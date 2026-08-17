"""
app/api/ws.py — WebSocket endpoint for live review progress.

WS /ws/{review_id} — subscribe to live events for a review pipeline.
"""
from __future__ import annotations

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.websocket.manager import ws_manager

router = APIRouter(tags=["WebSocket"])


@router.websocket("/ws/{review_id}")
async def websocket_endpoint(websocket: WebSocket, review_id: str) -> None:
    """
    WebSocket connection for live review pipeline events.

    Connect to receive real-time progress updates for a specific review.
    Events follow the WSEvent schema.

    Example client usage:
        const ws = new WebSocket(`ws://localhost:8000/ws/${reviewId}`);
        ws.onmessage = (event) => {
          const data = JSON.parse(event.data);
          console.log(data.type, data.message);
        };
    """
    await ws_manager.connect(websocket, review_id)
    try:
        # Keep connection alive, client can send ping messages
        while True:
            data = await websocket.receive_text()
            if data == "ping":
                await websocket.send_text("pong")
    except WebSocketDisconnect:
        ws_manager.disconnect(websocket, review_id)
