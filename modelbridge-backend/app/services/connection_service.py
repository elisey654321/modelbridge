from __future__ import annotations

from typing import Optional, List
from uuid import UUID, uuid4
from datetime import datetime
import random
import asyncio

from app.schemas.connection import (
    ConnectionStatusOut,
    HandshakeInfoOut,
    SessionInfoOut,
    PingResult,
)


class ConnectionService:
    """
    Интерфейс сервиса мониторинга подключений к MCP‑серверам.
    """
    async def list_statuses(self, only_active: bool = False) -> List[ConnectionStatusOut]:
        raise NotImplementedError

    async def get_status(self, server_id: UUID) -> Optional[ConnectionStatusOut]:
        raise NotImplementedError

    async def ping(self, server_id: UUID, timeout_ms: int) -> Optional[PingResult]:
        raise NotImplementedError

    async def handshake(self, server_id: UUID, timeout_ms: int) -> Optional[HandshakeInfoOut]:
        raise NotImplementedError

    async def list_sessions(self, server_id: UUID) -> Optional[List[SessionInfoOut]]:
        raise NotImplementedError

    async def close_session(self, server_id: UUID, session_id: UUID, force: bool) -> Optional[bool]:
        raise NotImplementedError

    async def reconnect(self, server_id: UUID) -> Optional[bool]:
        raise NotImplementedError


# ------------------------------
# In‑memory реализация для dev/test
# ------------------------------

class InMemoryConnectionService(ConnectionService):
    def __init__(self) -> None:
        self._statuses: dict[UUID, ConnectionStatusOut] = {}
        self._sessions: dict[UUID, list[SessionInfoOut]] = {}
        self._lock = asyncio.Lock()

        # Для примера сразу создадим один сервер в статусах
        sample_server_id = uuid4()
        self._statuses[sample_server_id] = ConnectionStatusOut(
            server_id=sample_server_id,
            name="Example MCP server",
            transport="http",
            active=True,
            last_error=None,
            last_latency_ms=123,
            updated_at=datetime.utcnow(),
        )
        self._sessions[sample_server_id] = [
            SessionInfoOut(
                session_id=uuid4(),
                server_id=sample_server_id,
                transport="http",
                remote_addr="127.0.0.1",
                created_at=datetime.utcnow(),
                last_activity_at=datetime.utcnow(),
                state="active",
            )
        ]

    async def list_statuses(self, only_active: bool = False) -> List[ConnectionStatusOut]:
        async with self._lock:
            if only_active:
                return [s for s in self._statuses.values() if s.active]
            return list(self._statuses.values())

    async def get_status(self, server_id: UUID) -> Optional[ConnectionStatusOut]:
        async with self._lock:
            return self._statuses.get(server_id)

    async def ping(self, server_id: UUID, timeout_ms: int) -> Optional[PingResult]:
        async with self._lock:
            if server_id not in self._statuses:
                return None
        # имитация проверки
        await asyncio.sleep(0.05)
        ok = random.choice([True, True, True, False])  # 75% success
        return PingResult(ok=ok, latency_ms=random.randint(50, 300) if ok else None,
                          error=None if ok else "Timeout")

    async def handshake(self, server_id: UUID, timeout_ms: int) -> Optional[HandshakeInfoOut]:
        async with self._lock:
            if server_id not in self._statuses:
                return None
        await asyncio.sleep(0.1)
        return HandshakeInfoOut(
            server_id=server_id,
            ok=True,
            protocol_version="1.0",
            server_name="Example MCP",
            server_version="0.1.0",
            transport="http",
            tools=["echo", "sum"],
            resources=["files", "memory"],
            prompts=["greeting"],
            details={"note": "This is a simulated handshake"},
        )

    async def list_sessions(self, server_id: UUID) -> Optional[List[SessionInfoOut]]:
        async with self._lock:
            return self._sessions.get(server_id)

    async def close_session(self, server_id: UUID, session_id: UUID, force: bool) -> Optional[bool]:
        async with self._lock:
            sessions = self._sessions.get(server_id)
            if not sessions:
                return None
            for s in sessions:
                if s.session_id == session_id:
                    s.state = "closed"
                    s.last_activity_at = datetime.utcnow()
                    return True
            return None

    async def reconnect(self, server_id: UUID) -> Optional[bool]:
        async with self._lock:
            if server_id not in self._statuses:
                return None
            self._statuses[server_id].active = True
            self._statuses[server_id].updated_at = datetime.utcnow()
            return True


# ------------------------------
# FastAPI dependency
# ------------------------------

_singleton_service: Optional[InMemoryConnectionService] = None


def get_connection_service() -> ConnectionService:
    global _singleton_service
    if _singleton_service is None:
        _singleton_service = InMemoryConnectionService()
    return _singleton_service
