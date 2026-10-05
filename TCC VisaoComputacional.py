import numpy as np
import cv2
import conexao_clp
import keyboard

contador, contador_A, contador_B, contador_C, contador_D = 0, 0, 0, 0, 0

produto_presente = False

def cores_HSV():
    cor = {
        "vermelho": ([0, 100, 100], [10, 255, 255])
    }
    return cor

def calculo_pixels(pixels_encontrados, pixel_total):
    percentual = pixels_encontrados / pixel_total
    return percentual

if keyboard.is_pressed("L"):
    conexao_clp.clp.write_coil(0, True, )
elif keyboard.is_pressed("P"):
    conexao_clp.clp.write_coil(0, False, )
elif keyboard.is_pressed("+"):
    conexao_clp.clp.write_coil(1, True, )
elif keyboard.is_pressed("-"):
    conexao_clp.clp.write_coil(1, False, )

camera = cv2.VideoCapture(0)
vermelho_HSV = cores_HSV()

if not camera.isOpened():
    print("Não consegui abrir a câmera")
    exit()

while True:

    ret, frame = camera.read()

    if not ret:
        print("Não consegui capturar o frame")
        break

    cv2.imshow("Camera", frame)

    minimo = np.array(vermelho_HSV["vermelho"][0])
    maximo = np.array(vermelho_HSV["vermelho"][1])

    recorte = frame[200: 300, 200: 300]

    cv2.imshow("Recorte", recorte)

    recorte_hsv = cv2.cvtColor(recorte, cv2.COLOR_BGR2HSV)

    mascara = cv2.inRange(recorte_hsv,minimo, maximo)

    pixels_encontrados = cv2.countNonZero(mascara)

    pixel_total = mascara.shape[0] * mascara.shape[1]

    nivel = calculo_pixels(pixels_encontrados, pixel_total)

    tem_produto_agora = nivel> 0.05

    if tem_produto_agora != produto_presente:
        produto_presente = tem_produto_agora
        if (tem_produto_agora):

            if nivel >= 0.90 and tem_produto_agora == True:#%
                print("Vermelho Encontrado")
                contador += 1
                contador_A += 1

            elif nivel > 0.65 and nivel < 0.89 and tem_produto_agora == True:
                print("Vermelho Encontrado Nivel De Confiabilidade Alto")

                contador += 1
                contador_B += 1

            elif nivel >= 0.45 and nivel < 0.64 and tem_produto_agora == True:
                print("Vermelho Encontrado Nivel De Confiabilidade Medio")
                conexao_clp.clp.write_coil(3, True, )
                contador += 1
                contador_C += 1

            elif nivel > 0.01 and nivel < 0.45 and tem_produto_agora == True:
                print("Produto Com Confiabilidade Baixa!!!")
                conexao_clp.clp.write_coil(2, True, )
                contador += 1
                contador_D += 1

            else:
                conexao_clp.clp.write_coil(2, False, )
                conexao_clp.clp.write_coil(3, False, )
                conexao_clp.clp.write_coil(4, False, )

    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

camera.release()
cv2.destroyAllWindows()