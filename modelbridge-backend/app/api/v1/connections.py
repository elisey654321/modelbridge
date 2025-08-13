# modelbridge-backend/app/api/v1/connections.py

from typing import Optional, List
from uuid import UUID

from fastapi import APIRouter, HTTPException, Path, Query, status, Depends

from app.core.logging import get_logger
from app.schemas.connection import (
    ConnectionStatusOut,
    HandshakeInfoOut,
    SessionInfoOut,
)
from app.services.connection_service import (
    ConnectionService,
    get_connection_service,
)

router = APIRouter()
logger = get_logger(__name__)


@router.get(
    "",
    response_model=List[ConnectionStatusOut],
    summary="Сводный статус подключений ко всем серверам",
    tags=["connections"],
)
async def list_connections(
    only_active: bool = Query(False, description="Вернуть только активные подключения"),
    svc: ConnectionService = Depends(get_connection_service),
):
    """
    Возвращает список статусов подключений (активных/неактивных) ко всем зарегистрированным MCP-серверам.
    """
    try:
        return await svc.list_statuses(only_active=only_active)
    except Exception as e:
        logger.exception("Failed to list connection statuses")
        raise HTTPException(status_code=500, detail=f"Internal error: {e}")


@router.get(
    "/{server_id}",
    response_model=ConnectionStatusOut,
    summary="Статус подключения по серверу",
    tags=["connections"],
)
async def get_connection_status(
    server_id: UUID = Path(..., description="ID сервера"),
    svc: ConnectionService = Depends(get_connection_service),
):
    """
    Статус подключения для конкретного сервера (транспорт, latency, ошибки).
    """
    try:
        status_out = await svc.get_status(server_id)
        if status_out is None:
            raise HTTPException(status_code=404, detail="Server not found or no status available")
        return status_out
    except HTTPException:
        raise
    except Exception as e:
        logger.exception("Failed to get connection status")
        raise HTTPException(status_code=500, detail=f"Internal error: {e}")


@router.post(
    "/{server_id}/ping",
    summary="Быстрый ping MCP-сервера",
    tags=["connections"],
)
async def ping_server(
    server_id: UUID,
    timeout_ms: int = Query(3_000, ge=100, le=60_000, description="Таймаут пинга в мс"),
    svc: ConnectionService = Depends(get_connection_service),
):
    """
    Выполняет быструю проверку доступности транспорта (TCP/HTTP/SSE) без полного handshake.
    """
    try:
        result = await svc.ping(server_id, timeout_ms=timeout_ms)
        if result is None:
            raise HTTPException(status_code=404, detail="Server not found")
        return {"status": "ok" if result.ok else "fail", "latency_ms": result.latency_ms, "error": result.error}
    except HTTPException:
        raise
    except Exception as e:
        logger.exception("Failed to ping server")
        raise HTTPException(status_code=500, detail=f"Internal error: {e}")


@router.post(
    "/{server_id}/handshake",
    response_model=HandshakeInfoOut,
    summary="Handshake с MCP-сервером (capabilities, версии)",
    tags=["connections"],
)
async def handshake_server(
    server_id: UUID,
    timeout_ms: int = Query(10_000, ge=500, le=120_000, description="Таймаут handshake в мс"),
    svc: ConnectionService = Depends(get_connection_service),
):
    """
    Выполняет полноценный handshake с MCP-сервером и возвращает обнаруженные возможности:
    версии протокола, поддерживаемые ресурсы, tools, prompts, transport.
    """
    try:
        info = await svc.handshake(server_id, timeout_ms=timeout_ms)
        if info is None:
            raise HTTPException(status_code=404, detail="Server not found")
        return info
    except HTTPException:
        raise
    except Exception as e:
        logger.exception("Failed to perform handshake")
        raise HTTPException(status_code=500, detail=f"Internal error: {e}")


@router.get(
    "/{server_id}/sessions",
    response_model=List[SessionInfoOut],
    summary="Активные сессии/подключения по серверу",
    tags=["connections"],
)
async def list_server_sessions(
    server_id: UUID,
    svc: ConnectionService = Depends(get_connection_service),
):
    """
    Возвращает список активных/недавних сессий (например, HTTP/SSE каналов) для заданного сервера.
    """
    try:
        sessions = await svc.list_sessions(server_id)
        if sessions is None:
            raise HTTPException(status_code=404, detail="Server not found")
        return sessions
    except HTTPException:
        raise
    except Exception as e:
        logger.exception("Failed to list sessions")
        raise HTTPException(status_code=500, detail=f"Internal error: {e}")


@router.delete(
    "/{server_id}/sessions/{session_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Прервать конкретную сессию подключения",
    tags=["connections"],
)
async def close_session(
    server_id: UUID,
    session_id: UUID,
    force: bool = Query(False, description="Принудительно закрыть подключение"),
    svc: ConnectionService = Depends(get_connection_service),
):
    """
    Закрывает (или помечает на закрытие) активную сессию конкретного сервера.
    """
    try:
        result = await svc.close_session(server_id, session_id, force=force)
        if result is None:
            raise HTTPException(status_code=404, detail="Server or session not found")
        if not result:
            raise HTTPException(status_code=409, detail="Unable to close session")
        return None
    except HTTPException:
        raise
    except Exception as e:
        logger.exception("Failed to close session")
        raise HTTPException(status_code=500, detail=f"Internal error: {e}")


@router.post(
    "/{server_id}/reconnect",
    summary="Переподключиться к серверу (пересоздать клиент/канал)",
    tags=["connections"],
)
async def reconnect_server(
    server_id: UUID,
    svc: ConnectionService = Depends(get_connection_service),
):
    """
    Пересоздаёт транспорт/клиент для заданного сервера (полезно после сбоев).
    """
    try:
        ok = await svc.reconnect(server_id)
        if ok is None:
            raise HTTPException(status_code=404, detail="Server not found")
        return {"status": "ok" if ok else "fail"}
    except HTTPException:
        raise
    except Exception as e:
        logger.exception("Failed to reconnect server")
        raise HTTPException(status_code=500, detail=f"Internal error: {e}")
