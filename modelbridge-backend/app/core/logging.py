import logging
import sys
import uuid
from typing import Optional

import structlog
from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware

from app.core import config


def setup_logging() -> None:
    """
    Настройка глобального логирования с использованием structlog.
    Вызывается в main.py при импорте модуля.
    """
    timestamper = structlog.processors.TimeStamper(fmt="iso")
    shared_processors = [
        structlog.contextvars.merge_contextvars,  # добавить contextvars (request_id и др.)
        timestamper,
        structlog.processors.StackInfoRenderer(),  # стек при ошибках
        structlog.processors.format_exc_info,      # форматировать exc_info
    ]

    if config.settings.DEBUG:
        # Дев-режим: читаемый вывод
        structlog.configure(
            processors=shared_processors + [
                structlog.dev.ConsoleRenderer()  # красиво в консоли
            ],
            wrapper_class=structlog.make_filtering_bound_logger(logging.DEBUG),
            context_class=dict,
            logger_factory=structlog.stdlib.LoggerFactory(),
            cache_logger_on_first_use=True,
        )
    else:
        # Продакшн: JSON-формат
        structlog.configure(
            processors=shared_processors + [
                structlog.processors.JSONRenderer()
            ],
            wrapper_class=structlog.make_filtering_bound_logger(logging.INFO),
            context_class=dict,
            logger_factory=structlog.stdlib.LoggerFactory(),
            cache_logger_on_first_use=True,
        )

    # Настройка стандартного logging для совместимости с uvicorn и др.
    logging.basicConfig(
        format="%(message)s",
        stream=sys.stdout,
        level=logging.DEBUG if config.settings.DEBUG else logging.INFO,
    )


def get_logger(name: Optional[str] = None):
    """
    Возвращает конфигурированный structlog logger.
    name — привязка логгера к модулю.
    """
    if name:
        return structlog.get_logger(name)
    return structlog.get_logger()


class RequestIDMiddleware(BaseHTTPMiddleware):
    """
    Middleware для генерации уникального request_id и добавления его в контекст логов.
    """

    async def dispatch(self, request: Request, call_next):
        request_id = request.headers.get("X-Request-ID", str(uuid.uuid4()))
        structlog.contextvars.bind_contextvars(request_id=request_id)

        response = await call_next(request)
        response.headers["X-Request-ID"] = request_id

        # Очистка контекста после запроса
        structlog.contextvars.clear_contextvars()
        return response


# Инициализация логирования сразу при импорте
setup_logging()
