# modelbridge-backend/app/api/v1/deployments.py

from typing import Optional
from uuid import UUID

from fastapi import APIRouter, HTTPException, Path, Query, status, Depends

from app.core.logging import get_logger
from app.utils.pagination import Page
from app.schemas.deployment import (
    DeploymentCreate,
    DeploymentOut,
    DeploymentStatusOut,
    DeploymentLogsOut,
)
from app.services.deployment_service import (
    DeploymentService,
    get_deployment_service,
)

router = APIRouter()
logger = get_logger(__name__)


@router.get(
    "",
    response_model=Page[DeploymentOut],
    summary="Список деплоев (пагинация/фильтры)",
    tags=["deployments"],
)
async def list_deployments(
    server_id: Optional[UUID] = Query(None, description="Фильтр по серверу"),
    status_filter: Optional[str] = Query(None, description="Фильтр по статусу: pending|running|success|failed|stopped"),
    limit: int = Query(20, ge=1, le=200),
    offset: int = Query(0, ge=0),
    svc: DeploymentService = Depends(get_deployment_service),
):
    try:
        items, total = await svc.list_deployments(
            server_id=server_id,
            status_filter=status_filter,
            limit=limit,
            offset=offset,
        )
        return Page[DeploymentOut](items=items, total=total, limit=limit, offset=offset)
    except Exception as e:
        logger.exception("Failed to list deployments")
        raise HTTPException(status_code=500, detail=f"Internal error: {e}")


@router.post(
    "",
    response_model=DeploymentOut,
    status_code=status.HTTP_201_CREATED,
    summary="Создать деплой (старт развертывания)",
    tags=["deployments"],
)
async def create_deployment(
    payload: DeploymentCreate,
    svc: DeploymentService = Depends(get_deployment_service),
):
    """
    Создаёт задание на деплой (например, запуск контейнера/обновление образа).
    """
    try:
        deployment = await svc.create_deployment(payload)
        return deployment
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))
    except Exception as e:
        logger.exception("Failed to create deployment")
        raise HTTPException(status_code=500, detail=f"Internal error: {e}")


@router.get(
    "/{deployment_id}",
    response_model=DeploymentOut,
    summary="Получить деплой по ID",
    tags=["deployments"],
)
async def get_deployment(
    deployment_id: UUID = Path(..., description="ID деплоя"),
    svc: DeploymentService = Depends(get_deployment_service),
):
    try:
        dep = await svc.get_deployment(deployment_id)
        if not dep:
            raise HTTPException(status_code=404, detail="Deployment not found")
        return dep
    except HTTPException:
        raise
    except Exception as e:
        logger.exception("Failed to get deployment")
        raise HTTPException(status_code=500, detail=f"Internal error: {e}")


@router.get(
    "/{deployment_id}/status",
    response_model=DeploymentStatusOut,
    summary="Статус деплоя",
    tags=["deployments"],
)
async def get_deployment_status(
    deployment_id: UUID,
    svc: DeploymentService = Depends(get_deployment_service),
):
    try:
        status_info = await svc.get_status(deployment_id)
        if status_info is None:
            raise HTTPException(status_code=404, detail="Deployment not found")
        return status_info
    except HTTPException:
        raise
    except Exception as e:
        logger.exception("Failed to get deployment status")
        raise HTTPException(status_code=500, detail=f"Internal error: {e}")


@router.post(
    "/{deployment_id}/stop",
    summary="Остановить деплой/контейнер",
    tags=["deployments"],
)
async def stop_deployment(
    deployment_id: UUID,
    svc: DeploymentService = Depends(get_deployment_service),
):
    try:
        ok = await svc.stop(deployment_id)
        if ok is None:
            raise HTTPException(status_code=404, detail="Deployment not found")
        return {"status": "ok" if ok else "fail"}
    except HTTPException:
        raise
    except Exception as e:
        logger.exception("Failed to stop deployment")
        raise HTTPException(status_code=500, detail=f"Internal error: {e}")


@router.post(
    "/{deployment_id}/restart",
    summary="Перезапустить деплой/контейнер",
    tags=["deployments"],
)
async def restart_deployment(
    deployment_id: UUID,
    svc: DeploymentService = Depends(get_deployment_service),
):
    try:
        ok = await svc.restart(deployment_id)
        if ok is None:
            raise HTTPException(status_code=404, detail="Deployment not found")
        return {"status": "ok" if ok else "fail"}
    except HTTPException:
        raise
    except Exception as e:
        logger.exception("Failed to restart deployment")
        raise HTTPException(status_code=500, detail=f"Internal error: {e}")


@router.get(
    "/{deployment_id}/logs",
    response_model=DeploymentLogsOut,
    summary="Логи деплоя/контейнера",
    tags=["deployments"],
)
async def get_deployment_logs(
    deployment_id: UUID,
    tail: Optional[int] = Query(200, ge=1, le=10_000, description="Сколько последних строк вернуть"),
    since_seconds: Optional[int] = Query(None, ge=1, description="Логи за N секунд"),
    svc: DeploymentService = Depends(get_deployment_service),
):
    try:
        logs = await svc.get_logs(deployment_id, tail=tail, since_seconds=since_seconds)
        if logs is None:
            raise HTTPException(status_code=404, detail="Deployment not found")
        return logs
    except HTTPException:
        raise
    except Exception as e:
        logger.exception("Failed to fetch deployment logs")
        raise HTTPException(status_code=500, detail=f"Internal error: {e}")


@router.delete(
    "/{deployment_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Удалить запись деплоя",
    tags=["deployments"],
)
async def delete_deployment(
    deployment_id: UUID,
    svc: DeploymentService = Depends(get_deployment_service),
):
    try:
        deleted = await svc.delete(deployment_id)
        if not deleted:
            raise HTTPException(status_code=404, detail="Deployment not found")
        return None
    except HTTPException:
        raise
    except Exception as e:
        logger.exception("Failed to delete deployment")
        raise HTTPException(status_code=500, detail=f"Internal error: {e}")
