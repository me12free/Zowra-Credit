# Quick start — full stack (API + PostgreSQL + SvelteKit)

This guide gets **Zowra Credit** running locally: **Docker** for the API and database, **npm** for the **SvelteKit** admin dashboard, and explains **default credentials** (including the seeded admin user).

For deeper detail, see the [Documentation index](#documentation-index) at the end.

---

## Prerequisites

| Tool | Notes |
|------|--------|
| **Docker** & **Docker Compose** | Recommended for API + Postgres |
| **Node.js** 20+ & **npm** 10+ | For `frontend/` (Vite 7 / Svelte 5) |
| **Git** | Clone the repository |

Optional for full USSD/M-Pesa testing: Africa’s Talking and Safaricom Daraja accounts (see [USSD_DARAJA_E2E_INTEGRATION_GUIDE.md](USSD_DARAJA_E2E_INTEGRATION_GUIDE.md)).

---

## 1. Clone and backend environment

```bash
git clone https://github.com/me12free/Zowra-Credit.git
cd Zowra-Credit
cp .env.example .env
```

Generate strong tokens (recommended):

```bash
python3 scripts/generate_secrets.py
```

Paste the printed lines into **`.env`** (root). At minimum set:

- **`JWT_SECRET_KEY`** — backend only; signs user JWTs (`/auth/*`).
- **`ADMIN_API_TOKEN`** — same value as frontend **`VITE_ADMIN_API_TOKEN`** for `/admin/*`.
- **`CLIENT_API_TOKEN`** — optional; if set, match **`VITE_CLIENT_API_TOKEN`** on the frontend.

See [SECRETS_SETUP.md](SECRETS_SETUP.md) for what each variable does.

---

## 2. Start API and database (Docker)

From the **repository root**:

```bash
docker compose up --build -d
```

- **API:** [http://localhost:8000](http://localhost:8000)  
- **Health:** [http://localhost:8000/health](http://localhost:8000/health)  
- **OpenAPI:** [http://localhost:8000/docs](http://localhost:8000/docs)  
- **PostgreSQL:** `localhost:5433` → container `5432` (see `docker-compose.yml`)

On first startup the API runs **`create_all`**, **PostgreSQL migrations** (`app/db_migrate.py`), and may **seed a default admin user** (see below).

---

## 3. Default seeded admin user

When **`SEED_DEFAULT_ADMIN`** is enabled (default **on** in non-production, **off** in production unless you set it explicitly), the API creates an **admin** row if no user with the same email exists:

| Setting | Default (development) |
|--------|-------------------------|
| **Email** | `admin@zowra.com` (`DEFAULT_ADMIN_EMAIL`; avoid `.local` — Pydantic rejects it) |
| **Password** | `ChangeMe_Admin123!` (`DEFAULT_ADMIN_PASSWORD`) |
| **Phone** | `254700000001` (`DEFAULT_ADMIN_PHONE`) |
| **Name** | `Zowra Admin` (`DEFAULT_ADMIN_FULL_NAME`) |

**Use this to sign in** at the SvelteKit app (**`/login`**) with email + password. **Change the password** after first login in any real deployment.

- In **production**, you must set a **non-default** `DEFAULT_ADMIN_PASSWORD` if `SEED_DEFAULT_ADMIN=1`, or the app will refuse to start.
- To **disable** seeding: set `SEED_DEFAULT_ADMIN=0` in `.env`.

If you previously seeded **`admin@zowra.local`** or **`admin@example.com`** on the same **`DEFAULT_ADMIN_PHONE`**, **restart the API** (`docker compose restart api`): the seed step migrates that row to **`admin@zowra.com`** and re-hashes **`DEFAULT_ADMIN_PASSWORD`** so **`ChangeMe_Admin123!`** matches when your `.env` does. Or run the SQL `UPDATE` manually if you prefer.

---

## 4. Frontend (SvelteKit dashboard)

```bash
cd frontend
npm install
cp .env.example .env
```

Edit **`frontend/.env`**:

| Variable | Value |
|----------|--------|
| **`VITE_PUBLIC_API_URL`** | `http://localhost:8000` (or your API URL) |
| **`VITE_ADMIN_API_TOKEN`** | Same as **`ADMIN_API_TOKEN`** in root `.env` |
| **`VITE_CLIENT_API_TOKEN`** | Same as **`CLIENT_API_TOKEN`** if the API enforces it |

Start the dev server:

```bash
npm run dev
```

Open **[http://localhost:5173](http://localhost:5173)** — sign in with the seeded admin (or **Sign up** to create a `farmer` user).

The backend **CORS** list in `app/main.py` includes `http://localhost:5173`. For another origin, add it there.

More detail: [frontend/README.md](frontend/README.md), [FRONTEND_DASHBOARD_GUIDE.md](FRONTEND_DASHBOARD_GUIDE.md).

---

## 5. Run API without Docker (optional)

```bash
pip install -r requirements.txt
export DATABASE_URL=postgresql+psycopg2://postgres:postgres@localhost:5432/zowra_credit
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Use a running PostgreSQL instance and the same `.env` as above.

---

## 6. Verify

1. `GET http://localhost:8000/health` → JSON OK.  
2. Open `http://localhost:5173/login` → sign in with seeded admin credentials.  
3. Dashboard loads **KPIs** from `GET /admin/summary` (requires `VITE_ADMIN_API_TOKEN`).

---

## 7. Tests

```bash
pytest tests/
```

---

## Documentation index

| Document | Description |
|----------|-------------|
| [README.md](README.md) | Project overview, team, demo, env summary |
| [docs/TESTER_SETUP_AT_AND_DARAJA.md](docs/TESTER_SETUP_AT_AND_DARAJA.md) | **AT + Daraja:** accounts, keys, callbacks, simulating USSD |
| [docs/README.md](docs/README.md) | Docs hub |
| [docs/LOAN_AND_CONSENT_FLOW.md](docs/LOAN_AND_CONSENT_FLOW.md) | USSD, consent, repayment |
| [docs/FEES_AND_SETTLEMENT.md](docs/FEES_AND_SETTLEMENT.md) | Fees, B2C, SMS |
| [USSD_DARAJA_E2E_INTEGRATION_GUIDE.md](USSD_DARAJA_E2E_INTEGRATION_GUIDE.md) | AT + Daraja callbacks |
| [FRONTEND_DASHBOARD_GUIDE.md](FRONTEND_DASHBOARD_GUIDE.md) | Dashboard + API mapping |
| [frontend/README.md](frontend/README.md) | SvelteKit env and dev server |
| [SECURITY.md](SECURITY.md) | Tokens, HTTPS, web auth notes |
| [SECRETS_SETUP.md](SECRETS_SETUP.md) | Generating secrets |
| [FEATURES_AND_FLOWS.md](FEATURES_AND_FLOWS.md) | Feature overview |
| [docs/screenshots/README.md](docs/screenshots/README.md) | Screenshot assets |

---

_Keep `.env` and `frontend/.env` out of version control; use `.env.example` files as templates._
