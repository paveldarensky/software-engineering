import pytest

from src.api.app import create_app
from src.infrastructure.db.order_repository import SQLiteOrderRepository
from src.infrastructure.payments.mock_payment_service import MockPaymentService


@pytest.fixture
def repository(tmp_path):
    repo = SQLiteOrderRepository(str(tmp_path / "checkout.db"))
    yield repo
    repo.close()


@pytest.fixture
def app(repository):
    payment = MockPaymentService()
    return create_app(repository=repository, payment=payment)


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def payment(app):
    return app.extensions["payment"]
