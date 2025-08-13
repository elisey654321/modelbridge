# modelbridge-backend/app/api/v1/health.py

from fastapi import APIRouter, status
from app.core import config
from app.core.logging import get_logger

# при необходимости можно импортировать адаптеры/сервисы для проверок
# from app.data import db
# from app.adapters import docker_adapter

router = APIRouter()
logger = get_logger(__name__)


@router.get("/health", summary="Проверка доступности API", tags=["health"])
async def health_check():
    """
    Простой health-check для оркестраторов и балансировщиков.
    """
    return {
        "status": "ok",
        "version": config.settings.VERSION
    }


@router.get(
    "/health/details",
    summary="Расширенная проверка состояния компонентов",
    tags=["health"]
)
async def health_details():
    """
    Возвращает подробный статус основных компонентов системы.
    Можно расширить — добавить БД, Docker, MCP и прочие.
    """
    checks = {}
    overall_status = True

    # --- Пример проверки базы данных ---
    try:
        # await db.alive()  # какую-то простую SELECT 1 проверку
        checks["database"] = "ok"
    except Exception as e:
        logger.exception("Database health check failed")
        checks["database"] = f"error: {e}"
        overall_status = False

    # --- Пример проверки Docker API ---
    try:
        # docker_adapter.ping()
        checks["docker"] = "ok"
    except Exception as e:
        logger.exception("Docker health check failed")
        checks["docker"] = f"error: {e}"
        overall_status = False

    return {
        "status": "ok" if overall_status else "fail",
        "version": config.settings.VERSION,
        "components": checks
    }, (status.HTTP_200_OK if overall_status else status.HTTP_503_SERVICE_UNAVAILABLE)
