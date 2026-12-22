import asyncio
import json
from typing import Any, Dict, Optional, Set

from fastapi import WebSocket

from app.core.logging import get_logger

logger = get_logger(__name__)


class WebSocketManager:
    """Manages active WebSocket dashboard subscribers with thread-safe broadcast."""

    def __init__(self) -> None:
        self._connections: Set[WebSocket] = set()
        self._loop: Optional[asyncio.AbstractEventLoop] = None

    def set_event_loop(self, loop: asyncio.AbstractEventLoop) -> None:
        self._loop = loop

    async def connect(self, websocket: WebSocket) -> None:
        await websocket.accept()
        self._connections.add(websocket)
        logger.info("WebSocket client connected", extra={"extra_data": {"clients": len(self._connections)}})

    def disconnect(self, websocket: WebSocket) -> None:
        self._connections.discard(websocket)
        logger.info("WebSocket client disconnected", extra={"extra_data": {"clients": len(self._connections)}})

    async def broadcast_json(self, message: Dict[str, Any]) -> None:
        if not self._connections:
            return
        payload = json.dumps(message, default=str)
        dead: Set[WebSocket] = set()
        for ws in list(self._connections):
            try:
                await ws.send_text(payload)
            except Exception:
                dead.add(ws)
        for ws in dead:
            self._connections.discard(ws)

    def broadcast_from_thread(self, message: Dict[str, Any]) -> None:
        if self._loop and self._loop.is_running() and self._connections:
            asyncio.run_coroutine_threadsafe(self.broadcast_json(message), self._loop)

    @property
    def active_count(self) -> int:
        return len(self._connections)


ws_manager = WebSocketManager()
