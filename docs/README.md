# Zowra Credit — documentation

Start with the root [**README.md**](../README.md) (problem, solution, setup, team, demo links).

## Core product & money flows

| Document | Description |
|----------|-------------|
| [**LOAN_AND_CONSENT_FLOW.md**](LOAN_AND_CONSENT_FLOW.md) | USSD menus, lender/borrower journey, consent vs repayment, STK routing, state machine. |
| [**FEES_AND_SETTLEMENT.md**](FEES_AND_SETTLEMENT.md) | Consent fee vs loan, disbursement fee bands, B2C to lenders, background worker, optional SMS. |

## Integration & operations

| Document | Description |
|----------|-------------|
| [**../USSD_DARAJA_E2E_INTEGRATION_GUIDE.md**](../USSD_DARAJA_E2E_INTEGRATION_GUIDE.md) | Africa’s Talking USSD + Safaricom Daraja endpoints, callback URLs, testing. |
| [**../FRONTEND_DASHBOARD_GUIDE.md**](../FRONTEND_DASHBOARD_GUIDE.md) | Static portal and JSON APIs for dashboards. |
| [**../SECURITY.md**](../SECURITY.md) | Tokens (`CLIENT_API_TOKEN`, `ADMIN_API_TOKEN`, webhooks). |
| [**../SECRETS_SETUP.md**](../SECRETS_SETUP.md) | Generating secrets locally. |
| [**../FEATURES_AND_FLOWS.md**](../FEATURES_AND_FLOWS.md) | Feature overview (may overlap README). |
| [**../TODO_AND_E2E_FLOW.md**](../TODO_AND_E2E_FLOW.md) | E2E notes / backlog. |

## Screenshots (for README / pitch)

Place images in [**screenshots/**](screenshots/README.md) and reference them from the main README.

## Environment

All variables are documented in the repository **[`.env.example`](../.env.example)** (copy to `.env`).
