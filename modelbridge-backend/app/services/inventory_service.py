from __future__ import annotations

from typing import Optional, Tuple, List, Dict
from uuid import UUID, uuid4
from datetime import datetime
import asyncio
import random

from app.schemas.server import ServerCreate, ServerUpdate, ServerOut, TransportConfig


class InventoryService:
    """
    Интерфейс реестра MCP‑серверов (инвентарь).
    """
    async def list_servers(
        self,
        query: Optional[str],
        transport: Optional[str],
        limit: int,
        offset: int,
    ) -> Tuple[List[ServerOut], int]:
        raise NotImplementedError

    async def create_server(self, payload: ServerCreate) -> ServerOut:
        raise NotImplementedError

    async def get_server(self, server_id: UUID) -> Optional[ServerOut]:
        raise NotImplementedError

    async def update_server(self, server_id: UUID, payload: ServerUpdate) -> Optional[ServerOut]:
        raise NotImplementedError

    async def patch_server(self, server_id: UUID, payload: ServerUpdate) -> Optional[ServerOut]:
        raise NotImplementedError

    async def delete_server(self, server_id: UUID) -> bool:
        raise NotImplementedError

    async def handshake(self, server_id: UUID):
        """
        Возвращает простую структуру с ок/деталями (для примера).
        """
        raise NotImplementedError

    async def ping(self, server_id: UUID) -> Optional[bool]:
        raise NotImplementedError


# ------------------------------
# In-memory реализация для dev/test
# ------------------------------

class _HandshakeResult:
    def __init__(self, ok: bool, details: Dict):
        self.ok = ok
        self.details = details


class InMemoryInventoryService(InventoryService):
    def __init__(self) -> None:
        self._items: Dict[UUID, ServerOut] = {}
        self._lock = asyncio.Lock()

        # Загрузим один пример сервера
        demo_id = uuid4()
        now = datetime.utcnow()
        self._items[demo_id] = ServerOut(
            id=demo_id,
            name="Demo MCP Server",
            description="Example server for development",
            transport="http",
            url="http://localhost:8080",
            config=TransportConfig(timeout_ms=5_000, health_path="/health"),
            enabled=True,
            tags=["demo", "local"],
            created_at=now,
            updated_at=now,
        )

    async def list_servers(
        self,
        query: Optional[str],
        transport: Optional[str],
        limit: int,
        offset: int,
    ) -> Tuple[List[ServerOut], int]:
        async with self._lock:
            items = list(self._items.values())

            if query:
                q = query.lower()
                items = [
                    s for s in items
                    if (q in s.name.lower())
                    or (s.description and q in s.description.lower())
                    or (s.url and q in str(s.url).lower())
                ]

            if transport:
                items = [s for s in items if s.transport == transport]

            total = len(items)
            items = items[offset: offset + limit]
            return items, total

    async def create_server(self, payload: ServerCreate) -> ServerOut:
        async with self._lock:
            # Простейшая валидация: name уникален в in-memory
            for s in self._items.values():
                if s.name == payload.name:
                    raise ValueError("Server with this name already exists")

            now = datetime.utcnow()
            new_id = uuid4()
            server = ServerOut(
                id=new_id,
                name=payload.name,
                description=payload.description,
                transport=payload.transport,
                url=payload.url,
                config=payload.config or TransportConfig(),
                enabled=payload.enabled,
                tags=payload.tags or [],
                created_at=now,
                updated_at=now,
            )
            self._items[new_id] = server
            return server

    async def get_server(self, server_id: UUID) -> Optional[ServerOut]:
        async with self._lock:
            return self._items.get(server_id)

    async def update_server(self, server_id: UUID, payload: ServerUpdate) -> Optional[ServerOut]:
        async with self._lock:
            current = self._items.get(server_id)
            if not current:
                return None

            # Полная замена значений, где передано
            updated = current.model_copy()
            if payload.name is not None:
                updated.name = payload.name
            if payload.description is not None:
                updated.description = payload.description
            if payload.transport is not None:
                updated.transport = payload.transport
            if payload.url is not None:
                updated.url = payload.url
            if payload.config is not None:
                updated.config = payload.config
            if payload.enabled is not None:
                updated.enabled = payload.enabled
            if payload.tags is not None:
                updated.tags = payload.tags

            updated.updated_at = datetime.utcnow()
            self._items[server_id] = updated
            return updated

    async def patch_server(self, server_id: UUID, payload: ServerUpdate) -> Optional[ServerOut]:
        # Для in-memory patch совпадает с update (обновляем только переданные поля)
        return await self.update_server(server_id, payload)

    async def delete_server(self, server_id: UUID) -> bool:
        async with self._lock:
            existed = server_id in self._items
            self._items.pop(server_id, None)
            return existed

    async def handshake(self, server_id: UUID):
        async with self._lock:
            if server_id not in self._items:
                return None
        # Имитация задержки и ответа
        await asyncio.sleep(0.1)
        ok = True
        details = {
            "protocol_version": "1.0",
            "server_version": "0.1.0",
            "capabilities": ["tools", "resources", "prompts"],
        }
        return _HandshakeResult(ok=ok, details=details)

    async def ping(self, server_id: UUID) -> Optional[bool]:
        async with self._lock:
            if server_id not in self._items:
                return None
        await asyncio.sleep(0.02)
        return random.choice([True, True, True, False])  # 75% success


# ------------------------------
# FastAPI dependency
# ------------------------------

_singleton_service: Optional[InMemoryInventoryService] = None


def get_inventory_service() -> InventoryService:
    global _singleton_service
    if _singleton_service is None:
        _singleton_service = InMemoryInventoryService()
    return _singleton_service
