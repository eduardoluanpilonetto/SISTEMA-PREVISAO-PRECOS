"""US-008: candles ponto no tempo, versionados, com consulta "as of" e estado de validação."""

import uuid
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal

import pytest
from sqlalchemy import text

from market_signals.marketdata.candles import (
    CandleInput,
    CandleStore,
    DayBasis,
    ValidationStatus,
    utc_day_interval,
)
from tests.conftest import DbHandle

pytestmark = pytest.mark.db

D = date(2026, 11, 3)
T0 = datetime(2026, 11, 4, 3, 0, tzinfo=UTC)  # 00:00 de Brasília do dia seguinte


def candle(
    asset: str, day: date = D, close: str = "50.71", *, at: datetime = T0, **kw: object
) -> CandleInput:
    values: dict[str, object] = {
        "asset_id": asset,
        "source_id": "b3_cotahist",
        "session_date": day,
        "day_basis": DayBasis.B3_SESSION,
        "source_symbol": "PETR4",
        "quote_currency": "BRL",
        "open": Decimal("49.80"),
        "high": Decimal("51.02"),
        "low": Decimal("49.50"),
        "close": Decimal(close),
        "volume": Decimal("93496300"),
        "quote_volume": Decimal("4712345678.90"),
        "available_at": at,
        "available_at_approximate": True,
        "collected_at": at,
    }
    values.update(kw)
    return CandleInput(**values)  # type: ignore[arg-type]


@pytest.fixture
def store(migrated_db: DbHandle) -> CandleStore:
    return CandleStore(migrated_db.app_engine)


def unique_asset() -> str:
    return f"t_{uuid.uuid4().hex[:10]}"


def test_stored_candle_has_all_required_fields(store: CandleStore) -> None:
    asset = unique_asset()
    summary = store.write([candle(asset)])
    assert (summary.new_candles, summary.new_versions, summary.unchanged) == (1, 0, 0)
    [stored] = store.latest(asset, "b3_cotahist")
    assert stored.session_date == D
    assert (stored.open, stored.high, stored.low, stored.close) == (
        Decimal("49.80"), Decimal("51.02"), Decimal("49.50"), Decimal("50.71"),
    )  # fmt: skip
    assert stored.volume == Decimal("93496300")
    assert stored.available_at == T0 and stored.available_at.tzinfo is UTC
    assert stored.source_id == "b3_cotahist"
    assert stored.version == 1
    assert stored.available_at_approximate is True
    assert stored.validation_status is ValidationStatus.NOT_VALIDATED


def test_source_precision_is_preserved(store: CandleStore) -> None:
    asset = unique_asset()
    store.write([candle(asset, close="47427.88000000", open=Decimal("0.00012345"))])
    [stored] = store.latest(asset, "b3_cotahist")
    assert str(stored.close) == "47427.88000000"
    assert str(stored.open) == "0.00012345"


def test_rewriting_same_content_is_idempotent(store: CandleStore) -> None:
    asset = unique_asset()
    store.write([candle(asset)])
    later = T0 + timedelta(days=1)
    again = store.write([candle(asset, close="50.710", at=later)])  # mesmo valor, outra forma
    assert (again.new_candles, again.new_versions, again.unchanged) == (0, 0, 1)
    assert len(store.versions(asset, "b3_cotahist", D)) == 1


def test_correction_creates_new_version_and_keeps_original(store: CandleStore) -> None:
    asset = unique_asset()
    store.write([candle(asset)])
    corrected_at = T0 + timedelta(days=3)
    summary = store.write(
        [candle(asset, close="50.75", at=corrected_at, available_at_approximate=False)]
    )
    assert (summary.new_candles, summary.new_versions) == (0, 1)
    versions = store.versions(asset, "b3_cotahist", D)
    assert [(v.version, v.close) for v in versions] == [
        (1, Decimal("50.71")),
        (2, Decimal("50.75")),
    ]
    assert store.latest(asset, "b3_cotahist")[0].close == Decimal("50.75")


def test_as_of_returns_exactly_versions_available_until_x(store: CandleStore) -> None:
    asset = unique_asset()
    d1, d2 = date(2026, 11, 3), date(2026, 11, 4)
    t1 = datetime(2026, 11, 4, 3, 0, tzinfo=UTC)
    t2 = datetime(2026, 11, 5, 3, 0, tzinfo=UTC)
    store.write([candle(asset, d1, at=t1), candle(asset, d2, close="47.12", at=t2)])
    assert [
        c.session_date for c in store.as_of(asset, "b3_cotahist", t1 - timedelta(seconds=1))
    ] == []
    assert [c.session_date for c in store.as_of(asset, "b3_cotahist", t1)] == [d1]
    assert [c.session_date for c in store.as_of(asset, "b3_cotahist", t2)] == [d1, d2]
    assert [c.session_date for c in store.as_of(asset, "b3_cotahist", t2, start=d2)] == [d2]
    assert [c.session_date for c in store.as_of(asset, "b3_cotahist", t2, end=d1)] == [d1]


def test_candle_corrected_on_d_plus_3_queried_as_of_d_returns_original(store: CandleStore) -> None:
    asset = unique_asset()
    store.write([candle(asset)])
    store.write([candle(asset, close="99.99", at=T0 + timedelta(days=3))])
    [as_of_d] = store.as_of(asset, "b3_cotahist", T0 + timedelta(hours=12))
    assert (as_of_d.version, as_of_d.close) == (1, Decimal("50.71"))
    [now] = store.latest(asset, "b3_cotahist")
    assert (now.version, now.close) == (2, Decimal("99.99"))


def test_crypto_utc_day_uses_same_schema(store: CandleStore) -> None:
    asset = unique_asset()
    day = date(2026, 3, 10)
    start, end = utc_day_interval(day)
    assert start == datetime(2026, 3, 10, 0, 0, 0, tzinfo=UTC)
    assert end == datetime(2026, 3, 10, 23, 59, 59, tzinfo=UTC)
    store.write(
        [
            candle(
                asset, day, close="81234.56000000", source_id="binance_spot_public",
                day_basis=DayBasis.UTC_DAY, source_symbol="BTCUSDT", quote_currency="USDT",
                at=end + timedelta(minutes=6),
            )
        ]
    )  # fmt: skip
    [stored] = store.latest(asset, "binance_spot_public")
    assert stored.day_basis is DayBasis.UTC_DAY
    assert stored.quote_currency == "USDT"


def _validate(db: DbHandle, candle_id: int, status: str, when: datetime) -> None:
    with db.app_engine.begin() as conn:
        conn.execute(
            text(
                "INSERT INTO candle_validations (candle_version_id, status, reason, decided_at, "
                "decided_by) VALUES (:i, :s, 'teste', :w, 'teste')"
            ),
            {"i": candle_id, "s": status, "w": when},
        )


def test_not_validated_candles_are_excluded_from_valid_query(
    store: CandleStore, migrated_db: DbHandle
) -> None:
    asset = unique_asset()
    store.write([candle(asset)])
    later = T0 + timedelta(days=10)
    assert store.valid_as_of(asset, "b3_cotahist", later) == []
    [stored] = store.as_of(asset, "b3_cotahist", later)
    _validate(migrated_db, stored.id, "valid", T0 + timedelta(days=1))
    assert store.valid_as_of(asset, "b3_cotahist", T0) == []  # decisão ainda não existia
    [valid] = store.valid_as_of(asset, "b3_cotahist", later)
    assert valid.validation_status is ValidationStatus.VALID


def test_quarantined_and_new_unvalidated_version_are_not_valid(
    store: CandleStore, migrated_db: DbHandle
) -> None:
    asset = unique_asset()
    store.write([candle(asset)])
    [v1] = store.latest(asset, "b3_cotahist")
    _validate(migrated_db, v1.id, "valid", T0 + timedelta(hours=1))
    # Nova versão (correção) ainda não validada: o dia some da consulta de dados válidos.
    store.write([candle(asset, close="50.80", at=T0 + timedelta(days=2))])
    assert store.valid_as_of(asset, "b3_cotahist", T0 + timedelta(days=1))[0].version == 1
    assert store.valid_as_of(asset, "b3_cotahist", T0 + timedelta(days=3)) == []
    [v2] = store.latest(asset, "b3_cotahist")
    _validate(migrated_db, v2.id, "quarantined", T0 + timedelta(days=4))
    assert store.valid_as_of(asset, "b3_cotahist", T0 + timedelta(days=5)) == []
    assert store.latest(asset, "b3_cotahist")[0].validation_status is ValidationStatus.QUARANTINED


def test_app_role_cannot_update_or_delete_candles(
    store: CandleStore, migrated_db: DbHandle
) -> None:
    asset = unique_asset()
    store.write([candle(asset)])
    for sql in (
        "UPDATE candle_versions SET close = 1 WHERE asset_id = :a",
        "DELETE FROM candle_versions WHERE asset_id = :a",
    ):
        with pytest.raises(Exception, match=r"permission denied|imutável"):
            with migrated_db.app_engine.begin() as conn:
                conn.execute(text(sql), {"a": asset})
    with pytest.raises(Exception, match="imutável"):
        with migrated_db.owner_engine.begin() as conn:
            conn.execute(
                text("UPDATE candle_versions SET close = 1 WHERE asset_id = :a"), {"a": asset}
            )


def test_same_day_twice_in_batch_is_refused(store: CandleStore) -> None:
    asset = unique_asset()
    with pytest.raises(ValueError, match="Dia repetido"):
        store.write([candle(asset), candle(asset, close="1")])


def test_input_rules() -> None:
    with pytest.raises(TypeError, match="Decimal"):
        candle("x", close="1", open=50.1)  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="posterior"):
        candle("x", available_at=T0 + timedelta(seconds=1))
    with pytest.raises(TypeError, match="quote_volume"):
        candle("x", quote_volume=1.5)


def test_store_never_backdates_a_correction(store: CandleStore) -> None:
    """Achado 1 (M1A): mesmo com available_at aproximado na entrada, a v2 vale da coleta."""
    asset = unique_asset()
    store.write([candle(asset)])
    collected = T0 + timedelta(days=30)
    store.write([candle(asset, close="50.75", at=T0, collected_at=collected)])
    _v1, v2 = store.versions(asset, "b3_cotahist", D)
    assert (v2.available_at, v2.available_at_approximate) == (collected, False)
    [seen] = store.as_of(asset, "b3_cotahist", collected - timedelta(seconds=1))
    assert seen.version == 1


def _raw_insert(conn: object, asset: str, version: int, available: datetime, collected: datetime,
                approximate: bool) -> None:  # fmt: skip
    conn.execute(  # type: ignore[attr-defined]
        text(
            "INSERT INTO candle_versions (asset_id, source_id, session_date, day_basis, version, "
            "source_symbol, quote_currency, open, high, low, close, volume, available_at, "
            "available_at_approximate, collected_at, content_sha256) VALUES (:a, 'b3_cotahist', "
            ":d, 'b3_session', :v, 'X', 'BRL', 1, 1, 1, :c, 1, :av, :ap, :co, :h)"
        ),
        {"a": asset, "d": D, "v": version, "c": version, "av": available, "ap": approximate,
         "co": collected, "h": f"h{version}"},
    )  # fmt: skip


@pytest.mark.parametrize(
    ("available_offset_days", "approximate"),
    [(0, True), (-1, False), (-30, False)],
    ids=["aproximado", "antes-da-coleta", "antes-da-v1"],
)
def test_database_refuses_backdated_correction_from_any_caller(
    migrated_db: DbHandle, available_offset_days: int, approximate: bool
) -> None:
    asset = unique_asset()
    collected = T0 + timedelta(days=10)
    with migrated_db.app_engine.begin() as conn:
        _raw_insert(conn, asset, 1, T0, T0, True)
    with pytest.raises(Exception, match="correção retroativa recusada"):
        with migrated_db.app_engine.begin() as conn:
            _raw_insert(
                conn, asset, 2, collected + timedelta(days=available_offset_days), collected,
                approximate,
            )  # fmt: skip
    with migrated_db.app_engine.begin() as conn:  # a forma correta é aceita
        _raw_insert(conn, asset, 2, collected, collected, False)


def test_database_refuses_version_without_predecessor(migrated_db: DbHandle) -> None:
    with pytest.raises(Exception, match="sem a versão anterior"):
        with migrated_db.app_engine.begin() as conn:
            _raw_insert(conn, unique_asset(), 3, T0, T0, False)
