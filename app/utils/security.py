"""
app/utils/security.py — GitHub webhook signature verification and
other security utilities.
"""
from __future__ import annotations

import hashlib
import hmac
import secrets

from app.config import get_settings
from app.utils.logging import get_logger

logger = get_logger(__name__)


def verify_github_signature(payload_body: bytes, signature_header: str | None) -> bool:
    """
    Verify that the incoming webhook payload was signed by GitHub using
    the configured webhook secret (HMAC-SHA256).

    Args:
        payload_body: Raw request body bytes.
        signature_header: Value of the X-Hub-Signature-256 header.

    Returns:
        True if the signature is valid, False otherwise.
    """
    settings = get_settings()

    if not settings.github_webhook_secret:
        logger.warning("github_webhook_secret not configured — skipping signature verification")
        return True  # Allow in dev if secret not set

    if signature_header is None:
        logger.error("Missing X-Hub-Signature-256 header")
        return False

    if not signature_header.startswith("sha256="):
        logger.error("Invalid signature format", header=signature_header[:20])
        return False

    expected_signature = (
        "sha256="
        + hmac.new(
            key=settings.github_webhook_secret.encode("utf-8"),
            msg=payload_body,
            digestmod=hashlib.sha256,
        ).hexdigest()
    )

    return secrets.compare_digest(expected_signature, signature_header)


def generate_secure_token(length: int = 32) -> str:
    """Generate a cryptographically secure random token."""
    return secrets.token_urlsafe(length)
