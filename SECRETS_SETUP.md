# Secrets and Keys Setup

Use the generator script to print strong tokens only. For **Docker + Postgres + SvelteKit + seeded admin**, see **[QUICKSTART.md](QUICKSTART.md)**.

## 1) Generate secrets

Run from project root:

```bash
python3 scripts/generate_secrets.py
```

It prints:

| Variable | Where to add |
|----------|----------------|
| **`JWT_SECRET_KEY`** | **Backend only** — root `.env` (or Docker Compose `env_file`). Signs user session JWTs for `/auth/login`, `/auth/signup`, `/auth/me`. **Never** put this in the frontend: the browser only stores the **issued token** after login, not the signing secret. |
| **`ADMIN_API_TOKEN`** | **Backend** `.env` **and** **frontend** `frontend/.env` as `VITE_ADMIN_API_TOKEN` — for `GET /admin/*` (dashboard, loans, users, payments). |
| **`CLIENT_API_TOKEN`** | **Backend** `.env` **and** **frontend** as `VITE_CLIENT_API_TOKEN` — for `/api/v1/*` and `POST /mpesa/stk-push` / `POST /mpesa/simulate` when the API enforces this. |
| **`MPESA_WEBHOOK_TOKEN`** | **Backend only** — for `POST /mpesa/webhook` (custom JSON webhook), not Daraja STK/C2B callbacks. |

**Summary:** `JWT_SECRET_KEY` = backend only. Tokens that the script also echoes as `VITE_*` = backend **and** frontend with the same values.

## 1b) Default admin user (web login)

The API can **seed one admin user** at startup (PostgreSQL) when **`SEED_DEFAULT_ADMIN`** is enabled—see **[QUICKSTART.md](QUICKSTART.md)** and **`.env.example`** (`DEFAULT_ADMIN_EMAIL`, `DEFAULT_ADMIN_PASSWORD`, etc.). This is **not** a secret generator: set a **strong** `DEFAULT_ADMIN_PASSWORD` in production if you enable seeding. The generator script does not print admin credentials.

## 2) Fill required provider credentials in `.env`

Open `.env` and set/update:

- `DATABASE_URL`
- `MPESA_CONSUMER_KEY`
- `MPESA_CONSUMER_SECRET`
- `MPESA_SHORTCODE`
- `MPESA_PASSKEY`
- `MPESA_INITIATOR_NAME`
- `MPESA_INITIATOR_PASSWORD`
- `AT_API_KEY`
- `AT_USERNAME`
- `BASE_URL`
- `APP_ENV`
- `LOG_LEVEL`

Then paste the generated values:

- `ADMIN_API_TOKEN`
- **`JWT_SECRET_KEY`**
- `MPESA_WEBHOOK_TOKEN`
- `CLIENT_API_TOKEN`

In production, `APP_ENV=production` requires non-default `ADMIN_API_TOKEN` and **`JWT_SECRET_KEY`** (do not use the dev placeholder).

## 3) Where to add callback URLs

Using your current ngrok URL `https://e410-102-204-12-234.ngrok-free.app`:

- Africa's Talking USSD callback:
  - `https://e410-102-204-12-234.ngrok-free.app/ussd`
- Daraja STK callback:
  - `https://e410-102-204-12-234.ngrok-free.app/mpesa/stk/callback`
- Daraja C2B validation:
  - `https://e410-102-204-12-234.ngrok-free.app/mpesa/c2b/validation`
- Daraja C2B confirmation:
  - `https://e410-102-204-12-234.ngrok-free.app/mpesa/c2b/confirmation`

## 4) Run backend

```bash
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Run with Docker instead:

```bash
docker compose up --build
```

This starts both:

- `api` on `http://localhost:8000`
- `db` as PostgreSQL with database `zowra_credit`
