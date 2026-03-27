# TODO and End-to-End Flow

## Phase 1: Setup

- [x] Setup FastAPI project
- [x] Setup PostgreSQL database configuration
- [x] Setup environment variables
- [x] Setup Africa's Talking integration points
- [x] Configure USSD callback endpoint

## Phase 2: USSD Implementation

- [x] Build USSD menu
- [x] Handle session state
- [x] Implement input parsing
- [x] Add USSD flow validation

## Phase 3: Core Backend Logic

- [x] Create user model
- [x] Create loan model
- [x] Create payment model
- [x] Implement loan creation logic
- [x] Implement loan status updates

## Phase 4: M-Pesa Integration

- [x] Setup Daraja API credentials mapping
- [x] Implement STK Push helper
- [x] Implement webhook endpoint
- [x] Parse and validate M-Pesa payloads

## Phase 5: Webhook Handling

- [x] Receive payment notifications
- [x] Match phone to loan
- [x] Update loan status
- [x] Record payment

## Phase 6: Testing

- [x] Test health endpoint
- [x] Test USSD menu progression
- [x] Validate loan lifecycle with webhook simulation

## Phase 7: Demo Preparation

- [x] Prepare demo script in README
- [x] Ensure all major flows are documented

## End-to-End Flow

1. Lender creates credit.
2. Loan is stored as `pending`.
3. Borrower sends KES 1 for agreement confirmation.
4. Webhook confirms the loan.
5. Loan becomes `confirmed`.
6. Borrower repays in one or more payments.
7. System updates balance after each payment.
8. Loan is marked as `repaid` when fully settled.
