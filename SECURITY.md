# Security

Security is a core part of Zowra Credit.

## 1. Environment Variables

Store secrets securely:

- M-Pesa API keys
- Africa's Talking API key
- Database credentials

Never hardcode credentials in source code.

## 2. HTTPS Only

Use HTTPS for:

- USSD callback endpoint
- M-Pesa webhooks
- API endpoints

## 3. Webhook Validation

M-Pesa webhooks must be validated:

- Verify source authenticity when possible
- Validate payload structure and required fields
- Reject malformed or unknown requests

## 4. Input Validation

- Sanitize all USSD inputs
- Validate phone numbers
- Validate amounts

## 5. Authentication

- Use phone number as user identity
- Optionally enforce OTP verification for stronger trust
- Prevent spoofing via provider-level controls

### Web dashboard (SvelteKit)

- **JWT** (`HS256`): signed with **`JWT_SECRET_KEY`** (backend only). Returned by **`POST /auth/login`** and **`POST /auth/signup`**; stored client-side for **`Authorization: Bearer`** on **`/auth/me`** and similar routes.
- **Admin JSON routes** (`GET /admin/*`): use static **`ADMIN_API_TOKEN`** as **`X-Admin-Token`** (frontend: **`VITE_ADMIN_API_TOKEN`**). This is separate from the user JWT.
- **Optional default admin:** the API may seed one **`users`** row with **`role=admin`** when **`SEED_DEFAULT_ADMIN`** is on—change **`DEFAULT_ADMIN_PASSWORD`** immediately in any shared or production environment. See **QUICKSTART.md**.

## 6. Database Security

- Use ORM parameterization to prevent SQL injection
- Restrict DB access with least privilege users
- Encrypt sensitive fields when required by policy

## 7. Rate Limiting

- Prevent USSD abuse
- Limit repeated requests from the same source

## 8. Logging and Monitoring

- Log all credit and repayment events
- Log failed requests with safe error context
- Monitor suspicious activity patterns

## 9. Error Handling

- Do not expose internal stack traces to clients
- Return safe, user-friendly error messages

## 10. Payment Integrity

- Verify M-Pesa transaction IDs
- Never trust client-side payment claims
- Match each payment to the correct loan before updating ledger

## Security Principle

Trust only verified payments, not user input.
