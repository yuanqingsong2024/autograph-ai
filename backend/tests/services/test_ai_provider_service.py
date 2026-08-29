import pytest
from datetime import datetime
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

from backend.services.ai_provider_service import AIProviderService


def provider(**overrides):
    values = dict(id=1, provider_key="openai", display_name="OpenAI", api_key="enc-key",
                  secret_key=None, base_url=None, icon_url=None, website=None, docs_url=None,
                  is_enabled=True, is_builtin=False, sort_order=0, created_at=None, updated_at=None)
    values.update(overrides)
    return SimpleNamespace(**values)


def model(**overrides):
    values = dict(id=2, provider_id=1, model_id="gpt-4o-mini", display_name="GPT",
                  group_name=None, capabilities=None, context_length=4096, max_output=2048,
                  input_price=0.0, output_price=0.0, default_temperature=0.7,
                  is_enabled=True, is_default=False, is_builtin=False, sort_order=0,
                  created_at=None, updated_at=None)
    values.update(overrides)
    return SimpleNamespace(**values)


@pytest.fixture
def service():
    db = MagicMock()
    config = MagicMock()
    config.encrypt_api_key.side_effect = lambda value: f"encrypted:{value}"
    config.decrypt_api_key.side_effect = lambda value: f"decrypted:{value}"
    return AIProviderService(db, config)


@pytest.mark.asyncio
@pytest.mark.parametrize("data,missing", [({}, "provider_key"), ({"provider_key": "x"}, "display_name")])
async def test_create_provider_rejects_missing_required_fields(service, data, missing):
    with pytest.raises(ValueError, match=missing):
        await service.create_provider(data)
    service.db.execute.assert_not_called()
    service.db.add.assert_not_called()


@pytest.mark.asyncio
async def test_create_provider_rejects_duplicate_key_without_encrypting(service):
    result = MagicMock()
    result.scalar_one_or_none.return_value = provider()
    service.db.execute = AsyncMock(return_value=result)

    with pytest.raises(ValueError, match="已存在"):
        await service.create_provider({"provider_key": "openai", "display_name": "Duplicate", "api_key": "key"})
    service.config_manager.encrypt_api_key.assert_not_called()
    service.db.add.assert_not_called()


@pytest.mark.asyncio
async def test_delete_provider_rejects_builtin(service):
    service._get_provider_or_raise = AsyncMock(return_value=provider(is_builtin=True))
    with pytest.raises(ValueError, match="内置供应商不可删除"):
        await service.delete_provider(1)
    service.db.delete.assert_not_called()


@pytest.mark.asyncio
@pytest.mark.parametrize("configured,models,expected", [
    (False, [], "供应商未配置 API Key"),
    (True, [], "供应商下无可用模型"),
])
async def test_test_connection_short_circuits_without_external_adapter(service, configured, models, expected):
    p = provider(api_key="enc" if configured else None)
    service._get_provider_or_raise = AsyncMock(return_value=p)
    result = MagicMock()
    result.scalar_one_or_none.return_value = models[0] if models else None
    service.db.execute = AsyncMock(return_value=result)
    with patch("backend.services.ai_provider_service.AdapterFactory.create") as create:
        response = await service.test_provider_connection(1)
    assert response["success"] is False
    assert expected in response["message"]
    create.assert_not_called()


@pytest.mark.asyncio
async def test_test_connection_returns_failure_and_hides_adapter_exception(service):
    service._get_provider_or_raise = AsyncMock(return_value=provider())
    result = MagicMock()
    result.scalar_one_or_none.return_value = model()
    service.db.execute = AsyncMock(return_value=result)
    adapter = MagicMock()
    adapter.test_connection = AsyncMock(side_effect=RuntimeError("network down"))
    with patch("backend.services.ai_provider_service.AdapterFactory.create", return_value=adapter):
        response = await service.test_provider_connection(1)
    assert response == {"success": False, "message": "network down", "response_time": 0}


def test_provider_to_dict_does_not_expose_key_by_default(service):
    result = service._provider_to_dict(provider())
    assert result["has_api_key"] is True
    assert "api_key" not in result


def test_provider_to_dict_includes_decrypted_keys_only_when_requested(service):
    result = service._provider_to_dict(provider(secret_key="enc-secret"), include_api_key=True)
    assert result["api_key"] == "decrypted:enc-key"
    assert result["secret_key"] == "decrypted:enc-secret"


@pytest.mark.asyncio
async def test_enabled_providers_skips_key_decryption_failure(service):
    p = provider()
    service.config_manager.decrypt_api_key.side_effect = ValueError("bad ciphertext")
    result = MagicMock()
    result.scalars.return_value.all.return_value = [p]
    service.db.execute = AsyncMock(return_value=result)
    response = await service.get_enabled_providers_with_models()
    assert response == []
    assert service.db.execute.await_count == 1
