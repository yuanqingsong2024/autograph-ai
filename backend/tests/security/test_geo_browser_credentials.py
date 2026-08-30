"""浏览器凭据与策略安全测试"""
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from backend.models.db_models import Base
from backend.services.sampling.browser_policy import BrowserPolicyService
from backend.services.sampling.browser_credentials import BrowserCredentialService


@pytest.fixture
def policy():
    return BrowserPolicyService()


@pytest.fixture
def db_session():
    engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    session = Session()
    yield session
    session.close()
    engine.dispose()


@pytest.fixture
def credentials(db_session):
    return BrowserCredentialService(db=db_session)


def test_credential_storage_does_not_return_plaintext(credentials):
    ref = credentials.store_credential(1, "chatgpt", {"cookie": "secret_value"})
    status = credentials.get_status(ref)
    # 只返回脱敏状态
    assert "configured" in status
    assert "enabled" in status
    assert "last_verified" in status
    assert "cookie" not in status
    assert "secret_value" not in status


def test_allowlist_rejects_loopback(policy):
    assert not policy.check_allowlist("http://127.0.0.1/", "chatgpt")
    assert not policy.check_allowlist("http://localhost/", "chatgpt")


def test_allowlist_rejects_private_ip(policy):
    assert not policy.check_allowlist("http://192.168.1.1/", "chatgpt")
    assert not policy.check_allowlist("http://10.0.0.1/", "chatgpt")
    assert not policy.check_allowlist("http://172.16.0.1/", "chatgpt")


def test_allowlist_rejects_link_local(policy):
    assert not policy.check_allowlist("http://169.254.169.254/", "chatgpt")


def test_allowlist_accepts_platform_domain(policy):
    assert policy.check_allowlist("https://chatgpt.com/", "chatgpt")
    assert policy.check_allowlist("https://www.chatgpt.com/", "chatgpt")


def test_allowlist_rejects_wrong_platform(policy):
    assert not policy.check_allowlist("https://evil.com/", "chatgpt")


def test_tos_checklist_prevents_enabling_without_all_items(policy):
    incomplete = {"tos_accepted": True}
    missing = policy.validate_tos_checklist(incomplete)
    assert len(missing) > 0
    assert "data_retention_agreed" in missing


def test_global_disabled_by_default(policy):
    assert not policy.is_global_enabled()


def test_credential_rotate_returns_new_ref(credentials):
    ref = credentials.store_credential(1, "chatgpt", {"token": "abc"})
    new_ref = credentials.rotate_credential(ref)
    assert new_ref is not None
    assert new_ref != ref
    # 旧引用已失效
    assert not credentials.verify_credential(ref)
    assert credentials.verify_credential(new_ref)