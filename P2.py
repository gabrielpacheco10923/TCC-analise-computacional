import cv2

# Abre a câmera. O número 0 significa "primeira câmera conectada"
# (geralmente a webcam padrão). Se você tiver mais de uma câmera,
# pode ser 1, 2, etc.
camera = cv2.VideoCapture(0)

# Verifica se a câmera abriu corretamente
if not camera.isOpened():
    print("Não consegui abrir a câmera")
    exit()

# Loop infinito: fica lendo frame por frame da câmera até você mandar parar
while True:
    # camera.read() devolve dois valores:
    # - ret: True/False, se conseguiu ler o frame ou não
    # - frame: a imagem em si (um array, como já vimos)
    ret, frame = camera.read()

    if not ret:
        print("Não consegui capturar o frame")
        break

    # Mostra o frame numa janela chamada "Camera"
    cv2.imshow("Camera", frame)

    # Espera 1 milissegundo por uma tecla. Se for 'q', sai do loop.
    # O "& 0xFF" é um detalhe técnico de compatibilidade, pode ignorar por ora.
    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

# Libera a câmera e fecha as janelas abertas
camera.release()
cv2.destroyAllWindows()