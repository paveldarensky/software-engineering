# План изменений (Architecture & Artifacts Plan)

* `migrations/001_create_orders.sql` — создание таблицы `orders` (поля `id`, `customer_id`, `status`, `total_amount`, `payment_id`, `created_at`) и таблицы `order_items` для хранения позиций заказа. **Закрывает критерии:** AC-2, AC-4.
* `src/db/models.py` и `src/db/order_repository.py` — модели данных заказа и методы сохранения нового заказа в статусе `PENDING_PAYMENT`, а также обновления статуса на `PAID` (с записью `payment_id`) или `CANCELLED`. **Закрывает критерии:** AC-2, AC-4.
* `src/adapters/payment_client.py` — ACL-адаптер для вызова `POST /v1/payments` с передачей `Idempotency-Key`, разбором успешного ответа и маппингом ошибок `409` / `502` / `Timeout` в типизированные исключения. **Закрывает критерии:** AC-1, AC-3, AC-4.
* `src/services/order_checkout_service.py` — сервис-оркестратор: расчёт итоговой суммы заказа, сохранение заказа, вызов `PaymentClient` и выполнение компенсирующего перевода в `CANCELLED` при ошибке оплаты. **Закрывает критерии:** AC-1, AC-2, AC-3, AC-4.
* `src/api/orders_controller.py` — Flask-маршрут `POST /v1/orders`, валидация входного JSON и сериализация ответов `201 Created` или ошибок RFC 7807 (`400`, `409`, `502`). **Закрывает критерии:** AC-1, AC-4, AC-5.
* `tests/mocks/payment_mock.py` и `tests/test_order_checkout.py` — заглушка платёжного сервиса по контракту OpenAPI и интеграционные тесты всех сценариев. **Закрывает критерии:** AC-1, AC-2, AC-3, AC-4, AC-5.
