"""US-005: catálogo de fontes e universo de ações configurável."""

import shutil
from datetime import date
from pathlib import Path

import pytest

from market_signals.config import ConfigurationError
from market_signals.runtime import runtime_info
from market_signals.universe import (
    CONFIG_DIR,
    AssetRole,
    UnknownAssetError,
    UnknownSourceError,
    config_sha256,
    load_universe,
)

Q06 = [
    "PETR4", "VALE3", "ITUB4", "BBDC4", "BBAS3", "B3SA3", "ABEV3", "WEGE3",
    "SUZB3", "PRIO3", "RENT3", "ITSA4", "GGBR4", "RADL3", "EQTL3",
]  # fmt: skip


@pytest.fixture
def config_copy(tmp_path: Path) -> Path:
    shutil.copytree(CONFIG_DIR, tmp_path / "config")
    return tmp_path / "config"


def _edit(path: Path, old: str, new: str) -> None:
    text = path.read_text(encoding="utf-8")
    assert old in text, old
    path.write_text(text.replace(old, new, 1), encoding="utf-8")


def _append_asset(config: Path, block: str) -> None:
    with (config / "universe.toml").open("a", encoding="utf-8") as fh:
        fh.write("\n" + block)


def test_versioned_config_lists_exactly_the_15_q06_equities() -> None:
    universe = load_universe()
    active = universe.active_equities(date(2026, 12, 10))
    assert [a.ticker_on(date(2026, 12, 10)).symbol for a in active] == Q06  # type: ignore[union-attr]
    assert len({a.id for a in active}) == 15


def test_every_source_has_terms_restrictions_and_provisional_mark() -> None:
    universe = load_universe()
    for source in universe.sources.values():
        assert source.name and source.endpoint and source.restrictions
        assert source.terms_url.startswith("https://")
        assert source.terms_read_on == date(2026, 12, 10)
        assert source.decided_in == "ADR-006"
        assert source.provisional and source.provisional_note
    binance = universe.source("binance_spot_public")
    assert binance.provisional_note == (
        "fonte provisória — exchange de referência ainda não definida (Q-17)"
    )


def test_missing_required_field_fails(config_copy: Path) -> None:
    _edit(config_copy / "universe.toml", 'name = "Vale ON"\n', "")
    with pytest.raises(ConfigurationError, match=r"Configuração inválida.*name"):
        load_universe(config_copy)


def test_unknown_field_fails(config_copy: Path) -> None:
    _edit(config_copy / "universe.toml", 'name = "Vale ON"', 'name = "Vale ON"\nsetor = "x"')
    with pytest.raises(ConfigurationError, match="setor"):
        load_universe(config_copy)


def test_duplicate_asset_id_fails(config_copy: Path) -> None:
    _edit(config_copy / "universe.toml", 'id = "vale_on"', 'id = "petrobras_pn"')
    with pytest.raises(ConfigurationError, match=r"Ids de ativo duplicados"):
        load_universe(config_copy)


def test_duplicate_source_id_fails(config_copy: Path) -> None:
    _edit(config_copy / "sources.toml", 'id = "binance_spot_public"', 'id = "b3_cotahist"')
    with pytest.raises(ConfigurationError, match="Ids de fonte duplicados"):
        load_universe(config_copy)


def test_asset_with_source_missing_from_catalog_fails(config_copy: Path) -> None:
    _edit(
        config_copy / "universe.toml",
        'primary_source = "b3_cotahist"',
        'primary_source = "fonte_inexistente"',
    )
    with pytest.raises(UnknownSourceError, match="fonte_inexistente"):
        load_universe(config_copy)


def test_malformed_toml_fails(config_copy: Path) -> None:
    (config_copy / "sources.toml").write_text("version = ", encoding="utf-8")
    with pytest.raises(ConfigurationError, match="malformado"):
        load_universe(config_copy)


def test_missing_file_fails(tmp_path: Path) -> None:
    with pytest.raises(ConfigurationError, match="ausente"):
        load_universe(tmp_path)


def test_ticker_change_keeps_same_internal_id(config_copy: Path) -> None:
    _edit(
        config_copy / "universe.toml",
        'tickers = [{ symbol = "PRIO3", valid_from = 1990-01-01 }]',
        'tickers = [{ symbol = "HRTP3", valid_from = 2010-01-01 }, '
        '{ symbol = "PRIO3", valid_from = 2023-06-01 }]',
    )
    universe = load_universe(config_copy)
    old = universe.asset_for_symbol("HRTP3", date(2020, 1, 2))
    new = universe.asset_for_symbol("PRIO3", date(2024, 1, 2))
    assert old is not None and new is not None
    assert old.id == new.id == "prio_on"
    assert universe.asset_for_symbol("PRIO3", date(2020, 1, 2)) is None
    assert universe.asset_for_symbol("HRTP3", date(2024, 1, 2)) is None
    assert old.ticker_on(date(2009, 12, 31)) is None
    assert old.current_ticker.symbol == "PRIO3"


def test_ticker_dates_must_increase(config_copy: Path) -> None:
    _edit(
        config_copy / "universe.toml",
        'tickers = [{ symbol = "PRIO3", valid_from = 1990-01-01 }]',
        'tickers = [{ symbol = "PRIO3", valid_from = 2023-06-01 }, '
        '{ symbol = "HRTP3", valid_from = 2010-01-01 }]',
    )
    with pytest.raises(ConfigurationError, match="valid_from crescente"):
        load_universe(config_copy)


def test_same_ticker_in_two_assets_at_same_time_fails(config_copy: Path) -> None:
    _edit(config_copy / "universe.toml", 'symbol = "VALE3"', 'symbol = "PETR4"')
    with pytest.raises(ConfigurationError, match="PETR4 vigente ao mesmo tempo"):
        load_universe(config_copy)


def test_removed_asset_leaves_signal_list_but_stays_queryable(config_copy: Path) -> None:
    _edit(
        config_copy / "universe.toml",
        'tickers = [{ symbol = "EQTL3", valid_from = 1990-01-01 }]',
        'tickers = [{ symbol = "EQTL3", valid_from = 1990-01-01 }]\nremoved_on = 2027-01-04',
    )
    universe = load_universe(config_copy)
    before = {a.id for a in universe.signal_assets(date(2027, 1, 3))}
    after = {a.id for a in universe.signal_assets(date(2027, 1, 4))}
    assert "equatorial_on" in before
    assert "equatorial_on" not in after
    assert len(after) == 14
    assert universe.asset("equatorial_on").name == "Equatorial ON"
    assert "equatorial_on" in {a.id for a in universe.displayable_assets()}


def test_visualization_asset_never_receives_signal(config_copy: Path) -> None:
    _append_asset(
        config_copy,
        '[[assets]]\nid = "teste_cripto"\nname = "Teste"\nasset_class = "crypto"\n'
        'role = "visualization"\nmarket = "X"\nquote_currency = "USDT"\n'
        'primary_source = "binance_spot_public"\n'
        'tickers = [{ symbol = "TST/USDT", valid_from = 2020-01-01, source_symbol = "TSTUSDT" }]\n',
    )
    universe = load_universe(config_copy)
    assert [a.id for a in universe.visualization_assets()] == ["teste_cripto"]
    assert universe.asset("teste_cripto").role is AssetRole.VISUALIZATION
    assert "teste_cripto" not in {a.id for a in universe.signal_assets(date(2026, 12, 10))}
    assert "teste_cripto" not in {a.id for a in universe.active_equities(date(2026, 12, 10))}


def test_visualization_role_only_for_crypto(config_copy: Path) -> None:
    _edit(config_copy / "universe.toml", 'role = "universe"', 'role = "visualization"')
    with pytest.raises(ConfigurationError, match="visualization só existe para cripto"):
        load_universe(config_copy)


def test_provisional_source_requires_note(config_copy: Path) -> None:
    _edit(
        config_copy / "sources.toml",
        'provisional_note = "Fonte escolhida no mini-spike (ADR-006); a US-002 confirma ou '
        'substitui."\n',
        "",
    )
    with pytest.raises(ConfigurationError, match="provisional_note"):
        load_universe(config_copy)


def test_series_without_catalog_source_fails_explicitly() -> None:
    with pytest.raises(UnknownSourceError, match=r"Série sem fonte registrada no catálogo"):
        load_universe().source("yahoo")


def test_unknown_asset_fails_explicitly() -> None:
    with pytest.raises(UnknownAssetError):
        load_universe().asset("nao_existe")


def test_config_hash_changes_with_content(config_copy: Path) -> None:
    before = config_sha256(config_copy)
    _edit(config_copy / "universe.toml", 'name = "Vale ON"', 'name = "Vale S.A. ON"')
    assert before is not None and config_sha256(config_copy) != before
    assert load_universe(config_copy).config_sha256 == config_sha256(config_copy)
    (config_copy / "sources.toml").unlink()
    assert config_sha256(config_copy) is None


def test_job_runtime_records_universe_config_hash() -> None:
    assert runtime_info()["universe_config_sha256"] == config_sha256()


def test_config_hash_ignores_line_endings(config_copy: Path) -> None:
    path = config_copy / "universe.toml"
    lf = path.read_bytes().replace(b"\r\n", b"\n")
    path.write_bytes(lf)
    hash_lf = config_sha256(config_copy)
    path.write_bytes(lf.replace(b"\n", b"\r\n"))
    assert config_sha256(config_copy) == hash_lf
