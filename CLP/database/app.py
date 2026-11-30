import json
import re

import pandas as pd
import streamlit as st
from database import init_db, get_summary, get_inspections, get_status, get_latest_plc_snapshot
from streamlit_autorefresh import st_autorefresh


st.set_page_config(
    page_title="TCC | Inspeção Visual",
    page_icon="🏭",
    layout="wide"
)

init_db()
st_autorefresh(interval=2000, key="atualizacao_dashboard")


st.markdown("""
<style>
.stApp {
    background: #071321;
    color: #e8f0fc;
}
[data-testid='stSidebar'] {
    background: #0b1727;
    border-right: 1px solid #20354d;
}
[data-testid='stMetric'] {
    background: #10243a;
    border: 1px solid #203a55;
    padding: 14px;
    border-radius: 12px;
}
.block-container {
    padding-top: 1.2rem;
    padding-bottom: 2rem;
}
h1, h2, h3 {
    color: #edf5ff;
}
div[data-testid='stDataFrame'] {
    border: 1px solid #203a55;
    border-radius: 10px;
}
</style>
""", unsafe_allow_html=True)


def identificar_classificacao(row):
    detalhes = row.get("details", {})

    if isinstance(detalhes, str):
        try:
            detalhes = json.loads(detalhes)
        except (json.JSONDecodeError, TypeError):
            detalhes = {}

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

    # Compatibilidade com registros antigos sem classificação explícita.
    if "mista" in defeito:
        return "B — Mista (legado)"
    if cor == "vermelho":
        return "A — Vermelha"
    if cor == "verde":
        return "B — Verde"
    if str(row.get("result", "")).upper() == "APROVADA":
        return "C — Aprovada"

    return "Não identificada"


def obter_contagem_i1(status, dataframe):
    # Primeiro tenta localizar o estado publicado pelo sensor no status dos componentes.
    for chave, valor in status.items():
        chave_normalizada = str(chave).strip().lower()

        if "sensor capacitivo i1" in chave_normalizada:
            texto = str(valor)

            if isinstance(valor, dict):
                texto = " ".join(str(item) for item in valor.values())

            encontrado = re.search(r"(\d+)", texto)
            if encontrado:
                return int(encontrado.group(1))

    # Caso o status não esteja disponível, usa o último valor salvo nos detalhes da inspeção.
    if not dataframe.empty and "details" in dataframe.columns:
        for detalhes in dataframe["details"]:
            if isinstance(detalhes, str):
                try:
                    detalhes = json.loads(detalhes)
                except (json.JSONDecodeError, TypeError):
                    detalhes = {}

            if isinstance(detalhes, dict) and "contador_sensor_I1" in detalhes:
                try:
                    return int(detalhes["contador_sensor_I1"])
                except (TypeError, ValueError):
                    pass

    return None


def formatar_numero(valor):
    try:
        return f"{int(valor):,}".replace(",", ".")
    except (TypeError, ValueError):
        return "0"


def formatar_percentual(valor):
    try:
        return f"{float(valor or 0):.2f}%"
    except (TypeError, ValueError):
        return "0,00%"


with st.sidebar:
    st.markdown("## 🏭 TCC · Inspeção Visual")
    page = st.radio(
        "Navegação",
        ["Visão geral", "Inspeções", "Relatórios"]
    )
    st.divider()
    st.caption("Python · OpenCV · Finder OPTA · Modbus TCP")
    st.caption("Supervisório de acompanhamento")


summary = get_summary()
status = get_status() or {}
df = pd.DataFrame(get_inspections(limit=500))
plc = get_latest_plc_snapshot()
contador_i1 = obter_contagem_i1(status, df)

if not df.empty:
    df["classification"] = df.apply(identificar_classificacao, axis=1)

    if "match_percent" in df.columns:
        df["match_percent"] = pd.to_numeric(df["match_percent"], errors="coerce")
    else:
        df["match_percent"] = 0

    if "timestamp" in df.columns:
        df["timestamp"] = pd.to_datetime(df["timestamp"], errors="coerce")

    for coluna in ["result", "color_name", "defect", "inspection_id"]:
        if coluna not in df.columns:
            df[coluna] = None


def mostrar_estado_componente(chave, nome):
    estado = status.get(chave, "Desconhecido")
    detalhe = status.get(chave + "_detail", "Sem atualização.")

    st.metric(nome, str(estado).capitalize())
    st.caption(str(detalhe))


if page == "Visão geral":
    st.title("Painel de Inspeção Industrial")
    st.caption("Acompanhamento da inspeção visual, classificação das peças e integração com a automação.")

    cols = st.columns(5)
    cols[0].metric("Peças inspecionadas", formatar_numero(summary.get("total", 0)))
    cols[1].metric("Aprovadas", formatar_numero(summary.get("approved", 0)))
    cols[2].metric("Reprovadas", formatar_numero(summary.get("rejected", 0)))
    cols[3].metric("Correspondência média", formatar_percentual(summary.get("avg_match", 0)))
    cols[4].metric(
        "Contagem do I1",
        formatar_numero(contador_i1) if contador_i1 is not None else "—"
    )

    st.divider()
    st.subheader("Classificação das peças")

    if not df.empty:
        contagem = df["classification"].value_counts()
        a, b, c = st.columns(3)
        a.metric("Classe A · Vermelha", int(contagem.get("A — Vermelha", 0)))
        b.metric("Classe B · Verde", int(contagem.get("B — Verde", 0)))
        c.metric("Classe C · Aprovada", int(contagem.get("C — Aprovada", 0)))
        st.caption("Distribuição das classificações nos últimos 500 registros carregados.")
        st.bar_chart(contagem)
    else:
        st.info("As classificações aparecerão após as primeiras inspeções.")

    left, right = st.columns([1.1, 1])

    with left:
        st.subheader("Última inspeção")

        if not df.empty:
            last = df.iloc[0]
            result = str(last.get("result", "—")).upper()
            simbolo = "🟢" if result == "APROVADA" else "🔴"

            st.markdown(f"### {simbolo} {result}")
            st.write("Classificação:", last.get("classification", "Não identificada"))
            st.write("Cor analisada:", str(last.get("color_name") or "—").capitalize())
            percentual = float(last.get("match_percent") or 0)
            st.metric("Correspondência de cor", f"{percentual:.2f}%")
            st.caption(f"ID {last.get('inspection_id')} · {last.get('timestamp')}")
            st.progress(min(max(percentual / 100, 0), 1))
        else:
            st.info("Sem inspeções registradas. Verifique a integração com inspection_bridge.py.")

    with right:
        st.subheader("Correspondência ao longo do tempo")

        if not df.empty:
            plot = df.dropna(subset=["match_percent"])

            if "timestamp" in plot.columns:
                plot = plot.dropna(subset=["timestamp"]).sort_values("timestamp")

            if not plot.empty and "timestamp" in plot.columns:
                st.line_chart(plot.set_index("timestamp")["match_percent"])
            else:
                st.info("Ainda não há dados suficientes para o gráfico.")
        else:
            st.info("O gráfico aparecerá quando o programa registrar inspeções.")

    st.divider()
    st.subheader("Inspeções recentes")

    if not df.empty:
        colunas = [
            "inspection_id", "timestamp", "classification", "result",
            "match_percent", "color_name", "defect"
        ]
        st.dataframe(df[colunas].head(10), use_container_width=True, hide_index=True)
    else:
        st.info("Nenhuma inspeção registrada.")

    st.divider()
    st.subheader("Estado dos componentes")

    a, b, c = st.columns(3)

    with a:
        mostrar_estado_componente("opencv", "Python / OpenCV")
    with b:
        mostrar_estado_componente("opta", "Finder OPTA")
    with c:
        mostrar_estado_componente("arduino", "Arduino")

    if contador_i1 is not None:
        st.caption(f"Sensor capacitivo I1 · Peças detectadas: {contador_i1}")


elif page == "Inspeções":
    st.title("Histórico de inspeções")
    st.caption("Consulte, filtre e exporte os registros realizados pelo sistema.")

    if df.empty:
        st.info("Ainda não existem registros.")
    else:
        a, b, c, d = st.columns(4)

        resultados = sorted(df["result"].dropna().astype(str).unique())
        escolhidos_resultados = a.multiselect(
            "Resultado", resultados, default=resultados
        )

        classificacoes = sorted(df["classification"].dropna().unique())
        escolhidas_classificacoes = b.multiselect(
            "Classificação", classificacoes, default=classificacoes
        )

        cores_disponiveis = sorted(df["color_name"].dropna().astype(str).unique())
        escolhidas_cores = c.multiselect(
            "Cor", cores_disponiveis, default=cores_disponiveis
        )

        minimo = d.slider("Correspondência mínima (%)", 0, 100, 0)

        filtrado = df[
            df["result"].astype(str).isin(escolhidos_resultados)
            & df["classification"].isin(escolhidas_classificacoes)
            & df["color_name"].astype(str).isin(escolhidas_cores)
        ]

        filtrado = filtrado[filtrado["match_percent"].fillna(0) >= minimo]

        colunas = [
            "inspection_id", "timestamp", "classification", "result",
            "match_percent", "color_name", "defect"
        ]

        st.write(f"Registros encontrados: **{len(filtrado)}**")
        st.dataframe(
            filtrado[colunas],
            use_container_width=True,
            hide_index=True
        )

        st.download_button(
            "Exportar inspeções filtradas (CSV)",
            filtrado[colunas].to_csv(index=False).encode("utf-8-sig"),
            "inspecoes_tcc.csv",
            "text/csv"
        )


elif page == "Relatórios":
    st.title("Relatórios")
    st.caption("Indicadores consolidados dos últimos 500 registros carregados.")

    if df.empty:
        st.info("Sem dados para gerar relatórios.")
    else:
        taxa_aprovacao = df["result"].astype(str).str.upper().eq("APROVADA").mean() * 100
        correspondencia_media = df["match_percent"].mean()

        a, b, c = st.columns(3)
        a.metric("Total no histórico carregado", formatar_numero(len(df)))
        b.metric("Taxa de aprovação", f"{taxa_aprovacao:.2f}%")
        c.metric("Correspondência média", formatar_percentual(correspondencia_media))

        st.divider()
        st.subheader("Quantidade por classificação")
        st.bar_chart(df["classification"].value_counts())

        st.subheader("Resultados")
        st.bar_chart(df["result"].astype(str).str.upper().value_counts())

        st.subheader("Correspondência média por cor")
        media_cor = df.groupby("color_name")["match_percent"].mean().dropna()

        if not media_cor.empty:
            st.bar_chart(media_cor)
        else:
            st.info("Não há dados de correspondência por cor.")

        st.download_button(
            "Baixar histórico completo (CSV)",
            df.to_csv(index=False).encode("utf-8-sig"),
            "historico_inspecoes.csv",
            "text/csv"
        )



st.divider()
st.caption(
    "Atualização automática a cada 2 segundos · "
    "Dashboard de supervisão: não comanda os atuadores."
)
