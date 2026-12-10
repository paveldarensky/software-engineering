import os
from pathlib import Path

import psycopg


def apply_migrations(database_url: str):
    migration_directory = Path(__file__).parent / "migrations"
    migration_files = sorted(migration_directory.glob("*.sql"))
    if not migration_files:
        raise RuntimeError(f"No SQL migrations found in {migration_directory}")

    with psycopg.connect(database_url) as connection:
        for migration_file in migration_files:
            migration_sql = migration_file.read_text(encoding="utf-8")
            for statement in migration_sql.split(";"):
                if statement.strip():
                    connection.execute(statement)


def main():
    database_url = os.environ.get("ORDER_CHECKOUT_DATABASE_URL", "")
    if not database_url:
        raise SystemExit("Set ORDER_CHECKOUT_DATABASE_URL before applying migrations.")
    apply_migrations(database_url)


if __name__ == "__main__":
    main()
