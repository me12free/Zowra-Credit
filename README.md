# Zowra Credit

**Credit to buy goods (e.g. farm inputs) over USSD + M-Pesa**

Zowra Credit is a **FastAPI** backend that powers **USSD** (Africa’s Talking) and **Safaricom Daraja** (M-Pesa STK, C2B, optional B2C) so lenders and borrowers can **agree on credit for a purchase**, **seal it with a small consent payment**, **repay in full or in part**, and keep a **single source-of-truth ledger**—without a smartphone app for end users.

A **SvelteKit** admin dashboard (`frontend/`) provides **sign-in**, **KPIs**, and **admin** views for operators (see **[QUICKSTART.md](QUICKSTART.md)** for API + DB + frontend setup). The **static portal** at `/portal/` remains an optional JSON viewer; **primary borrower/lender UX is USSD** (`/ussd`).

---

## About

Zowra Credit targets **anyone who sells or buys on credit for real goods**—especially **farmers** needing inputs (seed, fertilizer, feed), **small shops** restocking inventory, and similar **purchase-on-credit** situations. It gives a **traceable** ledger: who offered credit for what amount, who accepted, what is still owed, and what was repaid—**tied to real M-Pesa events**. **Web dashboard:** login at `/login` (JWT), admin metrics via `VITE_ADMIN_API_TOKEN` on `/admin/*`.

**What it does**

- **Lender** creates a credit offer (principal, flat interest %, repayment days) via USSD **1 — Give a Loan** (confirm before send) or API.
- **Borrower** reviews pending offers under USSD **4 — Loan Requests**, accepts (consent STK) or declines.
- After consent, the loan is **confirmed**; **balance** tracks amount still owed (principal + agreed interest as `total_repayable`).
- **Borrower** repays via USSD **3 — Repay** (or **2 — My Loans → Loans I Owe**); both use **repayment STK** with routing `LOAN-{id}`; paybill/C2B can also post repayments.
- **Ledger**: every repayment is a `payments` row; `amount_repaid` and `balance` update; optional **disbursement fee** and **B2C** to lender when configured.
- **SMS** (optional, Africa’s Talking) and **email** (optional, Resend) notify on activation/repayment/disbursement.
- **Web:** SvelteKit app (`frontend/`) for **dashboard**, **users/loans/transactions** admin views, and **JWT auth** (`/auth/login`, `/auth/signup`).

---

## Problem

Buying **goods on credit** (inputs, stock, equipment) is common, but it is **poorly documented**. Agreements are often verbal, repayments are hard to reconcile, and **trust** breaks when nobody agrees on the balance. Smartphones and bank apps exclude many users.

## Solution

Zowra Credit **binds each agreement and repayment to M-Pesa** and stores state in **PostgreSQL**:

- **USSD** for menus (no app install).
- **STK Push** for consent (small fee, default KES 1) and repayments.
- **Account references** `ZOWRA-{id}` (consent) vs `LOAN-{id}` (repayment), plus **`stk_checkout_sessions`** so callbacks still route when Daraja omits metadata.
- **API** + **SvelteKit frontend** + optional static portal for demos and integrations (`CLIENT_API_TOKEN` when set).

---

## How it works (high level)

```mermaid
flowchart LR
  U[USSD / AT] --> API[FastAPI]
  W[Web dashboard] --> API
  API --> DB[(PostgreSQL)]
  API --> D[Daraja STK / C2B]
  D --> CB[/mpesa/stk/callback/]
  CB --> API
  API --> DB
```

1. **Offer** → `pending`, `balance = 0` until accepted.
2. **Consent STK** (`ZOWRA-{id}`) → `confirmed`, `balance = total_repayable`.
3. **Repayment** (`LOAN-{id}` or checkout correlation) → `payments` row, balance down; may become `repaid`.
4. Optional **disbursement job** → B2C net to lender per configured fee bands.

Detailed behaviour (product, fees, AT/Daraja, dashboard, security): **[docs/REFERENCE.md](docs/REFERENCE.md)**.

---

## Screenshots

Assets live in [`frontend/assets/`](frontend/assets/) (see [docs/screenshots/README.md](docs/screenshots/README.md)).

| # | Feature |
|---|--------|
| 1 | USSD main menu (Give a Loan / My Loans / Repay / Loan Requests) |
| 2 | Loan Requests / pending offers |
| 3 | My Loans (Loans I Gave / Owe) |
| 4 | Repay a Loan |
| 5 | Web dashboard (add when ready) |
| 6 | Swagger `/docs` or repayment log (optional) |

**Preview**

![USSD — main menu](frontend/assets/01-ussd-main.png)

![USSD — loan requests](frontend/assets/02-ussd-requests.png)

![USSD — my loans](frontend/assets/03-ussd-my-loans.png)

![USSD — repay](frontend/assets/04-ussd-repay.png)

---

## Public demo (optional)

| Resource | Link |
|----------|------|
| **Deployed API** | _Add your public base URL when you have one (e.g. ngrok or a hosted API)_ |
| **Extra assets** | _Optional: link to slides, recordings, or APKs on your own storage_ |

---

## Test accounts (multi-role)

Use **Kenya-format MSISDNs** (`2547…`). Replace with numbers registered in **Africa’s Talking** / **Daraja sandbox** for your environment.

| Role | Test phone / login | Usage |
|------|-------------------|--------|
| **Lender** | `2547XXXXXXXX` | USSD **1** create credit; appears as lender on loans |
| **Borrower** | `2547YYYYYYYY` | USSD **4** accept/decline; **2** / **3** repay |
| **API / portal** | Same phones | `GET /api/v1/...?phone=2547...` + header `X-Client-Token: <CLIENT_API_TOKEN>` if set |
| **Admin (HTTP)** | `X-Admin-Token: <ADMIN_API_TOKEN>` | `GET /admin/*` (dashboard JSON) |
| **Default web admin** | Email `admin@zowra.com` / password from `DEFAULT_ADMIN_PASSWORD` | Seeded when `SEED_DEFAULT_ADMIN` is on (see [QUICKSTART.md](QUICKSTART.md)); sign in at web **`/login`** |

**Sandbox M-Pesa:** use [Safaricom Daraja test credentials](https://developer.safaricom.co.ke/) and test numbers in your app. **Do not commit** real secrets—use `.env` locally.

---

## Team & collaboration

| Name | GitHub |
|------|--------|
| James | [@jgatheru-xbt](https://github.com/jgatheru-xbt) |
| Salome | [@SalomeGitau83](https://github.com/SalomeGitau83) |
| Timothy | [@T007-tim](https://github.com/T007-tim) |
| John | [@me12free](https://github.com/me12free) |

---

## Quick start (full stack)

**End-to-end setup (Docker, PostgreSQL, SvelteKit, seeded admin user):** **[QUICKSTART.md](QUICKSTART.md)**

### Prerequisites

- Docker & Docker Compose **or** Python 3.12+, PostgreSQL
- Node.js 20+ for `frontend/`
- Safaricom Daraja app (sandbox or production) for M-Pesa
- Africa’s Talking account (USSD callback URL to your API)

### 1. Clone and configure

```bash
git clone https://github.com/<your-org>/Zowra-Credit.git
cd Zowra-Credit
cp .env.example .env
# Edit .env: DATABASE_URL, MPESA_*, BASE_URL (public HTTPS for callbacks), AT_*, tokens
```

Generate strong tokens (optional helper):

```bash
python3 scripts/generate_secrets.py
```

Set `JWT_SECRET_KEY` (backend only), `CLIENT_API_TOKEN`, and `ADMIN_API_TOKEN` in `.env` (see [docs/REFERENCE.md §6 — Secrets & security](docs/REFERENCE.md#6-secrets--security)). When `CLIENT_API_TOKEN` is set, send `X-Client-Token` or `Authorization: Bearer` on protected routes.

### 2. Run with Docker (recommended)

```bash
docker compose up --build -d
```

API: `http://localhost:8000` · Health: `GET /health` · OpenAPI: `http://localhost:8000/docs` · Portal: `http://localhost:8000/portal/`

### 3. Run the SvelteKit dashboard

```bash
cd frontend && npm install && cp .env.example .env
# Set VITE_PUBLIC_API_URL, VITE_ADMIN_API_TOKEN (match ADMIN_API_TOKEN)
npm run dev
```

→ **http://localhost:5173** (CORS must include this origin — already set in `app/main.py`).

### 4. Run API locally (without Docker)

```bash
pip install -r requirements.txt
export DATABASE_URL=postgresql+psycopg2://user:pass@localhost:5432/zowra_credit
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

On startup, the app runs **`create_all`**, **PostgreSQL migrations** in `app/db_migrate.py`, and optional **default admin seed** (`app/seed_default_admin.py`).

### 5. Wire external callbacks

- **USSD:** Africa’s Talking → `POST https://<BASE_URL>/ussd` (form fields `sessionId`, `phoneNumber`, `text`, …).
- **STK callback:** Daraja app → `https://<BASE_URL>/mpesa/stk/callback` (must match `BASE_URL` + `MPESA_CALLBACK_PATH`).
- **C2B:** register validation/confirmation URLs to `/mpesa/c2b/validation` and `/mpesa/c2b/confirmation`.

AT + Daraja setup and callbacks: [docs/REFERENCE.md §3](docs/REFERENCE.md#3-africas-talking--daraja-testers).

---

## Environment variables

Copy **`.env.example`** to `.env` and fill all required keys. Grouped summary:

| Group | Variables |
|-------|-----------|
| **Database** | `DATABASE_URL` |
| **M-Pesa** | `MPESA_CONSUMER_KEY`, `MPESA_CONSUMER_SECRET`, `MPESA_SHORTCODE`, `MPESA_PASSKEY`, `MPESA_CALLBACK_PATH`, optional B2C + `MPESA_B2C_*` |
| **App** | `BASE_URL`, `APP_ENV`, `LOG_LEVEL`, `JWT_SECRET_KEY` (backend only; user auth JWTs), `ADMIN_API_TOKEN`, `CLIENT_API_TOKEN`, `MPESA_WEBHOOK_TOKEN` (custom webhook only) |
| **Seed admin** | `SEED_DEFAULT_ADMIN`, `DEFAULT_ADMIN_EMAIL`, `DEFAULT_ADMIN_PASSWORD`, `DEFAULT_ADMIN_PHONE`, `DEFAULT_ADMIN_FULL_NAME` |
| **USSD / SMS** | `AT_API_KEY`, `AT_USERNAME`, `AT_SMS_ENABLED`, `AT_SMS_SANDBOX` |
| **Loan rules** | `MAX_INTEREST_RATE_PERCENT`, repayment day limits, `CONSENT_FEE_KES`, `MIN_PARTIAL_REPAY_PERCENT_OF_PRINCIPAL` |
| **Disbursement** | `DISBURSEMENT_FEE_BANDS_JSON`, `MIN_DISBURSEMENT_KES`, `DISBURSEMENT_WORKER_INTERVAL_SEC` |
| **Optional** | `RESEND_*`, `ZOWRA_TESTING` (pytest/sqlite only) |

See inline comments in [`.env.example`](.env.example). Frontend: copy **`frontend/.env.example`** → **`frontend/.env`** (`VITE_*` only).

---

## Key API surface

| Endpoint | Purpose |
|----------|---------|
| `POST /ussd` | Africa’s Talking USSD (public) |
| `POST /mpesa/stk/callback` | Daraja STK result (public) |
| `POST /mpesa/c2b/*` | Paybill C2B (public) |
| `POST /auth/login`, `POST /auth/signup`, `GET /auth/me` | Web JWT auth |
| `GET /api/v1/loans`, `/grouped`, `/repayable`, `/dashboard/summary` | Client token if set |
| `GET /api/v1/loans/{id}/ledger` | Payments ledger for a loan |
| `POST /api/v1/loans`, `POST .../repay` | Create / repay (token if set) |
| `GET /admin/*` | Admin (`X-Admin-Token`) |

Interactive: `/docs`

---

## Documentation index

| Document | Content |
|----------|---------|
| **[QUICKSTART.md](QUICKSTART.md)** | **Full stack setup:** Docker, DB, env, SvelteKit, seeded admin |
| **[docs/REFERENCE.md](docs/REFERENCE.md)** | **Single deep-dive:** product & loans, fees & B2C, AT & Daraja, API surface, dashboard env, secrets & security, E2E checklist |
| [docs/README.md](docs/README.md) | Short pointer to the three docs above |
| [frontend/README.md](frontend/README.md) | SvelteKit env, `npm run dev`, CORS |
| [docs/screenshots/README.md](docs/screenshots/README.md) | Screenshot assets |

---

## Tech stack & tools

| Layer | Technology |
|-------|------------|
| Runtime | Python 3.12 |
| API | FastAPI, Uvicorn |
| ORM / DB | SQLAlchemy, PostgreSQL |
| Payments | Safaricom Daraja (OAuth, STK Push, C2B, B2C) |
| USSD | Africa’s Talking |
| SMS | Africa’s Talking Messaging API (sandbox/production URLs) |
| Email (optional) | Resend |
| **Web UI** | **SvelteKit 2**, Vite 7, Svelte 5, Tailwind CSS (`frontend/`) |
| Container | Docker, Docker Compose |
| Testing | pytest, httpx |
| **AI-assisted development** | Cursor IDE / AI pair-programming for implementation and documentation |

---

## Code quality

- Service-layer logic in `app/services/`, routes thin.
- **No secrets** in code; configuration via `.env`.
- **Idempotent** M-Pesa refs where applicable; ledger reconcile helper for drift.
- Run tests: `pytest tests/`
