from decimal import Decimal

import psycopg
from psycopg.rows import dict_row

from src.domain.models import Order, OrderItem, OrderStatus


class OrderNotFoundError(KeyError):
    pass


class InvalidOrderTransitionError(ValueError):
    pass


class PostgresOrderRepository:
    def __init__(self, database_url: str):
        if not database_url:
            raise ValueError("ORDER_CHECKOUT_DATABASE_URL must be configured")
        self.database_url = database_url

    def create(self, order: Order) -> Order:
        with psycopg.connect(self.database_url) as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    INSERT INTO orders (
                        order_id, buyer_id, status, total_amount, currency,
                        payment_id, trace_id
                    ) VALUES (%s, %s, %s, %s, %s, %s, %s)
                    """,
                    (
                        order.order_id,
                        order.buyer_id,
                        order.status.value,
                        order.total_amount,
                        order.currency,
                        order.payment_id,
                        order.trace_id,
                    ),
                )
                cursor.executemany(
                    """
                    INSERT INTO order_items (
                        order_id, item_position, item_id, quantity,
                        unit_price, line_total
                    ) VALUES (%s, %s, %s, %s, %s, %s)
                    """,
                    [
                        (
                            order.order_id,
                            position,
                            item.item_id,
                            item.quantity,
                            item.unit_price,
                            item.line_total,
                        )
                        for position, item in enumerate(order.items)
                    ],
                )
        return order

    def mark_paid(self, order_id: str, payment_id: str) -> Order:
        with psycopg.connect(self.database_url, row_factory=dict_row) as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    UPDATE orders
                    SET status = %s, payment_id = %s, updated_at = CURRENT_TIMESTAMP
                    WHERE order_id = %s AND status = %s
                    RETURNING order_id
                    """,
                    (OrderStatus.PAID.value, payment_id, order_id, OrderStatus.PENDING.value),
                )
                if cursor.fetchone() is None:
                    self._raise_for_missing_transition(connection, order_id, OrderStatus.PAID)
            return self._get(connection, order_id)

    def cancel(self, order_id: str) -> Order:
        with psycopg.connect(self.database_url, row_factory=dict_row) as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    UPDATE orders
                    SET status = %s, updated_at = CURRENT_TIMESTAMP
                    WHERE order_id = %s AND status = %s
                    RETURNING order_id
                    """,
                    (OrderStatus.CANCELLED.value, order_id, OrderStatus.PENDING.value),
                )
                if cursor.fetchone() is None:
                    self._raise_for_missing_transition(connection, order_id, OrderStatus.CANCELLED)
            return self._get(connection, order_id)

    def get(self, order_id: str) -> Order:
        with psycopg.connect(self.database_url, row_factory=dict_row) as connection:
            return self._get(connection, order_id)

    def get_by_trace_id(self, trace_id: str) -> Order | None:
        with psycopg.connect(self.database_url, row_factory=dict_row) as connection:
            with connection.cursor() as cursor:
                cursor.execute("SELECT order_id FROM orders WHERE trace_id = %s", (trace_id,))
                row = cursor.fetchone()
            return None if row is None else self._get(connection, row["order_id"])

    def _get(self, connection, order_id: str) -> Order:
        with connection.cursor() as cursor:
            cursor.execute("SELECT * FROM orders WHERE order_id = %s", (order_id,))
            row = cursor.fetchone()
            if row is None:
                raise OrderNotFoundError(order_id)
            cursor.execute(
                """
                SELECT item_id, quantity, unit_price
                FROM order_items
                WHERE order_id = %s
                ORDER BY item_position
                """,
                (order_id,),
            )
            item_rows = cursor.fetchall()
        return Order(
            order_id=row["order_id"],
            buyer_id=row["buyer_id"],
            status=OrderStatus(row["status"]),
            total_amount=Decimal(row["total_amount"]),
            currency=row["currency"],
            trace_id=row["trace_id"],
            payment_id=row["payment_id"],
            items=tuple(
                OrderItem(
                    item_id=item["item_id"],
                    quantity=item["quantity"],
                    unit_price=Decimal(item["unit_price"]),
                )
                for item in item_rows
            ),
        )

    @staticmethod
    def _raise_for_missing_transition(connection, order_id: str, target: OrderStatus):
        with connection.cursor() as cursor:
            cursor.execute("SELECT status FROM orders WHERE order_id = %s", (order_id,))
            row = cursor.fetchone()
        if row is None:
            raise OrderNotFoundError(order_id)
        raise InvalidOrderTransitionError(
            f"Cannot transition order {order_id} from {row['status']} to {target.value}"
        )
