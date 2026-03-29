# Zowra Credit — documentation

Start with the root [**README.md**](../README.md) (problem, solution, team, demo links) and [**QUICKSTART.md**](../QUICKSTART.md) for **API + PostgreSQL + SvelteKit** in one flow (including the **seeded default admin** for web login).

**Testing USSD + M-Pesa:** [**TESTER_SETUP_AT_AND_DARAJA.md**](TESTER_SETUP_AT_AND_DARAJA.md) — Africa’s Talking (API key, USSD callback, simulation), Safaricom Daraja (sandbox app, consumer key/secret, passkey, shortcode), ngrok, and **`.env`** mapping.

The **web dashboard** lives in [**frontend/**](../frontend/) (Vite / Svelte 5 / Tailwind). It uses **`/auth/login`** (JWT) for session and **`VITE_ADMIN_API_TOKEN`** for **`/admin/*`** JSON routes—see [**frontend/README.md**](../frontend/README.md) and [**FRONTEND_DASHBOARD_GUIDE.md**](../FRONTEND_DASHBOARD_GUIDE.md).

## Core product & money flows

| Document | Description |
|----------|-------------|
| [**LOAN_AND_CONSENT_FLOW.md**](LOAN_AND_CONSENT_FLOW.md) | USSD menus, lender/borrower journey, consent vs repayment, STK routing, state machine. |
| [**FEES_AND_SETTLEMENT.md**](FEES_AND_SETTLEMENT.md) | Consent fee vs loan, disbursement fee bands, B2C to lenders, background worker, optional SMS. |

## Integration & operations

| Document | Description |
|----------|-------------|
| [**TESTER_SETUP_AT_AND_DARAJA.md**](TESTER_SETUP_AT_AND_DARAJA.md) | **Step-by-step for testers:** AT account & API key, USSD callback & simulation, Daraja sandbox & credentials, ngrok, env mapping. |
| [**../USSD_DARAJA_E2E_INTEGRATION_GUIDE.md**](../USSD_DARAJA_E2E_INTEGRATION_GUIDE.md) | Africa’s Talking USSD + Safaricom Daraja endpoints, callback URLs, E2E script. |
| [**../FRONTEND_DASHBOARD_GUIDE.md**](../FRONTEND_DASHBOARD_GUIDE.md) | Dashboard requirements + API mapping (implemented UI: `frontend/`). |
| [**../SECURITY.md**](../SECURITY.md) | Tokens (`CLIENT_API_TOKEN`, `ADMIN_API_TOKEN`, JWT), webhooks. |
| [**../SECRETS_SETUP.md**](../SECRETS_SETUP.md) | Generating secrets locally. |
| [**../FEATURES_AND_FLOWS.md**](../FEATURES_AND_FLOWS.md) | Feature overview (may overlap README). |
## Screenshots (for README / pitch)

Place images in [**screenshots/**](screenshots/README.md) and reference them from the main README.

## Environment

All variables are documented in the repository **[`.env.example`](../.env.example)** (copy to `.env`). **Seed admin** and **JWT** keys are documented there. Frontend: **`frontend/.env.example`**.
