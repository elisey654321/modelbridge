from typing import Optional, List, Dict, Any, Literal
from pydantic import BaseModel


class ModelInfo(BaseModel):
    id: str
    provider: str
    type: Literal["chat", "embedding", "completion", "tool"]
    name: Optional[str] = None
    description: Optional[str] = None
    active: bool = True
    capabilities: Optional[List[str]] = None
    default_params: Optional[Dict[str, Any]] = None

    model_config = {
        "protected_namespaces": ()
    }


class ModelProviderInfo(BaseModel):
    id: str
    name: str
    description: Optional[str] = None
    total_models: int

    model_config = {
        "protected_namespaces": ()
    }


class ModelParamsSchema(BaseModel):
    id: str                  # ID модели
    params_schema: Dict[str, Any]  # JSON Schema параметров

    model_config = {
        "protected_namespaces": ()
    }
