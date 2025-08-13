from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core import config, logging, events
from app.api.v1 import (
    health,
    servers,
    deployments,
    connections,
    models,
    prompts,
    tools,
    resources,
    tenants,
    secrets,
)

# Инициализируем логгер
logger = logging.get_logger(__name__)

# Создаём приложение FastAPI
app = FastAPI(
    title="ModelBridge API",
    version="1.0.0",
    description="API для управления MCP-серверами, моделями, деплоями и подключениями",
    openapi_url="/openapi.json",
    docs_url="/docs",
    redoc_url="/redoc"
)

# Настройка CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=config.settings.CORS_ORIGINS or ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Подключение роутеров v1
app.include_router(health.router, prefix="/api/v1", tags=["health"])
app.include_router(servers.router, prefix="/api/v1/servers", tags=["servers"])
app.include_router(deployments.router, prefix="/api/v1/deployments", tags=["deployments"])
app.include_router(connections.router, prefix="/api/v1/connections", tags=["connections"])
app.include_router(models.router, prefix="/api/v1/models", tags=["models"])
app.include_router(prompts.router, prefix="/api/v1/prompts", tags=["prompts"])
app.include_router(tools.router, prefix="/api/v1/tools", tags=["tools"])
app.include_router(resources.router, prefix="/api/v1/resources", tags=["resources"])
app.include_router(tenants.router, prefix="/api/v1/tenants", tags=["tenants"])
app.include_router(secrets.router, prefix="/api/v1/secrets", tags=["secrets"])

# События запуска / остановки приложения
@app.on_event("startup")
async def on_startup():
    logger.info("🚀 ModelBridge API startup")
    await events.startup_event()

@app.on_event("shutdown")
async def on_shutdown():
    logger.info("🛑 ModelBridge API shutdown")
    await events.shutdown_event()

# Простейший корневой эндпоинт
@app.get("/", tags=["root"])
async def root():
    return {"status": "ok", "message": "ModelBridge API is running"}


# Возможность локального запуска `python main.py`
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host=config.settings.HOST,
        port=config.settings.PORT,
        reload=config.settings.DEBUG
    )
