from __future__ import annotations

from typing import Optional, Literal, Dict, Any
from uuid import UUID, uuid4
from datetime import datetime

from pydantic import BaseModel, Field, HttpUrl, constr


TransportType = Literal["stdio", "http", "sse", "streamable_http"]


class TransportConfig(BaseModel):
    # Общие
    timeout_ms: int = Field(default=10_000, ge=100, le=300_000)
    headers: Optional[Dict[str, str]] = None

    # HTTP/SSE
    base_url: Optional[HttpUrl] = None
    sse_url: Optional[HttpUrl] = None
    health_path: Optional[str] = "/health"
    verify_tls: bool = True

    # STDIO (локальная команда)
    command: Optional[constr(strip_whitespace=True)] = None
    args: Optional[list[str]] = None
    env: Optional[Dict[str, str]] = None
    working_dir: Optional[str] = None

    # Прочее
    metadata: Dict[str, Any] = Field(default_factory=dict)


class ServerBase(BaseModel):
    name: constr(strip_whitespace=True, min_length=1)
    description: Optional[str] = None
    transport: TransportType = "http"
    url: Optional[HttpUrl] = None
    config: Optional[TransportConfig] = None
    enabled: bool = True
    tags: Optional[list[str]] = None


class ServerCreate(ServerBase):
    # Для stdio — url может быть не нужен, но нужен command в config
    pass


class ServerUpdate(BaseModel):
    name: Optional[constr(strip_whitespace=True, min_length=1)] = None
    description: Optional[str] = None
    transport: Optional[TransportType] = None
    url: Optional[HttpUrl] = None
    config: Optional[TransportConfig] = None
    enabled: Optional[bool] = None
    tags: Optional[list[str]] = None


class ServerOut(ServerBase):
    id: UUID = Field(default_factory=uuid4)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
