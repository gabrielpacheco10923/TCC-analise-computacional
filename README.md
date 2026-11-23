# TCC — Dashboard integrado ao código enviado

## Arquivos principais
- `dashboard/app.py`: dashboard Streamlit.
- `CLP/database/database.py`: banco SQLite local (`inspecoes.db`).
- `CLP/database/inspection_bridge.py`: funções usadas pelo programa de inspeção para salvar dados.
- `TCC VisaoComputacional.py`: versão do seu programa principal integrada ao dashboard.
- `src/conexao_clp.py`: arquivo de conexão enviado por você, mantido separado.
- `requirements.txt`: dependências.
- `INICIAR_DASHBOARD.bat`: atalho para iniciar a interface.

## Como executar
1. Extraia esta pasta. Abra o terminal dentro dela.
2. Instale dependências: `py -m pip install -r requirements.txt`
3. Terminal 1: `py -m streamlit run app.py`
4. Terminal 2, na mesma pasta: `py "TCC VisaoComputacional.py"`
5. Deixe os dois terminais abertos. O dashboard usa o mesmo arquivo local `inspecoes.db` para mostrar os registros.

## Antes de testar
- O arquivo `src/conexao_clp.py` continua com `127.0.0.1:502`, exatamente como enviado. Isso serve apenas se o simulador Modbus estiver no mesmo PC. Para o Finder OPTA físico, substitua pelo IP real dele.
- O programa mantém a análise HSV, região `frame[200:300, 200:300]`, limite de presença `0.05`, critérios A `>= 0.90`, B `>= 0.65` e a reprovação abaixo disso. O percentual é multiplicado por 100 apenas ao registrar no dashboard.
- A categoria C continua sem regra porque não havia regra C no código original.
- A coil 2 continua sendo acionada em reprovação e não é resetada automaticamente, preservando o comportamento original. Confirme a lógica do CLP antes de conectar atuadores.
- O estado OPTA no painel é indicativo pelo cliente PyModbus; não é uma leitura física das entradas/saídas. O dashboard não envia comandos ao CLP.
- A ponte registra a inspeção quando a peça sai da região monitorada. Teste primeiro com simulador e sem atuadores conectados.

## Integração feita
A cada peça classificada, `log_inspection(...)` salva resultado, percentual e contadores no SQLite. O painel lê esse banco. `publish_plc_snapshot(...)` publica os contadores para a página CLP/Integração.
