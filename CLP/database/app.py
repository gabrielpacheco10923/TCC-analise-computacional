import streamlit as st
import pandas as pd
from database import init_db, get_summary, get_inspections, get_status, get_latest_plc_snapshot
from streamlit_autorefresh import st_autorefresh

st.set_page_config(page_title="TCC | Inspeção Visual", page_icon="🏭", layout="wide")
init_db()
st_autorefresh(interval=2000, key="atualizacao_dashboard")

st.markdown("""
<style>
.stApp {background:#071321;color:#e8f0fc}
[data-testid='stSidebar'] {background:#0b1727;border-right:1px solid #20354d}
[data-testid='stMetric'] {background:#10243a;border:1px solid #203a55;padding:14px;border-radius:12px}
.block-container {padding-top:1.2rem}
h1,h2,h3 {color:#edf5ff}
</style>
""", unsafe_allow_html=True)


def identificar_classificacao(row):
    detalhes = row.get("details", {})
    if not isinstance(detalhes, dict):
        detalhes = {}

    classificacao = str(detalhes.get("classificacao", "")).strip().upper()
    cor = str(row.get("color_name") or "").strip().lower()
    defeito = str(row.get("defect") or "").strip().lower()

    if classificacao == "A":
        return "A — Vermelha"
    if classificacao == "B":
        if "mista" in defeito:
            return "B — Mista (legado)"
        return "B — Verde"
    if classificacao == "C":
        return "C — Aprovada"

    # Compatibilidade com registros antigos que não possuíam classificação.
    if "mista" in defeito:
        return "B — Mista (legado)"
    if cor == "vermelho":
        return "A — Vermelha"
    if cor == "verde":
        return "B — Verde"
    if str(row.get("result", "")).upper() == "APROVADA":
        return "C — Aprovada"
    return "Não identificada"


with st.sidebar:
    st.markdown("## 🏭 TCC · Inspeção Visual")
    page = st.radio("Navegação", ["Visão geral", "Inspeções", "Relatórios", "CLP / Integração"])
    st.divider()
    st.caption("Python · OpenCV · Finder OPTA · Modbus TCP")

summary = get_summary()
status = get_status()
df = pd.DataFrame(get_inspections(limit=500))
plc = get_latest_plc_snapshot()

if not df.empty:
    df["classification"] = df.apply(identificar_classificacao, axis=1)
    df["match_percent"] = pd.to_numeric(df["match_percent"], errors="coerce")
    df["timestamp"] = pd.to_datetime(df["timestamp"], errors="coerce")

if page == "Visão geral":
    st.title("Painel de Inspeção Industrial")
    st.caption("Inspeção visual, qualidade e estado da automação.")

    cols = st.columns(4)
    cols[0].metric("Peças inspecionadas", f"{summary['total']:,}".replace(",", "."))
    cols[1].metric("Aprovadas", f"{summary['approved']:,}".replace(",", "."))
    cols[2].metric("Reprovadas", f"{summary['rejected']:,}".replace(",", "."))
    cols[3].metric("Correspondência média", f"{summary['avg_match']:.2f}%")

    st.subheader("Classificação das peças")
    if not df.empty:
        contagem = df["classification"].value_counts()
        a, b, c = st.columns(3)
        a.metric("Classe A · Vermelha", int(contagem.get("A — Vermelha", 0)))
        b.metric("Classe B · Verde", int(contagem.get("B — Verde", 0)))
        c.metric("Classe C · Aprovada", int(contagem.get("C — Aprovada", 0)))
        st.caption("Contagem das classificações nos últimos 500 registros carregados.")
        st.bar_chart(contagem)
    else:
        st.info("As classificações aparecerão após as primeiras inspeções.")

    left, right = st.columns([1.1, 1])
    with left:
        st.subheader("Última inspeção")
        if not df.empty:
            last = df.iloc[0]
            result = str(last.get("result", "—")).upper()
            st.markdown("### " + ("🟢 " if result == "APROVADA" else "🔴 ") + result)
            st.write("Classificação:", last.get("classification", "Não identificada"))
            st.write("Cor analisada:", str(last.get("color_name") or "—").capitalize())
            st.metric("Correspondência de cor", f"{float(last.get('match_percent') or 0):.2f}%")
            st.caption(f"ID {last.get('inspection_id')} · {last.get('timestamp')}")
            st.progress(min(max(float(last.get("match_percent") or 0) / 100, 0), 1))
        else:
            st.info("Sem inspeções. Integre o programa principal com inspection_bridge.py.")

    with right:
        st.subheader("Correspondência ao longo do tempo")
        if not df.empty:
            plot = df.dropna(subset=["match_percent", "timestamp"]).sort_values("timestamp")
            if not plot.empty:
                st.line_chart(plot.set_index("timestamp")["match_percent"])
        else:
            st.info("O gráfico aparecerá quando o programa registrar inspeções.")

    st.divider()
    st.subheader("Inspeções recentes")
    if not df.empty:
        columns = ["inspection_id", "timestamp", "classification", "result",
                   "match_percent", "color_name", "defect"]
        st.dataframe(df[columns].head(10), use_container_width=True, hide_index=True)

    st.subheader("Estado dos componentes")
    a, b, c = st.columns(3)
    for col, key, label in [
        (a, "opencv", "Python / OpenCV"),
        (b, "opta", "Finder OPTA"),
        (c, "arduino", "Arduino")
    ]:
        with col:
            col.metric(label, str(status.get(key, "desconhecido")).capitalize())
            col.caption(status.get(key + "_detail", "Sem atualização."))

elif page == "Inspeções":
    st.title("Histórico de inspeções")
    if df.empty:
        st.info("Ainda não existem registros.")
    else:
        a, b, c, d = st.columns(4)
        results = sorted(df["result"].dropna().unique())
        chosen_results = a.multiselect("Resultado", results, default=results)
        classes = sorted(df["classification"].dropna().unique())
        chosen_classes = b.multiselect("Classificação", classes, default=classes)
        colors = sorted(df["color_name"].dropna().unique())
        chosen_colors = c.multiselect("Cor", colors, default=colors)
        minimum = d.slider("Correspondência mínima (%)", 0, 100, 0)

        filtered = df[
            df["result"].isin(chosen_results)
            & df["classification"].isin(chosen_classes)
            & df["color_name"].isin(chosen_colors)
        ]
        filtered = filtered[filtered["match_percent"].fillna(0) >= minimum]

        columns = ["inspection_id", "timestamp", "classification", "result",
                   "match_percent", "color_name", "defect"]
        st.dataframe(filtered[columns], use_container_width=True, hide_index=True)
        st.download_button(
            "Exportar CSV",
            filtered[columns].to_csv(index=False).encode("utf-8-sig"),
            "inspecoes_tcc.csv",
            "text/csv"
        )

elif page == "Relatórios":
    st.title("Relatórios")
    if df.empty:
        st.info("Sem dados para gerar relatórios.")
    else:
        a, b, c = st.columns(3)
        a.metric("Total no histórico carregado", len(df))
        b.metric("Taxa de aprovação", f"{df['result'].eq('APROVADA').mean() * 100:.2f}%")
        c.metric("Correspondência média", f"{df['match_percent'].mean():.2f}%")

        st.subheader("Quantidade por classificação")
        st.bar_chart(df["classification"].value_counts())

        st.subheader("Resultados")
        st.bar_chart(df["result"].value_counts())

        st.subheader("Correspondência média por cor")
        media_cor = df.groupby("color_name")["match_percent"].mean().dropna()
        if not media_cor.empty:
            st.bar_chart(media_cor)

        st.download_button(
            "Baixar histórico CSV",
            df.to_csv(index=False).encode("utf-8-sig"),
            "historico_inspecoes.csv",
            "text/csv"
        )

else:
    st.title("CLP / Integração")
    st.warning("O dashboard não abre uma segunda conexão Modbus. Ele exibe somente os dados que seu programa publicar.")
    if plc:
        st.subheader("Último estado publicado do OPTA")
        st.json(plc)
    else:
        st.info("Nenhum estado do OPTA publicado ainda.")

    st.code(
        "OpenCV → decisão da inspeção → ponte Python/SQLite → Dashboard\n"
        "Python/PyModbus ↔ Finder OPTA via Modbus TCP",
        language="text"
    )
    st.markdown("Exemplo de integração no seu programa:")
    st.code(
        "from inspection_bridge import log_inspection, set_component_status, publish_plc_snapshot\n\n"
        "log_inspection(result='REPROVADA', match_percent=percentual, "
        "color_name='vermelho', details={'classificacao': 'A'})\n"
        "log_inspection(result='REPROVADA', match_percent=percentual, "
        "color_name='verde', details={'classificacao': 'B'})\n"
        "log_inspection(result='APROVADA', match_percent=percentual, "
        "color_name='outra cor', details={'classificacao': 'C'})",
        language="python"
    )
    st.caption("O dashboard não aciona saídas do CLP. Ele apenas apresenta os dados registrados no banco.")

st.divider()
st.caption("Atualização automática a cada 2 segundos · O dashboard não comanda os atuadores.")
