import pytest

from src.api.app import create_app
from src.infrastructure.payments.payment_client import HttpPaymentClient
from tests.support.payment_mock import PaymentMockServer
from tests.support.sqlite_order_repository import SQLiteOrderRepository


@pytest.fixture
def repository(tmp_path):
    repo = SQLiteOrderRepository(str(tmp_path / "orders.db"))
    yield repo
    repo.close()


@pytest.fixture
def payment_server():
    server = PaymentMockServer()
    yield server
    server.close()


@pytest.fixture
def app(repository, payment_server):
    return create_app(
        repository=repository,
        payment_client=HttpPaymentClient(payment_server.base_url, timeout_seconds=0.1),
    )


@pytest.fixture
def client(app):
    return app.test_client()
