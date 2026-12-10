# Controle de Qualidade com Visão Computacional

Sistema de inspeção e triagem de peças em esteira usando Python, OpenCV e Arduino Opta. TCC do curso Técnico em Automação Industrial, IFSP campus Suzano.

**Autor:** [Gabriel Pereira Pacheco]

## Como funciona

A câmera analisa a cor de cada peça. Peças reprovadas são desviadas por atuadores, e as demais seguem na esteira. Cada inspeção é registrada para o dashboard.

| Cor detectada | Resultado | Classe | Ação |
|---|---|---|---|
| Vermelho | Reprovada | A | Atuador 1 |
| Verde | Reprovada | B | Atuador 2 |
| Outra | Aprovada | C | Segue na esteira |

```mermaid
flowchart TD
    A[Peça entra no recorte da câmera] --> B[Guarda o maior nível de vermelho e verde]
    B --> C[Peça sai do recorte]
    C --> D{Nível >= 10%?}
    D -- Sim --> E[Registra reprovada e agenda o atuador]
    D -- Não --> F[Aguarda o sensor óptico]
    E --> G[Sensor óptico confirma a passagem]
    F --> H[Sensor óptico: registra aprovada]
```

**Premissa de montagem:** o sensor óptico fica depois da câmera, e toda peça (inclusive a reprovada) passa por ele.

## Hardware

- Esteira com 2 atuadores em uso
- Arduino Opta (Modbus TCP via Ethernet, programado em C++ no Arduino IDE)
- Câmera industrial
- Sensor óptico

O Python atua como mestre Modbus e o Opta como escravo.

### Mapa Modbus

| Coil (saída) | Função |
|---|---|
| 0 | Sistema |
| 1 | Esteira |
| 2 | Atuador 1 |
| 3 | Atuador 2 |

| Entrada discreta | Função | Usada no código |
|---|---|---|
| 0 (I1) | Sensor óptico | Sim |
| 1 (I2) | Sensor indutivo | Não |
| 2 (I3) | Sensor da rampa 1 | Não |
| 3 (I4) | Sensor da rampa 2 | Não |

## Instalação e execução

```bash
pip install opencv-python numpy keyboard pymodbus
python main.py  # [PREENCHER com o nome real do arquivo]
```

1. Carregue o programa no Opta.
2. Coloque o PC na mesma rede do Opta e configure o IP em `conexao_clp.py`.
3. Execute o programa. A esteira liga automaticamente.

No Linux, a biblioteca `keyboard` exige permissão de root.

**Dashboard:** [PREENCHER como iniciar e acessar]

## Controles

| Tecla | Ação |
|---|---|
| `L` / `P` | Liga / desliga o sistema (coil 0) |
| `+` / `-` | Liga / desliga a esteira |
| `Q` (com a janela da câmera em foco) | Encerra |

Ao encerrar, o programa desliga a esteira e os atuadores.

## Calibração

Os parâmetros abaixo ficam no topo do código.

| Parâmetro | Valor atual | Descrição |
|---|---|---|
| `HSV_VERMELHO_MIN` / `MAX` | `[0,100,100]` / `[10,255,255]` | Faixa do vermelho |
| `HSV_VERDE_MIN` / `MAX` | `[40,80,70]` / `[85,255,255]` | Faixa do verde |
| `LIMITE_VERMELHA`, `LIMITE_VERDE` | 0.10 | Fração mínima do recorte para reprovar |
| `ATRASO_ATUADOR_1`, `ATRASO_ATUADOR_2` | 1.0 s | Espera entre a classificação e o avanço |
| `DURACAO_ACIONAMENTO` | 1.0 s | Tempo com o atuador avançado |
| `TEMPO_RECUO` | 0.5 s | Folga para unir acionamentos seguidos |
| `USAR_SENSOR` | `True` | Ativa a leitura do sensor óptico |
| `SENSOR_INVERTIDO` | `True` | Inverte o sinal lido |

Dentro do laço principal também há o recorte analisado (`frame[200:300, 200:300]`, 100×100 pixels) e o limite de presença da peça (0.05).

## Estrutura do código

| Função | Responsabilidade |
|---|---|
| `acionar` | Escreve em uma coil e informa erros |
| `ler_sensor_optico` | Lê o I1; em caso de falha, mantém a última leitura |
| `registrar` | Grava a inspeção sem interromper o sistema se houver erro |
| `atualizar_contagem_sensor` | Envia a contagem do sensor ao dashboard |
| `agendar` | Programa o atuador; estende o pulso se os acionamentos se sobrepõem |
| `verificar_agendamentos` | Liga e desliga os atuadores no tempo certo, sem travar o laço |
| `cores_HSV` | Agrupa as faixas de cor |
| `calculo_pixels` | Calcula a fração de pixels de uma cor |

Módulos locais: `conexao_clp.py` (conexão com o Opta) e `CLP/database/database.py` (banco de dados do dashboard).

## Escalabilidade

O projeto pode ser adaptado via código a outros produtos e defeitos, alterando as faixas de cor, os limites e os tempos, ou acrescentando novos critérios de análise e outros mecanismos de descarte.

## Limitações conhecidas

- Apenas uma peça reprovada pode aguardar o sensor óptico por vez.
- A classificação depende de iluminação constante.
- Os atuadores são acionados por tempo, então mudar a velocidade da esteira exige recalibrar.
