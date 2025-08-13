from __future__ import annotations

from typing import Optional, List, Literal, Dict, Any
from uuid import UUID, uuid4
from datetime import datetime

from pydantic import BaseModel, Field


TransportType = Literal["stdio", "http", "sse", "streamable_http"]
SessionState = Literal["active", "closing", "closed"]


class PingResult(BaseModel):
    ok: bool
    latency_ms: Optional[int] = None
    error: Optional[str] = None


class ConnectionStatusOut(BaseModel):
    server_id: UUID
    name: Optional[str] = None
    transport: TransportType = "http"
    active: bool = False
    last_error: Optional[str] = None
    last_latency_ms: Optional[int] = None
    updated_at: Optional[datetime] = None


class HandshakeInfoOut(BaseModel):
    server_id: UUID
    ok: bool = True
    protocol_version: Optional[str] = None
    server_name: Optional[str] = None
    server_version: Optional[str] = None
    transport: Optional[TransportType] = None
    tools: Optional[List[str]] = None
    resources: Optional[List[str]] = None
    prompts: Optional[List[str]] = None
    details: Dict[str, Any] = Field(default_factory=dict)
    error: Optional[str] = None


class SessionInfoOut(BaseModel):
    session_id: UUID = Field(default_factory=uuid4)
    server_id: UUID
    transport: TransportType = "http"
    remote_addr: Optional[str] = None
    created_at: Optional[datetime] = None
    last_activity_at: Optional[datetime] = None
    state: SessionState = "active"
