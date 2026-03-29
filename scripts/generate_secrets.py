import secrets


def token(size: int = 48) -> str:
    return secrets.token_urlsafe(size)


def main() -> None:
    admin_token = token(32)
    jwt_secret = token(48)
    webhook_token = token(32)
    client_token = token(32)

    print("# --- Root `.env` (FastAPI / docker compose `env_file`) — copy key=value lines below ---")
    print(f"ADMIN_API_TOKEN={admin_token}")
    print(f"JWT_SECRET_KEY={jwt_secret}")
    print(f"MPESA_WEBHOOK_TOKEN={webhook_token}")
    print(f"CLIENT_API_TOKEN={client_token}")
    print()
    print("# --- Where each value goes ---")
    print("#")
    print("# JWT_SECRET_KEY")
    print("#   • Backend ONLY (root `.env` or Docker `env_file`).")
    print("#   • Used to sign and verify user JWTs for /auth/login, /auth/signup, /auth/me.")
    print("#   • Do NOT add to frontend .env — the app never needs the signing secret.")
    print("#   • After login, the browser stores only the issued access_token (localStorage), not this key.")
    print("#   • Must differ from ADMIN_API_TOKEN and CLIENT_API_TOKEN.")
    print("#")
    print("# ADMIN_API_TOKEN")
    print("#   • Backend `.env` AND frontend `.env` / `.env.local` as VITE_ADMIN_API_TOKEN")
    print("#     (for GET /admin/* in the web dashboard).")
    print("#")
    print("# CLIENT_API_TOKEN")
    print("#   • Backend `.env` AND frontend as VITE_CLIENT_API_TOKEN")
    print("#     (for /api/v1/* and POST /mpesa/stk-push, /mpesa/simulate when enforced).")
    print("#")
    print("# MPESA_WEBHOOK_TOKEN")
    print("#   • Backend `.env` only (custom POST /mpesa/webhook header).")
    print()
    print("# --- Optional: paste into frontend `.env` (frontend/ folder) ---")
    print(f"VITE_ADMIN_API_TOKEN={admin_token}")
    print(f"VITE_CLIENT_API_TOKEN={client_token}")
    print()
    print("# Frontend also needs (set manually):")
    print("#   VITE_PUBLIC_API_URL=http://localhost:8000")
    print()
    print("# Default web admin user is NOT generated here — API seeds from .env at startup")
    print("# (DEFAULT_ADMIN_EMAIL, DEFAULT_ADMIN_PASSWORD, SEED_DEFAULT_ADMIN). See QUICKSTART.md; token roles: docs/REFERENCE.md §6.")
    print()


if __name__ == "__main__":
    main()
