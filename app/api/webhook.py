"""
app/api/webhook.py — GitHub webhook receiver endpoint.

POST /webhook — receives GitHub webhook events, validates HMAC signature,
stores event in DB, enqueues background processing.
"""
from __future__ import annotations

import json

from fastapi import APIRouter, BackgroundTasks, Header, HTTPException, Request, status

from app.services.webhook_service import WebhookService
from app.utils.logging import get_logger
from app.utils.security import verify_github_signature

router = APIRouter(prefix="/webhook", tags=["Webhook"])
logger = get_logger(__name__)


@router.post("", status_code=status.HTTP_202_ACCEPTED)
async def receive_webhook(
    request: Request,
    background_tasks: BackgroundTasks,
    x_hub_signature_256: str | None = Header(default=None, alias="X-Hub-Signature-256"),
    x_github_event: str | None = Header(default=None, alias="X-GitHub-Event"),
    x_github_delivery: str | None = Header(default=None, alias="X-GitHub-Delivery"),
) -> dict:
    """
    Receive and validate a GitHub webhook event.

    Validates the HMAC-SHA256 signature, then enqueues the event
    for asynchronous processing by the review pipeline.
    """
    body = await request.body()

    # ── Signature Verification ──────────────────────────────
    if not verify_github_signature(body, x_hub_signature_256):
        logger.error(
            "Webhook signature verification failed",
            delivery=x_github_delivery,
            event=x_github_event,
        )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid webhook signature",
        )

    logger.info(
        "Webhook received",
        event=x_github_event,
        delivery=x_github_delivery,
    )

    try:
        payload = json.loads(body)
    except json.JSONDecodeError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid JSON payload: {exc}",
        )

    # Only process pull_request events
    if x_github_event not in ("pull_request", "ping"):
        logger.info("Ignoring non-PR event", event=x_github_event)
        return {"status": "ignored", "event": x_github_event}

    if x_github_event == "ping":
        return {"status": "pong", "zen": payload.get("zen", "")}

    # Enqueue background processing
    service = WebhookService()
    background_tasks.add_task(service.process_webhook, payload, x_github_event, x_github_delivery)

    return {
        "status": "accepted",
        "delivery": x_github_delivery,
        "event": x_github_event,
    }
