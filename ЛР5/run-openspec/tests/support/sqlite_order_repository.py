import sqlite3
from decimal import Decimal

from src.domain.models import Order, OrderItem, OrderStatus
from src.infrastructure.db.order_repository import (
    InvalidOrderTransitionError,
    OrderNotFoundError,
)


class SQLiteOrderRepository:
    def __init__(self, database_path: str = ":memory:"):
        self.connection = sqlite3.connect(database_path, check_same_thread=False)
        self.connection.row_factory = sqlite3.Row
        self.connection.execute("PRAGMA foreign_keys = ON")
        self.connection.executescript(
            """
            CREATE TABLE orders (
                order_id TEXT PRIMARY KEY,
                buyer_id TEXT NOT NULL,
                status TEXT NOT NULL,
                total_amount TEXT NOT NULL,
                currency TEXT NOT NULL,
                payment_id TEXT,
                trace_id TEXT NOT NULL
            );
            CREATE TABLE order_items (
                order_id TEXT NOT NULL REFERENCES orders(order_id),
                item_position INTEGER NOT NULL,
                item_id TEXT NOT NULL,
                quantity INTEGER NOT NULL,
                unit_price TEXT NOT NULL,
                line_total TEXT NOT NULL,
                PRIMARY KEY (order_id, item_position)
            );
            """
        )
        self.connection.commit()

    def create(self, order: Order) -> Order:
        with self.connection:
            self.connection.execute(
                """
                INSERT INTO orders VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    order.order_id,
                    order.buyer_id,
                    order.status.value,
                    format(order.total_amount, ".2f"),
                    order.currency,
                    order.payment_id,
                    order.trace_id,
                ),
            )
            self.connection.executemany(
                """
                INSERT INTO order_items VALUES (?, ?, ?, ?, ?, ?)
                """,
                [
                    (
                        order.order_id,
                        position,
                        item.item_id,
                        item.quantity,
                        format(item.unit_price, ".2f"),
                        format(item.line_total, ".2f"),
                    )
                    for position, item in enumerate(order.items)
                ],
            )
        return order

    def mark_paid(self, order_id: str, payment_id: str) -> Order:
        return self._transition(
            order_id,
            OrderStatus.PAID,
            payment_id=payment_id,
        )

    def cancel(self, order_id: str) -> Order:
        return self._transition(order_id, OrderStatus.CANCELLED)

    def get(self, order_id: str) -> Order:
        row = self.connection.execute(
            "SELECT * FROM orders WHERE order_id = ?",
            (order_id,),
        ).fetchone()
        if row is None:
            raise OrderNotFoundError(order_id)
        item_rows = self.connection.execute(
            """
            SELECT item_id, quantity, unit_price
            FROM order_items
            WHERE order_id = ?
            ORDER BY item_position
            """,
            (order_id,),
        ).fetchall()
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

    def get_by_trace_id(self, trace_id: str) -> Order | None:
        row = self.connection.execute(
            "SELECT order_id FROM orders WHERE trace_id = ?",
            (trace_id,),
        ).fetchone()
        return None if row is None else self.get(row["order_id"])

    def close(self):
        self.connection.close()

    def _transition(self, order_id: str, target: OrderStatus, payment_id=None) -> Order:
        with self.connection:
            cursor = self.connection.execute(
                """
                UPDATE orders
                SET status = ?, payment_id = COALESCE(?, payment_id)
                WHERE order_id = ? AND status = ?
                """,
                (target.value, payment_id, order_id, OrderStatus.PENDING.value),
            )
            if cursor.rowcount != 1:
                row = self.connection.execute(
                    "SELECT status FROM orders WHERE order_id = ?",
                    (order_id,),
                ).fetchone()
                if row is None:
                    raise OrderNotFoundError(order_id)
                raise InvalidOrderTransitionError(
                    f"Cannot transition order {order_id} from {row['status']} to {target.value}"
                )
        return self.get(order_id)
