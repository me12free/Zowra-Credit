# Tester setup: Africa’s Talking (AT) + Safaricom Daraja

This guide is for **anyone testing Zowra end-to-end**: USSD (Africa’s Talking) and M-Pesa (Safaricom Daraja). Complete **local API + database + env** first: **[QUICKSTART.md](../QUICKSTART.md)**. Generate app tokens with **`python3 scripts/generate_secrets.py`** and copy values into **`.env`** — see **[SECRETS_SETUP.md](../SECRETS_SETUP.md)**.

**You will need:**

1. A **public HTTPS URL** for webhooks (e.g. **ngrok**, Cloudflare Tunnel, or a deployed host). Daraja and AT must reach your API; `http://localhost:8000` alone is not enough for callbacks.
2. An **Africa’s Talking** account (sandbox is enough to start).
3. A **Safaricom Developer / Daraja** account and a **sandbox app** with M-Pesa credentials.

---

## Part A — Public URL (required for callbacks)

1. Run Zowra API (Docker or `uvicorn`) so it listens on port **8000** (or your chosen port).
2. Expose it with HTTPS, for example:

   ```bash
   ngrok http 8000
   ```

3. Copy the **https://** forwarding URL (e.g. `https://abc123.ngrok-free.app`).
4. Set in **`.env`**:

   ```env
   BASE_URL=https://abc123.ngrok-free.app
   ```

   Daraja and AT will call:

   - **USSD:** `POST {BASE_URL}/ussd`
   - **STK result:** `POST {BASE_URL}/mpesa/stk/callback` (must match `MPESA_CALLBACK_PATH`, default `/mpesa/stk/callback`)
   - **C2B:** `{BASE_URL}/mpesa/c2b/validation` and `{BASE_URL}/mpesa/c2b/confirmation`

5. **Restart the API** after changing `BASE_URL`.

If the tunnel URL changes, update `BASE_URL` and any URLs registered in AT/Daraja dashboards.

---

## Part B — Africa’s Talking (USSD + SMS)

Official docs hub: **[developers.africastalking.com](https://developers.africastalking.com/)** (USSD, SMS, REST).

### B1. Create an account

1. Go to **[africastalking.com](https://africastalking.com/)** → sign up / log in.
2. Use the **sandbox** while learning (no real SMS charges; sandbox rules apply).

### B2. API key and username

1. Open the **Dashboard** (or **Settings** / **API** section — labels may vary by UI version).
2. Find **API Key** — copy it into **`.env`**:

   ```env
   AT_API_KEY=<paste your API key>
   ```

3. Set **username**:

   - **Sandbox:** often `sandbox` (matches AT sandbox API base URL).
   - **Production:** your **registered AT username** (not sandbox).

   ```env
   AT_USERNAME=sandbox
   ```

4. Optional: force sandbox SMS API URL:

   ```env
   AT_SMS_SANDBOX=1
   ```

   (If unset, sandbox URL is often used when `AT_USERNAME` is `sandbox`.)

### B3. USSD service and callback URL

1. In the AT dashboard, open **USSD** (or **Services** → USSD).
2. **Create** a USSD service (or use the sandbox USSD channel if offered).
3. Set **Callback URL** to:

   ```text
   https://<your-public-host>/ussd
   ```

   Example: `https://abc123.ngrok-free.app/ussd`

   The Zowra API implements **`POST /ussd`** and expects form fields such as `sessionId`, `serviceCode`, `phoneNumber`, `text` (see **[USSD_DARAJA_E2E_INTEGRATION_GUIDE.md](../USSD_DARAJA_E2E_INTEGRATION_GUIDE.md)** §4).

4. Note your **service code** (e.g. `*384*100#` style — AT assigns or you configure per product).

### B4. Simulating USSD from Africa’s Talking

Options depend on your AT dashboard version:

- **Sandbox / simulator:** Many accounts expose a **Simulator** or **USSD Sandbox** where you dial a test code and AT **POSTs** to your callback URL. Use a **sandbox test phone** in **Kenya format** `2547XXXXXXXX`.
- **Manual HTTP test:** You can POST to your own `/ussd` with `curl` using the same field names AT sends (see integration guide) to verify the API without AT first.

If simulation fails, check AT **logs** / **delivery reports** for failed callbacks and confirm your tunnel URL is **HTTPS** and reachable.

### B5. SMS (optional for Zowra)

If you enable SMS notices in Zowra (`AT_SMS_ENABLED=1`), ensure **SMS** is enabled on your AT app and sender ID rules are satisfied. Sandbox SMS may only reach **verified test numbers**.

---

## Part C — Safaricom Daraja (M-Pesa STK / C2B / B2C)

Official portal: **[developer.safaricom.co.ke](https://developer.safaricom.co.ke/)**.

### C1. Create a developer account

1. Register at **developer.safaricom.co.ke**.
2. Log in and open **My Apps** (or equivalent).

### C2. Create a sandbox app

1. **Add a new app** (sandbox).
2. Subscribe the app to the APIs you need, at minimum:

   - **Lipa Na M-Pesa Online** (STK Push) — for consent and repayment STK.
   - **M-Pesa Sandbox** (OAuth) — to get access tokens.

   Optionally add **C2B**, **B2C** if you test paybill/B2C flows.

3. Open the app’s **Keys** / **Credentials** tab and copy:

   - **Consumer Key**
   - **Consumer Secret**

   Put in **`.env`**:

   ```env
   MPESA_CONSUMER_KEY=...
   MPESA_CONSUMER_SECRET=...
   ```

### C3. Sandbox shortcode, passkey, initiator (STK)

1. In the Daraja **sandbox** documentation or **test credentials** section, find:

   - **Business shortcode** (sandbox often uses a well-known test shortcode — e.g. **174379** in many samples; **always confirm in your Daraja app / docs**).
   - **Lipa Na M-Pesa Online passkey** (sandbox test passkey).
   - **Initiator name / password** if you use B2C or certain admin flows.

2. Set in **`.env`** (adjust to Daraja’s current sandbox values):

   ```env
   MPESA_SHORTCODE=174379
   MPESA_PASSKEY=<sandbox passkey from Daraja docs / app>
   MPESA_INITIATOR_NAME=testapi
   MPESA_INITIATOR_PASSWORD=<if required by your product>
   ```

3. **Never** set `MPESA_DEBUG_LOG_CREDENTIALS=1` in production; it logs secrets.

### C4. Register callback URLs in Daraja

In the Daraja portal, **register** the same public URLs Zowra uses (must match `BASE_URL` + paths):

| Purpose | Example URL |
|--------|----------------|
| STK callback | `https://<host>/mpesa/stk/callback` |
| C2B Validation | `https://<host>/mpesa/c2b/validation` |
| C2B Confirmation | `https://<host>/mpesa/c2b/confirmation` |

Paths must match **`MPESA_CALLBACK_PATH`** and C2B path env vars in **`.env`** (defaults are under `/mpesa/...`).

### C5. OAuth and testing

- Daraja STK calls use **OAuth** client credentials (`consumer key` + `consumer secret`); Zowra’s backend handles token fetch — you only need the keys in `.env`.
- Use **sandbox test phone numbers** listed in Daraja documentation (Kenya format `2547…`).
- Sandbox **PIN** / **test credentials** follow Safaricom’s current sandbox guide (may change — follow the portal help).

### C6. Simulate payments without a real phone (optional)

Zowra exposes helpers (when configured) such as **`POST /mpesa/simulate`** for development — see **[USSD_DARAJA_E2E_INTEGRATION_GUIDE.md](../USSD_DARAJA_E2E_INTEGRATION_GUIDE.md)** §7 and OpenAPI **`/docs`**.

---

## Part D — Zowra secrets (API tokens)

1. From repo root:

   ```bash
   python3 scripts/generate_secrets.py
   ```

2. Copy the printed **`JWT_SECRET_KEY`**, **`ADMIN_API_TOKEN`**, **`CLIENT_API_TOKEN`**, etc., into **`.env`** as described in **[SECRETS_SETUP.md](../SECRETS_SETUP.md)**.
3. For the SvelteKit app, mirror **`ADMIN_API_TOKEN`** → **`VITE_ADMIN_API_TOKEN`** in **`frontend/.env`**.

---

## Part E — Verification checklist

| Step | Check |
|------|--------|
| API up | `GET {BASE_URL}/health` returns `200` |
| USSD reachable | AT simulator or `curl` POST to `{BASE_URL}/ussd` returns `CON`/`END` text |
| Daraja STK | Initiate STK from Zowra or Daraja test tool; callback hits `/mpesa/stk/callback` |
| Env | No typos in `MPESA_*`, `AT_*`, `BASE_URL` (HTTPS, no trailing slash issues) |
| Logs | API logs show USSD lines and/or Daraja callback handling |

---

## Further reading

| Document | Content |
|----------|---------|
| [QUICKSTART.md](../QUICKSTART.md) | Docker, Postgres, frontend, seeded admin |
| [SECRETS_SETUP.md](../SECRETS_SETUP.md) | Token generation |
| [USSD_DARAJA_E2E_INTEGRATION_GUIDE.md](../USSD_DARAJA_E2E_INTEGRATION_GUIDE.md) | Endpoint details, payloads, E2E script |
| [docs/LOAN_AND_CONSENT_FLOW.md](LOAN_AND_CONSENT_FLOW.md) | USSD menus and loan state |

---

_Africa’s Talking and Safaricom UIs and sandbox rules change over time; always confirm field names and test numbers in their official dashboards and documentation._
