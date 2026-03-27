# Features and Flows

Zowra Credit supports informal financial groups broadly (farmer cooperatives, chamas, and community groups), with the current demo flow centered on farmer credit.

## 1. Credit Creation

### Flow

- Lender dials USSD
- Selects "Create Credit"
- Inputs borrower phone number
- Inputs amount
- Confirms request

### Outcome

- Loan is created with `status = "pending"`

## 2. Credit Confirmation (Digital Signature)

### Flow

- Borrower sends KES 1 via M-Pesa
- System receives webhook
- System matches transaction phone number to pending loan

### Outcome

- Loan status changes to `confirmed`
- Agreement becomes valid

## 3. View Loans

### Flow

- User selects "View My Loans"
- System fetches loans by phone number

### Output

- Loan amount
- Loan status
- Outstanding balance

## 4. Repayment

### Flow

- User selects "Repay Loan"
- Chooses loan
- Enters amount
- STK Push can be triggered or user can pay manually

### Outcome

- Payment is recorded
- Loan balance is updated
- Loan is marked `repaid` when outstanding balance reaches zero

## 5. Ledger Tracking

Each loan tracks:

- Total amount
- Amount repaid
- Remaining balance
- Status

## USSD Menu

Welcome menu:

1. Create Credit
2. View My Loans
3. Repay Loan

## Status Flow

`pending -> confirmed -> repaid`
