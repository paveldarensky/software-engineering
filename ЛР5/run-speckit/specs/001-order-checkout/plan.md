# Implementation Plan: Order Checkout

**Branch**: `001-order-checkout` | **Date**: 2026-12-10 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-order-checkout/spec.md`

## Summary

Implement a Flask REST endpoint that validates checkout input, delegates the workflow to an
order orchestrator, persists state through a database repository, and calls the payment
service through an Anti-Corruption Layer. SQLite is used for isolated pytest runs; PostgreSQL
is the production persistence target. Mock payment clients cover success, conflict, gateway
failure, and timeout behavior.

## Technical Context

**Language/Version**: Python 3.11+

**Primary Dependencies**: Flask, pytest, an HTTP client library, and a database adapter supporting
SQLite and PostgreSQL

**Storage**: SQLite for tests and PostgreSQL for production

**Testing**: pytest with Flask test client, repository tests, and deterministic payment mock stubs

**Target Platform**: Linux-hosted HTTP service

**Project Type**: Web REST service

**Performance Goals**: Checkout returns a payment success or documented failure within the configured
payment timeout; no performance target beyond the timeout is specified

**Constraints**: Exact decimal money, RFC 7807 errors, bounded payment calls, idempotency keys,
and database compensation on payment failure

**Scale/Scope**: One synchronous `POST /v1/orders` workflow and one adjacent payment endpoint

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

Pass — the design satisfies the constitution:

- RFC 7807 is the only API error format.
- Payment access is isolated behind an ACL and translated into domain outcomes.
- pytest covers success and all required failure modes.
- Python, Flask, SQLite tests, PostgreSQL production, and pytest match the approved stack.
- Exact decimal state and idempotency/compensation rules are explicit.

## Project Structure

### Documentation (this feature)

```text
specs/001-order-checkout/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── openapi.yaml
└── tasks.md
```

### Source Code (repository root)

```text
src/
├── api/
│   ├── app.py
│   ├── orders_controller.py
│   └── problem_details.py
├── application/
│   └── order_checkout_service.py
├── domain/
│   ├── models.py
│   └── payment_port.py
└── infrastructure/
    ├── db/
    │   ├── connection.py
    │   └── order_repository.py
    └── payments/
        ├── payment_acl.py
        └── payment_http_client.py

tests/
├── unit/
├── integration/
└── contract/
```

**Structure Decision**: A single Flask service is selected. The controller depends on the
orchestrator, the orchestrator depends on domain ports, and infrastructure adapters implement
the database and payment boundaries. This prevents payment vendor schemas from entering domain
code and keeps SQLite test configuration isolated.

## Complexity Tracking

No constitution violations require justification. The repository and payment-port boundaries are
required by the approved architecture principles, while remaining implementations stay in a
single deployable service.
