<!--
Sync Impact Report
- Version change: template scaffold -> 1.0.0
- Modified principles: none (initial filled constitution)
- Added sections: API Problem Details; Anti-Corruption Isolation; Testing and Mock
  Interoperability; Technology and Persistence; Idempotency and Transactional Correctness;
  Additional Constraints; Development Workflow
- Removed sections: none
- Follow-up TODOs:
  - TODO(RATIFICATION_DATE): determine the project's original adoption date
-->

# Order Checkout Constitution

## Core Principles

### I. RFC 7807 API Errors (NON-NEGOTIABLE)

The Order Checkout API MUST return every error in RFC 7807 Problem Details format.
The response MUST contain `type`, `title`, `status`, and `detail`; when correlation is
required by the API contract, it MUST also contain `traceId`. HTTP status codes and response
content MUST remain consistent with the error category, and validation failures MUST NOT call
external payment services or modify persisted state.

**Rationale:** A strict, structured error contract makes clients deterministic and preserves
diagnostic context across service boundaries.

### II. Anti-Corruption Layer (NON-NEGOTIABLE)

Every call to an external or adjacent service MUST cross a dedicated Anti-Corruption Layer
(ACL). Domain code MUST consume translated domain types rather than raw transport payloads,
HTTP details, or vendor-specific models. The ACL MUST enforce timeouts, map remote failures to
domain outcomes, and ensure that transport changes do not leak into core order behavior.

**Rationale:** Isolating inter-service contracts prevents third-party representations from
contaminating the order domain and limits the cost of integration changes.

### III. Test-Driven Integration Coverage

Tests MUST be written before implementation for new behavior. The implementation sequence MUST
follow red, green, and refactor: a failing test demonstrates the required behavior, the smallest
implementation makes it pass, and only then is the code refactored. Inter-service calls MUST be
covered with deterministic mock stubs, including success, conflict, gateway failure, and timeout
cases. Regression tests MUST cover changed contracts.

**Rationale:** Test-first discipline verifies intended behavior and makes integration failures
explicit before they reach production.

### IV. Approved Technology and Persistence Stack

Implementations MUST use Python 3.11 or newer and Flask for the HTTP API. SQLite MUST be used
for tests, and PostgreSQL MUST be used for production persistence. pytest MUST be the test
runner. Database money values MUST use fixed-precision types with at least two decimal places,
and application code MUST avoid floating-point arithmetic for monetary calculations.

**Rationale:** A consistent runtime and explicit persistence boundaries make behavior portable
between tests and production while preserving financial accuracy.

### V. Idempotency and Transactional Correctness

Payment initiation MUST use a stable, non-empty `Idempotency-Key` that is uniquely associated
with the order and attempt. The order workflow MUST prevent duplicate payment processing,
persist terminal state atomically, and compensate to `CANCELLED` when a payment is rejected or
cannot be confirmed. Successful responses MUST not be returned unless the corresponding order
and payment identifiers are durably persisted.

**Rationale:** Idempotency and atomic state transitions prevent duplicate charges and inconsistent
orders during retries or upstream failures.

## Additional Constraints

- Every API request that requires correlation MUST preserve `traceId` across logs and API
  responses.
- Inter-service adapters MUST have bounded connection and response timeouts.
- Secrets and credentials MUST come from environment configuration and MUST NOT be committed to
  source control.
- Public response fields and database state names MUST remain compatible with the adopted API
  contract unless an approved major constitution amendment authorizes a breaking change.

## Development Workflow

- Acceptance behavior MUST be defined as automated pytest cases before implementation begins.
- Pull requests MUST include focused unit tests and integration tests for affected contract or
  boundary behavior.
- Test suites MUST run against SQLite and MUST keep external services replaced by deterministic
  mock implementations.
- Code review MUST verify all five principles, especially Problem Details responses, ACL
  isolation, monetary precision, idempotency, and persisted compensation behavior.
- A change is complete only when focused tests pass and the relevant API and database contracts
  remain aligned.

## Governance

This constitution supersedes conflicting local conventions for the Order Checkout project.
Amendments require an updated constitution document, a documented rationale, a migration plan
for incompatible changes, and approval by the project maintainers. Pull request and code
reviewers MUST verify compliance with the principles and MUST flag or reject non-compliant
behavior.

Constitution changes use semantic versioning: MAJOR for incompatible governance or principle
removal/redefinition, MINOR for a new principle or materially expanded guidance, and PATCH for
clarifications or non-semantic refinements. Each amendment MUST update the governance version
and `Last Amended` date.

**Version**: 1.0.0 | **Ratified**: TODO(RATIFICATION_DATE): determine original adoption date | **Last Amended**: 2026-12-10
