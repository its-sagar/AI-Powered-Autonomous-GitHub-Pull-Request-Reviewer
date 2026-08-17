"""
app/websocket/manager.py — WebSocket connection manager.
Manages active connections and broadcasts events by review_id.
"""
from __future__ import annotations

import asyncio
from collections import defaultdict

from fastapi import WebSocket

from app.utils.logging import get_logger
from app.websocket.events import WSEvent

logger = get_logger(__name__)


class WebSocketManager:
    """
    Manages WebSocket connections.
    Clients subscribe by review_id to receive live pipeline events.
    """

    def __init__(self) -> None:
        # Map: review_id -> list of active WebSocket connections
        self._connections: dict[str, list[WebSocket]] = defaultdict(list)

    async def connect(self, websocket: WebSocket, review_id: str) -> None:
        """Accept and register a WebSocket connection."""
        await websocket.accept()
        self._connections[review_id].append(websocket)
        logger.info("WebSocket connected", review_id=review_id)

    def disconnect(self, websocket: WebSocket, review_id: str) -> None:
        """Remove a disconnected WebSocket."""
        connections = self._connections.get(review_id, [])
        if websocket in connections:
            connections.remove(websocket)
        if not connections:
            self._connections.pop(review_id, None)
        logger.info("WebSocket disconnected", review_id=review_id)

    async def broadcast(self, review_id: str, event: WSEvent) -> None:
        """Broadcast an event to all connections subscribed to review_id."""
        connections = self._connections.get(review_id, [])
        if not connections:
            return

        message = event.model_dump_json()
        dead_connections: list[WebSocket] = []

        for ws in connections:
            try:
                await ws.send_text(message)
            except Exception as exc:
                logger.warning("Failed to send WS message", error=str(exc))
                dead_connections.append(ws)

        for ws in dead_connections:
            self.disconnect(ws, review_id)

    async def send_event(
        self,
        review_id: str,
        event_type: str,
        message: str,
        data: dict | None = None,
    ) -> None:
        """Convenience method to create and broadcast an event."""
        from app.websocket.events import WSEvent, WSEventType
        event = WSEvent(
            type=WSEventType(event_type),
            review_id=review_id,
            message=message,
            data=data,
        )
        await self.broadcast(review_id, event)


# Singleton instance
ws_manager = WebSocketManager()
