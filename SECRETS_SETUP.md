# Secrets and Keys Setup

Use the generator script to print strong tokens only.

## 1) Generate secrets

Run from project root:

```bash
python scripts/generate_secrets.py
```

It prints:

- `ADMIN_API_TOKEN=...`
- `MPESA_WEBHOOK_TOKEN=...`
- `CLIENT_API_TOKEN=...` (same value in backend `.env` and frontend env; send as `X-Client-Token` on `/api/v1/*` and on `POST /mpesa/stk-push` / `POST /mpesa/simulate` when the backend has this variable set)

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
- `MPESA_WEBHOOK_TOKEN`
- `CLIENT_API_TOKEN`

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
