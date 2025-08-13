from __future__ import annotations

from typing import Optional, Tuple, List, Dict
from uuid import UUID, uuid4
from datetime import datetime, timedelta
import asyncio

from app.schemas.deployment import (
    DeploymentCreate,
    DeploymentOut,
    DeploymentStatusOut,
    DeploymentLogsOut,
    DeploymentStatus,
)


class DeploymentService:
    """
    Интерфейс сервиса деплоев.
    """
    async def list_deployments(
        self,
        server_id: Optional[UUID],
        status_filter: Optional[str],
        limit: int,
        offset: int,
    ) -> Tuple[List[DeploymentOut], int]:
        raise NotImplementedError

    async def create_deployment(self, payload: DeploymentCreate) -> DeploymentOut:
        raise NotImplementedError

    async def get_deployment(self, deployment_id: UUID) -> Optional[DeploymentOut]:
        raise NotImplementedError

    async def get_status(self, deployment_id: UUID) -> Optional[DeploymentStatusOut]:
        raise NotImplementedError

    async def stop(self, deployment_id: UUID) -> Optional[bool]:
        raise NotImplementedError

    async def restart(self, deployment_id: UUID) -> Optional[bool]:
        raise NotImplementedError

    async def get_logs(
        self,
        deployment_id: UUID,
        tail: Optional[int],
        since_seconds: Optional[int],
    ) -> Optional[DeploymentLogsOut]:
        raise NotImplementedError

    async def delete(self, deployment_id: UUID) -> bool:
        raise NotImplementedError


# Простая in-memory реализация для разработки
class InMemoryDeploymentService(DeploymentService):
    def __init__(self) -> None:
        # Хранилище деплоев и логов
        self._deployments: Dict[UUID, DeploymentOut] = {}
        self._logs: Dict[UUID, List[str]] = {}
        # Примитивная блокировка для конкурентного доступа
        self._lock = asyncio.Lock()

    async def list_deployments(
        self,
        server_id: Optional[UUID],
        status_filter: Optional[str],
        limit: int,
        offset: int,
    ) -> Tuple[List[DeploymentOut], int]:
        async with self._lock:
            items = list(self._deployments.values())
            if server_id:
                items = [d for d in items if d.server_id == server_id]
            if status_filter:
                items = [d for d in items if d.status == status_filter]
            total = len(items)
            items = items[offset: offset + limit]
            return items, total

    async def create_deployment(self, payload: DeploymentCreate) -> DeploymentOut:
        async with self._lock:
            dep_id = uuid4()
            now = datetime.utcnow()
            dep = DeploymentOut(
                id=dep_id,
                server_id=payload.server_id,
                image=payload.image,
                command=payload.command,
                env=payload.env,
                ports=payload.ports,
                volumes=payload.volumes,
                resources=payload.resources,
                strategy=payload.strategy or "rolling",
                status="pending",
                message="Deployment created",
                created_at=now,
                updated_at=now,
                started_at=None,
                finished_at=None,
                metadata=payload.metadata or {},
            )
            self._deployments[dep_id] = dep
            self._logs[dep_id] = [
                f"[{now.isoformat()}] Deployment created",
                f"[{now.isoformat()}] Strategy: {dep.strategy}",
                f"[{now.isoformat()}] Image: {dep.image or 'n/a'}",
            ]
        # Имитация асинхронного запуска
        asyncio.create_task(self._simulate_run(dep_id))
        return dep

    async def _simulate_run(self, dep_id: UUID) -> None:
        # Небольшой сценарий статусов: pending -> running -> success
        try:
            await asyncio.sleep(0.2)
            async with self._lock:
                dep = self._deployments.get(dep_id)
                if not dep:
                    return
                dep.status = "running"
                dep.started_at = datetime.utcnow()
                dep.updated_at = dep.started_at
                self._logs[dep_id].append(f"[{dep.updated_at.isoformat()}] Status: running")

            await asyncio.sleep(0.5)
            async with self._lock:
                dep = self._deployments.get(dep_id)
                if not dep:
                    return
                dep.status = "success"
                dep.finished_at = datetime.utcnow()
                dep.updated_at = dep.finished_at
                dep.message = "Deployment finished successfully"
                self._logs[dep_id].append(f"[{dep.updated_at.isoformat()}] Status: success")
        except Exception as e:
            async with self._lock:
                dep = self._deployments.get(dep_id)
                if dep:
                    dep.status = "failed"
                    dep.updated_at = datetime.utcnow()
                    dep.message = f"Deployment failed: {e}"
                    self._logs[dep_id].append(f"[{dep.updated_at.isoformat()}] Status: failed ({e})")

    async def get_deployment(self, deployment_id: UUID) -> Optional[DeploymentOut]:
        async with self._lock:
            return self._deployments.get(deployment_id)

    async def get_status(self, deployment_id: UUID) -> Optional[DeploymentStatusOut]:
        async with self._lock:
            dep = self._deployments.get(deployment_id)
            if not dep:
                return None
            return DeploymentStatusOut(
                id=dep.id,
                server_id=dep.server_id,
                status=dep.status,
                message=dep.message,
                started_at=dep.started_at,
                finished_at=dep.finished_at,
            )

    async def stop(self, deployment_id: UUID) -> Optional[bool]:
        async with self._lock:
            dep = self._deployments.get(deployment_id)
            if not dep:
                return None
            if dep.status in ("success", "failed", "stopped"):
                # Уже завершён или остановлен
                return True
            dep.status = "stopped"
            dep.updated_at = datetime.utcnow()
            dep.finished_at = dep.updated_at
            dep.message = "Deployment stopped by user"
            self._logs[deployment_id].append(f"[{dep.updated_at.isoformat()}] Stopped by user")
            return True

    async def restart(self, deployment_id: UUID) -> Optional[bool]:
        async with self._lock:
            dep = self._deployments.get(deployment_id)
            if not dep:
                return None
            # Сброс состояния и перезапуск
            dep.status = "pending"
            dep.message = "Restart requested"
            dep.updated_at = datetime.utcnow()
            dep.started_at = None
            dep.finished_at = None
            self._logs[deployment_id].append(f"[{dep.updated_at.isoformat()}] Restart requested")
        asyncio.create_task(self._simulate_run(deployment_id))
        return True

    async def get_logs(
        self,
        deployment_id: UUID,
        tail: Optional[int],
        since_seconds: Optional[int],
    ) -> Optional[DeploymentLogsOut]:
        async with self._lock:
            if deployment_id not in self._deployments:
                return None
            lines = self._logs.get(deployment_id, [])

            if since_seconds is not None:
                cutoff = datetime.utcnow() - timedelta(seconds=since_seconds)
                lines = [ln for ln in lines if _line_after(ln, cutoff)]

            if tail is not None:
                lines = lines[-tail:]

            dep = self._deployments[deployment_id]
            return DeploymentLogsOut(
                id=deployment_id,
                server_id=dep.server_id,
                lines=lines,
                since=(datetime.utcnow() - timedelta(seconds=since_seconds)) if since_seconds else None,
                tail=tail,
            )

    async def delete(self, deployment_id: UUID) -> bool:
        async with self._lock:
            existed = deployment_id in self._deployments
            self._deployments.pop(deployment_id, None)
            self._logs.pop(deployment_id, None)
            return existed


def _line_after(line: str, cutoff: datetime) -> bool:
    # Ожидаем формат: [ISO_TIME] message
    if not line.startswith("["):
        return True
    try:
        ts_str = line.split("]")[0].lstrip("[")
        ts = datetime.fromisoformat(ts_str)
        return ts >= cutoff
    except Exception:
        return True


# FastAPI dependency
_singleton_service: Optional[InMemoryDeploymentService] = None


def get_deployment_service() -> DeploymentService:
    global _singleton_service
    if _singleton_service is None:
        _singleton_service = InMemoryDeploymentService()
    return _singleton_service
