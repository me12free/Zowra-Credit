# Zowra Credit

**Community Impact · USSD + M-Pesa credit tracking for informal groups**

Zowra Credit is a **FastAPI** backend that powers **USSD** (Africa’s Talking) and **Safaricom Daraja** (M-Pesa STK, C2B, optional B2C) so lenders and borrowers can **create offers**, **seal agreements with a consent payment**, **repay in full or in part**, and keep a **single source-of-truth ledger**—without a smartphone app for end users.

---

## About

Zowra Credit exists to give **chamas, farmer groups, youth circles, and similar associations** a **traceable** way to run informal credit: who offered what, who accepted, what is owed, and what was repaid—**tied to real M-Pesa events**. The **web portal** (`/portal/`) is an optional read-only JSON viewer for demos; **primary UX is USSD** (`/ussd`).

**What it does**

- **Lender** creates a credit offer (principal, flat interest %, repayment days) via USSD **1** or API.
- **Borrower** reviews pending offers under USSD **4 — Requests**, accepts (consent STK) or declines.
- After consent, the loan is **confirmed**; **balance** tracks amount still owed (principal + agreed interest as `total_repayable`).
- **Borrower** repays via USSD **2** (My loans) or **3** (Repay)—both queue **repayment STK** with routing `LOAN-{id}`; paybill/C2B can also post repayments.
- **Ledger**: every repayment is a `payments` row; `amount_repaid` and `balance` update; optional **disbursement fee** and **B2C** to lender when configured.
- **SMS** (optional, Africa’s Talking) and **email** (optional, Resend) notify on activation/repayment/disbursement.

---

## Problem

Informal credit is everywhere, but it is **poorly documented**. Agreements are often verbal, repayments are hard to reconcile, and **trust** breaks when nobody agrees on the balance. Smartphones and bank apps exclude many users.

## Solution

Zowra Credit **binds each agreement and repayment to M-Pesa** and stores state in **PostgreSQL**:

- **USSD** for menus (no app install).
- **STK Push** for consent (small fee, default KES 1) and repayments.
- **Account references** `ZOWRA-{id}` (consent) vs `LOAN-{id}` (repayment), plus **`stk_checkout_sessions`** so callbacks still route when Daraja omits metadata.
- **API + static portal** for judges and integrations (`CLIENT_API_TOKEN` when set).

---

## How it works (high level)

```mermaid
flowchart LR
  U[USSD / AT] --> API[FastAPI]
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

Detailed behaviour: [docs/LOAN_AND_CONSENT_FLOW.md](docs/LOAN_AND_CONSENT_FLOW.md), [docs/FEES_AND_SETTLEMENT.md](docs/FEES_AND_SETTLEMENT.md).

---

## Screenshots

Add your captures under [`docs/screenshots/`](docs/screenshots/) (see [docs/screenshots/README.md](docs/screenshots/README.md)). Suggested shots:

| # | Feature |
|---|--------|
| 1 | USSD main menu (Create Credit / My Loans / Repay / Requests) |
| 2 | Pending offer detail (Requests) |
| 3 | My loans list with balances / “left” |
| 4 | Repay flow (full / partial) |
| 5 | Web portal `/portal/` summary JSON (optional) |
| 6 | Swagger `/docs` or successful repayment log |

Example (uncomment after adding files):

<!-- ![USSD main menu](docs/screenshots/01-ussd-main.png) -->

---

## Live demo & assets

| Resource | Link |
|----------|------|
| **Deployed API / demo** | _Replace with your public URL (e.g. `https://api.your-demo.com` or ngrok)_ |
| **Drive / APK / pitch** | _Mandatory: [Google Drive](https://drive.google.com) or similar — add APK, slides, screen recordings_ |

**Repository:** must be **public** for submission (verify GitHub visibility).

---

## Test accounts (multi-role)

Use **Kenya-format MSISDNs** (`2547…`). Replace with numbers registered in **Africa’s Talking** / **Daraja sandbox** for your environment.

| Role | Test phone | Usage |
|------|------------|--------|
| **Lender** | `2547XXXXXXXX` | USSD **1** create credit; appears as lender on loans |
| **Borrower** | `2547YYYYYYYY` | USSD **4** accept/decline; **2** / **3** repay |
| **API / portal** | Same phones | `GET /api/v1/...?phone=2547...` + header `X-Client-Token: <CLIENT_API_TOKEN>` if set |
| **Admin** | N/A | `X-Admin-Token: <ADMIN_API_TOKEN>` on `/admin/*` |

**Sandbox M-Pesa:** use [Safaricom Daraja test credentials](https://developer.safaricom.co.ke/) and test numbers in your app. **Do not commit** real secrets—use `.env` locally.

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
| Container | Docker, Docker Compose |
| Testing | pytest, httpx |
| **AI-assisted development** | Cursor IDE / AI pair-programming for implementation and documentation _(disclose per competition rules)_ |

---

## Team & collaboration

**All contributors are listed below (maximum 6).** Replace placeholders with real names before submission.

| Name | Role |
|------|------|
| _Name 1_ | _e.g. Backend / API, M-Pesa integration_ |
| _Name 2_ | _e.g. USSD flows, product_ |
| _Name 3_ | _e.g. DevOps, Docker, deployment_ |
| _Name 4_ | _e.g. Documentation, QA_ |
| _Name 5_ | _Optional_ |
| _Name 6_ | _Optional_ |

_Add a line here if the repository is forked or if external mentors were involved (no more than 6 core members per rules above)._

---

## Quick start

### Prerequisites

- Docker & Docker Compose **or** Python 3.12+, PostgreSQL
- Safaricom Daraja app (sandbox or production)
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

Set `JWT_SECRET_KEY` (backend only), `CLIENT_API_TOKEN`, and `ADMIN_API_TOKEN` in `.env` (see [SECRETS_SETUP.md](SECRETS_SETUP.md)). When `CLIENT_API_TOKEN` is set, send `X-Client-Token` or `Authorization: Bearer` on protected routes.

### 2. Run with Docker (recommended)

```bash
docker compose up --build -d
```

API: `http://localhost:8000` · Health: `GET /health` · OpenAPI: `http://localhost:8000/docs` · Portal: `http://localhost:8000/portal/`

### 3. Run locally (without Docker)

```bash
pip install -r requirements.txt
export DATABASE_URL=postgresql+psycopg2://user:pass@localhost:5432/zowra_credit
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

On startup, the app runs **`create_all`** and **PostgreSQL migrations** in `app/db_migrate.py`.

### 4. Wire external callbacks

- **USSD:** Africa’s Talking → `POST https://<BASE_URL>/ussd` (form fields `sessionId`, `phoneNumber`, `text`, …).
- **STK callback:** Daraja app → `https://<BASE_URL>/mpesa/stk/callback` (must match `BASE_URL` + `MPESA_CALLBACK_PATH`).
- **C2B:** register validation/confirmation URLs to `/mpesa/c2b/validation` and `/mpesa/c2b/confirmation`.

Full integration notes: [USSD_DARAJA_E2E_INTEGRATION_GUIDE.md](USSD_DARAJA_E2E_INTEGRATION_GUIDE.md).

---

## Environment variables

Copy **`.env.example`** to `.env` and fill all required keys. Grouped summary:

| Group | Variables |
|-------|-----------|
| **Database** | `DATABASE_URL` |
| **M-Pesa** | `MPESA_CONSUMER_KEY`, `MPESA_CONSUMER_SECRET`, `MPESA_SHORTCODE`, `MPESA_PASSKEY`, `MPESA_CALLBACK_PATH`, optional B2C + `MPESA_B2C_*` |
| **App** | `BASE_URL`, `APP_ENV`, `LOG_LEVEL`, `JWT_SECRET_KEY` (backend only; user auth JWTs), `ADMIN_API_TOKEN`, `CLIENT_API_TOKEN`, `MPESA_WEBHOOK_TOKEN` (custom webhook only) |
| **USSD / SMS** | `AT_API_KEY`, `AT_USERNAME`, `AT_SMS_ENABLED`, `AT_SMS_SANDBOX` |
| **Loan rules** | `MAX_INTEREST_RATE_PERCENT`, repayment day limits, `CONSENT_FEE_KES`, `MIN_PARTIAL_REPAY_PERCENT_OF_PRINCIPAL` |
| **Disbursement** | `DISBURSEMENT_FEE_BANDS_JSON`, `MIN_DISBURSEMENT_KES`, `DISBURSEMENT_WORKER_INTERVAL_SEC` |
| **Optional** | `RESEND_*`, `ZOWRA_TESTING` (pytest/sqlite only) |

See inline comments in [`.env.example`](.env.example).

---

## Key API surface

| Endpoint | Purpose |
|----------|---------|
| `POST /ussd` | Africa’s Talking USSD (public) |
| `POST /mpesa/stk/callback` | Daraja STK result (public) |
| `POST /mpesa/c2b/*` | Paybill C2B (public) |
| `GET /api/v1/loans`, `/grouped`, `/repayable`, `/dashboard/summary` | Client token if set |
| `GET /api/v1/loans/{id}/ledger` | Payments ledger for a loan |
| `POST /api/v1/loans`, `POST .../repay` | Create / repay (token if set) |
| `GET /admin/*` | Admin (`X-Admin-Token`) |

Interactive: `/docs`

---

## Documentation index

| Document | Content |
|----------|---------|
| [docs/README.md](docs/README.md) | Doc index |
| [docs/LOAN_AND_CONSENT_FLOW.md](docs/LOAN_AND_CONSENT_FLOW.md) | Offers, consent, repayment, USSD menus |
| [docs/FEES_AND_SETTLEMENT.md](docs/FEES_AND_SETTLEMENT.md) | Fees, B2C, worker, SMS |
| [USSD_DARAJA_E2E_INTEGRATION_GUIDE.md](USSD_DARAJA_E2E_INTEGRATION_GUIDE.md) | AT + Daraja wiring |
| [FRONTEND_DASHBOARD_GUIDE.md](FRONTEND_DASHBOARD_GUIDE.md) | Portal / API usage |
| [SECURITY.md](SECURITY.md) | Tokens and callbacks |
| [SECRETS_SETUP.md](SECRETS_SETUP.md) | Generating secrets |

---

## Code quality

- Service-layer logic in `app/services/`, routes thin.
- **No secrets** in code; configuration via `.env`.
- **Idempotent** M-Pesa refs where applicable; ledger reconcile helper for drift.
- Run tests: `pytest tests/`

---

## License & track

- **Track:** Community Impact  
- **Tagline:** Simple credit tracking powered by M-Pesa.

---

## Judge demo (≈2 min)

1. State the problem (informal credit, no shared ledger).
2. USSD **1** — lender creates offer to borrower test number.
3. USSD **4** — borrower accepts → consent STK (KES 1).
4. USSD **2** or **3** — repayment STK; show balance / portal / API.
5. Close: same flow for any group with basic phones.

---

_This README is the single entry point for judges; keep demo links, Drive assets, team table, and screenshots paths updated before deadline._
