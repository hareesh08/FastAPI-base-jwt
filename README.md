# FastAPI Auth Boilerplate

Production-ready FastAPI authentication and user management template. Works with **PostgreSQL**, **MySQL**, and **SQLite** by changing one environment variable.

## Tech Stack

- **FastAPI** 0.115 (async)
- **SQLAlchemy 2.0** (async ORM)
- **Alembic** (async migrations)
- **Pydantic v2** + pydantic-settings
- **JWT** (python-jose) with access + refresh tokens
- **bcrypt** (passlib) for password hashing
- **pytest** + httpx (async tests against SQLite in-memory)

## Quick Start

```bash
# 1. Clone and enter directory
cd fastapi-auth-boilerplate

# 2. Create virtual environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Configure environment
cp .env.example .env
# Edit .env - at minimum change SECRET_KEY

# 5. Run migrations (creates tables)
alembic upgrade head

# 6. Start dev server
uvicorn app.main:app --reload
```

Open http://localhost:8000/docs for interactive API docs.

## Database Configuration

Swap databases by changing `DATABASE_URL` in `.env`:

```bash
# SQLite (default, file-based)
DATABASE_URL=sqlite+aiosqlite:///./app.db

# PostgreSQL
DATABASE_URL=postgresql+asyncpg://user:pass@localhost:5432/appdb

# MySQL
DATABASE_URL=mysql+aiomysql://user:pass@localhost:3306/appdb
```

No code changes required. Run `alembic upgrade head` after switching.

## Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `DATABASE_URL` | `sqlite+aiosqlite:///./app.db` | SQLAlchemy async connection string |
| `SECRET_KEY` | `change-me-to-a-random-64-char-string` | **Must change in production** (min 32 bytes) |
| `ALGORITHM` | `HS256` | JWT signing algorithm |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `30` | Access token lifetime |
| `REFRESH_TOKEN_EXPIRE_DAYS` | `7` | Refresh token lifetime |
| `DEBUG` | `False` | Debug mode |
| `API_V1_PREFIX` | `/api/v1` | API version prefix |
| `CORS_ORIGINS` | `["*"]` | CORS allowed origins (JSON array) |

## API Endpoints

All endpoints prefixed with `/api/v1`.

### Auth (`/auth`)

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| POST | `/signup` | ❌ | Register new user, returns tokens |
| POST | `/login` | ❌ | Login (OAuth2 form), returns tokens |
| POST | `/refresh` | ❌ | Exchange refresh token for new access + refresh |

### Users (`/users`)

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| GET | `/me` | ✅ User | Current user profile |
| PUT | `/me` | ✅ User | Full update (username, full_name) |
| PATCH | `/me` | ✅ User | Partial update |
| POST | `/me/change-password` | ✅ User | Change password (requires old) |
| DELETE | `/me` | ✅ User | Soft delete (deactivate) |
| GET | `/{user_id}` | 👑 Superuser | Get any user by ID |
| GET | `/` | 👑 Superuser | Paginated user list |

### Health

| Method | Path | Description |
|--------|------|-------------|
| GET | `/health` | Returns `{"status": "ok"}` |

## Running Tests

```bash
pytest -v
```

Tests run against SQLite in-memory database (no external DB needed).

## Docker

```bash
# Build and run with PostgreSQL
docker-compose up --build
```

The compose file spins up:
- `app` - FastAPI on port 8000
- `db` - PostgreSQL 16

Override `DATABASE_URL` in `.env` to use MySQL or SQLite instead.

## Project Structure

```
app/
├── api/
│   ├── deps.py              # FastAPI dependencies (auth, DB)
│   └── v1/
│       ├── router.py        # API router aggregation
│       └── endpoints/
│           ├── auth.py      # /auth/*
│           └── users.py     # /users/*
├── core/
│   ├── config.py            # Pydantic Settings
│   ├── database.py          # Async engine, session, get_db
│   └── security.py          # JWT, bcrypt, password hashing
├── crud/
│   └── user.py              # User CRUD operations
├── exceptions.py            # Global exception handlers
├── main.py                  # FastAPI app, CORS, routes
├── models/
│   ├── base.py              # DeclarativeBase, TimestampMixin
│   └── user.py              # User model
└── schemas/
    ├── token.py             # Token, TokenPayload
    └── user.py              # UserCreate, UserUpdate, UserResponse, PasswordChange
```

## Security Checklist

- [x] Passwords hashed with bcrypt (never logged/returned)
- [x] JWT secret from env, min 32 bytes recommended
- [x] Short-lived access tokens (30 min default)
- [x] Refresh tokens rotated on use (new token issued, old invalidated)
- [x] Admin endpoints protected by `is_superuser` guard
- [x] SQLAlchemy ORM everywhere — no raw SQL
- [x] Explicit `String(length=N)` on all columns (MySQL compatible)
- [x] CORS origins configurable via env
- [ ] Rate limiting on `/auth/login` and `/auth/signup` (add `slowapi` or reverse proxy)

## License

MIT — use freely in any project.