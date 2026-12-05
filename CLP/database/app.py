import json
import re
import io
import unicodedata
from html import escape
import pandas as pd
import streamlit as st
from database import init_db, get_summary, get_inspections, get_status
from streamlit_autorefresh import st_autorefresh
try:
    import plotly.express as px
except ImportError:
    px = None
st.set_page_config(page_title='TCC | Inspeção Visual', page_icon='🏭', layout='wide')
init_db()
st_autorefresh(interval=2000, key='atualizacao_dashboard')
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
.overview-card {
    border: 1px solid #29435f;
    border-radius: 16px;
    padding: 20px 22px;
    min-height: 245px;
    box-shadow: 0 8px 24px rgba(0,0,0,.16);
}
.overview-card.approved {
    background: linear-gradient(135deg, rgba(18,105,72,.42), rgba(10,39,39,.96));
    border-color: #2f9d70;
}
.overview-card.rejected {
    background: linear-gradient(135deg, rgba(142,42,52,.48), rgba(48,22,34,.97));
    border-color: #d34f5d;
}
.overview-card.unknown {
    background: linear-gradient(135deg, rgba(48,72,96,.58), rgba(13,29,46,.98));
    border-color: #496782;
}
.card-eyebrow { color: #c5d4e5; font-size: .82rem; letter-spacing: .08em; text-transform: uppercase; }
.card-result { color: #fff; font-size: 1.8rem; font-weight: 800; margin: 8px 0 16px; }
.card-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 12px 20px; }
.card-field-label { color: #b7c8da; font-size: .78rem; }
.card-field-value { color: #f4f8fc; font-size: 1rem; font-weight: 650; overflow-wrap: anywhere; }
.match-track { width: 100%; height: 10px; border-radius: 20px; background: rgba(4,14,25,.55); overflow: hidden; margin-top: 8px; }
.match-fill { height: 100%; border-radius: 20px; background: #56c7a2; }
.rejected .match-fill { background: #ff7d86; }
.classification-chart { background: #0c1c2d; border: 1px solid #203a55; border-radius: 14px; padding: 18px 20px; }
.classification-row { display: grid; grid-template-columns: minmax(135px, 1.1fr) 3fr auto; align-items: center; gap: 14px; margin: 13px 0; }
.classification-label { color: #e8f0fc; font-size: .9rem; }
.classification-track { height: 13px; background: #1b3046; border-radius: 20px; overflow: hidden; }
.classification-fill { height: 100%; border-radius: 20px; }
.classification-count { color: #f4f8fc; font-weight: 750; white-space: nowrap; font-variant-numeric: tabular-nums; }
.chart-panel { background: #0c1c2d; border: 1px solid #203a55; border-radius: 14px; padding: 16px 18px 10px; }
.chart-meta { display: flex; flex-wrap: wrap; gap: 10px 22px; margin: 0 0 8px; color: #c5d4e5; font-size: .85rem; }
.chart-meta strong { color: #fff; }
.recent-wrap { border: 1px solid #203a55; border-radius: 14px; overflow: hidden; background: #0c1c2d; }
.recent-table { width: 100%; border-collapse: collapse; font-size: .88rem; }
.recent-table th { text-align: left; color: #aebfd1; background: #122840; padding: 12px 13px; font-weight: 650; white-space: nowrap; }
.recent-table td { padding: 12px 13px; border-top: 1px solid rgba(130,160,190,.13); color: #e8f0fc; }
.recent-table tr.approved-row { background: rgba(24,128,85,.13); border-left: 4px solid #36b982; }
.recent-table tr.rejected-row { background: rgba(190,55,68,.14); border-left: 4px solid #ed6570; }
.recent-table tr.unknown-row { background: rgba(95,120,145,.10); border-left: 4px solid #71869b; }
.status-pill { display: inline-block; padding: 4px 9px; border-radius: 99px; font-size: .76rem; font-weight: 800; white-space: nowrap; }
.status-pill.approved { background: rgba(41,174,118,.2); color: #76e0b2; border: 1px solid rgba(67,200,145,.4); }
.status-pill.rejected { background: rgba(229,76,88,.2); color: #ff9aa1; border: 1px solid rgba(229,76,88,.4); }
.status-pill.unknown { background: rgba(120,145,170,.18); color: #c0d0df; border: 1px solid rgba(120,145,170,.35); }
.section-panel { background: #0c1c2d; border: 1px solid #203a55; border-radius: 15px; padding: 16px 18px; }
.alert-panel { background: rgba(190,55,68,.16); border: 1px solid #d65b68; border-left: 5px solid #ed6570; border-radius: 12px; padding: 12px 16px; }
.ok-panel { background: rgba(24,128,85,.14); border: 1px solid #35a879; border-left: 5px solid #36b982; border-radius: 12px; padding: 12px 16px; }
@media (max-width: 700px) {
    .classification-row { grid-template-columns: 1fr auto; gap: 7px 10px; }
    .classification-track { grid-column: 1 / -1; grid-row: 2; }
    .card-grid { grid-template-columns: 1fr 1fr; }
    .recent-wrap { overflow-x: auto; }
}
</style>
""", unsafe_allow_html=True)

def identificar_classificacao(row):
    detalhes = row.get('details', {})
    if isinstance(detalhes, str):
        try:
            detalhes = json.loads(detalhes)
        except (json.JSONDecodeError, TypeError):
            detalhes = {}
    if not isinstance(detalhes, dict):
        detalhes = {}
    classificacao = str(detalhes.get('classificacao', '')).strip().upper()
    cor = str(row.get('color_name') or '').strip().lower()
    defeito = str(row.get('defect') or '').strip().lower()
    if classificacao == 'A':
        return 'A — Vermelha'
    if classificacao == 'B':
        if 'mista' in defeito:
            return 'B — Mista (legado)'
        return 'B — Verde'
    if classificacao == 'C':
        return 'C — Aprovada'
    if 'mista' in defeito:
        return 'B — Mista (legado)'
    if cor == 'vermelho':
        return 'A — Vermelha'
    if cor == 'verde':
        return 'B — Verde'
    if str(row.get('result', '')).upper() == 'APROVADA':
        return 'C — Aprovada'
    return 'Não identificada'

def obter_contagem_i1(status, dataframe):
    for chave, valor in status.items():
        chave_normalizada = str(chave).strip().lower()
        if 'sensor capacitivo i1' in chave_normalizada:
            texto = str(valor)
            if isinstance(valor, dict):
                texto = ' '.join((str(item) for item in valor.values()))
            encontrado = re.search('(\\d+)', texto)
            if encontrado:
                return int(encontrado.group(1))
    if not dataframe.empty and 'details' in dataframe.columns:
        for detalhes in dataframe['details']:
            if isinstance(detalhes, str):
                try:
                    detalhes = json.loads(detalhes)
                except (json.JSONDecodeError, TypeError):
                    detalhes = {}
            if isinstance(detalhes, dict) and 'contador_sensor_I1' in detalhes:
                try:
                    return int(detalhes['contador_sensor_I1'])
                except (TypeError, ValueError):
                    pass
    return None

def formatar_numero(valor):
    try:
        return f'{int(valor):,}'.replace(',', '.')
    except (TypeError, ValueError):
        return '0'

def formatar_percentual(valor):
    try:
        return f'{float(valor or 0):.2f}%'
    except (TypeError, ValueError):
        return '0,00%'

def normalizar_chave(valor):
    texto = unicodedata.normalize('NFKD', str(valor).strip().lower())
    texto = ''.join((char for char in texto if not unicodedata.combining(char)))
    return re.sub('[^a-z0-9]', '', texto)

def detalhes_como_dict(valor):
    if isinstance(valor, dict):
        return valor
    if isinstance(valor, str):
        try:
            convertido = json.loads(valor)
            return convertido if isinstance(convertido, dict) else {}
        except (json.JSONDecodeError, TypeError):
            return {}
    return {}

def converter_percentual(valor):
    if valor is None:
        return None
    texto = str(valor).strip().replace('%', '').replace(',', '.')
    try:
        numero = float(texto)
        if pd.isna(numero) or numero < 0 or numero > 100:
            return None
        return numero
    except (TypeError, ValueError):
        return None

def obter_taxa_erro(row):
    """Busca uma taxa de erro explícita; se não existir, estima 100 - correspondência."""
    candidatos = {'taxaerro', 'taxadeerro', 'percentualerro', 'percentualdeerro', 'erropercentual', 'erropercent', 'erropct', 'errorrate', 'errorpercent', 'errorpercentage', 'defectrate', 'defectpercent', 'defectpercentage', 'taxadefalha', 'percentualdefeito'}
    for chave in row.index:
        chave_norm = normalizar_chave(chave)
        parece_taxa = chave_norm in candidatos or (any((token in chave_norm for token in ('erro', 'error', 'defect', 'falha'))) and any((token in chave_norm for token in ('rate', 'percent', 'pct', 'taxa'))))
        if parece_taxa:
            valor = converter_percentual(row.get(chave))
            if valor is not None:
                return (valor, f'Campo: {chave}')
    detalhes = detalhes_como_dict(row.get('details'))
    for chave, bruto in detalhes.items():
        chave_norm = normalizar_chave(chave)
        parece_taxa = chave_norm in candidatos or (any((token in chave_norm for token in ('erro', 'error', 'defect', 'falha'))) and any((token in chave_norm for token in ('rate', 'percent', 'pct', 'taxa'))))
        if parece_taxa:
            valor = converter_percentual(bruto)
            if valor is not None:
                return (valor, f'Detalhes: {chave}')
    correspondencia = converter_percentual(row.get('match_percent'))
    if correspondencia is not None:
        return (max(0.0, min(100.0, 100.0 - correspondencia)), 'Estimativa: 100% − correspondência')
    return (None, 'Não informado')

def estilizar_linhas_inspecao(dataframe):

    def colorir(row):
        estado = row.get('Situação', row.get('Resultado', ''))
        if str(estado).upper() == 'APROVADA':
            estilo = 'background-color: #123c30; color: #e8fff4;'
        elif 'REPROV' in str(estado).upper() or 'REJEIT' in str(estado).upper():
            estilo = 'background-color: #4a2029; color: #fff0f1;'
        else:
            estilo = 'background-color: #263748; color: #eef5fb;'
        estilos = [estilo] * len(row)
        for indice, coluna in enumerate(row.index):
            if normalizar_chave(coluna) in {'taxaerro', 'taxadeerro', 'taxaerropercentual', 'taxadeerropercentual', 'erropercentual'}:
                try:
                    if float(row.iloc[indice]) > 80:
                        estilos[indice] = 'background-color: #8f2835; color: #ffffff; font-weight: 800;'
                except (TypeError, ValueError):
                    pass
        return estilos
    return dataframe.style.apply(colorir, axis=1)

def exportar_inspecoes_excel(dataframe, filtros):
    """Gera Excel com dados filtrados, critérios aplicados, indicadores e gráfico."""
    try:
        import xlsxwriter
    except ImportError as exc:
        raise RuntimeError('Instale o mecanismo Excel com: python -m pip install XlsxWriter') from exc
    colunas_origem = {'ID': 'inspection_id', 'Data e hora': 'timestamp', 'Classificação': 'classification', 'Resultado': 'resultado_normalizado', 'Correspondência (%)': 'match_percent', 'Taxa de erro (%)': 'taxa_erro_percentual', 'Origem da taxa de erro': 'origem_taxa_erro', 'Alerta acima de 80%': 'alerta_erro_80', 'Cor': 'color_name', 'Defeito / observação': 'defect'}
    dados = pd.DataFrame({rotulo: dataframe.get(origem) for rotulo, origem in colunas_origem.items()})
    if 'Data e hora' in dados.columns:
        dados['Data e hora'] = pd.to_datetime(dados['Data e hora'], errors='coerce')
    buffer = io.BytesIO()
    with pd.ExcelWriter(buffer, engine='xlsxwriter', datetime_format='dd/mm/yyyy hh:mm:ss') as writer:
        dados.to_excel(writer, sheet_name='Inspeções filtradas', index=False)
        resumo_ws = writer.book.add_worksheet('Resumo e filtros')
        workbook = writer.book
        titulo = workbook.add_format({'bold': True, 'font_size': 16, 'font_color': '#FFFFFF', 'bg_color': '#17324D'})
        cabecalho = workbook.add_format({'bold': True, 'font_color': '#FFFFFF', 'bg_color': '#245477', 'border': 1})
        chave_fmt = workbook.add_format({'bold': True, 'font_color': '#19344D'})
        valor_fmt = workbook.add_format({'text_wrap': True, 'valign': 'top'})
        aprovado_fmt = workbook.add_format({'bg_color': '#D9EDE3', 'font_color': '#145A38'})
        reprovado_fmt = workbook.add_format({'bg_color': '#F7DADD', 'font_color': '#8C1D2C'})
        alerta_fmt = workbook.add_format({'bg_color': '#F4C7C9', 'font_color': '#8C1D2C', 'bold': True})
        resumo_ws.merge_range('A1:B1', 'RELATÓRIO DE INSPEÇÕES — FILTROS APLICADOS', titulo)
        resumo_ws.write_row('A3', ['Configuração', 'Valor aplicado'], cabecalho)
        linha = 3
        for nome, valor in filtros.items():
            resumo_ws.write(linha, 0, str(nome), chave_fmt)
            resumo_ws.write(linha, 1, str(valor), valor_fmt)
            linha += 1
        linha += 1
        resumo_ws.write_row(linha, 0, ['Indicador', 'Quantidade'], cabecalho)
        linha += 1
        estados = ['APROVADA', 'REPROVADA', 'NÃO IDENTIFICADA']
        inicio_grafico = linha
        for estado in estados:
            qtd = int(dataframe['resultado_normalizado'].eq(estado).sum()) if not dataframe.empty else 0
            resumo_ws.write(linha, 0, estado)
            resumo_ws.write_number(linha, 1, qtd)
            linha += 1
        resumo_ws.write(linha + 1, 0, 'Total de registros exportados', chave_fmt)
        resumo_ws.write_number(linha + 1, 1, len(dataframe))
        resumo_ws.write(linha + 2, 0, 'Peças com taxa de erro > 80%', chave_fmt)
        resumo_ws.write_number(linha + 2, 1, int(dataframe['alerta_erro_80'].sum()) if not dataframe.empty else 0)
        chart = workbook.add_chart({'type': 'doughnut'})
        chart.add_series({'name': 'Inspeções por resultado', 'categories': ['Resumo e filtros', inicio_grafico, 0, inicio_grafico + 2, 0], 'values': ['Resumo e filtros', inicio_grafico, 1, inicio_grafico + 2, 1], 'data_labels': {'percentage': True, 'category': True, 'leader_lines': True}, 'points': [{'fill': {'color': '#2EAD76'}}, {'fill': {'color': '#D94F5F'}}, {'fill': {'color': '#8293A5'}}]})
        chart.set_title({'name': 'Distribuição das inspeções filtradas'})
        chart.set_hole_size(58)
        chart.set_legend({'position': 'bottom'})
        resumo_ws.insert_chart('D3', chart, {'x_scale': 1.35, 'y_scale': 1.25})
        resumo_ws.set_column('A:A', 31)
        resumo_ws.set_column('B:B', 48)
        resumo_ws.set_column('D:D', 22)
        dados_ws = writer.sheets['Inspeções filtradas']
        if len(dados.columns):
            dados_ws.freeze_panes(1, 0)
            dados_ws.autofilter(0, 0, max(1, len(dados)), len(dados.columns) - 1)
            dados_ws.set_column(0, len(dados.columns) - 1, 20)
            idx_resultado = list(dados.columns).index('Resultado')
            idx_erro = list(dados.columns).index('Taxa de erro (%)')
            ultima_linha = max(1, len(dados))
            ultima_coluna = len(dados.columns) - 1
            letra_resultado = xlsxwriter.utility.xl_col_to_name(idx_resultado)
            dados_ws.conditional_format(1, 0, ultima_linha, ultima_coluna, {'type': 'formula', 'criteria': f'=${letra_resultado}2="APROVADA"', 'format': aprovado_fmt})
            dados_ws.conditional_format(1, 0, ultima_linha, ultima_coluna, {'type': 'formula', 'criteria': f'=OR(${letra_resultado}2="REPROVADA",${letra_resultado}2="REJEITADA")', 'format': reprovado_fmt})
            letra_erro = xlsxwriter.utility.xl_col_to_name(idx_erro)
            dados_ws.conditional_format(1, idx_erro, ultima_linha, idx_erro, {'type': 'cell', 'criteria': '>', 'value': 80, 'format': alerta_fmt})
    buffer.seek(0)
    return buffer.getvalue()

def normalizar_resultado(valor):
    texto = str(valor or '').strip().upper()
    if any((palavra in texto for palavra in ('REPROV', 'REJEIT'))):
        return ('REPROVADA', 'rejected')
    if 'APROV' in texto:
        return ('APROVADA', 'approved')
    return ('NÃO IDENTIFICADA', 'unknown')

def valor_percentual(valor):
    try:
        numero = pd.to_numeric(valor, errors='coerce')
        if pd.isna(numero):
            return 0.0
        return float(numero)
    except (TypeError, ValueError):
        return 0.0

def formatar_data(valor):
    try:
        if pd.isna(valor):
            return '—'
        return pd.Timestamp(valor).strftime('%d/%m/%Y %H:%M:%S')
    except (TypeError, ValueError):
        return str(valor)

def renderizar_grafico_classificacao(dataframe):
    ordem = [('A — Vermelha', '#ed5965'), ('B — Verde', '#35bd87'), ('C — Aprovada', '#4da3e6'), ('B — Mista (legado)', '#e4ad56'), ('Não identificada', '#8497aa')]
    contagem = dataframe['classification'].value_counts()
    total = int(len(dataframe))
    maior = max([int(contagem.get(nome, 0)) for nome, _ in ordem] + [1])
    linhas = []
    for nome, cor in ordem:
        quantidade = int(contagem.get(nome, 0))
        if quantidade == 0 and nome not in dataframe['classification'].values:
            continue
        percentual = quantidade / total * 100 if total else 0
        largura = quantidade / maior * 100 if maior else 0
        linhas.append(f"<div class='classification-row'><div class='classification-label'>{escape(nome)}</div><div class='classification-track'><div class='classification-fill' style='width:{largura:.2f}%;background:{cor};'></div></div><div class='classification-count'>{quantidade} <span style='color:#9fb2c6;font-weight:500'>({percentual:.1f}%)</span></div></div>")
    st.markdown("<div class='classification-chart'>" + ''.join(linhas) + f"<div style='border-top:1px solid #203a55;margin-top:14px;padding-top:12px;color:#9fb2c6;font-size:.8rem'>Base: {total} inspeções carregadas (limite de 500 registros).</div></div>", unsafe_allow_html=True)

def renderizar_grafico_correspondencia(dataframe):
    plot = dataframe.dropna(subset=["match_percent"]).copy()
    if "timestamp" in plot.columns:
        plot = plot.dropna(subset=["timestamp"]).sort_values("timestamp")

    if plot.empty or "timestamp" not in plot.columns:
        st.info("Ainda não há dados suficientes com data e correspondência para montar o gráfico.")
        return

    valores = plot["match_percent"].astype(float).tolist()
    datas = plot["timestamp"].tolist()
    n = len(valores)

    largura, altura = 760, 300
    esquerda, direita, topo, base = 58, 18, 20, 48
    area_w = largura - esquerda - direita
    area_h = altura - topo - base

    def coord_x(indice):
        return esquerda + (area_w / (n - 1) * indice if n > 1 else area_w / 2)

    def coord_y(valor):
        limitado = min(100.0, max(0.0, valor))
        return topo + (100.0 - limitado) / 100.0 * area_h

    pontos = [(coord_x(i), coord_y(v), v) for i, v in enumerate(valores)]
    linha = " ".join(f"{x:.1f},{y:.1f}" for x, y, _ in pontos)
    area = f"{esquerda},{topo + area_h} " + linha + f" {esquerda + area_w},{topo + area_h}"

    grade = []
    for tick in (0, 25, 50, 75, 100):
        y = coord_y(tick)
        grade.append(
            f"<line x1='{esquerda}' y1='{y:.1f}' x2='{largura-direita}' y2='{y:.1f}' stroke='#29435d' stroke-width='1'/>"
            f"<text x='{esquerda-12}' y='{y+4:.1f}' text-anchor='end' fill='#9fb2c6' font-size='12'>{tick}%</text>"
        )

    indices_rotulos = sorted(set([0, (n - 1) // 2, n - 1]))
    rotulos_x = []
    for indice in indices_rotulos:
        data_label = formatar_data(datas[indice])
        data_label = data_label[:10] + " " + data_label[11:16] if len(data_label) >= 16 else data_label
        rotulos_x.append(
            f"<text x='{coord_x(indice):.1f}' y='{altura-15}' text-anchor='middle' fill='#9fb2c6' font-size='11'>{escape(data_label)}</text>"
        )

    circulos = []
    for x, y, valor in pontos:
        circulos.append(
            f"<circle cx='{x:.1f}' cy='{y:.1f}' r='4.2' fill='#67d5c0' stroke='#0c1c2d' stroke-width='2'>"
            f"<title>{valor:.2f}%</title></circle>"
        )

    media = sum(valores) / n
    minimo = min(valores)
    maximo = max(valores)
    ultimo = valores[-1]
    svg = (
        f"<svg viewBox='0 0 {largura} {altura}' role='img' aria-label='Correspondência de cor ao longo do tempo' "
        f"style='width:100%;height:auto;display:block' xmlns='http://www.w3.org/2000/svg'>"
        + "".join(grade)
        + f"<polygon points='{area}' fill='rgba(58,190,170,.12)'/>"
        + f"<polyline points='{linha}' fill='none' stroke='#67d5c0' stroke-width='3.2' stroke-linecap='round' stroke-linejoin='round'/>"
        + "".join(circulos) + "".join(rotulos_x) + "</svg>"
    )
    st.markdown(
        f"<div class='chart-panel'><div class='chart-meta'>"
        f"<span>Média: <strong>{media:.2f}%</strong></span>"
        f"<span>Última: <strong>{ultimo:.2f}%</strong></span>"
        f"<span>Mínima: <strong>{minimo:.2f}%</strong></span>"
        f"<span>Máxima: <strong>{maximo:.2f}%</strong></span>"
        f"</div>{svg}</div>",
        unsafe_allow_html=True,
    )
    st.caption("Cada ponto representa uma inspeção. O eixo vertical mostra a correspondência de cor de 0% a 100%; o eixo horizontal mostra a data e a hora.")

def renderizar_ultima_inspecao(ultima):
    resultado, estado = normalizar_resultado(ultima.get("result"))
    percentual = min(100.0, max(0.0, valor_percentual(ultima.get("match_percent"))))
    simbolo = "✓" if estado == "approved" else ("✕" if estado == "rejected" else "•")
    classe = escape(str(ultima.get("classification") or "Não identificada"))
    cor = escape(str(ultima.get("color_name") or "—").capitalize())
    defeito = escape(str(ultima.get("defect") or "—"))
    identificador = escape(str(ultima.get("inspection_id") or "—"))
    data = escape(formatar_data(ultima.get("timestamp")))
    st.markdown(
        f"<div class='overview-card {estado}'>"
        f"<div class='card-eyebrow'>Resultado da inspeção mais recente</div>"
        f"<div class='card-result'>{simbolo} {resultado}</div>"
        f"<div class='card-grid'>"
        f"<div><div class='card-field-label'>Classificação</div><div class='card-field-value'>{classe}</div></div>"
        f"<div><div class='card-field-label'>Cor analisada</div><div class='card-field-value'>{cor}</div></div>"
        f"<div><div class='card-field-label'>Identificação</div><div class='card-field-value'>ID {identificador}</div></div>"
        f"<div><div class='card-field-label'>Data e hora</div><div class='card-field-value'>{data}</div></div>"
        f"<div><div class='card-field-label'>Defeito / observação</div><div class='card-field-value'>{defeito}</div></div>"
        f"<div><div class='card-field-label'>Correspondência de cor</div><div class='card-field-value'>{percentual:.2f}%</div></div>"
        f"</div><div class='match-track'><div class='match-fill' style='width:{percentual:.2f}%'></div></div>"
        f"</div>",
        unsafe_allow_html=True,
    )

def renderizar_inspecoes_recentes(dataframe):
    linhas = []
    recentes = dataframe.head(10)
    for _, row in recentes.iterrows():
        resultado, estado = normalizar_resultado(row.get("result"))
        simbolo = "✓" if estado == "approved" else ("✕" if estado == "rejected" else "•")
        percentual = valor_percentual(row.get("match_percent"))
        identificador = escape(str(row.get("inspection_id") or "—"))
        data = escape(formatar_data(row.get("timestamp")))
        classificacao = escape(str(row.get("classification") or "Não identificada"))
        cor = escape(str(row.get("color_name") or "—").capitalize())
        defeito = escape(str(row.get("defect") or "—"))
        linhas.append(
            f"<tr class='{estado}-row'>"
            f"<td>{identificador}</td><td>{data}</td><td>{classificacao}</td>"
            f"<td><span class='status-pill {estado}'>{simbolo} {resultado}</span></td>"
            f"<td>{percentual:.2f}%</td><td>{cor}</td><td>{defeito}</td></tr>"
        )

    st.markdown(
        "<div class='recent-wrap'><table class='recent-table'><thead><tr>"
        "<th>ID</th><th>Data e hora</th><th>Classificação</th><th>Resultado</th>"
        "<th>Correspondência</th><th>Cor</th><th>Defeito / observação</th>"
        "</tr></thead><tbody>" + "".join(linhas) + "</tbody></table></div>",
        unsafe_allow_html=True,
    )
with st.sidebar:
    st.markdown('## 🏭 TCC · Inspeção Visual')
    page = st.radio('Navegação', ['Visão geral', 'Inspeções', 'Relatórios'])
    st.divider()
    st.caption('Supervisório de acompanhamento')
summary = get_summary()
status = get_status() or {}
df = pd.DataFrame(get_inspections(limit=500))
contador_i1 = obter_contagem_i1(status, df)
if not df.empty:
    df['classification'] = df.apply(identificar_classificacao, axis=1)
    if 'match_percent' in df.columns:
        df['match_percent'] = pd.to_numeric(df['match_percent'], errors='coerce')
    else:
        df['match_percent'] = 0
    if 'timestamp' in df.columns:
        df['timestamp'] = pd.to_datetime(df['timestamp'], errors='coerce')
    else:
        df['timestamp'] = pd.NaT
    for coluna in ['result', 'color_name', 'defect', 'inspection_id']:
        if coluna not in df.columns:
            df[coluna] = None
else:
    for coluna in ['result', 'color_name', 'defect', 'inspection_id', 'classification', 'match_percent', 'timestamp', 'details']:
        if coluna not in df.columns:
            df[coluna] = None
if not df.empty:
    df['resultado_normalizado'] = df['result'].apply(lambda valor: normalizar_resultado(valor)[0])
    df['estado_visual'] = df['result'].apply(lambda valor: normalizar_resultado(valor)[1])
    metricas_erro = df.apply(obter_taxa_erro, axis=1, result_type='expand')
    metricas_erro.columns = ['taxa_erro_percentual', 'origem_taxa_erro']
    df['taxa_erro_percentual'] = pd.to_numeric(metricas_erro['taxa_erro_percentual'], errors='coerce')
    df['origem_taxa_erro'] = metricas_erro['origem_taxa_erro']
    df['alerta_erro_80'] = df['taxa_erro_percentual'].gt(80)

def preparar_tabela_exibicao(dataframe):
    colunas = {'inspection_id': 'ID', 'timestamp': 'Data e hora', 'classification': 'Classificação', 'resultado_normalizado': 'Resultado', 'match_percent': 'Correspondência (%)', 'taxa_erro_percentual': 'Taxa de erro (%)', 'color_name': 'Cor', 'defect': 'Defeito / observação'}
    disponiveis = [origem for origem in colunas if origem in dataframe.columns]
    exibicao = dataframe[disponiveis].rename(columns={origem: colunas[origem] for origem in disponiveis}).copy()
    if 'Taxa de erro (%)' in exibicao.columns:
        exibicao['Taxa de erro (%)'] = exibicao['Taxa de erro (%)'].round(2)
    if 'Correspondência (%)' in exibicao.columns:
        exibicao['Correspondência (%)'] = exibicao['Correspondência (%)'].round(2)
    return exibicao

def renderizar_grafico_plotly(fig, altura=360):
    if px is None:
        st.warning('Para habilitar os gráficos interativos, instale as dependências: python -m pip install plotly xlsxwriter')
        return
    fig.update_layout(template='plotly_dark', paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)', height=altura, margin=dict(l=18, r=18, t=55, b=20), legend_title_text='', hoverlabel=dict(bgcolor='#10243a'))
    st.plotly_chart(fig, width='stretch', theme=None)
if page == 'Visão geral':
    st.title('Painel de Inspeção Industrial')
    st.caption('Acompanhamento da inspeção visual, classificação das peças e integração com a automação.')
    cols = st.columns(5)
    cols[0].metric('Peças inspecionadas', formatar_numero(summary.get('total', 0)))
    cols[1].metric('Aprovadas', formatar_numero(summary.get('approved', 0)))
    cols[2].metric('Reprovadas', formatar_numero(summary.get('rejected', 0)))
    cols[3].metric('Correspondência média', formatar_percentual(summary.get('avg_match', 0)))
    cols[4].metric('Contagem do I1', formatar_numero(contador_i1) if contador_i1 is not None else '—')
    df_overview = df.copy()
    if not df_overview.empty and 'timestamp' in df_overview.columns:
        df_overview = df_overview.sort_values('timestamp', ascending=False, na_position='last')
    st.divider()
    st.subheader('Classificação das peças')
    if not df_overview.empty:
        renderizar_grafico_classificacao(df_overview)
    else:
        st.info('As classificações aparecerão após as primeiras inspeções.')
    left, right = st.columns([1.0, 1.15], gap='large')
    with left:
        st.subheader('Última inspeção')
        if not df_overview.empty:
            renderizar_ultima_inspecao(df_overview.iloc[0])
        else:
            st.info('Sem inspeções registradas. Verifique a integração com inspection_bridge.py.')
    with right:
        st.subheader('Correspondência ao longo do tempo')
        if not df_overview.empty:
            renderizar_grafico_correspondencia(df_overview)
        else:
            st.info('O gráfico aparecerá quando o programa registrar inspeções.')
    st.divider()
    st.subheader('Inspeções recentes')
    st.caption('Verde identifica peças aprovadas; vermelho identifica peças reprovadas. Registros sem resultado reconhecido aparecem em cinza.')
    if not df_overview.empty:
        renderizar_inspecoes_recentes(df_overview)
    else:
        st.info('Nenhuma inspeção registrada.')
elif page == 'Inspeções':
    st.title('Histórico de inspeções')
    st.caption('Filtre os registros, acompanhe a distribuição dos resultados e identifique peças com maior índice de erro.')
    if df.empty:
        st.info('Ainda não existem registros.')
    else:
        base = df.copy()
        base['timestamp'] = pd.to_datetime(base['timestamp'], errors='coerce')
        base['match_percent'] = pd.to_numeric(base['match_percent'], errors='coerce')
        base['taxa_erro_percentual'] = pd.to_numeric(base['taxa_erro_percentual'], errors='coerce')
        st.subheader('Filtros de inspeção')
        with st.container(border=True):
            f1, f2, f3 = st.columns([1, 1, 1.25])
            resultados_disponiveis = ['APROVADA', 'REPROVADA', 'NÃO IDENTIFICADA']
            resultados_presentes = [r for r in resultados_disponiveis if r in base['resultado_normalizado'].values]
            resultados_escolhidos = f1.multiselect('Resultado', resultados_presentes, default=resultados_presentes)
            classes_disponiveis = sorted(base['classification'].dropna().astype(str).unique().tolist())
            classes_escolhidas = f2.multiselect('Classificação', classes_disponiveis, default=classes_disponiveis)
            cores_disponiveis = sorted(base['color_name'].dropna().astype(str).unique().tolist())
            cores_escolhidas = f3.multiselect('Cor identificada', cores_disponiveis, default=cores_disponiveis)
            datas_validas = base['timestamp'].dropna()
            if not datas_validas.empty:
                data_minima = datas_validas.min().date()
                data_maxima = datas_validas.max().date()
                g1, g2, g3 = st.columns([1.35, 1, 1])
                periodo = g1.date_input('Período', value=(data_minima, data_maxima), min_value=data_minima, max_value=data_maxima)
            else:
                periodo = None
                g1, g2, g3 = st.columns([1.35, 1, 1])
                g1.info('Não há datas válidas para filtrar.')
            correspondencia_faixa = g2.slider('Correspondência (%)', 0, 100, (0, 100))
            somente_alertas = g3.checkbox('Somente peças com erro acima de 80%')
        filtrado = base[base['resultado_normalizado'].isin(resultados_escolhidos)]
        filtrado = filtrado[filtrado['classification'].astype(str).isin(classes_escolhidas)]
        filtrado = filtrado[filtrado['color_name'].astype(str).isin(cores_escolhidas)]
        filtrado = filtrado[filtrado['match_percent'].fillna(-1).between(correspondencia_faixa[0], correspondencia_faixa[1])]
        if periodo and isinstance(periodo, (tuple, list)) and (len(periodo) == 2):
            inicio, fim = periodo
            filtrado = filtrado[filtrado['timestamp'].isna() | (filtrado['timestamp'].dt.date >= inicio) & (filtrado['timestamp'].dt.date <= fim)]
        if somente_alertas:
            filtrado = filtrado[filtrado['taxa_erro_percentual'].gt(80)]
        filtrado = filtrado.sort_values('timestamp', ascending=False, na_position='last')
        filtros_aplicados = {
            'Resultado': ', '.join(resultados_escolhidos) if resultados_escolhidos else 'Nenhum',
            'Classificação': ', '.join(classes_escolhidas) if classes_escolhidas else 'Nenhuma',
            'Cor': ', '.join(cores_escolhidas) if cores_escolhidas else 'Nenhuma',
            'Período': f"{periodo[0].strftime('%d/%m/%Y')} a {periodo[1].strftime('%d/%m/%Y')}" if periodo and isinstance(periodo, (tuple, list)) and len(periodo) == 2 else 'Sem filtro de data',
            'Faixa de correspondência': f'{correspondencia_faixa[0]}% a {correspondencia_faixa[1]}%',
            'Somente taxa de erro >80%': 'Sim' if somente_alertas else 'Não',
            'Regra do alerta': 'Taxa de erro estritamente maior que 80%'
        }
        aprovadas = int(filtrado['resultado_normalizado'].eq('APROVADA').sum())
        reprovadas = int(filtrado['resultado_normalizado'].eq('REPROVADA').sum())
        alertas = int(filtrado['alerta_erro_80'].sum())
        k1, k2, k3, k4 = st.columns(4)
        k1.metric('Registros encontrados', formatar_numero(len(filtrado)))
        k2.metric('Aprovadas', formatar_numero(aprovadas))
        k3.metric('Reprovadas', formatar_numero(reprovadas))
        k4.metric('Erro acima de 80%', formatar_numero(alertas))
        st.divider()
        graf_esq, graf_dir = st.columns([1, 1.2], gap='large')
        with graf_esq:
            st.subheader('Distribuição dos resultados')
            distribuicao = filtrado['resultado_normalizado'].value_counts().reindex(resultados_disponiveis, fill_value=0)
            distribuicao = distribuicao[distribuicao > 0]
            if not distribuicao.empty and px is not None:
                fig = px.pie(names=distribuicao.index, values=distribuicao.values, hole=0.58, color=distribuicao.index, color_discrete_map={'APROVADA': '#2EAD76', 'REPROVADA': '#D94F5F', 'NÃO IDENTIFICADA': '#8293A5'})
                fig.update_traces(textposition='inside', textinfo='percent+label')
                renderizar_grafico_plotly(fig, 340)
            elif filtrado.empty:
                st.info('Nenhum registro corresponde aos filtros selecionados.')
            else:
                st.info('Instale Plotly para visualizar o gráfico interativo.')
        with graf_dir:
            st.subheader('Peças por classificação')
            classes = filtrado['classification'].fillna('Não identificada').value_counts().reset_index()
            classes.columns = ['Classificação', 'Quantidade']
            if not classes.empty and px is not None:
                fig = px.bar(classes, x='Quantidade', y='Classificação', orientation='h', text='Quantidade', color='Classificação')
                fig.update_layout(showlegend=False, yaxis={'categoryorder': 'total ascending'})
                renderizar_grafico_plotly(fig, 340)
            elif filtrado.empty:
                st.info('Nenhuma classificação para exibir.')
        st.divider()
        st.subheader('Inspeções filtradas')
        if not filtrado.empty:
            exibicao = preparar_tabela_exibicao(filtrado)
            if 'Taxa de erro (%)' in exibicao.columns:
                exibicao['Alerta'] = filtrado['alerta_erro_80'].map({True: '⚠ ACIMA DE 80%', False: '—'}).values
            st.dataframe(estilizar_linhas_inspecao(exibicao), width='stretch', hide_index=True)
        else:
            st.info('Nenhuma inspeção encontrada com os filtros atuais.')
        st.subheader('Atenção: peças com taxa de erro acima de 80%')
        pecas_criticas = filtrado[filtrado['taxa_erro_percentual'].gt(80)].copy()
        if not pecas_criticas.empty:
            st.markdown(f"<div class='alert-panel'><strong>{len(pecas_criticas)} peça(s) em condição crítica.</strong> A taxa de erro ultrapassou 80% e merece verificação.</div>", unsafe_allow_html=True)
            criticas_exibicao = preparar_tabela_exibicao(pecas_criticas)
            st.dataframe(estilizar_linhas_inspecao(criticas_exibicao), width='stretch', hide_index=True)
        else:
            st.markdown("<div class='ok-panel'>Nenhuma peça acima do limite de erro de 80% nos registros filtrados.</div>", unsafe_allow_html=True)
        st.divider()
        st.subheader('Exportação')
        exp1, exp2 = st.columns(2)
        with exp1:
            try:
                arquivo_excel = exportar_inspecoes_excel(filtrado, filtros_aplicados)
                st.download_button('Baixar Excel com filtros e gráfico', data=arquivo_excel, file_name='inspecoes_filtradas_tcc.xlsx', mime='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet', width='stretch')
            except RuntimeError as erro:
                st.warning(str(erro))
        with exp2:
            csv_exportacao = preparar_tabela_exibicao(filtrado)
            if not csv_exportacao.empty:
                csv_exportacao['Origem da taxa de erro'] = filtrado['origem_taxa_erro'].values
                csv_exportacao['Alerta acima de 80%'] = filtrado['alerta_erro_80'].map({True: 'SIM', False: 'NÃO'}).values
            st.download_button('Baixar CSV dos registros filtrados', data=csv_exportacao.to_csv(index=False, sep=';', decimal=',').encode('utf-8-sig'), file_name='inspecoes_filtradas_tcc.csv', mime='text/csv', width='stretch')
elif page == 'Relatórios':
    st.title('Relatórios de desempenho')
    st.caption('Análise consolidada dos últimos 500 registros carregados, com gráficos interativos e indicadores de qualidade.')
    if df.empty:
        st.info('Sem dados para gerar relatórios.')
    else:
        relatorio = df.copy()
        relatorio['timestamp'] = pd.to_datetime(relatorio['timestamp'], errors='coerce')
        relatorio['match_percent'] = pd.to_numeric(relatorio['match_percent'], errors='coerce')
        relatorio['taxa_erro_percentual'] = pd.to_numeric(relatorio['taxa_erro_percentual'], errors='coerce')
        total = len(relatorio)
        aprovadas = int(relatorio['resultado_normalizado'].eq('APROVADA').sum())
        reprovadas = int(relatorio['resultado_normalizado'].eq('REPROVADA').sum())
        taxa_aprovacao = aprovadas / total * 100 if total else 0
        erro_medio = relatorio['taxa_erro_percentual'].mean()
        correspondencia_media = relatorio['match_percent'].mean()
        alertas = int(relatorio['taxa_erro_percentual'].gt(80).sum())
        m1, m2, m3, m4, m5 = st.columns(5)
        m1.metric('Inspeções', formatar_numero(total))
        m2.metric('Aprovadas', formatar_numero(aprovadas))
        m3.metric('Reprovadas', formatar_numero(reprovadas))
        m4.metric('Taxa de aprovação', formatar_percentual(taxa_aprovacao))
        m5.metric('Alertas de erro >80%', formatar_numero(alertas))
        if alertas:
            st.markdown(f"<div class='alert-panel'><strong>{alertas} registro(s)</strong> ultrapassaram 80% de taxa de erro.</div>", unsafe_allow_html=True)
        st.divider()
        st.subheader('1. Proporção de aprovação e reprovação')
        c1, c2 = st.columns([1, 1])
        with c1:
            resultados = relatorio['resultado_normalizado'].value_counts().reset_index()
            resultados.columns = ['Resultado', 'Quantidade']
            if px is not None and (not resultados.empty):
                fig = px.pie(resultados, names='Resultado', values='Quantidade', hole=0.6, color='Resultado', color_discrete_map={'APROVADA': '#2EAD76', 'REPROVADA': '#D94F5F', 'NÃO IDENTIFICADA': '#8293A5'})
                fig.update_traces(textposition='inside', textinfo='percent+label')
                renderizar_grafico_plotly(fig, 370)
            else:
                st.info('Instale Plotly para visualizar gráficos interativos.')
        with c2:
            st.subheader('Indicadores de qualidade')
            st.metric('Correspondência média', formatar_percentual(correspondencia_media))
            st.metric('Taxa de erro média', formatar_percentual(erro_medio))
            st.metric('Taxa de aprovação', formatar_percentual(taxa_aprovacao))
            st.caption('A taxa de erro é obtida do campo de erro do registro quando disponível; caso contrário, é estimada por 100% menos a correspondência.')
        st.divider()
        c3, c4 = st.columns(2, gap='large')
        with c3:
            st.subheader('2. Volume por classificação')
            classes = relatorio['classification'].fillna('Não identificada').value_counts().reset_index()
            classes.columns = ['Classificação', 'Quantidade']
            if px is not None and (not classes.empty):
                fig = px.bar(classes, x='Quantidade', y='Classificação', orientation='h', text='Quantidade', color='Classificação')
                fig.update_layout(showlegend=False, yaxis={'categoryorder': 'total ascending'})
                renderizar_grafico_plotly(fig, 360)
            else:
                st.info('Não há classificações para exibir.')
        with c4:
            st.subheader('3. Inspeções ao longo do tempo')
            serie = relatorio.dropna(subset=['timestamp']).copy()
            if not serie.empty and px is not None:
                serie['Dia'] = serie['timestamp'].dt.floor('D')
                por_dia = serie.groupby(['Dia', 'resultado_normalizado']).size().reset_index(name='Quantidade')
                fig = px.line(por_dia, x='Dia', y='Quantidade', color='resultado_normalizado', markers=True, color_discrete_map={'APROVADA': '#2EAD76', 'REPROVADA': '#D94F5F', 'NÃO IDENTIFICADA': '#8293A5'})
                fig.update_layout(legend_title_text='Resultado', xaxis_title='Dia', yaxis_title='Quantidade')
                renderizar_grafico_plotly(fig, 360)
            else:
                st.info('Ainda não há datas válidas suficientes para a série temporal.')
        st.divider()
        st.subheader('4. Distribuição da taxa de erro')
        erros_validos = relatorio.dropna(subset=['taxa_erro_percentual'])
        if not erros_validos.empty and px is not None:
            fig = px.histogram(erros_validos, x='taxa_erro_percentual', nbins=20, labels={'taxa_erro_percentual': 'Taxa de erro (%)', 'count': 'Quantidade de peças'}, color_discrete_sequence=['#5B9BD5'])
            fig.add_vline(x=80, line_dash='dash', line_color='#F06A75', annotation_text='Limite de alerta: 80%')
            fig.update_layout(yaxis_title='Quantidade de peças', xaxis_title='Taxa de erro (%)')
            renderizar_grafico_plotly(fig, 370)
        else:
            st.info('Não há uma taxa de erro calculável nos registros disponíveis.')
        st.divider()
        st.subheader('Registros com maior taxa de erro')
        maiores_erros = relatorio.dropna(subset=['taxa_erro_percentual']).sort_values('taxa_erro_percentual', ascending=False).head(10)
        if not maiores_erros.empty:
            maiores_exibicao = preparar_tabela_exibicao(maiores_erros)
            maiores_exibicao['Origem da taxa de erro'] = maiores_erros['origem_taxa_erro'].values
            maiores_exibicao['Alerta acima de 80%'] = maiores_erros['alerta_erro_80'].map({True: '⚠ SIM', False: 'NÃO'}).values
            st.dataframe(estilizar_linhas_inspecao(maiores_exibicao), width='stretch', hide_index=True)
        st.download_button('Baixar relatório completo (CSV)', data=preparar_tabela_exibicao(relatorio).assign(**{'Origem da taxa de erro': relatorio['origem_taxa_erro'].values, 'Alerta acima de 80%': relatorio['alerta_erro_80'].map({True: 'SIM', False: 'NÃO'}).values}).to_csv(index=False, sep=';', decimal=',').encode('utf-8-sig'), file_name='relatorio_inspecoes_com_indicadores.csv', mime='text/csv')
        st.caption('O CSV inclui os indicadores e campos usados nos novos relatórios. O formato CSV é textual e não armazena gráficos; os gráficos interativos permanecem disponíveis no painel.')
st.divider()
st.caption('Atualização automática a cada 2 segundos · Dashboard de supervisão: não comanda os atuadores.')
