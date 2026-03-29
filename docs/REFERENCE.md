# Zowra Credit — reference (product, integrations, security)

**Read order:** [README.md](../README.md) (what & why) → [QUICKSTART.md](../QUICKSTART.md) (install & run) → **this file** (depth). OpenAPI: `/docs` on a running API.

---

## 1. Product & loan lifecycle

**Audience:** Credit for **real purchases** (e.g. farm inputs, shop stock). Identity is **phone** (`2547…`); no separate name field on loans.

| Phase | What happens |
|-------|----------------|
| **Offer** | Lender creates loan: borrower MSISDN, principal (KES), flat interest %, repayment days. Clamped by env (`MAX_INTEREST_RATE_PERCENT`, min/max days). `status=pending`, `total_repayable` set, `balance=0` until acceptance. **No STK** until borrower accepts. |
| **Review** | USSD **4 — Requests**: borrower sees pending offers, **Accept** or **Decline**. Decline → `rejected`. |
| **Consent STK** | After **Accept**, consent STK for **`CONSENT_FEE_KES`** (default 1). **Not** principal repayment. Success → `confirmed`, `balance = total_repayable`, maturity set. Signature `Payment` is audit-only (does not reduce balance). |
| **Repayment** | Paybill/STK with **`LOAN-{id}`** (or routed APIs). `payment_type=repayment` reduces `balance` until `repaid`. |

**STK routing:** Daraja may omit `AccountReference`. Mitigations: `stk_checkout_sessions` (`CheckoutRequestID` → `loan_id`), raw JSON fallback for `ZOWRA-{id}` / `LOAN-{id}`. No blind “latest pending loan” guess.

**State summary**

| Event | `status` | `balance` |
|-------|----------|-----------|
| Offer created | `pending` | 0 |
| Declined | `rejected` | 0 |
| Consent OK | `confirmed` | `total_repayable` |
| Repayments | `confirmed` | ↓ |
| Done | `repaid` | 0 |

**M-Pesa phone UI:** Amount, paybill name (Safaricom-registered), **Account reference** (`ZOWRA-{id}`). `TransactionDesc` is short (≤~13 chars); full terms live in USSD **Requests** detail, logs, optional email/SMS — **not** as a long paragraph on the PIN screen (Safaricom limitation).

**Code map:** `loan_service.py`, `ussd_service.py`, `mpesa_service.py`, `stk_session_service.py`, routes `ussd.py` / `mpesa.py`, `notification_service.py`.

---

## 2. Fees, settlement, B2C

| Revenue | Notes |
|---------|--------|
| **Consent fee** | Once, STK `ZOWRA-{loan_id}`, amount `CONSENT_FEE_KES`. Not loan principal. |
| **Disbursement fee** | Per repayment, from **bands** (`DISBURSEMENT_FEE_BANDS_JSON` or defaults). Net = gross − fee. |

**Repayment:** Paybill/C2B/STK with **`LOAN-{id}`** → `repay_loan` → ledger.

**B2C to lender:** Worker processes `disbursement_jobs` (idempotent on `payment_id`). Skips if net ≤ 0, net < `MIN_DISBURSEMENT_KES`, or `MPESA_B2C_ENABLED` off. Requires Daraja B2C credentials. **Ledger repayment stands** even if B2C skipped.

**Worker:** `DISBURSEMENT_WORKER_INTERVAL_SEC` (`0` disables in-process loop).

**SMS:** `AT_SMS_ENABLED=1` — optional notices on repayment / disbursement.

**USSD menu 3:** Can queue **repayment STK** (`LOAN-{id}`).

---

## 3. Africa’s Talking & Daraja (testers)

**Prereqs:** [QUICKSTART.md](../QUICKSTART.md), **HTTPS** public base URL (`ngrok` etc.), **`BASE_URL=https://…`** in `.env`.

### Africa’s Talking

- Dashboard → **API key** → `AT_API_KEY`; **username** `sandbox` (sandbox) or production username.
- **USSD callback:** `https://<BASE_URL>/ussd` — form fields: `sessionId`, `serviceCode`, `phoneNumber`, `text`. Response plain text `CON` / `END`.
- Docs: [developers.africastalking.com](https://developers.africastalking.com/)

### Safaricom Daraja

- [developer.safaricom.co.ke](https://developer.safaricom.co.ke/) — sandbox app → **Consumer Key / Secret** → `MPESA_CONSUMER_KEY`, `MPESA_CONSUMER_SECRET`.
- **Shortcode, passkey, initiator** from sandbox docs/app → `MPESA_SHORTCODE`, `MPESA_PASSKEY`, etc.
- Register callback URLs: `…/mpesa/stk/callback`, C2B validation/confirmation paths matching `.env` (`MPESA_CALLBACK_PATH`, …).
- OAuth: backend handles tokens; you only configure keys.

**Never** enable `MPESA_DEBUG_LOG_CREDENTIALS` outside local debugging.

---

## 4. API endpoints (integration)

| Area | Examples |
|------|-----------|
| Public | `GET /health`, `POST /ussd`, Daraja `POST /mpesa/stk/callback`, C2B |
| Auth | `POST /auth/login`, `/auth/signup`, `GET /auth/me` (JWT) |
| Client API | `GET/POST /api/v1/...` — `X-Client-Token` if `CLIENT_API_TOKEN` set |
| Admin | `GET /admin/*` — `X-Admin-Token` |
| STK helpers | `POST /mpesa/stk-push`, `POST /mpesa/simulate` (dev) |

Custom JSON webhook: `POST /mpesa/webhook` — `MPESA_WEBHOOK_TOKEN` if set.

**E2E script (concept):** create loan → consent (STK or simulate) → repay → check `/api/v1/dashboard/summary`, ledger.

---

## 5. Web dashboard

**`frontend/`** — SvelteKit, Vite, Tailwind. Dev: `http://localhost:5173`.

| Env | Role |
|-----|------|
| `VITE_PUBLIC_API_URL` | API base (e.g. `http://localhost:8000`) |
| `VITE_ADMIN_API_TOKEN` | Same as `ADMIN_API_TOKEN` — **`/admin/*`** |
| `VITE_CLIENT_API_TOKEN` | Same as `CLIENT_API_TOKEN` if API enforces it |

JWT from login is for **`/auth/me`**; **admin KPIs** use the **static admin token**, not JWT.

Details: [frontend/README.md](../frontend/README.md).

---

## 6. Secrets & security

**Generate tokens:** `python3 scripts/generate_secrets.py` → paste into root **`.env`**.

| Variable | Where |
|----------|--------|
| `JWT_SECRET_KEY` | **Backend only** — signs user JWTs. Never in frontend. |
| `ADMIN_API_TOKEN` | Backend + `VITE_ADMIN_API_TOKEN` |
| `CLIENT_API_TOKEN` | Backend + `VITE_CLIENT_API_TOKEN` (if used) |
| `MPESA_WEBHOOK_TOKEN` | Backend only (`/mpesa/webhook`) |

**Production:** change default `ADMIN_API_TOKEN`, `JWT_SECRET_KEY`, and seeded `DEFAULT_ADMIN_PASSWORD` if seeding is on.

**HTTPS** for callbacks. **No** stack traces to clients. Webhook validation when tokens are configured.

---

## 7. E2E checklist

- [ ] `GET /health` OK behind public URL  
- [ ] USSD simulator or `POST /ussd` returns menu text  
- [ ] STK push + callback updates loan  
- [ ] C2B / `LOAN-{id}` maps correctly  
- [ ] Admin routes need valid `X-Admin-Token`  
- [ ] Duplicate M-Pesa refs idempotent where applicable  

---

## Environment tables (quick)

Loan rules: `CONSENT_FEE_KES`, `MAX_INTEREST_RATE_PERCENT`, `MIN_/MAX_/DEFAULT_REPAYMENT_PERIOD_DAYS`, `MIN_PARTIAL_REPAY_PERCENT_OF_PRINCIPAL`.

Disbursement: `DISBURSEMENT_FEE_BANDS_JSON`, `MIN_DISBURSEMENT_KES`, `DISBURSEMENT_WORKER_INTERVAL_SEC`, `MPESA_B2C_*`, `AT_SMS_*`, `RESEND_*`.

Full keys: **[`.env.example`](../.env.example)**.
