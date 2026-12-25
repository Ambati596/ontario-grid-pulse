from load.raw_loader import connect, load_all
from tests.make_fixtures import make_all


def table_counts(con):
    return con.execute(
        "select (select count(*) from raw.ieso_demand), (select count(*) from raw.open_meteo)"
    ).fetchone()


def test_load_is_idempotent(tmp_path):
    raw_root = tmp_path / "raw"
    make_all(raw_root)
    con = connect(tmp_path / "test.duckdb")

    load_all(con, raw_root)
    first = table_counts(con)
    load_all(con, raw_root)
    second = table_counts(con)
    con.close()

    assert first == second
    assert first == (5 * 24 + 1, 5 * 5 * 24)