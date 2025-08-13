from __future__ import annotations

from typing import Optional, Dict, Any, Literal, List
from uuid import UUID, uuid4
from datetime import datetime

from pydantic import BaseModel, Field


DeploymentStatus = Literal["pending", "running", "success", "failed", "stopped"]


class ResourcesSpec(BaseModel):
    cpu: Optional[float] = Field(default=None, ge=0, description="vCPU, например 0.5, 1, 2")
    memory_mb: Optional[int] = Field(default=None, ge=16, description="RAM в мегабайтах")
    gpu: Optional[int] = Field(default=None, ge=0, description="Количество GPU")


class DeploymentCreate(BaseModel):
    server_id: UUID
    image: Optional[str] = Field(default=None, description="Docker образ или идентификатор артифакта")
    command: Optional[List[str]] = None
    env: Optional[Dict[str, str]] = None
    ports: Optional[Dict[str, int]] = Field(default=None, description="name->container_port")
    volumes: Optional[List[str]] = Field(default=None, description="host_path:container_path[:ro]")
    resources: Optional[ResourcesSpec] = None
    strategy: Optional[str] = Field(default="rolling", description="rolling|recreate|blue-green")
    metadata: Dict[str, Any] = Field(default_factory=dict)


class DeploymentOut(BaseModel):
    id: UUID = Field(default_factory=uuid4)
    server_id: UUID
    image: Optional[str] = None
    command: Optional[List[str]] = None
    env: Optional[Dict[str, str]] = None
    ports: Optional[Dict[str, int]] = None
    volumes: Optional[List[str]] = None
    resources: Optional[ResourcesSpec] = None
    strategy: Optional[str] = "rolling"
    status: DeploymentStatus = "pending"
    message: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    started_at: Optional[datetime] = None
    finished_at: Optional[datetime] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)


class DeploymentStatusOut(BaseModel):
    id: UUID
    server_id: UUID
    status: DeploymentStatus
    message: Optional[str] = None
    started_at: Optional[datetime] = None
    finished_at: Optional[datetime] = None


class DeploymentLogsOut(BaseModel):
    id: UUID
    server_id: UUID
    lines: List[str] = Field(default_factory=list)
    since: Optional[datetime] = None
    tail: Optional[int] = None
