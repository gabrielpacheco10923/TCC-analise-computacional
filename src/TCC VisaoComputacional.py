
import numpy as np
import cv2
import conexao_clp
import keyboard
import time
from CLP.database.database import (
    init_db,
    add_inspection,
    set_status,
    publish_plc_snapshot as _publish_plc_snapshot
)

# COILS (Saídas)
# 0 = Sistema
# 1 = Esteira
# 2 = Atuador 1
# 3 = Atuador 2

# DISCRETE INPUTS (Entradas)
# 0 = I1 - Sensor Óptico
# 1 = I2 - Sensor Indutivo
# 2 = I3 - Sensor Rampa 1
# 3 = I4 - Sensor Rampa 2

# Faixas HSV (H: 0-179, S: 0-255, V: 0-255)
HSV_VERMELHO_MIN = [0, 100, 100]
HSV_VERMELHO_MAX = [10, 255, 255]
HSV_VERDE_MIN = [40, 80, 70]
HSV_VERDE_MAX = [85, 255, 255]


COIL_ESTEIRA = 1
COIL_ATUADOR_1 = 2
COIL_ATUADOR_2 = 3


ENDERECO_SENSOR_OPTICO = 0


USAR_SENSOR = True
SENSOR_INVERTIDO = True

ATRASO_ATUADOR_1 = 1.0
ATRASO_ATUADOR_2 = 1.0
DURACAO_ACIONAMENTO = 1.0
TEMPO_RECUO = 0.5

# Limites da triagem
LIMITE_VERMELHA = 0.10
LIMITE_VERDE = 0.10

contador, contador_A, contador_B, contador_C = 0, 0, 0, 0
contador_sensor = 0

produto_presente = False

nivel_vermelho_maximo = 0
nivel_verde_maximo = 0

# Indica se existe uma peça reprovada aguardando confirmação do sensor
reprovada_pendente = False

agendamentos = []

sensor_optico_ultimo = False
sensor_optico_anterior = False
sensor_erro_avisado = False


def acionar(coil, valor):
    resposta = conexao_clp.clp.write_coil(coil, valor)

    if resposta.isError():
        print(f"ERRO ao acionar coil {coil}: {resposta}")
    else:
        print("coil", coil, "->", valor)


def ler_sensor_optico():

    global sensor_optico_ultimo, sensor_erro_avisado

    try:
        resposta = conexao_clp.clp.read_discrete_inputs(
            ENDERECO_SENSOR_OPTICO
        )

        if resposta.isError():
            if not sensor_erro_avisado:
                print(f"Erro ao ler o sensor: {resposta}")
                sensor_erro_avisado = True
        else:
            sensor_optico_ultimo = (
                bool(resposta.bits[0]) != SENSOR_INVERTIDO
            )
            sensor_erro_avisado = False

    except Exception as erro:
        if not sensor_erro_avisado:
            print(f"Erro ao ler o sensor: {erro}")
            sensor_erro_avisado = True

    return sensor_optico_ultimo


def registrar(**dados):
    try:
        add_inspection(**dados)
    except Exception as erro:
        print(f"Erro ao registrar no dashboard: {erro}")


def atualizar_contagem_sensor():
    try:
        set_status(
            "opta",
            "Contagem",
            f"Peças detectadas pelo sensor óptico: {contador_sensor}"
        )
    except Exception as erro:
        print(f"Erro ao atualizar contagem do sensor: {erro}")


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
        "vermelho": (HSV_VERMELHO_MIN, HSV_VERMELHO_MAX),
        "verde": (HSV_VERDE_MIN, HSV_VERDE_MAX)
    }
    return cor


def calculo_pixels(pixels_encontrados, pixel_total):
    percentual = pixels_encontrados / pixel_total
    return percentual


camera = cv2.VideoCapture(0)
cores = cores_HSV()

if not camera.isOpened():
    print("Não Foi Possivel Usar A Câmera")
    exit()

teclas_anteriores = set()

try:
    # Estado inicial dos atuadores/coils
    acionar(COIL_ATUADOR_1, False)
    acionar(COIL_ATUADOR_2, False)
    acionar(COIL_ESTEIRA, True)

    atualizar_contagem_sensor()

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

        # Leitura do sensor óptico
        if USAR_SENSOR:
            sensor_optico_atual = ler_sensor_optico()

            if sensor_optico_atual and not sensor_optico_anterior:

                contador_sensor += 1
                atualizar_contagem_sensor()

                if reprovada_pendente:
                    print("Sensor óptico: passagem de peça reprovada confirmada")

                    # A reprovação já foi registrada pela câmera.
                    # Apenas confirma a passagem e limpa o estado.
                    reprovada_pendente = False

                else:
                    print("Sensor óptico: peça sem reprovação pendente -> aprovada")

                    contador += 1
                    contador_C += 1

                    registrar(
                        result="APROVADA",
                        match_percent=0,
                        color_name="outra cor",
                        defect=None,
                        details={
                            "classificacao": "C",
                            "contador_sensor_I1": contador_sensor
                        }
                    )

            sensor_optico_anterior = sensor_optico_atual

        ret, frame = camera.read()

        if not ret:
            print("Não consegui capturar o frame")
            break

        cv2.imshow("Camera", frame)

        recorte = frame[200:300, 200:300]

        cv2.imshow("Recorte", recorte)

        recorte_hsv = cv2.cvtColor(recorte, cv2.COLOR_BGR2HSV)

        # Detecção do vermelho
        minimo_vermelho = np.array(cores["vermelho"][0])
        maximo_vermelho = np.array(cores["vermelho"][1])

        mascara_vermelho = cv2.inRange(
            recorte_hsv, minimo_vermelho, maximo_vermelho
        )

        pixels_vermelhos = cv2.countNonZero(mascara_vermelho)

        # Detecção do verde
        minimo_verde = np.array(cores["verde"][0])
        maximo_verde = np.array(cores["verde"][1])

        mascara_verde = cv2.inRange(
            recorte_hsv, minimo_verde, maximo_verde
        )

        pixels_verdes = cv2.countNonZero(mascara_verde)

        pixel_total = mascara_vermelho.shape[0] * mascara_vermelho.shape[1]

        nivel_vermelho = calculo_pixels(pixels_vermelhos, pixel_total)
        nivel_verde = calculo_pixels(pixels_verdes, pixel_total)

        tem_produto_agora = max(nivel_vermelho, nivel_verde) > 0.05

        if tem_produto_agora:
            if nivel_vermelho > nivel_vermelho_maximo:
                nivel_vermelho_maximo = nivel_vermelho

            if nivel_verde > nivel_verde_maximo:
                nivel_verde_maximo = nivel_verde

        if tem_produto_agora != produto_presente:
            produto_presente = tem_produto_agora

            if not tem_produto_agora:

                vermelho_detectado = (
                    nivel_vermelho_maximo >= LIMITE_VERMELHA
                )

                verde_detectado = (
                    nivel_verde_maximo >= LIMITE_VERDE
                )

                if vermelho_detectado and (
                    not verde_detectado
                    or nivel_vermelho_maximo >= nivel_verde_maximo
                ):

                    print(
                        f"Peça vermelha ({nivel_vermelho_maximo:.2f}) "
                        "-> agenda atuador 1"
                    )

                    agendar(COIL_ATUADOR_1, ATRASO_ATUADOR_1)

                    contador += 1
                    contador_A += 1
                    reprovada_pendente = True

                    registrar(
                        result="REPROVADA",
                        match_percent=nivel_vermelho_maximo * 100,
                        color_name="vermelho",
                        defect="Peça vermelha",
                        details={
                            "classificacao": "A",
                            "contador_sensor_I1": contador_sensor
                        }
                    )

                elif verde_detectado:

                    print(
                        f"Peça verde ({nivel_verde_maximo:.2f}) "
                        "-> agenda atuador 2"
                    )

                    agendar(COIL_ATUADOR_2, ATRASO_ATUADOR_2)

                    contador += 1
                    contador_B += 1
                    reprovada_pendente = True

                    registrar(
                        result="REPROVADA",
                        match_percent=nivel_verde_maximo * 100,
                        color_name="verde",
                        defect="Peça verde",
                        details={
                            "classificacao": "B",
                            "contador_sensor_I1": contador_sensor
                        }
                    )

                else:
                    print("Outra cor ou abaixo do limite -> aguarda sensor óptico")

                nivel_vermelho_maximo = 0
                nivel_verde_maximo = 0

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
