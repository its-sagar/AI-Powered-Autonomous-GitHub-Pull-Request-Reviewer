"""
app/websocket/events.py — WebSocket event types for live pipeline progress.
"""
from __future__ import annotations

from datetime import UTC, datetime
from enum import Enum
from typing import Any

from pydantic import BaseModel


class WSEventType(str, Enum):
    WEBHOOK_RECEIVED = "webhook_received"
    REPOSITORY_SYNCED = "repository_synced"
    GENERATING_EMBEDDINGS = "generating_embeddings"
    EMBEDDINGS_COMPLETE = "embeddings_complete"
    PLANNER_RUNNING = "planner_running"
    PLANNER_COMPLETE = "planner_complete"
    SECURITY_REVIEW_RUNNING = "security_review_running"
    BUG_REVIEW_RUNNING = "bug_review_running"
    PERFORMANCE_REVIEW_RUNNING = "performance_review_running"
    STYLE_REVIEW_RUNNING = "style_review_running"
    ARCHITECTURE_REVIEW_RUNNING = "architecture_review_running"
    REVIEW_COMPLETE = "review_complete"
    WAITING_FOR_APPROVAL = "waiting_for_approval"
    APPROVAL_RECEIVED = "approval_received"
    GENERATING_FIX = "generating_fix"
    FIX_GENERATED = "fix_generated"
    RUNNING_TESTS = "running_tests"
    TESTS_PASSED = "tests_passed"
    TESTS_FAILED = "tests_failed"
    CREATING_PULL_REQUEST = "creating_pull_request"
    PULL_REQUEST_CREATED = "pull_request_created"
    COMPLETED = "completed"
    ERROR = "error"


class WSEvent(BaseModel):
    """A WebSocket event sent to the frontend."""
    type: WSEventType
    review_id: str
    message: str
    data: dict[str, Any] | None = None
    timestamp: str = ""

    def model_post_init(self, __context: Any) -> None:
        if not self.timestamp:
            self.timestamp = datetime.now(UTC).isoformat()
