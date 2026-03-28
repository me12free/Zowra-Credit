# Zowra Credit — loan offer, consent fee, and repayment

This document is the **source of truth** for product behaviour: what gets captured at creation, what the borrower sees on M-Pesa, when a loan becomes **active**, and how that differs from **repayment**.

## Actors

| Role | Meaning |
|------|--------|
| **Lender** | Creates the offer: borrower MSISDN, principal (KES), flat interest %, repayment period (days). |
| **Borrower** | Must **explicitly accept** the recorded terms before any debt is due. Acceptance uses a small **consent STK** (configurable). |

There is **no separate “name” field** in the current schema: identity is **phone number** (Kenya 2547…). Display copy uses **masked** numbers (e.g. `2547***47`) for privacy.

## 1. Create loan (offer)

**Inputs (USSD or API)**

- **Borrower phone** — who receives the offer and the consent STK.
- **Principal (KES)** — loan amount.
- **Interest rate %** — one-time flat on principal (clamped to `MAX_INTEREST_RATE_PERCENT`).
- **Repayment period (days)** — time to repay after acceptance (clamped to min/max env).

**Persisted state**

- `Loan.status = pending`
- `Loan.total_repayable` = principal × (1 + interest/100)
- `Loan.balance = 0` until acceptance (no active debt in UI until confirmed)
- `Loan.repayment_period_days`, `Loan.maturity_date = null` until acceptance

The offer is **not** legally “active credit” until the borrower completes consent (below).

## 2. Consent fee STK (seal the agreement only)

After create, the system initiates **STK Push** to the **borrower** for amount **`CONSENT_FEE_KES`** (default **1**). This is **not** a repayment of principal or interest.

**What the fee does**

- Proves the borrower entered their M-Pesa PIN **for this offer**.
- **Activates** the loan: `pending` → `confirmed`, sets `confirmed_at`, sets `maturity_date = confirmed_at + repayment_period_days`, sets `balance = total_repayable` (full amount still owed).

**What the fee does *not* do**

- It does **not** reduce `amount_repaid` or the loan balance (see implementation: `payment_type=signature` is audit-only for the obligation).

**M-Pesa UI limitation**

Safaricom **STK `TransactionDesc`** is very short (typically **≤13 characters**). The phone prompt shows mainly **amount + Paybill/till**; a full legal paragraph **cannot** appear in that field. We therefore:

- Put a **short** descriptor on the STK (e.g. loan reference).
- Put the **full human summary** in: application logs, API/USSD responses where space allows, and this doc. Future: SMS or member portal for full terms.

## 3. If consent STK fails or PIN not entered

| Outcome | Loan state |
|--------|------------|
| STK push fails at Daraja (HTTP / OAuth / business error) | Stays **`pending`**; no activation. |
| Borrower dismisses prompt / wrong PIN / timeout / `ResultCode != 0` on callback | Stays **`pending`**; **no** activation. |

Only a **successful** STK callback with success result code runs signature confirmation.

Optional hardening: callback amount must match **`CONSENT_FEE_KES`** (within a few cents) before activation; otherwise log and **do not** confirm.

## 4. Repayment (separate from consent)

- Borrower repays using **Paybill / STK** with account reference **`LOAN-{id}`** (or routed repayment APIs) for **repayment** amounts.
- Those payments use `payment_type=repayment` and **do** reduce `balance` until `repaid`.

## 5. End-state summary

| Event | `status` | `balance` |
|-------|----------|-----------|
| Offer created | `pending` | 0 |
| Consent STK success | `confirmed` | `total_repayable` |
| Repayments | `confirmed` | decreases |
| Fully paid | `repaid` | 0 |

## 6. Configuration (env)

| Variable | Role |
|----------|------|
| `CONSENT_FEE_KES` | STK amount to seal agreement (default `1`). |
| `MAX_INTEREST_RATE_PERCENT` | Cap on offered rate. |
| `MIN_/MAX_/DEFAULT_REPAYMENT_PERIOD_DAYS` | Repayment window. |

## 7. Implementation map

- `app/services/loan_service.py` — `create_loan`, `apply_payment` (signature vs repayment), `confirm_loan_by_signature` (amount must match `consent_stk_charge_shillings(CONSENT_FEE_KES)`).
- `app/services/loan_acceptance_copy.py` — masked phone, USSD/API copy, Daraja-short `TransactionDesc`, log line.
- `app/services/mpesa_service.py` — `send_loan_acceptance_stk`, STK amount = consent fee, short `TransactionDesc`.
- `app/routes/mpesa.py` — STK callback: success → signature confirm; failure → no DB activation.

## 8. Implementation checklist (aligned with this doc)

| Step | Behaviour |
|------|-----------|
| Create offer | Store principal, rate, period, `total_repayable`; status `pending`; `balance` 0 until accept. |
| Consent STK | Amount = `CONSENT_FEE_KES` (rounded to whole KES for M-Pesa); `TransactionDesc` ≤13 chars; full copy in logs + API `borrower_offer_summary` + USSD END line. |
| Signature payment | Record `Payment` for audit; **do not** reduce loan balance; set `confirmed` + full `balance = total_repayable`. |
| STK failure / wrong PIN | Callback not success → loan stays `pending`. |
| Wrong amount on success callback | Reject activation if amount ≠ configured consent charge (anti-tamper). |
| Repayment | Separate flow (`LOAN-{id}` / repay APIs); reduces `balance`. |

## 9. What the borrower actually sees on the M-Pesa STK screen (important)

**This is controlled by Safaricom, not by our app text.** Lipa na M-Pesa STK Push only sends:

| Field | Typical effect on the phone |
|-------|----------------------------|
| **Amount** | Shown (e.g. Ksh 1). |
| **Business / Paybill name** | The name **registered for your shortcode** on Safaricom (sandbox often shows **“Daraja-Sandbox”** or similar — **not** “Zowra” unless your production till/Paybill is branded that way). |
| **Account reference** | Shown (we send **`ZOWRA-{loan_id}`** so the payment can be matched). |
| **`TransactionDesc`** | Very short (we send e.g. `Zowra L28`); **many handsets do not show it as a full sentence** in the main prompt. |

So the prompt often looks like: *“Pay Ksh X to [sandbox business name] Account **ZOWRA-28**”* — **not** the long USSD line with principal, rate, and “fee seals agreement.”

**Where the full offer text appears today**

- **USSD `END` message** right after create (summary + note that the phone STK is M-Pesa format only).
- **API** `borrower_offer_summary` on loan create.
- **Server logs** (`Offer L…` line).
- **Member portal / future SMS** for compliance-grade disclosure.

**Production:** Register a **real Lipa na M-Pesa shortcode/till** with the **business name** you want customers to see; the STK line will still not be a free-form paragraph — that is a **platform limitation**.

## 10. Loan list ordering (“My loans”)

Lists use **`created_at` descending, then `id` descending** — newest offer first. That matches “latest at the top” as long as `created_at` is set (it is on all new rows).
