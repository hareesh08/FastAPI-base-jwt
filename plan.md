# FastAPI Auth Boilerplate — Implementation Plan

## Goal
A reusable, production-ready FastAPI authentication + user-management template.
Must work unmodified against **PostgreSQL**, **MySQL**, and **SQLite** by swapping a single
`DATABASE_URL` env var. Intended to be dropped into any future project as a starting point.

This file is written for a coding agent to execute top-to-bottom. Each phase lists exact
files, contents, and acceptance checks. Do not skip the acceptance checks.

---

## 0. Tech Choices (fixed, don't deviate)
- **Framework**: FastAPI (async)
- **ORM**: SQLAlchemy 2.0 (async engine)
- **Migrations**: Alembic (async-compatible env.py)
- **Validation**: Pydantic v2 (`pydantic-settings` for config)
- **Auth**: JWT access + refresh tokens (`python-jose`), bcrypt via `passlib`
- **Drivers**: `aiosqlite` (SQLite), `asyncpg` (Postgres), `aiomysql` (MySQL)
- **Testing**: `pytest` + `httpx.AsyncClient` against SQLite in-memory

---

## 1. Project Structure
```
fastapi-auth-boilerplate/
├── app/
│   ├── api/
│   │   ├── deps.py
│   │   └── v1/
│   │       ├── router.py
│   │       └── endpoints/
│   │           ├── auth.py
│   │           └── users.py
│   ├── core/
│   │   ├── config.py
│   │   ├── security.py
│   │   └── database.py
│   ├── models/
│   │   ├── base.py
│   │   └── user.py
│   ├── schemas/
│   │   ├── user.py
│   │   └── token.py
│   ├── crud/
│   │   └── user.py
│   ├── exceptions.py
│   └── main.py
├── alembic/
│   ├── env.py
│   └── versions/
├── tests/
│   ├── conftest.py
│   ├── test_auth.py
│   └── test_users.py
├── .env.example
├── requirements.txt
├── alembic.ini
├── Dockerfile
├── docker-compose.yml
└── README.md
```

---

## 2. requirements.txt
```
fastapi==0.115.0
uvicorn[standard]==0.30.6
sqlalchemy==2.0.35
alembic==1.13.2
pydantic==2.9.2
pydantic-settings==2.5.2
python-jose[cryptography]==3.3.0
passlib[bcrypt]==1.7.4
python-multipart==0.0.12
email-validator==2.2.0
aiosqlite==0.20.0
asyncpg==0.29.0
aiomysql==0.2.0
greenlet==3.1.1
pytest==8.3.3
pytest-asyncio==0.24.0
httpx==0.27.2
```

## 3. .env.example
```
# Pick ONE. Comment/uncomment as needed.
DATABASE_URL=sqlite+aiosqlite:///./app.db
# DATABASE_URL=postgresql+asyncpg://user:pass@localhost:5432/appdb
# DATABASE_URL=mysql+aiomysql://user:pass@localhost:3306/appdb

SECRET_KEY=change-me-to-a-random-64-char-string
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30
REFRESH_TOKEN_EXPIRE_DAYS=7

DEBUG=False
API_V1_PREFIX=/api/v1
CORS_ORIGINS=["*"]
```

---

## 4. Core Layer

### app/core/config.py
- `Settings(BaseSettings)` loading all vars above from `.env`.
- Expose `settings.DATABASE_URL`, `settings.SECRET_KEY`, etc.
- Add a computed property `settings.db_dialect` (parse the URL scheme: `sqlite`, `postgresql`, `mysql`) — used later to toggle dialect-specific engine kwargs (e.g. SQLite needs `connect_args={"check_same_thread": False}`, Postgres/MySQL don't).

### app/core/database.py
- `engine = create_async_engine(settings.DATABASE_URL, ...)` with dialect-specific `connect_args`/`pool_pre_ping=True` (pre_ping matters for Postgres/MySQL, harmless for SQLite).
- `AsyncSessionLocal = async_sessionmaker(engine, expire_on_commit=False)`
- `async def get_db() -> AsyncGenerator[AsyncSession, None]:` yields a session, closes on exit, rolls back on exception.
- `async def init_db()`: only used for tests/dev quick-start (`Base.metadata.create_all`); production relies on Alembic instead.

### app/core/security.py
- `pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")`
- `hash_password(password: str) -> str`
- `verify_password(plain: str, hashed: str) -> bool`
- `create_access_token(subject: str, expires_delta: timedelta | None = None) -> str`
- `create_refresh_token(subject: str) -> str`
- `decode_token(token: str) -> dict` — raises `JWTError` on failure, caller converts to 401.

---

## 5. Models

### app/models/base.py
- `class Base(DeclarativeBase): pass`
- Common mixin `TimestampMixin` with `created_at`, `updated_at` (server-side defaults, `onupdate` for updated_at). Use `DateTime(timezone=True)` — behaves correctly across all 3 dialects.

### app/models/user.py
```python
class User(Base, TimestampMixin):
    __tablename__ = "users"
    id: Mapped[str]            # UUID stored as str(36) for cross-DB compatibility
    email: Mapped[str]         # unique, indexed
    username: Mapped[str]      # unique, indexed
    hashed_password: Mapped[str]
    full_name: Mapped[str | None]
    is_active: Mapped[bool]        # default True
    is_superuser: Mapped[bool]     # default False
```
**Note on UUID**: don't use Postgres-only `UUID` column type — store as `String(36)` generated via `str(uuid4())` in Python, so the same model works on SQLite/MySQL too.

---

## 6. Schemas (app/schemas/)

### user.py
- `UserBase`: email, username, full_name
- `UserCreate(UserBase)`: + password (validator: min length 8, at least one digit)
- `UserUpdate`: all fields Optional (for PATCH); keep a separate `UserReplace` if you want strict PUT semantics requiring all fields
- `UserResponse(UserBase)`: + id, is_active, is_superuser, created_at, updated_at, `model_config = ConfigDict(from_attributes=True)` — never include password
- `PasswordChange`: old_password, new_password

### token.py
- `Token`: access_token, refresh_token, token_type = "bearer"
- `TokenPayload`: sub, exp, type (`"access"` | `"refresh"`)

---

## 7. CRUD (app/crud/user.py)
All async, all take `db: AsyncSession`:
- `get_by_email(db, email)`
- `get_by_username(db, username)`
- `get_by_id(db, user_id)`
- `create(db, user_in: UserCreate)`
- `update(db, db_user: User, user_in: UserUpdate)` — partial, `exclude_unset=True`
- `deactivate(db, db_user: User)` — soft delete, sets `is_active=False`
- `authenticate(db, email, password)` — returns `User | None`
- `list_users(db, skip, limit)`
- `change_password(db, db_user, new_password)`

---

## 8. Dependencies (app/api/deps.py)
- `oauth2_scheme = OAuth2PasswordBearer(tokenUrl=f"{settings.API_V1_PREFIX}/auth/login")`
- `async def get_current_user(token: str = Depends(oauth2_scheme), db = Depends(get_db)) -> User`
  - decode token, verify `type == "access"`, fetch user, 401 if missing/invalid
- `async def get_current_active_user(user = Depends(get_current_user)) -> User` — 400 if `not is_active`
- `async def get_current_superuser(user = Depends(get_current_active_user)) -> User` — 403 if not superuser

---

## 9. Endpoints

### app/api/v1/endpoints/auth.py
| Method | Path | Body | Response | Notes |
|---|---|---|---|---|
| POST | `/auth/signup` | UserCreate | Token + UserResponse | 409 if email/username taken |
| POST | `/auth/login` | OAuth2PasswordRequestForm (email in `username` field) | Token | 401 on bad creds |
| POST | `/auth/refresh` | `{refresh_token}` | Token | validate `type == "refresh"`, issue new access token |

### app/api/v1/endpoints/users.py
| Method | Path | Auth | Notes |
|---|---|---|---|
| GET | `/users/me` | required | current user profile |
| PUT | `/users/me` | required | full replace (full_name, username — email change optional, consider re-verification) |
| PATCH | `/users/me` | required | partial update |
| POST | `/users/me/change-password` | required | verify old password first |
| DELETE | `/users/me` | required | soft delete → 204 |
| GET | `/users/{user_id}` | superuser | 404 if not found |
| GET | `/users/` | superuser | paginated, `skip`/`limit` query params |

Register both routers in `app/api/v1/router.py`, mounted under `settings.API_V1_PREFIX` in `main.py`.

---

## 10. app/exceptions.py + main.py
- Central exception handlers for: `RequestValidationError` (422), custom `AppException` (for consistent error envelope), `IntegrityError` from SQLAlchemy → map to 409.
- Standard response envelope (use consistently in handlers, not by wrapping every endpoint return):
```json
// success is just the raw resource — don't over-wrap normal 2xx responses
// errors:
{ "error": { "code": "STRING_CODE", "message": "human readable", "details": [] } }
```
- `main.py`: create app, add CORS middleware from `settings.CORS_ORIGINS`, include v1 router, add `GET /health` returning `{"status": "ok"}`, mount exception handlers.

---

## 11. Alembic
- `alembic.ini`: leave `sqlalchemy.url` blank; inject from `settings.DATABASE_URL` inside `env.py` instead (so migrations follow whichever DB is active).
- `alembic/env.py`: use **async** migration pattern (`run_sync` wrapping) — copy the standard SQLAlchemy 2.0 async Alembic template, point `target_metadata = Base.metadata`, import all models so autogenerate sees them.
- First migration: `alembic revision --autogenerate -m "create_users_table"`, then `alembic upgrade head`.
- Acceptance check: run migration against SQLite, Postgres, and MySQL (docker) and confirm identical schema semantics (watch for MySQL's stricter default `String` length requirements — always set explicit `String(length=...)`).

---

## 12. Tests (pytest + SQLite in-memory)
- `conftest.py`: override `get_db` to use `sqlite+aiosqlite:///:memory:` with `StaticPool`; create tables via `Base.metadata.create_all` at session start, drop at end; fixture for a pre-created test user; fixture returning valid auth headers.
- `test_auth.py`: signup success (201), duplicate email (409), weak password (422), login success (200), bad credentials (401), refresh flow.
- `test_users.py`: get me (200), PUT (200), PATCH partial (200), change password (200 + old-password rejection), delete (204), unauthorized access (401), non-superuser hitting admin routes (403).

---

## 13. Docker
- `Dockerfile`: multi-stage (builder installs deps, runner copies venv + app, runs `uvicorn app.main:app --host 0.0.0.0 --port 8000`).
- `docker-compose.yml`: `app` service + a `db` service (default to Postgres for the compose file, since SQLite needs no container and MySQL is a documented alt — mention both alternatives in README).

---

## 14. Security Checklist
- [ ] Passwords hashed with bcrypt, never logged or returned in any response
- [ ] JWT secret loaded from env, never hardcoded, minimum 32 bytes recommended
- [ ] Access token short-lived (30 min default), refresh token longer-lived and rotated on use
- [ ] All list/detail admin endpoints gated behind `get_current_superuser`
- [ ] SQLAlchemy ORM used everywhere — no raw string-interpolated SQL
- [ ] Explicit `String(length=...)` on all string columns (MySQL requirement, good practice everywhere)
- [ ] CORS origins configurable, not wildcard in production
- [ ] Rate limiting on `/auth/login` and `/auth/signup` — not built by default here; note as a follow-up (`slowapi` or a reverse-proxy layer)

---

## 15. Build Order (do this sequentially, testing after each phase)
1. `requirements.txt`, `.env.example`
2. `app/core/config.py` → `app/core/database.py` → `app/core/security.py`
3. `app/models/base.py` → `app/models/user.py`
4. `app/schemas/user.py` → `app/schemas/token.py`
5. `app/crud/user.py`
6. `app/api/deps.py`
7. `app/api/v1/endpoints/auth.py` → `users.py` → `router.py`
8. `app/exceptions.py` → `app/main.py` (smoke test: `GET /health`)
9. `alembic.ini`, `alembic/env.py`, first migration, apply against SQLite
10. `tests/conftest.py`, `test_auth.py`, `test_users.py` — run `pytest`, all green
11. Repeat migration + smoke test against Postgres and MySQL via docker-compose
12. `Dockerfile`, `docker-compose.yml`
13. `README.md` — quick start per database, env var table, how to run tests, how to swap DBs

## 16. Definition of Done
- `pytest` passes fully against SQLite.
- App boots and `/docs` loads correctly with all endpoints visible and correctly tagged (`auth`, `users`).
- Switching `DATABASE_URL` to Postgres or MySQL + re-running `alembic upgrade head` requires zero code changes.
- No secrets committed; `.env` is gitignored, only `.env.example` tracked.
