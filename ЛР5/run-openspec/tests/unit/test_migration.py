import sqlite3
from pathlib import Path


MIGRATION = (
    Path(__file__).parents[2]
    / "src"
    / "infrastructure"
    / "db"
    / "migrations"
    / "001_create_orders.sql"
)


def test_order_migration_is_idempotent_and_declares_fixed_precision_amount():
    connection = sqlite3.connect(":memory:")
    migration_sql = MIGRATION.read_text(encoding="utf-8")

    connection.executescript(migration_sql)
    connection.executescript(migration_sql)

    columns = {
        row[1]: row[2]
        for row in connection.execute("PRAGMA table_info(orders)").fetchall()
    }

    assert columns["total_amount"] == "NUMERIC(12, 2)"
    assert "payment_id" in columns
    assert "status" in columns
    assert connection.execute(
        "SELECT name FROM sqlite_master WHERE type = 'table' AND name = 'order_items'"
    ).fetchone() == ("order_items",)
    connection.close()
