from fastapi import Request
import secrets

from app.config import settings


def is_safe_content_type(request: Request) -> bool:
    content_type = request.headers.get("content-type", "")
    return "application/json" in content_type.lower()


def has_required_json_fields(payload: dict, required_fields: list[str]) -> bool:
    return all(field in payload and payload.get(field) not in (None, "") for field in required_fields)


def is_valid_webhook_token(request: Request) -> bool:
    configured = settings.mpesa_webhook_token.strip()
    if not configured:
        return True

    candidate = (
        request.headers.get("x-zowra-webhook-token")
        or request.headers.get("x-webhook-token")
        or ""
    ).strip()
    return secrets.compare_digest(candidate, configured)


def is_admin_token_valid(token: str) -> bool:
    return secrets.compare_digest(token.strip(), settings.admin_api_token.strip())
