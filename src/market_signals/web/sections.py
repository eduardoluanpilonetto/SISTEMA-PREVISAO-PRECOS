"""Menu da interface, na ordem do RF-035."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Section:
    slug: str
    title: str
    path: str
    icon: str
    # Histórias do backlog que entregam o conteúdo real da seção.
    stories: tuple[str, ...]


SECTIONS: tuple[Section, ...] = (
    Section("sinais", "Sinais atuais", "/sinais", "◎", ("US-051",)),
    Section("historico", "Histórico de sinais", "/historico", "☰", ("US-055",)),
    Section("ativos", "Ativos (gráfico)", "/ativos", "▤", ("US-096", "US-097")),
    Section("universo-cripto", "Universo cripto", "/universo-cripto", "◇", ("US-084",)),
    Section("desempenho", "Desempenho real", "/desempenho", "↗", ("US-057",)),
    Section("carteira", "Carteira simulada", "/carteira", "▦", ("US-058",)),
    Section("calibracao", "Calibração", "/calibracao", "◔", ("US-059",)),
    Section("backtests", "Backtests", "/backtests", "⟲", ("US-061", "US-062")),
    Section("modelos", "Modelos", "/modelos", "⚙", ("US-060",)),
    Section("saude", "Saúde dos dados e operação", "/saude", "♥", ("US-098", "US-053")),
    Section("alertas", "Alertas", "/alertas", "⚠", ("US-054",)),
    Section("prontidao", "Prontidão comercial", "/prontidao", "✓", ("US-065", "US-066")),
    Section("diario", "Diário", "/diario", "✎", ("US-063",)),
)

SECTIONS_BY_SLUG = {section.slug: section for section in SECTIONS}
