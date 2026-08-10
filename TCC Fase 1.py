import numpy as np
import cv2



camera = cv2.VideoCapture(0)
cores_HSV ={
"vermelho": ([0,100, 100], [10,255, 255])
}

if not camera.isOpened():
    print("Não consegui abrir a câmera")
    exit()


while True:

    ret, frame = camera.read()

    if not ret:
        print("Não consegui capturar o frame")
        break

    cv2.imshow("Camera", frame)

    minimo = np.array(cores_HSV["vermelho"][0])
    maximo = np.array(cores_HSV["vermelho"][1])

    recorte = frame[200: 300, 200: 300]

    cv2.imshow("Recorte", recorte)

    recorte_hsv = cv2.cvtColor(recorte, cv2.COLOR_BGR2HSV)

    mascara = cv2.inRange(recorte_hsv,minimo, maximo)

    pixelsEncontrados = cv2.countNonZero(mascara)

    pixelTotal = mascara.shape[0] * mascara.shape[1]

    percentual = pixelsEncontrados / pixelTotal

    if percentual >= 0.02:
        print("Vermelho Encontrado")

    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

camera.release()
cv2.destroyAllWindows()