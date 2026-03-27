# Zowra Credit

Zowra Credit is a USSD-based credit management system built on top of M-Pesa that helps informal groups create, confirm, and repay credit agreements in a structured and traceable way.

The system combines a digital ledger with real mobile money transactions to provide trust, visibility, and accountability for community-based finance.

## Problem

Informal credit and group finance are widely used across communities, but they are poorly tracked. Agreements are often verbal, repayment tracking is manual, and there is no standardized system to verify or enforce commitments.

## Solution

Zowra Credit provides:

- USSD-based credit creation
- M-Pesa-based agreement confirmation (KES 1 digital signature)
- Real-time debt tracking
- Structured repayment tracking

## Community Impact Positioning

Zowra Credit is designed for community-based financial systems such as:

- Farmer cooperatives
- Chamas and savings circles
- Youth and women groups
- Informal SACCO-like associations

The current demo focuses on farmer credit to keep judging simple, while the platform supports broader community finance use cases.

## Core Features

- Create credit via USSD
- Confirm agreements via M-Pesa
- Track loan balances
- Repay loans via M-Pesa
- Digital ledger for all transactions

## Tech Stack

- Backend: FastAPI (Python)
- USSD: Africa's Talking
- Payments: M-Pesa Daraja API
- Database: PostgreSQL

## Architecture

`User -> USSD -> FastAPI -> Database -> M-Pesa -> Webhook -> FastAPI`

## Getting Started

1. Clone the repository.
2. Configure environment variables from `.env.example`.
3. Install dependencies with `pip install -r requirements.txt`.
4. Run the API with `uvicorn app.main:app --reload`.
5. Connect Africa's Talking USSD callback and M-Pesa webhook URLs.
6. Generate tokens with `python3 scripts/generate_secrets.py` and set `CLIENT_API_TOKEN` for frontend/mobile. When set, send `X-Client-Token: <value>` (or `Authorization: Bearer <value>`) on `/api/v1/*`, `POST /mpesa/stk-push`, and `POST /mpesa/simulate`.

## Run with Docker (Recommended)

1. Ensure Docker Desktop is running.
2. Keep your `.env` file in project root (provider keys/tokens included).
3. Start all services:
   - `docker compose up --build`
4. API will be available at:
   - `http://localhost:8000`
5. Stop services:
   - `docker compose down`

## Core API Endpoints

- `GET /health` - health check (public)
- `POST /ussd` - Africa's Talking USSD callback (public; no client token)
- `POST /mpesa/stk-push` - trigger STK push (client token if `CLIENT_API_TOKEN` is set)
- `POST /mpesa/simulate` - simulate M-Pesa flows for testing (client token if set)
- `POST /mpesa/stk/callback` - Daraja STK callback (`MPESA_WEBHOOK_TOKEN` if set)
- `POST /mpesa/c2b/validation` / `POST /mpesa/c2b/confirmation` - C2B (`MPESA_WEBHOOK_TOKEN` if set)
- `POST /mpesa/webhook` - simple JSON webhook (`MPESA_WEBHOOK_TOKEN` if set)
- `GET /api/v1/loans?phone=2547XXXXXXXX` - list loans (includes `your_role`)
- `GET /api/v1/loans/grouped?phone=...` - loans split by borrower/lender and pending acceptance
- `GET /api/v1/loans/repayable?phone=...` - confirmed loans with balance > 0 (borrower)
- `POST /api/v1/loans` - create loan
- `GET /api/v1/loans/{loan_id}?phone=...` - loan details
- `GET /api/v1/loans/{loan_id}/ledger?phone=...` - ledger
- `POST /api/v1/loans/{loan_id}/repay` - record repayment
- `GET /api/v1/dashboard/summary?phone=...` - dashboard totals
- `GET /admin/*` - admin (`X-Admin-Token`)

Interactive docs: `http://localhost:8000/docs`

## Demo Flow

1. Lender creates credit via USSD.
2. Borrower confirms with a KES 1 M-Pesa transaction.
3. Loan is recorded and status changes to confirmed.
4. Borrower repays the loan.
5. Ledger updates in real-time.

## Judge-Ready 2 Minute Demo Script (Community Impact)

Use this sequence in your live pitch:

1. "Zowra Credit is financial coordination infrastructure for informal groups such as farmer cooperatives, chamas, and youth groups."
2. Open USSD flow and create a credit agreement (`pending` state).
3. Show borrower confirmation through M-Pesa (KES 1 signature), then refresh dashboard (`confirmed` state).
4. Trigger repayment and show ledger moving to zero balance (`repaid` state).
5. Close with impact: "This same flow works for any community group with a phone, no smartphone required."

## Track

Community Impact

## Tagline

Simple credit tracking powered by M-Pesa.
