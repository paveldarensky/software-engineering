# Phase 0 Research: Order Checkout

## Decision: Flask for the synchronous REST controller

**Rationale:** Flask exposes the required HTTP contract with a compact application layer and
supports dependency injection through application configuration for repository and payment
adapters.

**Alternatives considered:** Direct database access in the controller was rejected because it
would couple transport, domain state transitions, and persistence.

## Decision: SQLite for tests and PostgreSQL for production

**Rationale:** SQLite provides fast, isolated pytest state, while PostgreSQL preserves
production fixed-precision database behavior and concurrency semantics.

**Alternatives considered:** Using only SQLite was rejected because the constitution requires
PostgreSQL production persistence.

## Decision: Exact decimal monetary values

**Rationale:** Decimal arithmetic prevents binary floating-point rounding and the database stores
the fixed two-decimal total explicitly.

**Alternatives considered:** Binary floating-point values were rejected due to inconsistent
calculation and persistence behavior.

## Decision: Anti-Corruption Layer payment port

**Rationale:** The domain exposes payment initiation and domain outcomes, while the ACL translates
HTTP payloads, headers, status codes, and timeouts into domain types.

**Alternatives considered:** Passing raw HTTP responses into the orchestrator was rejected because
it would violate vendor isolation and make domain behavior transport-dependent.

## Decision: Idempotency key format

**Rationale:** The key `checkout-{orderId}-attempt-1` is non-empty and binds the attempt to the
order. The attempt segment can be incremented for later retry attempts.

**Alternatives considered:** A random key alone would not provide a clear, reproducible binding
to the order and was therefore not used.

## Decision: Payment failure compensation

**Rationale:** HTTP 409 and HTTP 502, plus client timeout, map to a cancelled order. The
repository performs the state transition so the orchestrator does not depend on database details.

**Alternatives considered:** Keeping the order in an intermediate status was rejected because
the specification requires a terminal `CANCELLED` state and compensation behavior.
