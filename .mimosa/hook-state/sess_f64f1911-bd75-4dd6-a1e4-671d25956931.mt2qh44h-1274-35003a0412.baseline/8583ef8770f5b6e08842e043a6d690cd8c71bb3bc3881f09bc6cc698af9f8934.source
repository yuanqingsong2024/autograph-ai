"""统一 ORM 模型注册回归测试。"""


def test_ai_service_models_are_exported_from_canonical_models_module():
    from backend.models import db_models
    from backend.services.ai_provider_service import AIProvider, AIProviderModel
    from backend.services.ai_model_service import AIModelConfig

    assert AIProvider is db_models.AIProvider
    assert AIProviderModel is db_models.AIProviderModel
    assert AIModelConfig is db_models.AIModelConfig


def test_backend_service_imports_use_one_module_identity():
    import sys

    import backend.services.ai_provider_service as canonical

    assert sys.modules.get("backend.services.ai_provider_service") is canonical
    assert "services.ai_provider_service" not in sys.modules


def test_canonical_models_share_one_metadata_registry():
    from backend.models.db_models import (
        Base,
        AIProvider,
        AIProviderModel,
        AIModelConfig,
    )

    assert AIProvider.metadata is Base.metadata
    assert AIProviderModel.metadata is Base.metadata
    assert AIModelConfig.metadata is Base.metadata
    assert {"ai_providers", "ai_provider_models", "ai_model_configs"}.issubset(
        Base.metadata.tables
    )
