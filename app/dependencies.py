import secrets

from fastapi import HTTPException, Request

from app.config import settings


def require_client_token(request: Request) -> None:
    """Require X-Client-Token or Authorization: Bearer for frontend/mobile API access."""
    configured = settings.client_api_token.strip()
    if not configured:
        return
    header = (request.headers.get("x-client-token") or "").strip()
    auth = request.headers.get("authorization") or ""
    token = header
    if auth.lower().startswith("bearer "):
        token = auth[7:].strip()
    if not token or not secrets.compare_digest(token, configured):
        raise HTTPException(status_code=401, detail="Invalid or missing client API token")
