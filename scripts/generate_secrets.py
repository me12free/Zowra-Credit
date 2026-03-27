import argparse
import secrets


def token(size: int = 48) -> str:
    return secrets.token_urlsafe(size)


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate secure .env values for Zowra Credit.")
    parser.add_argument(
        "--base-url",
        default="https://your-ngrok-url",
        help="Public HTTPS URL for callbacks (ngrok URL).",
    )
    parser.add_argument(
        "--database-url",
        default="postgresql+psycopg2://postgres:postgres@localhost:5432/zowra_credit",
        help="PostgreSQL connection URL.",
    )
    args = parser.parse_args()

    admin_token = token(32)
    webhook_token = token(32)

    print(f"ADMIN_API_TOKEN={admin_token}")
    print(f"MPESA_WEBHOOK_TOKEN={webhook_token}")


if __name__ == "__main__":
    main()
