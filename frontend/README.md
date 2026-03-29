# Zowra Credit — SvelteKit dashboard

Vite + Svelte 5 + Tailwind admin UI for the [Zowra Credit](../README.md) FastAPI backend. It calls **`/auth/signup`**, **`/auth/login`**, and **`/admin/*`** (dashboard KPIs, loans, users, payments).

**Full stack setup (Docker, database, env, default admin user):** [../QUICKSTART.md](../QUICKSTART.md)

---

## Requirements

| Requirement | Version / notes |
|-------------|------------------|
| **Node.js** | 20+ (matches Vite 7) |
| **npm** | 10+ |
| **Backend** | FastAPI on `http://localhost:8000` (or set `VITE_PUBLIC_API_URL`) |
| **PostgreSQL** | Running with migrations applied (see root `README.md`) |

---

## Quick setup

```bash
cd frontend
npm install
cp .env.example .env
# Edit .env: set VITE_ADMIN_API_TOKEN and optionally VITE_CLIENT_API_TOKEN to match the API .env
npm run dev
```

Open **http://localhost:5173/**

The API must allow this origin — `app/main.py` already includes `http://localhost:5173` in **CORS** `allow_origins`. If you use another port, add it to the backend CORS list.

---

## Environment variables (Vite)

Only variables prefixed with **`VITE_`** are exposed to the browser. Copy **[`.env.example`](.env.example)** → `.env` or `.env.local`.

| Variable | Required | Purpose |
|----------|----------|---------|
| **`VITE_PUBLIC_API_URL`** | No (defaults to `http://localhost:8000`) | FastAPI base URL |
| **`VITE_ADMIN_API_TOKEN`** | **Yes** for dashboard `/admin/*` | Must equal backend **`ADMIN_API_TOKEN`** → sent as `X-Admin-Token` |
| **`VITE_CLIENT_API_TOKEN`** | If API sets `CLIENT_API_TOKEN` | Sent as `X-Client-Token` on `/api/v1/*` and STK test routes |

**Important:** Admin routes use the **static admin API token**, not the JWT from login. The JWT is stored after login for future **`/auth/me`**-style calls; dashboard data comes from **`VITE_ADMIN_API_TOKEN`**.

---

## Connecting to the backend

1. Start API: `docker compose up -d` from repo root (or `uvicorn app.main:app` with `.env` loaded).
2. Ensure **`ADMIN_API_TOKEN`** in API `.env` matches **`VITE_ADMIN_API_TOKEN`** in `frontend/.env`.
3. If **`CLIENT_API_TOKEN`** is set on the API, set the same value in **`VITE_CLIENT_API_TOKEN`** (only needed for `/api/v1/*` from this app).
4. Run `npm run dev` and confirm the home page shows **ONLINE** (health check to `/health`).

### Auth API (already wired)

| Frontend | Backend |
|----------|---------|
| `POST /auth/signup` | Creates `User` (email, phone, hashed password), returns JWT |
| `POST /auth/login` | Returns JWT |
| `GET /admin/summary` etc. | Requires `X-Admin-Token` = `ADMIN_API_TOKEN` |

Phone on signup must be **unique** and match Kenya-style numbers expected by the API (`2547…`).

---

## Scripts

| Command | Description |
|---------|-------------|
| `npm run dev` | Dev server (Vite, HMR) |
| `npm run build` | Production build |
| `npm run preview` | Preview production build |
| `npm run check` | `svelte-check` + TypeScript |

---

## Troubleshooting

| Issue | Fix |
|-------|-----|
| CORS errors | Add your dev origin to `CORSMiddleware` in `app/main.py` |
| 401 on dashboard | Set `VITE_ADMIN_API_TOKEN` = backend `ADMIN_API_TOKEN` |
| API connection refused | Start backend; check `VITE_PUBLIC_API_URL` |
| `a11y_label_has_associated_control` | Labels wrap inputs (or use `for`/`id`); see login/signup |
| **`transport was disconnected` / `fetchModule` / 500 on `/login`** | Vite restarted mid-request (often **many `.env` saves in a few seconds**). **Stop** `npm run dev`, wait 2s, start again. Batch edits to `frontend/.env` in one save. |
| **`[404] GET /favicon.ico`** | Handled: `src/routes/favicon.ico/+server.ts` redirects to `/favicon.svg` |
| **Chrome `devtools.json`** | Harmless; optional `static/.well-known/appspecific/com.chrome.devtools.json` quiets some requests |

---

## Security

- **Never commit** `.env` or files containing real tokens (e.g. migrate off `EXPO_PUBLIC_API_KEY` if used — prefer `frontend/.env`).
- Rotate tokens if they were ever committed.

---

## Tech stack

- SvelteKit 2, Svelte 5, TypeScript  
- Vite 7, Tailwind CSS 4  
- `@tailwindcss/forms`
