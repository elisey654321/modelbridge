# modelbridge-backend/app/api/v1/servers.py

from typing import Optional, List
from uuid import UUID

from fastapi import APIRouter, HTTPException, Query, Path, status, Depends

from app.core.logging import get_logger
from app.schemas.server import (
    ServerCreate,
    ServerUpdate,
    ServerOut,
    TransportConfig,
)
from app.utils.pagination import Page
from app.services.inventory_service import InventoryService, get_inventory_service

router = APIRouter()
logger = get_logger(__name__)


@router.get(
    "",
    response_model=Page[ServerOut],
    summary="Список MCP-серверов (пагинация/фильтры)",
    tags=["servers"],
)
async def list_servers(
    q: Optional[str] = Query(None, description="Поиск по name/description/url"),
    transport: Optional[str] = Query(None, description="Фильтр по типу транспорта: stdio|http|sse"),
    limit: int = Query(20, ge=1, le=200),
    offset: int = Query(0, ge=0),
    svc: InventoryService = Depends(get_inventory_service),
):
    try:
        items, total = await svc.list_servers(query=q, transport=transport, limit=limit, offset=offset)
        return Page[ServerOut](items=items, total=total, limit=limit, offset=offset)
    except Exception as e:
        logger.exception("Failed to list servers")
        raise HTTPException(status_code=500, detail=f"Internal error: {e}")


@router.post(
    "",
    response_model=ServerOut,
    status_code=status.HTTP_201_CREATED,
    summary="Создать MCP-сервер",
    tags=["servers"],
)
async def create_server(
    payload: ServerCreate,
    svc: InventoryService = Depends(get_inventory_service),
):
    try:
        server = await svc.create_server(payload)
        return server
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))
    except Exception as e:
        logger.exception("Failed to create server")
        raise HTTPException(status_code=500, detail=f"Internal error: {e}")


@router.get(
    "/{server_id}",
    response_model=ServerOut,
    summary="Получить MCP-сервер по ID",
    tags=["servers"],
)
async def get_server(
    server_id: UUID = Path(..., description="ID сервера"),
    svc: InventoryService = Depends(get_inventory_service),
):
    try:
        server = await svc.get_server(server_id)
        if not server:
            raise HTTPException(status_code=404, detail="Server not found")
        return server
    except HTTPException:
        raise
    except Exception as e:
        logger.exception("Failed to get server")
        raise HTTPException(status_code=500, detail=f"Internal error: {e}")


@router.put(
    "/{server_id}",
    response_model=ServerOut,
    summary="Обновить MCP-сервер (полная замена)",
    tags=["servers"],
)
async def update_server(
    server_id: UUID,
    payload: ServerUpdate,
    svc: InventoryService = Depends(get_inventory_service),
):
    try:
        updated = await svc.update_server(server_id, payload)
        if not updated:
            raise HTTPException(status_code=404, detail="Server not found")
        return updated
    except HTTPException:
        raise
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))
    except Exception as e:
        logger.exception("Failed to update server")
        raise HTTPException(status_code=500, detail=f"Internal error: {e}")


@router.patch(
    "/{server_id}",
    response_model=ServerOut,
    summary="Частичное обновление MCP-сервера",
    tags=["servers"],
)
async def patch_server(
    server_id: UUID,
    payload: ServerUpdate,
    svc: InventoryService = Depends(get_inventory_service),
):
    try:
        updated = await svc.patch_server(server_id, payload)
        if not updated:
            raise HTTPException(status_code=404, detail="Server not found")
        return updated
    except HTTPException:
        raise
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))
    except Exception as e:
        logger.exception("Failed to patch server")
        raise HTTPException(status_code=500, detail=f"Internal error: {e}")


@router.delete(
    "/{server_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Удалить MCP-сервер",
    tags=["servers"],
)
async def delete_server(
    server_id: UUID,
    svc: InventoryService = Depends(get_inventory_service),
):
    try:
        deleted = await svc.delete_server(server_id)
        if not deleted:
            raise HTTPException(status_code=404, detail="Server not found")
        return None
    except HTTPException:
        raise
    except Exception as e:
        logger.exception("Failed to delete server")
        raise HTTPException(status_code=500, detail=f"Internal error: {e}")


@router.post(
    "/{server_id}/handshake",
    summary="Проверка соединения/handshake с MCP-сервером",
    tags=["servers"],
)
async def server_handshake(
    server_id: UUID,
    svc: InventoryService = Depends(get_inventory_service),
):
    try:
        result = await svc.handshake(server_id)
        if result is None:
            raise HTTPException(status_code=404, detail="Server not found")
        return {"status": "ok" if result.ok else "fail", "details": result.details}
    except HTTPException:
        raise
    except Exception as e:
        logger.exception("Failed to perform handshake")
        raise HTTPException(status_code=500, detail=f"Internal error: {e}")


@router.post(
    "/{server_id}/ping",
    summary="Ping MCP-сервера (быстрый чек доступности)",
    tags=["servers"],
)
async def server_ping(
    server_id: UUID,
    svc: InventoryService = Depends(get_inventory_service),
):
    try:
        ok = await svc.ping(server_id)
        if ok is None:
            raise HTTPException(status_code=404, detail="Server not found")
        return {"status": "ok" if ok else "fail"}
    except HTTPException:
        raise
    except Exception as e:
        logger.exception("Failed to ping server")
        raise HTTPException(status_code=500, detail=f"Internal error: {e}")
