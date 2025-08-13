# modelbridge-backend/app/api/v1/models.py

from typing import Optional, List
from uuid import UUID

from fastapi import APIRouter, HTTPException, Query, Path, Depends

from app.core.logging import get_logger
from app.utils.pagination import Page
from app.schemas.model import (
    ModelInfo,
    ModelProviderInfo,
    ModelParamsSchema,
)
from app.services.model_service import ModelService, get_model_service

router = APIRouter()
logger = get_logger(__name__)


@router.get(
    "",
    response_model=Page[ModelInfo],
    summary="Список доступных моделей",
    tags=["models"],
)
async def list_models(
    provider: Optional[str] = Query(None, description="Фильтр по провайдеру (openai, anthropic, local и т.п.)"),
    model_type: Optional[str] = Query(None, description="Тип модели: chat, embedding, completion, tool"),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    only_active: bool = Query(True, description="Показывать только активные модели"),
    svc: ModelService = Depends(get_model_service),
):
    """
    Возвращает список мощностей (LLM/MCP моделей), доступных в системе.
    """
    try:
        items, total = await svc.list_models(
            provider=provider,
            model_type=model_type,
            only_active=only_active,
            limit=limit,
            offset=offset,
        )
        return Page[ModelInfo](items=items, total=total, limit=limit, offset=offset)
    except Exception as e:
        logger.exception("Failed to list models")
        raise HTTPException(status_code=500, detail=f"Internal error: {e}")


@router.get(
    "/{model_id}",
    response_model=ModelInfo,
    summary="Детали модели",
    tags=["models"],
)
async def get_model(
    model_id: str = Path(..., description="ID/имя модели в её провайдере (например, gpt-4)"),
    svc: ModelService = Depends(get_model_service),
):
    try:
        model = await svc.get_model(model_id)
        if not model:
            raise HTTPException(status_code=404, detail="Model not found")
        return model
    except HTTPException:
        raise
    except Exception as e:
        logger.exception("Failed to get model details")
        raise HTTPException(status_code=500, detail=f"Internal error: {e}")


@router.get(
    "/providers",
    response_model=List[ModelProviderInfo],
    summary="Список провайдеров моделей",
    tags=["models"],
)
async def list_providers(
    svc: ModelService = Depends(get_model_service),
):
    """
    Возвращает доступных провайдеров LLM/MCP-бэкендов с метаданными.
    """
    try:
        return await svc.list_providers()
    except Exception as e:
        logger.exception("Failed to list model providers")
        raise HTTPException(status_code=500, detail=f"Internal error: {e}")


@router.get(
    "/{model_id}/schema",
    response_model=ModelParamsSchema,
    summary="JSON-схема параметров вызова модели",
    tags=["models"],
)
async def get_model_schema(
    model_id: str,
    svc: ModelService = Depends(get_model_service),
):
    """
    Возвращает JSON Schema с описанием параметров модели.
    Может использоваться UI для автогенерации форм или валидации.
    """
    try:
        schema = await svc.get_model_schema(model_id)
        if schema is None:
            raise HTTPException(status_code=404, detail="Model not found or schema unavailable")
        return schema
    except HTTPException:
        raise
    except Exception as e:
        logger.exception("Failed to get model schema")
        raise HTTPException(status_code=500, detail=f"Internal error: {e}")
