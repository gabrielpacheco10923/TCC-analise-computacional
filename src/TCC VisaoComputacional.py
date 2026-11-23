import numpy as np
import cv2
import conexao_clp
import keyboard
import time
from CLP.database.inspection_bridge import log_inspection


# COILS (Saídas)
# 0 = Sistema
# 1 = Esteira
# 2 = Atuador 1
# 3 = Atuador 2

# DISCRETE INPUTS (Entradas)
# 0 = I1 - Sensor Capacitivo
# 1 = I2 - Sensor Indutivo
# 2 = I3 - Sensor Rampa 1
# 3 = I4 - Sensor Rampa 2

COIL_ESTEIRA = 1
COIL_ATUADOR_1 = 2
COIL_ATUADOR_2 = 3


ENDERECO_SENSOR_CAPACITIVO = 0   # I1
ENDERECO_SENSOR_INDUTIVO = 1     # I2


USAR_SENSOR = True
SENSOR_INVERTIDO = False   # True se o sensor for NC

ATRASO_ATUADOR_1 = 1.0
ATRASO_ATUADOR_2 = 1.0
DURACAO_ACIONAMENTO = 1.0
TEMPO_RECUO = 0.5

# limites da triagem (valores de chute, calibrar no laboratório com valores media baixa de valores de pico)
LIMITE_VERMELHA = 0.90
LIMITE_MISTA = 0.25

contador, contador_A, contador_B, contador_C = 0, 0, 0, 0
produto_presente = False
nivel_maximo = 0
agendamentos = []

sensor_capacitivo_ultimo = False
sensor_erro_avisado = False


def acionar(coil, valor):
    resposta = conexao_clp.clp.write_coil(coil, valor)

    if resposta.isError():
        print(f"ERRO ao acionar coil {coil}: {resposta}")
    else:
        print("coil", coil, "->", valor)


def ler_sensor_capacitivo():

    global sensor_capacitivo_ultimo, sensor_erro_avisado
    try:
        resposta = conexao_clp.clp.read_discrete_inputs(ENDERECO_SENSOR_CAPACITIVO)
        if resposta.isError():
            if not sensor_erro_avisado:
                print(f"Erro ao ler o sensor: {resposta}")
                sensor_erro_avisado = True
        else:
            sensor_capacitivo_ultimo = bool(resposta.bits[0]) != SENSOR_INVERTIDO
            sensor_erro_avisado = False
    except Exception as erro:
        if not sensor_erro_avisado:
            print(f"Erro ao ler o sensor: {erro}")
            sensor_erro_avisado = True
    return sensor_capacitivo_ultimo


def registrar(**dados):
    try:
        log_inspection(**dados)
    except Exception as erro:
        print(f"Erro ao registrar no dashboard: {erro}")


def agendar(coil, atraso):
    liga_em = time.monotonic() + atraso
    desliga_em = liga_em + DURACAO_ACIONAMENTO

    for ag in agendamentos:
        if ag["coil"] == coil and liga_em <= ag["desliga_em"] + TEMPO_RECUO:
            ag["desliga_em"] = max(ag["desliga_em"], desliga_em)
            return

    agendamentos.append({
        "coil": coil,
        "liga_em": liga_em,
        "desliga_em": desliga_em,
        "ligado": False,
    })


def verificar_agendamentos():
    agora = time.monotonic()

    for ag in agendamentos[:]:
        if not ag["ligado"] and agora >= ag["liga_em"]:
            acionar(ag["coil"], True)
            ag["ligado"] = True

        if agora >= ag["desliga_em"]:
            if ag["ligado"]:
                acionar(ag["coil"], False)

            agendamentos.remove(ag)


def cores_HSV():
    cor = {
        "vermelho": ([0, 100, 100], [10, 255, 255])
    }
    return cor


def calculo_pixels(pixels_encontrados, pixel_total):
    percentual = pixels_encontrados / pixel_total
    return percentual


camera = cv2.VideoCapture(0)
vermelho_HSV = cores_HSV()

if not camera.isOpened():
    print("Não Foi Possivel Usar A Câmera")
    exit()

teclas_anteriores = set()

try:
   #Estado Inicial Dos Atuadores/coils
    acionar(COIL_ATUADOR_1, False)
    acionar(COIL_ATUADOR_2, False)
    acionar(COIL_ESTEIRA, True)

    while True:

        teclas_atuais = {
            tecla for tecla in ["l", "p", "+", "-"]
            if keyboard.is_pressed(tecla)
        }

        novas_teclas = teclas_atuais - teclas_anteriores

        if "l" in novas_teclas:
            conexao_clp.clp.write_coil(0, True)

        elif "p" in novas_teclas:
            conexao_clp.clp.write_coil(0, False)

        if "+" in novas_teclas:
            conexao_clp.clp.write_coil(1, True)

        elif "-" in novas_teclas:
            conexao_clp.clp.write_coil(1, False)

        teclas_anteriores = teclas_atuais

        ret, frame = camera.read()

        if not ret:
            print("Não consegui capturar o frame")
            break

        cv2.imshow("Camera", frame)

        minimo = np.array(vermelho_HSV["vermelho"][0])
        maximo = np.array(vermelho_HSV["vermelho"][1])

        recorte = frame[200:300, 200:300]

        cv2.imshow("Recorte", recorte)

        recorte_hsv = cv2.cvtColor(recorte, cv2.COLOR_BGR2HSV)

        mascara = cv2.inRange(recorte_hsv, minimo, maximo)

        pixels_encontrados = cv2.countNonZero(mascara)

        pixel_total = mascara.shape[0] * mascara.shape[1]

        nivel = calculo_pixels(pixels_encontrados, pixel_total)

        # presenca da peca: sensor (laboratorio) ou nivel de vermelho (casa)
        if USAR_SENSOR:
            tem_produto_agora = ler_sensor_capacitivo()
        else:
            tem_produto_agora = nivel > 0.05

        if tem_produto_agora and nivel > nivel_maximo:
            nivel_maximo = nivel

        if tem_produto_agora != produto_presente:
            produto_presente = tem_produto_agora

            if not tem_produto_agora:

                if nivel_maximo >= LIMITE_VERMELHA:
                    print(f"Peça toda vermelha ({nivel_maximo:.2f}) -> atuador 1")
                    agendar(COIL_ATUADOR_1, ATRASO_ATUADOR_1)
                    contador += 1
                    contador_A += 1
                    registrar(
                        result="REPROVADA",
                        match_percent=nivel_maximo * 100,
                        color_name="vermelho",
                        defect="Peça toda vermelha",
                        details={"classificacao": "A"}
                    )

                elif nivel_maximo >= LIMITE_MISTA:
                    print(f"Peça mista ({nivel_maximo:.2f}) -> atuador 2")
                    agendar(COIL_ATUADOR_2, ATRASO_ATUADOR_2)
                    contador += 1
                    contador_B += 1
                    registrar(
                        result="REPROVADA",
                        match_percent=nivel_maximo * 100,
                        color_name="vermelho",
                        defect="Peça mista",
                        details={"classificacao": "B"}
                    )

                else:
                    print(f"Outra cor ({nivel_maximo:.2f}) -> passa reto")
                    contador += 1
                    contador_C += 1
                    registrar(
                        result="APROVADA",
                        match_percent=nivel_maximo * 100,
                        color_name="vermelho",
                        defect=None,
                        details={"classificacao": "C"}
                    )

                nivel_maximo = 0

        verificar_agendamentos()

        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

finally:
    for coil in [COIL_ATUADOR_1, COIL_ATUADOR_2, COIL_ESTEIRA]:
        try:
            acionar(coil, False)
        except Exception as erro:
            print(f"Erro ao desligar coil {coil}: {erro}")

    camera.release()
    cv2.destroyAllWindows()