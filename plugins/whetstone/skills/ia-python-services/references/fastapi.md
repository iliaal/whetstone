# FastAPI Services

> When to read: when structuring a FastAPI app: project layout, dependency injection, async lifecycle, validation with Pydantic, OpenAPI generation.

## FastAPI Services

**Project structure:**
```
app/
├── api/v1/endpoints/    # Route handlers
├── core/                # config.py, security.py, database.py
├── models/              # SQLAlchemy models
├── schemas/             # Pydantic request/response
├── services/            # Business logic
├── repositories/        # Data access, when needed
└── main.py              # Lifespan, middleware, router includes
```

**Lifespan** for startup/shutdown: `@asynccontextmanager async def lifespan(app):`

**Configuration**: `pydantic_settings.BaseSettings` with `model_config = {"env_file": ".env"}`. Required fields = no default (fails fast at boot). `env_nested_delimiter = "__"` for grouped config. `secrets_dir` for Docker/K8s mounted secrets.

**Dependency injection**: `Depends(get_db)` for sessions, `Depends(get_current_user)` for auth. Override in tests with `app.dependency_overrides[get_db] = mock_db`.

FastAPI 0.118.0 restored default `yield` dependency cleanup after the response is sent. Versions 0.106.0 through 0.117.x cleaned up before sending the response. From 0.121.0, `Depends(get_db, scope="function")` opts into early cleanup, and `scope="request"` is the default for `yield` dependencies. Use function scope only when the streamed response does not need the resource. A request-scoped `yield` dependency can depend only on other request-scoped `yield` dependencies. Function scope can depend on either scope. When a stream uses the resource, exercise the route with the installed version and verify that the resource remains usable for the last chunk and releases after transmission. [FastAPI dependency scopes](https://fastapi.tiangolo.com/advanced/advanced-dependencies/#dependencies-with-yield-and-scope)

**Lifespan in tests**: `httpx.AsyncClient(transport=ASGITransport(app=app))` never runs lifespan startup or shutdown, so a pool, cache, or `app.state` attribute it initializes is absent under test. Wrap the app in `asgi_lifespan.LifespanManager` and pass `manager.app` to the transport. The sync `TestClient` runs lifespan only inside `with TestClient(app) as client:`; a bare `TestClient(app)` skips it.

**Responses**: return Pydantic models with `response_model`; pydantic-core serializes to JSON in Rust, so `ORJSONResponse` and `UJSONResponse` are deprecated (FastAPI 0.131.0, emit `FastAPIDeprecationWarning`) and no longer a performance win. Do not recommend them; reach for a custom `Response.render()` only for non-default encoding options such as indentation.

**Server-Sent Events**: native since FastAPI 0.135.0: `from fastapi.sse import EventSourceResponse, ServerSentEvent`, set `response_class=EventSourceResponse` on a path operation that `yield`s. Plain yielded objects become JSON `data:` fields (strings are JSON-quoted); yield `ServerSentEvent(data=..., event=..., id=..., retry=...)` to set SSE fields, or `raw_data=` for an unquoted string (`data` and `raw_data` are mutually exclusive). Works on any method, including `POST`. No third-party `sse-starlette` needed.

**Async DB**: SQLAlchemy `AsyncSession` with `asyncpg`. Session-per-request via `async with AsyncSessionLocal() as session: yield session`.

**Repository pattern**: Keep routes thin and business logic in services. Introduce a generic `BaseRepository[ModelType, CreateSchema, UpdateSchema]` only when at least three repositories share the same CRUD behavior.
