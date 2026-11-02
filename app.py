
import streamlit as st
import pandas as pd
from database import init_db, get_summary, get_inspections, get_status, get_latest_plc_snapshot
from streamlit_autorefresh import st_autorefresh

st.set_page_config(page_title="TCC | Inspeção Visual", page_icon="🏭", layout="wide")
init_db()
st_autorefresh(interval=2000, key="atualizacao_dashboard")

st.markdown("<style>.stApp{background:#071321;color:#e8f0fc}[data-testid='stSidebar']{background:#0b1727;border-right:1px solid #20354d}[data-testid='stMetric']{background:#10243a;border:1px solid #203a55;padding:14px;border-radius:12px}.block-container{padding-top:1.2rem}h1,h2,h3{color:#edf5ff}</style>", unsafe_allow_html=True)

with st.sidebar:
    st.markdown("## 🏭 TCC · Inspeção Visual")
    page = st.radio("Navegação", ["Visão geral", "Inspeções", "Relatórios", "CLP / Integração"])
    st.divider()
    st.caption("Python · OpenCV · Finder OPTA · Modbus TCP")

summary = get_summary()
status = get_status()
df = pd.DataFrame(get_inspections(limit=500))
plc = get_latest_plc_snapshot()

if page == "Visão geral":
    st.title("Painel de Inspeção Industrial")
    st.caption("Inspeção visual, qualidade e estado da automação.")
    cols = st.columns(4)
    cols[0].metric("Peças inspecionadas", f"{summary['total']:,}".replace(",", "."))
    cols[1].metric("Aprovadas", f"{summary['approved']:,}".replace(",", "."))
    cols[2].metric("Reprovadas", f"{summary['rejected']:,}".replace(",", "."))
    cols[3].metric("Correspondência média", f"{summary['avg_match']:.2f}%")
    left, right = st.columns([1.1, 1])
    with left:
        st.subheader("Última inspeção")
        if not df.empty:
            last = df.iloc[0]
            result = str(last.get("result", "—")).upper()
            st.markdown("### " + ("🟢 " if result == "APROVADA" else "🔴 ") + result)
            st.metric("Correspondência de cor", f"{float(last.get('match_percent') or 0):.2f}%")
            st.write("Cor analisada:", str(last.get("color_name") or "—").capitalize())
            st.caption(f"ID {last.get('inspection_id')} · {last.get('timestamp')}")
            st.progress(min(max(float(last.get("match_percent") or 0)/100, 0), 1))
        else:
            st.info("Sem inspeções. Integre o programa principal com inspection_bridge.py.")
    with right:
        st.subheader("Correspondência ao longo do tempo")
        if not df.empty:
            plot = df.copy()
            plot["match_percent"] = pd.to_numeric(plot["match_percent"], errors="coerce")
            plot = plot.dropna(subset=["match_percent"]).sort_values("timestamp")
            if not plot.empty:
                st.line_chart(plot.set_index("timestamp")["match_percent"])
        else:
            st.info("O gráfico aparecerá quando o programa registrar inspeções.")
    st.divider()
    st.subheader("Inspeções recentes")
    if not df.empty:
        columns = [x for x in ["inspection_id","timestamp","result","match_percent","color_name","defect"] if x in df.columns]
        st.dataframe(df[columns].head(10), use_container_width=True, hide_index=True)
    st.subheader("Estado dos componentes")
    a,b,c = st.columns(3)
    for col,key,label in [(a,"opencv","Python / OpenCV"),(b,"opta","Finder OPTA"),(c,"arduino","Arduino")]:
        with col:
            col.metric(label, str(status.get(key,"desconhecido")).capitalize())
            col.caption(status.get(key+"_detail","Sem atualização."))

elif page == "Inspeções":
    st.title("Histórico de inspeções")
    if df.empty:
        st.info("Ainda não existem registros.")
    else:
        a,b,c = st.columns(3)
        results = sorted(df["result"].dropna().unique())
        chosen = a.multiselect("Resultado", results, default=results)
        colors = sorted(df["color_name"].dropna().unique())
        chosen_colors = b.multiselect("Cor", colors, default=colors)
        minimum = c.slider("Correspondência mínima (%)", 0, 100, 0)
        filtered = df[df["result"].isin(chosen) & df["color_name"].isin(chosen_colors)]
        filtered = filtered[pd.to_numeric(filtered["match_percent"], errors="coerce").fillna(0) >= minimum]
        st.dataframe(filtered, use_container_width=True, hide_index=True)
        st.download_button("Exportar CSV", filtered.to_csv(index=False).encode("utf-8-sig"), "inspecoes_tcc.csv", "text/csv")

elif page == "Relatórios":
    st.title("Relatórios")
    if df.empty:
        st.info("Sem dados para gerar relatórios.")
    else:
        df["match_percent"] = pd.to_numeric(df["match_percent"], errors="coerce")
        a,b,c = st.columns(3)
        a.metric("Total no histórico", len(df))
        b.metric("Taxa de aprovação", f"{df['result'].eq('APROVADA').mean()*100:.2f}%")
        c.metric("Correspondência média", f"{df['match_percent'].mean():.2f}%")
        st.bar_chart(df["result"].value_counts())
        st.bar_chart(df.groupby("color_name")["match_percent"].mean())
        st.download_button("Baixar histórico CSV", df.to_csv(index=False).encode("utf-8-sig"), "historico_inspecoes.csv", "text/csv")

else:
    st.title("CLP / Integração")
    st.warning("O dashboard não abre uma segunda conexão Modbus. Ele exibe somente os dados que seu programa publicar.")
    if plc:
        st.subheader("Último estado publicado do OPTA")
        st.json(plc)
    else:
        st.info("Nenhum estado do OPTA publicado ainda.")
    st.code("OpenCV → decisão da inspeção → ponte Python/SQLite → Dashboard\nPython/PyModbus ↔ Finder OPTA via Modbus TCP", language="text")
    st.markdown("Exemplo de integração no seu programa:")
    st.code("from inspection_bridge import log_inspection, set_component_status, publish_plc_snapshot\n\nlog_inspection(result='APROVADA', match_percent=nivel_maximo * 100, color_name='vermelho')\nset_component_status('opta', 'conectado', 'Modbus TCP')\npublish_plc_snapshot({'sinal_exemplo': True})", language="python")
    st.caption("O sinal_exemplo é ilustrativo. Publique somente valores realmente lidos do OPTA, usando os endereços configurados no seu projeto.")

st.divider()
st.caption("Dados reais só aparecem após integração com o programa principal. O dashboard não aciona saídas do CLP.")
