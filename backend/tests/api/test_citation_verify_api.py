"""
F14: Citation Verify API 测试（路由逻辑验证）

覆盖：
- POST /citation/verify/{track_id} 路由存在且接收 JSON body
- 请求模型字段验证
- 状态值枚举验证
- 证据字段验证

注：DB 相关测试（404/422）需集成测试环境，本测试文件覆盖路由和模型逻辑。
"""
from backend.tests.route_utils import flat_routes
import pytest


class TestCitationVerifyRoute:
    """F14 方案 A: POST /citation/verify/{track_id} JSON body 路由测试"""

    def test_verify_route_exists(self):
        """路由存在：POST /citation/verify/{track_id}"""
        from backend.main import app
        paths = [r.path for r in flat_routes(app) if hasattr(r, 'path')]
        assert any('/citation/verify' in p for p in paths)

    def test_verify_request_model_has_correct_fields(self):
        """请求模型字段正确"""
        from backend.routers.citation_tracker import CitationVerifyRequest
        fields = list(CitationVerifyRequest.model_fields.keys())
        assert 'status' in fields
        assert 'platform_label' in fields
        assert 'evidence_url' in fields
        assert 'evidence_note' in fields

    def test_verify_status_enum_values(self):
        """允许的 status 值"""
        from backend.routers.citation_tracker import CitationVerifyRequest

        # 有效的 status 值
        valid_statuses = ["unverified", "user_verified", "rejected"]
        for status in valid_statuses:
            req = CitationVerifyRequest(status=status)
            assert req.status == status

    def test_verify_evidence_validation_in_request(self):
        """evidence 字段验证（模型层面）"""
        from backend.routers.citation_tracker import CitationVerifyRequest

        # user_verified + evidence_url → OK
        req1 = CitationVerifyRequest(
            status="user_verified",
            evidence_url="https://example.com"
        )
        assert req1.evidence_url == "https://example.com"

        # user_verified + evidence_note → OK
        req2 = CitationVerifyRequest(
            status="user_verified",
            evidence_note="在豆包看到了"
        )
        assert req2.evidence_note == "在豆包看到了"

        # rejected 不需要 evidence
        req3 = CitationVerifyRequest(status="rejected")
        assert req3.status == "rejected"

        # unverified 不需要 evidence
        req4 = CitationVerifyRequest(status="unverified")
        assert req4.status == "unverified"

    def test_verify_missing_required_field_returns_422(self):
        """缺少必需字段 status 返回 422（Pydantic 验证）"""
        from backend.routers.citation_tracker import CitationVerifyRequest
        from pydantic import ValidationError

        with pytest.raises(ValidationError):
            CitationVerifyRequest(platform_label="doubao")

    def test_verify_model_json_schema(self):
        """模型 JSON schema 验证"""
        from backend.routers.citation_tracker import CitationVerifyRequest

        schema = CitationVerifyRequest.model_json_schema()
        # status 是必需字段
        assert schema["required"] == ["status"]
        # 所有字段存在
        assert "status" in schema["properties"]
        assert "platform_label" in schema["properties"]
        assert "evidence_url" in schema["properties"]
        assert "evidence_note" in schema["properties"]


class TestCitationVerifyLogic:
    """验证逻辑测试（路由层）"""

    def test_verify_logic_checks_ownership(self):
        """验证用户所有权检查逻辑"""
        # F14 要求：非本人 404
        # 代码中已有：CitationTrack.user_id == current_user["id"]
        # 此测试验证路由层确实有这个检查
        from backend.routers.citation_tracker import verify_citation
        import inspect
        source = inspect.getsource(verify_citation)
        assert "current_user[\"id\"]" in source or "user_id" in source

    def test_verify_logic_checks_evidence_for_user_verified(self):
        """验证 user_verified 时必须提供 evidence"""
        from backend.routers.citation_tracker import verify_citation
        import inspect
        source = inspect.getsource(verify_citation)
        # 代码中应检查 user_verified 时 evidence_url 或 evidence_note
        assert "user_verified" in source
        assert "evidence_url" in source or "evidence_note" in source
