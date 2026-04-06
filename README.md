# Finance Data Processing Backend

A FastAPI backend for a finance dashboard system. Supports role-based access control, financial record management, and aggregated dashboard analytics.

---

## Stack

- **FastAPI** — web framework
- **SQLite + SQLAlchemy** — persistence (file-based, zero config)
- **JWT (HS256)** — auth via OAuth2 password flow
- **Pydantic v2** — request/response validation
- **passlib/bcrypt** — password hashing

---

## Setup

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Seed the database with test users and sample records
python seed.py

# 3. Start the server
uvicorn main:app --reload
```

API docs available at `http://localhost:8000/docs` once running.

---

## Test Credentials

| Username | Password    | Role     |
|----------|-------------|----------|
| admin    | admin123    | admin    |
| analyst  | analyst123  | analyst  |
| viewer   | viewer123   | viewer   |

To get a token:

```bash
curl -X POST http://localhost:8000/auth/login \
  -d "username=admin&password=admin123" \
  -H "Content-Type: application/x-www-form-urlencoded"
```

Use the returned `access_token` as a Bearer token on all subsequent requests.

---

## API Endpoints

### Auth
| Method | Path         | Description          |
|--------|--------------|----------------------|
| POST   | /auth/login  | Login, get JWT token |

### Users (admin only, except /me)
| Method | Path            | Description          |
|--------|-----------------|----------------------|
| GET    | /users/         | List all users       |
| GET    | /users/me       | Your own profile     |
| GET    | /users/{id}     | Get user by ID       |
| POST   | /users/         | Create a user        |
| PUT    | /users/{id}     | Update user          |
| DELETE | /users/{id}     | Delete user          |

### Records
| Method | Path              | Description                 | Roles           |
|--------|-------------------|-----------------------------|-----------------|
| GET    | /records/         | List records (with filters) | all             |
| GET    | /records/{id}     | Get single record           | all             |
| POST   | /records/         | Create record               | admin           |
| PUT    | /records/{id}     | Update record               | admin           |
| DELETE | /records/{id}     | Soft delete record          | admin           |

**Record filters (query params):**
- `type` — `income` or `expense`
- `category` — any string
- `date_from` / `date_to` — ISO 8601 datetime
- `skip` / `limit` — pagination (default: skip=0, limit=20, max limit=100)

### Dashboard
| Method | Path                       | Description                              | Roles             |
|--------|----------------------------|------------------------------------------|-------------------|
| GET    | /dashboard/summary         | Full summary (income, expenses, net, ...) | all              |
| GET    | /dashboard/summary/categories | Category-wise totals               | analyst, admin    |
| GET    | /dashboard/summary/trends  | Monthly income/expense/net trends        | analyst, admin    |
| GET    | /dashboard/summary/recent  | Last 10 records                          | all               |

---

## Role Permission Matrix

| Endpoint                   | viewer | analyst | admin |
|----------------------------|--------|---------|-------|
| POST /auth/login           | ✓      | ✓       | ✓     |
| GET /records/              | ✓      | ✓       | ✓     |
| GET /records/{id}          | ✓      | ✓       | ✓     |
| POST /records/             | ✗      | ✗       | ✓     |
| PUT /records/{id}          | ✗      | ✗       | ✓     |
| DELETE /records/{id}       | ✗      | ✗       | ✓     |
| GET /dashboard/summary     | ✓      | ✓       | ✓     |
| GET /dashboard/summary/categories | ✗ | ✓      | ✓     |
| GET /dashboard/summary/trends     | ✗ | ✓      | ✓     |
| GET /dashboard/summary/recent     | ✓ | ✓      | ✓     |
| GET /users/me              | ✓      | ✓       | ✓     |
| GET /users/                | ✗      | ✗       | ✓     |
| POST /users/               | ✗      | ✗       | ✓     |
| PUT /users/{id}            | ✗      | ✗       | ✓     |
| DELETE /users/{id}         | ✗      | ✗       | ✓     |

---

## Project Structure

```
finance_backend/
├── main.py              # app entrypoint, router registration, CORS
├── database.py          # SQLAlchemy engine + session + Base
├── dependencies.py      # get_current_user, require_admin, require_analyst, require_viewer
├── seed.py              # populate DB with test users + sample records
├── requirements.txt
├── models/
│   ├── user.py          # User ORM model
│   └── record.py        # FinancialRecord ORM model (with soft delete)
├── schemas/
│   ├── auth.py          # Token response schema
│   ├── user.py          # UserCreate, UserUpdate, UserOut
│   ├── record.py        # RecordCreate, RecordUpdate, RecordOut, PaginatedRecords
│   └── dashboard.py     # DashboardSummary, CategoryTotal, MonthlyTrend, RecentActivity
├── routers/
│   ├── auth.py          # POST /auth/login
│   ├── users.py         # CRUD /users
│   ├── records.py       # CRUD /records with filters
│   └── dashboard.py     # GET /dashboard/summary/*
├── services/
│   ├── auth.py          # login logic
│   ├── users.py         # user CRUD logic
│   ├── records.py       # record CRUD + filter logic
│   └── dashboard.py     # aggregation logic
└── utils/
    ├── hashing.py       # bcrypt hash/verify
    └── jwt.py           # make_token / decode_token
```

---

## Assumptions & Design Decisions

- **Soft delete on records, hard delete on users.** Financial records are soft-deleted (stamped with `deleted_at`) so the data stays for auditing. User deletion is hard since there's no strong reason to retain deleted user rows here.

- **JWT expiry is 24 hours.** Reasonable default for a dashboard — refresh token flow is out of scope.

- **Analyst can read records but not modify them.** The PDF left this a bit open; I interpreted "view records and access insights" as read-only access to records plus elevated dashboard access (category breakdowns, monthly trends).

- **Dashboard aggregation is in Python, not raw SQL.** For 30–10,000 records this is fine and keeps the code readable. At scale, I'd swap the Python loops for `func.sum()` + `group_by()` queries.

- **Admin creates records on behalf of the organization.** The `created_by` field tracks which admin created what — useful for audit trails.

- **SQLite is file-based (`finance.db`).** The file gets created automatically on first run. To reset everything, delete `finance.db` and re-run `python seed.py`.

- **SECRET_KEY is hardcoded for now.** In production this should come from an environment variable.

- **Rate limiting is applied via `slowapi`.** Login is capped at 10 requests/minute per IP to block brute force. All other endpoints default to 60/minute.
