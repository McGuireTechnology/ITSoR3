# Backend Design

This document describes the backend implementation model used in ITSoR.

The backend follows a **Hexagonal Architecture** (Ports and Adapters) with strict dependency direction:

- Inbound adapters (HTTP routes, app composition) call application use cases.
- Application use cases orchestrate domain behavior and outbound ports.
- Infrastructure implements ports and handles framework/DB/external concerns.
- Domain remains framework-agnostic and focused on business meaning.

## Core Structure

The backend structure is organized around these layers:

```text
API
    Apps - FastAPI app composition and router mounting boundaries
    Routes - HTTP endpoint handlers, request coordination, and response mapping
    Schemas - Transport DTOs for request validation and response serialization
    Deps - Dependency provider functions for auth, use cases, and shared services

Application
    Ports - Contracts for repositories, gateways, and external service boundaries
    Use Cases - Business workflow orchestration across domain logic and ports

Domain
    Ids - Strongly typed identity/value objects used across domain operations
    Models - Core business entities and value models with explicit invariants
    Policy - Business rules, authorization logic, and decision constraints

Infrastructure
    Adapters - Concrete implementations of application ports and integrations
    Database - Engine/session lifecycle, ORM mapping, and persistence plumbing
    Container - Composition root for dependency wiring and provider assembly

Main - Runtime entry point exporting the ASGI app for server startup
WSGI - WSGI-compatible entry point for deployment environments requiring WSGI
```

## Layer Responsibilities

### API Layer (`backend/itsor/api`)

Primary responsibilities:

- Define HTTP contracts and route topology.
- Validate request payloads with API schemas.
- Resolve dependencies and use case instances.
- Translate errors into HTTP status/detail responses.

Key modules:

- `api/apps/root.py` composes the FastAPI app, middleware, and router mounting.
- `api/routes/*.py` contains route handlers grouped by resource area.
- `api/schemas/**` holds request/response DTOs (transport-facing shapes).
- `api/deps.py` provides DI providers for use cases and auth/authz helpers.

What this layer should **not** do:

- Implement business rules directly.
- Access ORM repositories or database sessions directly from routes.
- Embed persistence-level model semantics in route handlers.

### Application Layer (`backend/itsor/application`)

Primary responsibilities:

- Implement use-case orchestration for business operations.
- Define and consume ports (abstractions) for outbound dependencies.
- Coordinate domain models, policies, and persistence adapters.

What this layer should **not** do:

- Depend on FastAPI request/response types.
- Depend directly on SQLAlchemy session lifecycle.
- Encode transport-specific concerns (query params, HTTP codes, cookies).

### Domain Layer (`backend/itsor/domain`)

Primary responsibilities:

- Represent core business concepts as models/value objects.
- Centralize identity types in `domain/ids`.
- Encode policy decisions and invariants in domain policy modules.

Design constraints:

- Keep domain logic framework-agnostic.
- Avoid imports from API/Application/Infrastructure.
- Prefer explicit value types over raw string IDs in domain-facing logic.

### Infrastructure Layer (`backend/itsor/infrastructure`)

Primary responsibilities:

- Implement adapters for ports (repositories/gateways/services).
- Manage DB setup/session creation and ORM concerns.
- Wire concrete implementations in the container/composition root.

Key modules:

- `infrastructure/database/sqlalchemy.py` for DB/session/table lifecycle.
- `infrastructure/container.py` for provider composition and adapter wiring.

## Entry Points and Runtime Composition

- `backend/itsor/main.py` exports the app used by runtime.
- `backend/itsor/api/apps/root.py` is the primary app composition root.
- `backend/itsor/wsgi.py` provides WSGI-compatible entrypoint usage.

Typical runtime flow:

1. HTTP request reaches route handler.
2. Route resolves use case through dependency provider.
3. Use case executes business operation (domain + ports).
4. Adapter executes persistence/external operation.
5. Route returns API schema response.

## Dependency Direction Rules

Allowed direction (high-level):

- `API -> Application -> Domain`
- `Infrastructure -> Application (port implementations)`
- `Infrastructure -> Domain (when mapping domain concepts)`

Disallowed direction examples:

- `Domain -> Application`
- `Domain -> Infrastructure`
- `Application -> API`
- `Routes -> ORM repositories directly`

## API Design Conventions

Current route strategy favors resource-oriented endpoints with nested relationships.

Conventions:

- Base resources use canonical IDs (`/users/{user_id}`, `/groups/{group_id}`, etc.).
- Junction/nested endpoints use related entity IDs in path segments when addressing a link in scope.
    - Example: `/groups/{group_id}/roles/{role_id}`.
- Route handlers may resolve a junction record internally, but should not expose opaque junction IDs in URL shape for scoped relations.

Error translation guidelines:

- Use `404` for missing scoped resources/links.
- Use `409` for uniqueness/conflict semantics.
- Use `401`/`403` for auth/authz failures.

## Auth and Authorization Placement

- Authentication primitives and token/session behavior are routed through `api/deps.py` and auth routes.
- Authorization decisions should be delegated to application/domain policy services, not hard-coded across route handlers.
- Route handlers remain enforcement boundaries; policy logic remains centralized.

## Data and Migration Model

- SQLAlchemy lifecycle and table creation are managed in infrastructure DB modules.
- Schema evolution is managed through `backend/migrations`.
- Migrations should reflect domain/application intent, not route-level accidental structure.

## Testing Strategy Alignment

Recommended coverage split:

- Domain tests: invariants, policy logic, value object behavior.
- Application tests: use-case orchestration and repository-port interactions.
- API tests: route contracts, status translation, and dependency overrides.
- Architecture tests: import boundaries and layer restrictions.

Useful existing patterns are present in `backend/tests` for route-level and architecture boundary validation.

## Feature Implementation Checklist

When adding a new backend capability:

1. Define domain concept/invariants first (if new behavior is domain-significant).
2. Add or extend use case(s) in Application layer.
3. Introduce/update ports as needed.
4. Implement/update infrastructure adapters.
5. Wire dependencies via `api/deps.py` and/or container providers.
6. Add/adjust API schemas and route handlers.
7. Add tests at appropriate layers.
8. Add migration(s) if persistence schema changes.

## Anti-Patterns to Avoid

- Business logic in route handlers.
- Direct DB operations from API layer.
- Leaking infrastructure entities into domain contracts.
- Tight coupling between frontend request shape and domain model shape.
- Introducing endpoint semantics that bypass established nested resource conventions.

## Related Documentation

- `docs/docs/developer/architecture.md`
- `docs/docs/developer/domain-model-reference.md`
- `docs/docs/developer/backend-auth-setup.md`
- `docs/docs/developer/authorization-resolution-policy.md`