# Frontend Dashboard Guide

This document defines the frontend product requirements for Zowra Credit web/mobile UI, so users can track credit beyond USSD.

**Implemented stack (this repo):** a **SvelteKit** app in **`frontend/`** (Vite 7, Svelte 5, Tailwind CSS 4). It runs at **`http://localhost:5173`** in dev, talks to FastAPI via **`VITE_PUBLIC_API_URL`**, uses **`POST /auth/login`** / **`POST /auth/signup`** (JWT in `localStorage`) and **`VITE_ADMIN_API_TOKEN`** on **`GET /admin/*`**. Full setup: **[QUICKSTART.md](QUICKSTART.md)** · env details: **[frontend/README.md](frontend/README.md)**.

A **default admin** user may be seeded by the API for first login—see **QUICKSTART.md** (`admin@zowra.com` by default / `DEFAULT_ADMIN_*`). Do not use a `.local` domain — login/signup use Pydantic `EmailStr`, which rejects it.

## Product Goal

Serve a broad community audience where **any user can lend or borrow**. The frontend must show both roles for the same phone number.

## User Types

- Community member (default): can create loans, borrow, repay, and track ledger.
- Admin/operator: can monitor all traffic, webhook health, and risk flags.

## Core UX Principle

Phone number is the primary identity. Every dashboard should support:

- "As lender" view
- "As borrower" view
- Combined view (default)

## Information Architecture

### 1) User Dashboard (Member)

- **Summary cards**
  - Total lent
  - Total borrowed
  - Total repaid
  - Open loans count
- **My loans list**
  - Loan ID, counterpart phone, amount, status, balance, created date
  - Tabs: `All`, `As Lender`, `As Borrower`, `Open`, `Repaid`
- **Loan detail page**
  - Loan profile: lender, borrower, amount, status, balance
  - Ledger timeline: signature event, repayment events, references
- **Create credit modal/form**
  - Borrower phone
  - Amount
- **Repay flow**
  - Choose loan
  - Enter amount
  - Trigger STK push or manual pay instructions

### 2) Admin Dashboard

- **Platform metrics**
  - Total users
  - Total loans
  - Total repayments
  - Pending vs confirmed vs repaid distribution
- **Operational monitoring**
  - Daraja callback success/failure
  - Duplicate transaction reference attempts
  - Failed payload validation logs
- **Risk and integrity panel**
  - Rejected callbacks
  - Suspicious repeated requests
  - Unmatched payments

## API Mapping for Frontend

Use these backend endpoints:

- `GET /api/v1/dashboard/summary?phone=2547XXXXXXXX`
- `GET /api/v1/loans?phone=2547XXXXXXXX`
- `POST /api/v1/loans`
  - Body:
    - `lender_phone`
    - `borrower_phone`
    - `amount`
- `GET /api/v1/loans/{loan_id}?phone=2547XXXXXXXX`
- `GET /api/v1/loans/{loan_id}/ledger?phone=2547XXXXXXXX`
- `POST /api/v1/loans/{loan_id}/repay`
  - Body:
    - `phone`
    - `amount`
    - `ref` (optional for manual/admin recordings)
- `POST /mpesa/stk-push`
  - Body:
    - `phone`
    - `amount`
    - `loan_id` or `account_reference`
    - `transaction_desc`

## Frontend State Design

Recommended state model:

- `authPhone`
- `summary`
- `loans[]`
- `selectedLoan`
- `ledger[]`
- `filters`
- `loading/error/success`

## Required Frontend Validations

- Phone must be normalized to `2547XXXXXXXX`
- Amount must be numeric and > 0
- Prevent submitting duplicate repayment form while loading
- Validate that repayment amount does not exceed expected max in UI prompt (backend still enforces integrity)

## Recommended Screens

- `/login-phone` (phone-based access)
- `/dashboard`
- `/loans`
- `/loans/:loanId`
- `/repay`
- `/admin` (restricted)
- `/admin/webhooks`
- `/admin/audit`

## Suggested Components

- `SummaryCards`
- `LoanTable`
- `LoanStatusBadge`
- `LedgerTimeline`
- `CreateLoanModal`
- `RepayLoanDrawer`
- `WebhookHealthPanel`
- `RiskEventsTable`

## Role Handling Rule

Do not hardcode one role per account. Any phone can be lender and borrower on different loans.

## Empty States

- No loans yet: show CTA `Create Credit`
- No repayments yet: show CTA `Record/Trigger Repayment`
- No open loans: show success card and repaid history

## Success Criteria for Frontend

- User can create, track, and repay loans without using raw API tools
- Loan lifecycle is visible from pending to repaid
- Ledger is transparent and auditable per loan
- Admin can monitor payment webhook health and anomalies
