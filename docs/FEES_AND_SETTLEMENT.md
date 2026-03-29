# Fees, paybill settlement, and lender disbursement (B2C)

**Local setup:** [QUICKSTART.md](../QUICKSTART.md).

This document complements [LOAN_AND_CONSENT_FLOW.md](LOAN_AND_CONSENT_FLOW.md) with **how Zowra earns** and how money moves after a borrower repays.

## Revenue streams

1. **Consent fee** — Paid once when the borrower signs the offer (STK `ZOWRA-{loan_id}`, amount `CONSENT_FEE_KES`). This is not loan principal or interest.

2. **Disbursement fee** — Retained from each **repayment** before sending the **net** amount to the lender via **M-Pesa B2C**. The fee is chosen from **configurable bands** (see env below).

## Borrower repayment flow (paybill in)

- Borrower pays to **your Lipa na M-Pesa shortcode** (same stack as STK/C2B).
- Account reference **`LOAN-{loan_id}`** routes the callback to `repay_loan` → ledger updates (`payments` row, `amount_repaid`, `balance`, loan may become `repaid`).
- **STK repayments** also persist **`CheckoutRequestID` → loan** in `stk_checkout_sessions` when Daraja returns it, so callbacks still route if **`AccountReference`** is missing from metadata (see [LOAN_AND_CONSENT_FLOW.md](LOAN_AND_CONSENT_FLOW.md) §5a).

## Lender payout (B2C out)

- Repayments land in the **business settlement account** tied to the paybill.
- A **disbursement job** is created per repayment payment (idempotent on `payment_id`).
- **Gross** = repayment amount; **fee** = band lookup on gross; **net** = gross − fee.
- **No B2C** is attempted if:
  - net ≤ 0, or
  - net &lt; `MIN_DISBURSEMENT_KES`, or
  - `MPESA_B2C_ENABLED` is off (job status `skipped`, reason `b2c_disabled`).
- When enabled and configured, the **worker** calls Daraja **B2C** to the **lender phone** on file (`Loan.lender_phone`).

If B2C is disabled or skipped, the **ledger repayment still stands**; funds remain in the business account until manual reconciliation or later enabling B2C.

## Worker

- In-process loop: `DISBURSEMENT_WORKER_INTERVAL_SEC` (set `0` in tests to disable).
- Processes `pending` jobs; marks `completed` / `failed` / `skipped` as appropriate.
- Endpoints for Daraja: `POST /mpesa/b2c/queue-timeout`, `POST /mpesa/b2c/result` (log + acknowledge; extend to update job rows from async results if needed).

## SMS (optional)

- With `AT_SMS_ENABLED=1`, borrowers and lenders receive SMS on **repayment recorded** and **disbursement completed** (when B2C succeeds).

## USSD menu 3 (Repay)

- Choosing pay full/partial **queues a repayment STK** to the borrower (same paybill path, `LOAN-{id}`), instead of only showing manual paybill text.

## Configuration (env)

| Variable | Purpose |
|----------|---------|
| `DISBURSEMENT_FEE_BANDS_JSON` | JSON array of `{ "min_kes", "max_kes", "fee_kes" }` (inclusive). Empty = built-in defaults. |
| `MIN_DISBURSEMENT_KES` | Minimum net KES before B2C runs (default `10`). |
| `DISBURSEMENT_WORKER_INTERVAL_SEC` | Background tick interval; `0` disables the in-app loop. |
| `MPESA_B2C_ENABLED` | `1` to run B2C from the worker. |
| `MPESA_B2C_URL` | Daraja B2C endpoint (sandbox default in code). |
| `MPESA_B2C_SECURITY_CREDENTIAL` | Encrypted initiator credential from Daraja. |
| `MPESA_B2C_QUEUE_TIMEOUT_URL` / `MPESA_B2C_RESULT_URL` | Override; default `BASE_URL` + `/mpesa/b2c/queue-timeout` and `/mpesa/b2c/result`. |
| `MPESA_B2C_COMMAND_ID` | Usually `BusinessPayment`. |
| `AT_SMS_ENABLED` | `1` to send Africa’s Talking SMS for repayment/disbursement notices. |

## Operational risk

If paybill credits the loan but **B2C fails**, the job is `failed` and the lender may not have received mobile money — use support playbooks (retry B2C, manual payout, or reconciliation).
