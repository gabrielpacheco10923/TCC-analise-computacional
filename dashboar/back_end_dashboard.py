import cv2
import numpy as np


class SistemaVisao:

  def __init__(self):
    self.rodando = False
    self.total_pecas = 0
    self.pecas_boas = 0
    self.pecas_defeituosas = 0
    self.cap = None

  def iniciar(self):
    self.rodando = True
    # Inicializa a sua câmera (0 para webcam padrão ou o índice/IP da sua câmera)
    self.cap = cv2.VideoCapture(0)

  def parar(self):
    self.rodando = False
    if self.cap and self.cap.isOpened():
      self.cap.release()

  def processar_frame(self):
    """Aqui você coloca o loop ou a chamada do seu código de visão computacional já pronto."""
    if not self.rodando or self.cap is None:
      return None

    ret, frame = self.cap.read()
    if not ret:
      return None

    # --- COLE SEU CÓDIGO DE VISÃO COMPUTACIONAL AQUI ---
    # Exemplo: detecção de cor, retângulos na tela, acionamento do atuador, etc.
    # Exemplo simples de texto na tela para teste:
    cv2.putText(
        frame,
        "Sistema Rodando - Inspecionando",
        (30, 40),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.8,
        (0, 255, 0),
        2,
    )

    # Retorne o frame processado pelo seu código
    return frame