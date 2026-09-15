import time
import cv2
import streamlit as st
from backend import SistemaVisao

# Configuração da página do supervisório
st.set_page_config(
    page_title="Supervisório - Separação de Peças", page_icon="⚙️", layout="wide"
)

# Mantém a instância do backend ativa na sessão
if "sistema" not in st.session_state:
    st.session_state.sistema = SistemaVisao()

sistema = st.session_state.sistema

# --- TELA DO DASHBOARD ---
st.title("🏭 Painel Supervisório - Separação de Peças por Cor")
st.markdown(
    "Interface de monitoramento em tempo real integrada ao seu backend de Visão"
    " Computacional."
)

# Barra Lateral de Controle
with st.sidebar:
    st.header("🎛️ Controles")

    if st.button("▶ Ligar Sistema / Esteira", type="primary", use_container_width=True):
        sistema.iniciar()
        st.rerun()

    if st.button("⏹ Parar Sistema", use_container_width=True):
        sistema.parar()
        st.rerun()

    st.divider()
    st.info("O sistema lê os dados do seu backend Python automaticamente.")

# Indicadores (KPIs) no topo
col1, col2, col3, col4 = st.columns(4)
col1.metric(
    "Status da Esteira", "EM OPERAÇÃO" if sistema.rodando else "PARADA"
)
col2.metric("Total de Peças", sistema.total_pecas)
col3.metric("Peças Aprovadas", sistema.pecas_boas)
col4.metric("Peças Rejeitadas", sistema.pecas_defeituosas)

st.markdown("---")

# Layout central: Vídeo da Câmera e Logs
col_video, col_status = st.columns([1.5, 1])

with col_video:
    st.subheader("📹 Visão da Câmera (Tempo Real)")
    video_placeholder = st.empty()

with col_status:
    st.subheader("📊 Status Operacional")
    log_placeholder = st.empty()

# --- LOOP DE ATUALIZAÇÃO DA TELA ---
if sistema.rodando:
    log_placeholder.success("🟢 Câmera ativa e processando frames.")

    # Loop para manter a tela atualizando o vídeo em tempo real
    while sistema.rodando:
        frame = sistema.processar_frame()

        if frame is not None:
            # O OpenCV usa BGR, o Streamlit precisa de RGB
            frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            video_placeholder.image(
                frame_rgb, channels="RGB", use_container_width=True
            )

        time.sleep(0.03)  # Taxa de atualização aproximada (~30 FPS)
        st.rerun()  # Atualiza o painel visual
else:
    video_placeholder.info(
        "⏹️ O sistema está parado. Clique em **'Ligar Sistema / Esteira'** na"
        " barra lateral."
    )
    log_placeholder.warning("🔴 Sistema em espera.")