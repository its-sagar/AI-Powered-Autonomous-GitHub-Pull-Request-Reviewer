"""
app/services/notification_service.py — Multi-channel notification service.
Sends WebSocket events and can be extended for Slack/Teams.
"""
from __future__ import annotations

from app.utils.logging import get_logger
from app.websocket.manager import ws_manager

logger = get_logger(__name__)


class NotificationService:
    """Multi-channel notification service."""

    async def notify_review_completed(self, review_id: str, total_findings: int) -> None:
        """Notify that a review is complete and waiting for approval."""
        message = f"Review complete. Found {total_findings} issues. Waiting for approval to generate fixes."
        await ws_manager.send_event(review_id, "waiting_for_approval", message)
        self._notify_slack(message)

    async def notify_tests_completed(self, review_id: str, passed: bool) -> None:
        """Notify that tests have finished."""
        status = "passed" if passed else "failed"
        message = f"Tests {status}. Waiting for approval to create PR."
        await ws_manager.send_event(review_id, "waiting_for_approval", message)
        self._notify_slack(message)

    def _notify_slack(self, message: str) -> None:
        """Stub for Slack notifications."""
        # TODO: Implement Slack webhook logic
        logger.debug("Slack notification stub", message=message)

    def _notify_teams(self, message: str) -> None:
        """Stub for MS Teams notifications."""
        # TODO: Implement MS Teams webhook logic
        logger.debug("Teams notification stub", message=message)
