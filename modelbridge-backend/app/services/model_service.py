from __future__ import annotations

from typing import Optional, List, Tuple, Dict
import asyncio

from app.schemas.model import ModelInfo, ModelProviderInfo, ModelParamsSchema


class ModelService:
    async def list_models(
        self,
        provider: Optional[str],
        model_type: Optional[str],
        only_active: bool,
        limit: int,
        offset: int,
    ) -> Tuple[List[ModelInfo], int]:
        raise NotImplementedError

    async def get_model(self, model_id: str) -> Optional[ModelInfo]:
        raise NotImplementedError

    async def list_providers(self) -> List[ModelProviderInfo]:
        raise NotImplementedError

    async def get_model_schema(self, model_id: str) -> Optional[ModelParamsSchema]:
        raise NotImplementedError


class InMemoryModelService(ModelService):
    def __init__(self) -> None:
        # Демонстрационные провайдеры и модели
        self._models: Dict[str, ModelInfo] = {
            "gpt-4o": ModelInfo(
                id="gpt-4o",
                provider="openai",
                type="chat",
                name="GPT-4o",
                description="OpenAI multimodal chat model",
                active=True,
                capabilities=["chat", "vision", "tools"],
                default_params={"temperature": 0.7, "max_tokens": 2_000},
            ),
            "gpt-4o-mini": ModelInfo(
                id="gpt-4o-mini",
                provider="openai",
                type="chat",
                name="GPT-4o-mini",
                description="Cheaper/faster variant",
                active=True,
                capabilities=["chat", "tools"],
                default_params={"temperature": 0.5, "max_tokens": 1_000},
            ),
            "text-embedding-3-large": ModelInfo(
                id="text-embedding-3-large",
                provider="openai",
                type="embedding",
                name="Text Embedding 3 Large",
                description="High-quality text embeddings",
                active=True,
                capabilities=["embedding"],
                default_params={"dimension": 3_072},
            ),
            "claude-3-5-sonnet": ModelInfo(
                id="claude-3-5-sonnet",
                provider="anthropic",
                type="chat",
                name="Claude 3.5 Sonnet",
                description="Anthropic flagship reasoning model",
                active=True,
                capabilities=["chat", "tools"],
                default_params={"temperature": 0.5},
            ),
            "llama-3-8b-instruct": ModelInfo(
                id="llama-3-8b-instruct",
                provider="local",
                type="chat",
                name="Llama 3 8B Instruct",
                description="Local open-source model",
                active=False,
                capabilities=["chat"],
                default_params={"temperature": 0.7},
            ),
        }

        # Примеры JSON Schema параметров
        self._schemas: Dict[str, Dict] = {
            "gpt-4o": {
                "type": "object",
                "properties": {
                    "temperature": {"type": "number", "minimum": 0, "maximum": 2, "default": 0.7},
                    "max_tokens": {"type": "integer", "minimum": 1, "maximum": 8_192, "default": 2_000},
                    "top_p": {"type": "number", "minimum": 0, "maximum": 1, "default": 1.0},
                },
                "additionalProperties": True,
            },
            "gpt-4o-mini": {
                "type": "object",
                "properties": {
                    "temperature": {"type": "number", "minimum": 0, "maximum": 2, "default": 0.5},
                    "max_tokens": {"type": "integer", "minimum": 1, "maximum": 4_096, "default": 1_000},
                },
                "additionalProperties": True,
            },
            "text-embedding-3-large": {
                "type": "object",
                "properties": {
                    "input_type": {"type": "string", "enum": ["text"], "default": "text"},
                },
                "additionalProperties": True,
            },
            "claude-3-5-sonnet": {
                "type": "object",
                "properties": {
                    "temperature": {"type": "number", "minimum": 0, "maximum": 1, "default": 0.5},
                },
                "additionalProperties": True,
            },
            "llama-3-8b-instruct": {
                "type": "object",
                "properties": {
                    "temperature": {"type": "number", "minimum": 0, "maximum": 2, "default": 0.7},
                    "max_tokens": {"type": "integer", "minimum": 1, "maximum": 4_096, "default": 1_024},
                },
                "additionalProperties": True,
            },
        }

    async def list_models(
        self,
        provider: Optional[str],
        model_type: Optional[str],
        only_active: bool,
        limit: int,
        offset: int,
    ) -> Tuple[List[ModelInfo], int]:
        await asyncio.sleep(0)  # уступить цикл
        items = list(self._models.values())
        if provider:
            items = [m for m in items if m.provider == provider]
        if model_type:
            items = [m for m in items if m.type == model_type]
        if only_active:
            items = [m for m in items if m.active]
        total = len(items)
        items = items[offset: offset + limit]
        return items, total

    async def get_model(self, model_id: str) -> Optional[ModelInfo]:
        await asyncio.sleep(0)
        return self._models.get(model_id)

    async def list_providers(self) -> List[ModelProviderInfo]:
        await asyncio.sleep(0)
        # агрегируем по провайдерам
        counts: Dict[str, int] = {}
        for m in self._models.values():
            counts[m.provider] = counts.get(m.provider, 0) + 1

        providers_map = {
            "openai": "OpenAI",
            "anthropic": "Anthropic",
            "local": "Local models",
        }

        providers: List[ModelProviderInfo] = []
        for pid, cnt in counts.items():
            providers.append(
                ModelProviderInfo(
                    id=pid,
                    name=providers_map.get(pid, pid.capitalize()),
                    description=None,
                    total_models=cnt,
                )
            )
        return providers

    async def get_model_schema(self, model_id: str) -> Optional[ModelParamsSchema]:
        await asyncio.sleep(0)
        schema = self._schemas.get(model_id)
        if schema is None:
            return None
        return ModelParamsSchema(id=model_id, params_schema=schema)


# FastAPI dependency
_singleton_service: Optional[InMemoryModelService] = None


def get_model_service() -> ModelService:
    global _singleton_service
    if _singleton_service is None:
        _singleton_service = InMemoryModelService()
    return _singleton_service
