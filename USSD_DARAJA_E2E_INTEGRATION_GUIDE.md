# USSD + Daraja + E2E Integration Guide

**New to AT + Daraja setup?** Start with **[docs/TESTER_SETUP_AT_AND_DARAJA.md](docs/TESTER_SETUP_AT_AND_DARAJA.md)** — accounts, API keys, ngrok, simulating USSD, and Daraja sandbox credentials.

This guide covers full integration from USSD to Daraja callbacks and frontend tracking. For **local API + Postgres + SvelteKit** and env wiring, see **[QUICKSTART.md](QUICKSTART.md)** first.

## 1. Prerequisites

- Python 3.10+
- PostgreSQL running locally or remotely
- Ngrok or public HTTPS URL
- Africa's Talking sandbox account
- Safaricom Daraja sandbox app credentials

## 2. Environment Setup

Copy `.env.example` to `.env` and set:

- `DATABASE_URL` (PostgreSQL only)
- `MPESA_CONSUMER_KEY`
- `MPESA_CONSUMER_SECRET`
- `MPESA_SHORTCODE`
- `MPESA_PASSKEY`
- `BASE_URL` (your public HTTPS base URL)

For app tokens, run:

```bash
python3 scripts/generate_secrets.py
```

Copy the printed **`key=value`** lines into `.env` (see **[SECRETS_SETUP.md](SECRETS_SETUP.md)**): `JWT_SECRET_KEY`, `ADMIN_API_TOKEN`, `MPESA_WEBHOOK_TOKEN`, `CLIENT_API_TOKEN`, etc.

Important callback paths:

- `MPESA_CALLBACK_PATH=/mpesa/stk/callback`
- `MPESA_C2B_VALIDATION_PATH=/mpesa/c2b/validation`
- `MPESA_C2B_CONFIRMATION_PATH=/mpesa/c2b/confirmation`
- `MPESA_WEBHOOK_TOKEN=change-me-webhook-token`
- `ADMIN_API_TOKEN=change-me-admin-token`

## 3. Run Backend

Install and start:

```bash
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Run with Docker Compose (API + PostgreSQL):

```bash
docker compose up --build
```

Notes:

- API runs on `http://localhost:8000`
- PostgreSQL is automatically provisioned with DB `zowra_credit`
- Inside Docker, API uses `postgresql+psycopg2://postgres:postgres@db:5432/zowra_credit`

Backend exposes:

- `POST /ussd`
- `POST /mpesa/stk-push`
- `POST /mpesa/stk/callback`
- `POST /mpesa/c2b/validation`
- `POST /mpesa/c2b/confirmation`
- `GET /api/v1/*` loan + dashboard endpoints
- `GET /admin/*` admin monitoring endpoints (requires `X-Admin-Token`)

## 4. Africa's Talking USSD Integration

Set USSD callback URL:

- `https://<public-domain>/ussd`

Expected form fields sent by AT:

- `sessionId`
- `serviceCode`
- `phoneNumber`
- `text`

Backend returns plain text with:

- `CON` for continue
- `END` for final response

## 5. Daraja Sandbox Integration

### STK Push initiation

Frontend/backend call:

- `POST /mpesa/stk-push`

Example payload:

```json
{
  "phone": "254700000001",
  "amount": 100,
  "loan_id": 4,
  "transaction_desc": "Loan repayment"
}
```

### STK callback receiver

Daraja callback URL:

- `https://<public-domain>/mpesa/stk/callback`

Backend parses real sandbox `Body.stkCallback.CallbackMetadata.Item` payload:

- `MpesaReceiptNumber`
- `PhoneNumber`
- `Amount`
- optional `AccountReference`

### C2B validation URL

- `https://<public-domain>/mpesa/c2b/validation`

### C2B confirmation URL

- `https://<public-domain>/mpesa/c2b/confirmation`

Backend parses sandbox C2B fields:

- `TransID`
- `TransAmount`
- `MSISDN`
- `BillRefNumber` (supports `LOAN-<id>` mapping)

## 6. Payment-to-Loan Mapping Rules

- If callback has `AccountReference` / `BillRefNumber` in `LOAN-<id>` format:
  - Treat as repayment for that loan ID
- Else:
  - Treat as signature payment for oldest pending loan of borrower

## 6.1 Webhook Security

When `MPESA_WEBHOOK_TOKEN` is set, all M-Pesa callback endpoints require one of:

- `X-Zowra-Webhook-Token`
- `X-Webhook-Token`

If token is missing or invalid, backend returns `401`.

## 7. End-to-End Test Script

### Step A: Create loan (USSD or API)

API example:

`POST /api/v1/loans` with lender, borrower, amount

### Step B: Confirm loan

Send M-Pesa signature payment (KES 1) via:

- actual Daraja callback OR
- `POST /mpesa/simulate` with `action=signature`

Expected:

- loan `pending -> confirmed`

### Step C: Repay loan

Use:

- STK push (`/mpesa/stk-push`) then callback, or
- C2B confirmation with `BillRefNumber=LOAN-<id>`, or
- `/mpesa/simulate` with `action=repayment`

Expected:

- `balance` decreases
- status becomes `repaid` when balance reaches 0

### Step D: Validate frontend

Check:

- `GET /api/v1/dashboard/summary?phone=...`
- `GET /api/v1/loans?phone=...`
- `GET /api/v1/loans/{id}/ledger?phone=...`

## 8. E2E Acceptance Checklist

- [ ] USSD create-credit flow works in AT sandbox
- [ ] STK push request accepted
- [ ] STK callback updates loan ledger
- [ ] C2B validation and confirmation return expected result codes
- [ ] Any phone can appear in both lender and borrower roles
- [ ] Frontend dashboard reflects real-time loan status transitions
- [ ] Duplicate transaction refs are ignored (idempotent behavior)
- [ ] Admin token protected endpoints return data only with valid `X-Admin-Token`

## 9. Admin Monitoring Endpoints

Use these routes with header `X-Admin-Token: <ADMIN_API_TOKEN>`:

- `GET /admin/summary`
- `GET /admin/users?offset=0&limit=100`
- `GET /admin/loans?offset=0&limit=100`

## 10. Troubleshooting

- `DATABASE_URL must use PostgreSQL`:
  - Fix `.env` to a PostgreSQL URL
- callback 415:
  - Ensure `Content-Type: application/json`
- unmatched payment:
  - Ensure `BillRefNumber` or `AccountReference` is `LOAN-<id>` for repayment mapping

## 11. Judge Demo Flow (Community Impact)

Pitch line:

"Zowra Credit tracks **credit for real purchases**—for example **farm inputs** or shop stock—so lender and borrower share one ledger, using only a **basic phone** and **M-Pesa**."

Demo sequence:

1. Create credit via USSD (seller extends credit for an agreed purchase amount)
2. Show pending on dashboard
3. Trigger confirmation payment and show confirmed status
4. Trigger repayment and show ledger + repaid state
5. Conclude with scale message: same pattern for **farmers**, **shops**, and any **goods-on-credit** use case
