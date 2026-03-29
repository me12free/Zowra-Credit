# Zowra Credit — loan offer, borrower review, consent fee, and repayment

**Local setup (API, DB, web UI):** [QUICKSTART.md](../QUICKSTART.md).

This document is the **source of truth** for product behaviour: what gets captured at creation, what the **borrower** sees on USSD before any M-Pesa prompt, when a loan becomes **active**, and how that differs from **repayment**.

For **fees (consent + disbursement)**, **paybill settlement**, **B2C to lenders**, and the **disbursement worker**, see [FEES_AND_SETTLEMENT.md](FEES_AND_SETTLEMENT.md).

## Actors

| Role | Meaning |
|------|--------|
| **Lender** | Creates the offer: borrower MSISDN, principal (KES), flat interest %, repayment period (days). |
| **Borrower** | Must **review the offer on USSD** (menu **4 — Requests**), then **Accept** to receive the consent STK. |

There is **no separate “name” field** in the current schema: identity is **phone number** (Kenya 2547…). Display copy uses **masked** numbers (e.g. `2547***47`) for privacy.

## 1. Create loan (offer)

**Inputs (USSD or API)**

- **Borrower phone** — who receives the offer (listed under **Requests**).
- **Principal (KES)** — loan amount.
- **Interest rate %** — one-time flat on principal (clamped to `MAX_INTEREST_RATE_PERCENT`).
- **Repayment period (days)** — time to repay after acceptance (clamped to min/max env).

**Persisted state**

- `Loan.status = pending`
- `Loan.total_repayable` = principal × (1 + interest/100)
- `Loan.balance = 0` until acceptance (no active debt in UI until confirmed)
- `Loan.repayment_period_days`, `Loan.maturity_date = null` until acceptance

**Important:** Creating an offer does **not** send STK immediately. The lender’s USSD `END` message explains that the borrower must open **menu 4 (Requests)** to review and accept.

The offer is **not** legally “active credit” until the borrower completes consent (below).

## 2. Borrower review — USSD menu 4 (Requests)

- **4** lists **pending** offers where this handset is the **borrower** (`borrower_phone` matches).
- The borrower opens an offer for **detail** (masked lender, principal, rate, days, total repayable).
- **1 — Accept** queues the **consent STK** (same deferred queue the USSD route processes in a background task).
- **2 — Decline** sets `Loan.status = rejected` and `rejected_at` (only while still `pending`).

Until the borrower accepts, the loan stays **`pending`**. **My loans** does not send STK for pending borrower rows; copy points to **menu 4**.

## 3. Consent fee STK (seal the agreement only)

STK Push runs **only after** the borrower taps **Accept** in **Requests**. Amount is **`CONSENT_FEE_KES`** (default **1**). This is **not** a repayment of principal or interest.

**What the fee does**

- Proves the borrower entered their M-Pesa PIN **for this offer**.
- **Activates** the loan: `pending` → `confirmed`, sets `confirmed_at`, sets `maturity_date = confirmed_at + repayment_period_days`, sets `balance = total_repayable` (full amount still owed).

**What the fee does *not* do**

- It does **not** reduce `amount_repaid` or the loan balance (see implementation: `payment_type=signature` is audit-only for the obligation).

**M-Pesa UI limitation**

Safaricom **STK `TransactionDesc`** is very short (typically **≤13 characters**). The phone prompt shows mainly **amount + Paybill/till**; a full legal paragraph **cannot** appear in that field. We therefore:

- Put a **short** descriptor on the STK (e.g. loan reference).
- Put the **full human summary** in: application logs, API/USSD responses where space allows, USSD **Requests** detail, and this doc. Future: SMS or member portal for full terms.

## 4. If consent STK fails or PIN not entered

| Outcome | Loan state |
|--------|------------|
| STK push fails at Daraja (HTTP / OAuth / business error) | Stays **`pending`**; no activation. |
| Borrower dismisses prompt / wrong PIN / timeout / `ResultCode != 0` on callback | Stays **`pending`**; **no** activation. |

Only a **successful** STK callback with success result code runs signature confirmation.

Optional hardening: callback amount must match **`CONSENT_FEE_KES`** (within a few cents) before activation; otherwise log and **do not** confirm.

## 5. Repayment (separate from consent)

- Borrower repays using **Paybill / STK** with account reference **`LOAN-{id}`** (or routed repayment APIs) for **repayment** amounts.
- Those payments use `payment_type=repayment` and **do** reduce `balance` until `repaid`.

### 5a. STK callback routing (Daraja metadata gaps)

Safaricom callbacks sometimes omit **`AccountReference`** in `CallbackMetadata`. The app mitigates this by:

1. **`stk_checkout_sessions`** — When an STK is initiated (`send_loan_acceptance_stk` / `send_repayment_stk`), Daraja’s **`CheckoutRequestID`** is stored with `loan_id` and purpose (`signature` | `repayment`). The STK callback resolves the loan **before** posting the payment.
2. **JSON blob fallback** — If metadata is empty, the handler scans the raw callback JSON for **`ZOWRA-{id}`** or **`LOAN-{id}`** (same idea as consent vs repayment).
3. **No blind fallback** — The API does **not** guess “most recent pending loan” when routing is unknown (that previously mis-attributed small amounts).

## 6. End-state summary

| Event | `status` | `balance` |
|-------|----------|-----------|
| Offer created | `pending` | 0 |
| Borrower declines (Requests) | `rejected` | 0 |
| Consent STK success | `confirmed` | `total_repayable` |
| Repayments | `confirmed` | decreases |
| Fully paid | `repaid` | 0 |

## 7. Optional notifications

- **Email (Resend):** If **`User.email`** is set for lender and/or borrower, a short activation email may be sent after successful STK signature. Requires **`RESEND_API_KEY`** and **`RESEND_FROM_EMAIL`**.
- **SMS (Africa's Talking):** With **`AT_SMS_ENABLED=1`** and valid **`AT_API_KEY`** / **`AT_USERNAME`**, SMS is sent for loan activation, repayment recorded, and (when B2C completes) disbursement notices. Sandbox uses the sandbox messaging host when **`AT_USERNAME=sandbox`** or **`AT_SMS_SANDBOX=1`**.

## 8. Configuration (env)

| Variable | Role |
|----------|--------|
| `CONSENT_FEE_KES` | STK amount to seal agreement (default `1`). |
| `MAX_INTEREST_RATE_PERCENT` | Cap on offered rate. |
| `MIN_/MAX_/DEFAULT_REPAYMENT_PERIOD_DAYS` | Repayment window. |
| `MIN_PARTIAL_REPAY_PERCENT_OF_PRINCIPAL` | USSD partial repay minimum. |
| `RESEND_API_KEY` / `RESEND_FROM_EMAIL` | Optional post-activation email. |
| `AT_SMS_ENABLED`, `AT_API_KEY`, `AT_USERNAME`, `AT_SMS_SANDBOX` | Optional SMS. |

## 9. Implementation map

- `app/services/loan_service.py` — `create_loan`, `list_pending_incoming_for_borrower`, `reject_loan_by_borrower`, `apply_payment` (signature vs repayment), `confirm_loan_by_signature`, ledger reconcile helper.
- `app/services/ussd_service.py` — menus **2**, **3**, **4 — Requests**, repayment STK queue, partial min validation.
- `app/services/loan_acceptance_copy.py` — masked phone, USSD/API copy.
- `app/services/mpesa_service.py` — `stk_push`, `send_loan_acceptance_stk`, `send_repayment_stk`, callback field extraction (incl. blob fallbacks).
- `app/services/stk_session_service.py` — `stk_checkout_sessions` record + resolve by `CheckoutRequestID`.
- `app/routes/ussd.py` — `BackgroundTasks` runs `_run_acceptance_stk` / `_run_repayment_stk`; records checkout sessions after successful Daraja acceptance.
- `app/routes/mpesa.py` — STK/C2B → `repay_loan` / `confirm_loan_by_signature`; checkout resolution before payload processing.
- `app/services/notification_service.py` — Resend + Africa's Talking SMS.

## 10. Implementation checklist (aligned with this doc)

| Step | Behaviour |
|------|------------|
| Create offer | Store principal, rate, period, `total_repayable`; status `pending`; **no** immediate STK. |
| Borrower review | USSD **4 — Requests** → detail → **Accept** or **Decline**. |
| Consent STK | Only after **Accept**; amount = `CONSENT_FEE_KES`; `TransactionDesc` ≤13 chars. |
| Signature payment | Record `Payment` for audit; **do not** reduce loan balance; set `confirmed` + full `balance = total_repayable`. |
| STK failure / wrong PIN | Callback not success → loan stays `pending`. |
| Wrong amount on success callback | Reject activation if amount ≠ configured consent charge (anti-tamper). |
| Repayment | Separate flow (`LOAN-{id}` / repay APIs); reduces `balance`. |

## 11. What the borrower actually sees on the M-Pesa STK screen (important)

**This is controlled by Safaricom, not by our app text.** Lipa na M-Pesa STK Push only sends:

| Field | Typical effect on the phone |
|-------|----------------------------|
| **Amount** | Shown (e.g. Ksh 1). |
| **Business / Paybill name** | The name **registered for your shortcode** on Safaricom (sandbox often shows **“Daraja-Sandbox”** or similar — **not** “Zowra” unless your production till/Paybill is branded that way). |
| **Account reference** | Shown (we send **`ZOWRA-{loan_id}`** so the payment can be matched). |
| **`TransactionDesc`** | Very short (we send e.g. `Zowra L28`); **many handsets do not show it as a full sentence** in the main prompt. |

So the prompt often looks like: *“Pay Ksh X to [sandbox business name] Account **ZOWRA-28**”* — **not** the long USSD line with principal, rate, and “fee seals agreement.”

**Where the full offer text appears today**

- **USSD menu 4 — Requests** detail (before STK).
- **API** `borrower_offer_summary` on loan create.
- **Server logs** (`Offer L…` line).
- **Email** (if `User.email` + Resend configured).
- **Member portal / future SMS** for compliance-grade disclosure.

**Production:** Register a **real Lipa na M-Pesa shortcode/till** with the **business name** you want customers to see; the STK line will still not be a free-form paragraph — that is a **platform limitation**.

## 12. Loan list ordering (“My loans” and “Requests”)

Lists use **`created_at` descending, then `id` descending** — newest offer first. That matches “latest at the top” as long as `created_at` is set (it is on all new rows).
