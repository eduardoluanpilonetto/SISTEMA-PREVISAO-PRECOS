"""Leiaute de referência e estado vazio honesto das seções ainda sem dados (US-099).

Cada tela descreve só **estrutura**: blocos, colunas e cartões nomeados como no RF
correspondente, com a natureza exigida (RN-033, RN-050) — nunca valores. Não há dado de
exemplo, nem esmaecido. As histórias listadas substituem o estado vazio quando entregues.
"""

from dataclasses import dataclass
from enum import StrEnum


class BlockKind(StrEnum):
    TABLE = "table"
    CARDS = "cards"
    CHART = "chart"


@dataclass(frozen=True)
class Block:
    title: str
    kind: BlockKind
    items: tuple[str, ...]  # colunas (tabela), cartões (cards) ou séries (gráfico)
    nature: str | None = None  # SIMULADO, REAL, SOMBRA, PRELIMINAR


@dataclass(frozen=True)
class EmptyScreen:
    slug: str
    requirement: str
    what: str
    why: str
    stories: tuple[str, ...]
    blocks: tuple[Block, ...]
    risk_warning: bool = False


_NO_MODEL = (
    "Nenhum modelo foi treinado nem avaliado ainda. Pelas regras atuais, sinais só são gerados "
    "por um modelo que passou no gate de aceitação (em sombra ou aprovado)."
)

SCREENS: tuple[EmptyScreen, ...] = (
    EmptyScreen(
        "sinais",
        "RF-036",
        "Os sinais vigentes da versão aprovada, um por ativo, com direção, probabilidade, "
        "confiança, horizonte e validade; resumo do dia por classe e motivos de não emissão.",
        _NO_MODEL,
        ("US-023", "US-033", "US-037", "US-051"),
        (
            Block(
                "Resumo do dia por classe",
                BlockKind.CARDS,
                (
                    "Sinais ALTA / BAIXA / NEUTRO",
                    "Elegíveis ÷ membros do universo",
                    "Não emissões por tipo",
                ),
                "REAL",
            ),
            Block(
                "Sinais vigentes",
                BlockKind.TABLE,
                (
                    "Ativo",
                    "Classe",
                    "Direção",
                    "Probabilidade de alta",
                    "Confiança",
                    "Horizonte",
                    "Preço de referência",
                    "Último preço",
                    "Variação desde a referência",
                    "Data de referência",
                    "Validade",
                    "Versão do modelo",
                    "Estado",
                ),
                "REAL",
            ),
            Block(
                "Sinais em sombra",
                BlockKind.TABLE,
                ("Ativo", "Direção", "Probabilidade de alta", "Versão do modelo"),
                "SOMBRA",
            ),
        ),
        risk_warning=True,
    ),
    EmptyScreen(
        "historico",
        "RF-039",
        "Todos os registros: sinais oficiais, em sombra e atrasados, não emissões e erratas, "
        "com filtros por período, classe, ativo, direção, versão, estado e resultado.",
        _NO_MODEL + " Sem sinal emitido, não há histórico.",
        ("US-037", "US-055"),
        (
            Block(
                "Registros",
                BlockKind.TABLE,
                (
                    "Data de referência",
                    "Ativo",
                    "Tipo",
                    "Direção",
                    "Probabilidade de alta",
                    "Versão",
                    "Estado",
                    "Resultado",
                ),
                "REAL",
            ),
        ),
        risk_warning=True,
    ),
    EmptyScreen(
        "universo-cripto",
        "RF-056",
        "Composição vigente do universo cripto (ranking, capitalização, liquidez, "
        "elegibilidade), histórico por mês, catálogo de exclusões e indicadores.",
        "O universo cripto ainda não foi montado: falta definir a exchange de referência e o "
        "agregador de capitalização (Q-17). BTC e ETH na tela Ativos são só visualização.",
        ("US-003", "US-084"),
        (
            Block(
                "Composição vigente",
                BlockKind.TABLE,
                (
                    "Posição no ranking",
                    "Moeda",
                    "Capitalização",
                    "Faixa de capitalização",
                    "Faixa de liquidez",
                    "Volume mediano",
                    "Par na referência",
                    "Elegível",
                    "Entrada no universo",
                ),
            ),
            Block(
                "Histórico e exclusões", BlockKind.TABLE, ("Mês", "Entradas", "Saídas", "Motivo")
            ),
        ),
    ),
    EmptyScreen(
        "desempenho",
        "RF-040",
        "Desempenho dos sinais oficiais: acurácia direcional com intervalo de confiança, taxa "
        "base, cobertura, Brier, sinais emitidos, apurados e pendentes, e a comparação com o "
        "esperado pelo backtest.",
        _NO_MODEL + " Sem sinais apurados, não há métrica real.",
        ("US-033", "US-037", "US-057"),
        (
            Block(
                "Forward test oficial",
                BlockKind.CARDS,
                (
                    "Acurácia direcional",
                    "Taxa base",
                    "Cobertura",
                    "Brier",
                    "Emitidos / apurados / pendentes",
                ),
                "REAL",
            ),
            Block(
                "Esperado pelo backtest",
                BlockKind.CARDS,
                ("Acurácia direcional", "Brier"),
                "SIMULADO",
            ),
            Block("Sombra", BlockKind.CARDS, ("Acurácia direcional", "Brier"), "SOMBRA"),
            Block(
                "Antes do marco oficial",
                BlockKind.CARDS,
                ("Acurácia direcional", "Brier"),
                "PRELIMINAR",
            ),
            Block(
                "Evolução no tempo",
                BlockKind.CHART,
                ("Acurácia móvel", "Brier móvel", "Acerto acumulado"),
                "REAL",
            ),
        ),
        risk_warning=True,
    ),
    EmptyScreen(
        "carteira",
        "RF-041",
        "Curva de capital da carteira simulada contra os baselines da classe, drawdown, "
        "métricas brutas e líquidas de custos, posições e operações simuladas.",
        _NO_MODEL + " A carteira simulada segue os sinais oficiais.",
        ("US-024", "US-026", "US-058"),
        (
            Block(
                "Métricas da carteira",
                BlockKind.CARDS,
                (
                    "Retorno acumulado",
                    "Retorno anualizado",
                    "Volatilidade",
                    "Sharpe",
                    "Drawdown máximo",
                    "Custos pagos",
                    "IR estimado",
                ),
                "REAL",
            ),
            Block(
                "Curva de capital e drawdown",
                BlockKind.CHART,
                ("Carteira simulada", "Buy & hold", "Média móvel"),
                "REAL",
            ),
            Block(
                "Posições e operações simuladas",
                BlockKind.TABLE,
                ("Data", "Ativo", "Operação", "Preço", "Custos"),
                "REAL",
            ),
        ),
    ),
    EmptyScreen(
        "calibracao",
        "RF-042",
        "Gráfico de confiabilidade (probabilidade prevista por faixa contra frequência "
        "observada), histograma das probabilidades, ECE e Brier, no forward test e no backtest.",
        _NO_MODEL,
        ("US-027", "US-059"),
        (
            Block("Forward test", BlockKind.CARDS, ("ECE", "Brier"), "REAL"),
            Block("Backtest da mesma versão", BlockKind.CARDS, ("ECE", "Brier"), "SIMULADO"),
            Block(
                "Confiabilidade",
                BlockKind.CHART,
                ("Probabilidade prevista x frequência observada", "Diagonal ideal"),
                "REAL",
            ),
        ),
    ),
    EmptyScreen(
        "backtests",
        "RF-043 e RF-044",
        "Lista de versões com resumo do backtest e resultado do gate; relatório completo com "
        "janelas walk-forward, baselines, custos e o quadro de critérios G1 a G13; comparação "
        "entre versões.",
        "Nenhum backtest foi executado ainda: faltam o pipeline de features, a divisão "
        "walk-forward e o simulador com custos.",
        ("US-019", "US-020", "US-024", "US-032", "US-061", "US-062"),
        (
            Block(
                "Versões e resultado do gate",
                BlockKind.TABLE,
                (
                    "Versão",
                    "Classe",
                    "Período fora da amostra",
                    "Acurácia",
                    "Brier",
                    "Retorno líquido",
                    "Gate",
                ),
                "SIMULADO",
            ),
            Block(
                "Quadro de critérios do gate",
                BlockKind.TABLE,
                ("Critério", "Valor medido", "Limite", "Situação"),
                "SIMULADO",
            ),
        ),
    ),
    EmptyScreen(
        "modelos",
        "RF-045",
        "Versões de modelo com estado (rascunho, em validação, sombra, aprovado, suspenso, "
        "aposentado), histórico de transições com motivos e a ficha de cada versão.",
        "Nenhuma versão de modelo foi registrada ainda.",
        ("US-030", "US-031", "US-060"),
        (
            Block(
                "Versões",
                BlockKind.TABLE,
                ("Versão", "Estado", "Criada em", "Última transição", "Motivo"),
            ),
            Block(
                "Ficha da versão",
                BlockKind.TABLE,
                ("Descrição", "Ativos", "Horizonte", "Features", "Dados", "Limitações"),
            ),
        ),
    ),
    EmptyScreen(
        "alertas",
        "RF-047 (a)",
        "Alertas com severidade, origem e status, que podem ser reconhecidos e resolvidos com "
        "comentário.",
        "O registro de alertas ainda não existe. Falhas de coleta aparecem hoje na tela Saúde.",
        ("US-006", "US-054"),
        (
            Block(
                "Alertas",
                BlockKind.TABLE,
                ("Aberto em", "Severidade", "Origem", "Descrição", "Status", "Comentário"),
            ),
        ),
    ),
    EmptyScreen(
        "prontidao",
        "RF-047 (b)",
        "Critérios C1 a C11 aplicáveis por classe: valor atual, limite, situação, progresso e "
        'data do marco oficial; antes do marco, a simulação "se o marco fosse hoje".',
        "Não há marco oficial de forward test nem sinais apurados para medir os critérios.",
        ("US-065", "US-066"),
        (
            Block(
                "Critérios de prontidão",
                BlockKind.TABLE,
                ("Critério", "Valor atual", "Limite", "Situação", "Progresso"),
                "REAL",
            ),
            Block(
                "Se o marco fosse hoje",
                BlockKind.TABLE,
                ("Critério", "Valor", "Situação"),
                "PRELIMINAR",
            ),
        ),
    ),
    EmptyScreen(
        "diario",
        "RF-048",
        "Anotações vinculadas a sinal, ativo, versão ou dia, com histórico de edição, busca e "
        "marcadores no gráfico do ativo.",
        "O diário de anotações ainda não foi implementado.",
        ("US-063",),
        (Block("Anotações", BlockKind.TABLE, ("Data", "Vínculo", "Etiquetas", "Texto")),),
    ),
)

SCREENS_BY_SLUG = {s.slug: s for s in SCREENS}
