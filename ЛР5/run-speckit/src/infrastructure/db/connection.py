import os


def sqlite_database_url():
    return os.getenv("ORDER_CHECKOUT_SQLITE_DB", ":memory:")


def postgres_database_url():
    return os.getenv("ORDER_CHECKOUT_DATABASE_URL", "")
