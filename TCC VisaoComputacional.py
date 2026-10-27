import numpy as np
import cv2
import conexao_clp
import keyboard
import time

COIL_ATUADOR_1 = 2
COIL_ATUADOR_2 = 3
conexao_clp.clp.write_coil(1, True)

ATRASO_ATUADOR_1 = 1.0
ATRASO_ATUADOR_2 = 1.0
DURACAO_ACIONAMENTO = 1.0

contador, contador_A, contador_B, contador_C, contador_D = 0, 0, 0, 0, 0
produto_presente = False
nivel_maximo = 0
agendamentos = []

def acionar(coil, valor):
    conexao_clp.clp.write_coil(coil, valor)
    print("coil", coil, "->", valor)

def agendar(coil, atraso):
    liga_em = time.monotonic() + atraso
    desliga_em = liga_em + DURACAO_ACIONAMENTO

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

acionar(COIL_ATUADOR_1, False)
acionar(COIL_ATUADOR_2, False)

teclas_anteriores = set()

try:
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

        tem_produto_agora = nivel > 0.05

        if tem_produto_agora and nivel > nivel_maximo:
            nivel_maximo = nivel

        if tem_produto_agora != produto_presente:
            produto_presente = tem_produto_agora

            if not tem_produto_agora:

                if nivel_maximo >= 0.90:
                    print(f"Vermelho Encontrado ({nivel_maximo:.2f})")
                    contador += 1
                    contador_A += 1

                elif nivel_maximo >= 0.65:
                    print(f"Vermelho Encontrado Nivel De Confiabilidade Alto ({nivel_maximo:.2f})")
                    contador += 1
                    contador_B += 1

                else:
                    print(f"Produto Com Confiabilidade Baixa!!! ({nivel_maximo:.2f})")
                    agendar(COIL_ATUADOR_1, ATRASO_ATUADOR_1)
                    contador += 1
                    contador_D += 1

                nivel_maximo = 0

        verificar_agendamentos()

        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

finally:
    for ag in agendamentos:
        if ag["ligado"]:
            try:
                acionar(ag["coil"], False)
            except Exception:
                pass

    for coil in [COIL_ATUADOR_1, COIL_ATUADOR_2]:
        try:
            acionar(coil, False)
        except Exception as erro:
            print(f"Erro ao desligar bobina {coil}: {erro}")

    camera.release()
    cv2.destroyAllWindows()