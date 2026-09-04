"""Skills 高阶功能测试。"""

from __future__ import annotations

import json
import tempfile
from pathlib import Path

import pytest

from backend.services.skills import (
    DynamicSkillManager,
    get_dynamic_skill_manager,
    TokenTracker,
    get_token_tracker,
    ContentCompressor,
    ContentType,
    SmartCompressor,
)


class TestDynamicSkillManager:
    """测试动态 Skill 管理器。"""

    def test_register_skill(self):
        """测试注册 Skill。"""
        manager = DynamicSkillManager()

        skill = manager.register(
            name="test-dynamic",
            description="动态注册的测试 Skill",
            body="# Test\n\n这是测试内容。",
            version="1.0.0",
            category="test",
        )

        assert skill.name == "test-dynamic"
        assert skill.version == "1.0.0"
        assert len(skill.versions) == 1

    def test_update_skill(self):
        """测试热更新 Skill。"""
        manager = DynamicSkillManager()

        manager.register(
            name="test-update",
            description="初始描述",
            body="# Initial",
            version="1.0.0",
        )

        updated = manager.update(
            name="test-update",
            description="更新后的描述",
            body="# Updated",
            version="1.1.0",
        )

        assert updated.description == "更新后的描述"
        assert updated.version == "1.1.0"
        assert len(updated.versions) == 2

    def test_unregister_skill(self):
        """测试注销 Skill。"""
        manager = DynamicSkillManager()

        manager.register(name="test-unreg", description="Test", body="# Test")
        assert "test-unreg" in manager.list_names()

        result = manager.unregister("test-unreg")
        assert result is True
        assert "test-unreg" not in manager.list_names()

    def test_enable_disable(self):
        """测试启用/禁用。"""
        manager = DynamicSkillManager()

        manager.register(name="test-toggle", description="Test", body="# Test")

        manager.disable("test-toggle")
        assert "test-toggle" not in manager.list_names(enabled_only=True)

        manager.enable("test-toggle")
        assert "test-toggle" in manager.list_names(enabled_only=True)

    def test_resolve_dependencies(self):
        """测试依赖解析。"""
        manager = DynamicSkillManager()

        manager.register(
            name="skill-a",
            description="A",
            body="# A",
            dependencies=["skill-b", "skill-c"],
        )
        manager.register(name="skill-b", description="B", body="# B")
        manager.register(name="skill-c", description="C", body="# C")

        deps = manager.resolve_dependencies("skill-a")
        assert "skill-b" in deps
        assert "skill-c" in deps
        assert "skill-a" not in deps

    def test_export_import(self):
        """测试导出/导入。"""
        manager = DynamicSkillManager()

        manager.register(
            name="test-export",
            description="导出测试",
            body="# Export Test",
            tags=["test", "export"],
        )

        exported = manager.export("test-export")
        assert exported["name"] == "test-export"
        assert exported["tags"] == ["test", "export"]

        manager2 = DynamicSkillManager()
        imported = manager2.import_skill(exported)
        assert imported.name == "test-export"
        assert imported.tags == ["test", "export"]

    def test_rollback(self):
        """测试版本回滚。"""
        manager = DynamicSkillManager()

        manager.register(name="test-rollback", description="V1", body="# V1", version="1.0.0")
        manager.update(name="test-rollback", description="V2", body="# V2", version="2.0.0")

        history = manager.get_version_history("test-rollback")
        assert len(history) == 2

        result = manager.rollback("test-rollback", "1.0.0")
        assert result is True

        skill = manager.get("test-rollback")
        assert skill.version == "1.0.0"


class TestTokenTracker:
    """测试 Token 追踪器。"""

    def test_record(self):
        """测试记录 Token。"""
        tracker = TokenTracker()

        tracker.start_task("task-1")
        tracker.record(
            skill_name="seo-analysis",
            task_id="task-1",
            input_tokens=1000,
            output_tokens=500,
            model="claude-sonnet-4",
        )
        result = tracker.end_task("task-1")

        assert result["input"] == 1000
        assert result["output"] == 500

    def test_statistics(self):
        """测试统计。"""
        tracker = TokenTracker()

        for i in range(3):
            tracker.start_task(f"task-{i}")
            tracker.record(
                skill_name="seo-analysis",
                task_id=f"task-{i}",
                input_tokens=1000,
                output_tokens=500,
                model="claude-sonnet-4",
            )
            tracker.end_task(f"task-{i}")

        stats = tracker.get_statistics()
        assert stats.total_input == 3000
        assert stats.total_output == 1500
        assert stats.record_count == 3

    def test_by_skill(self):
        """测试按 Skill 分组统计。"""
        tracker = TokenTracker()

        tracker.start_task("task-1")
        tracker.record(skill_name="seo-analysis", task_id="task-1", input_tokens=1000, output_tokens=500)
        tracker.end_task("task-1")

        tracker.start_task("task-2")
        tracker.record(skill_name="geo-optimization", task_id="task-2", input_tokens=2000, output_tokens=1000)
        tracker.end_task("task-2")

        by_skill = tracker.get_by_skill()
        assert "seo-analysis" in by_skill
        assert "geo-optimization" in by_skill
        assert by_skill["seo-analysis"]["total_input"] == 1000

    def test_compression_suggestions(self):
        """测试压缩建议。"""
        tracker = TokenTracker()

        for i in range(5):
            tracker.start_task(f"task-{i}")
            tracker.record(
                skill_name="content-generation",
                task_id=f"task-{i}",
                input_tokens=1000,
                output_tokens=2000,
                compression_ratio=0.2,
                model="claude-sonnet-4",
            )
            tracker.end_task(f"task-{i}")

        suggestions = tracker.get_compression_suggestions()
        assert len(suggestions) > 0

    def test_export_json(self):
        """测试导出 JSON。"""
        tracker = TokenTracker()

        tracker.start_task("task-1")
        tracker.record(skill_name="seo-analysis", task_id="task-1", input_tokens=1000, output_tokens=500)
        tracker.end_task("task-1")

        exported = tracker.export_records(format="json")
        data = json.loads(exported)
        assert len(data) == 1
        assert data[0]["skill"] == "seo-analysis"


class TestContentCompressor:
    """测试内容压缩器。"""

    def test_compress_json(self):
        """测试 JSON 压缩。"""
        compressor = ContentCompressor()

        json_content = json.dumps({
            "users": [
                {"id": 1, "name": "Alice", "email": "alice@example.com", "extra": "x"},
                {"id": 2, "name": "Bob", "email": "bob@example.com", "extra": "y"},
                {"id": 3, "name": "Charlie", "email": "charlie@example.com", "extra": "z"},
            ],
            "total": 100,
            "page": 1,
        })

        result = compressor.compress(json_content)

        assert result.content_type == ContentType.JSON
        assert result.original_size == len(json_content)
        assert result.compressed_size > 0

    def test_compress_log(self):
        """测试日志压缩。"""
        compressor = ContentCompressor()

        log_content = """
2024-01-01 10:00:00 INFO Starting application
2024-01-01 10:00:01 DEBUG Connection established
2024-01-01 10:00:02 ERROR Database connection failed
2024-01-01 10:00:03 ERROR Retry attempt 1
2024-01-01 10:00:04 ERROR Retry attempt 2
2024-01-01 10:00:05 INFO Retry successful
2024-01-01 10:00:06 DEBUG Processing request
2024-01-01 10:00:07 INFO Request completed
        """

        result = compressor.compress(log_content)

        assert result.content_type == ContentType.LOG
        assert result.compressed_size < result.original_size
        assert "ERROR" in result.compressed

    def test_compress_code(self):
        """测试代码压缩。"""
        compressor = ContentCompressor()

        code_content = """
import React from 'react'
import { useState, useEffect } from 'react'
import { fetchData } from './api'

# This is a comment that should be removed

def processData(data) {
    const processed = data.map(item => ({
        id: item.id,
        name: item.name,
        value: item.value * 2,
        timestamp: new Date().toISOString()
    }))
    return processed
}

export default function Component() {
    const [data, setData] = useState([])
    const [loading, setLoading] = useState(true)

    useEffect(() => {
        fetchData().then(result => {
            setData(processData(result))
            setLoading(false)
        })
    }, [])

    return <div>{data.length} items</div>
}
        """

        result = compressor.compress(code_content)

        assert result.content_type == ContentType.CODE
        assert result.compression_ratio > 0

    def test_force_type(self):
        """测试强制指定类型。"""
        compressor = ContentCompressor()

        result = compressor.compress('{"key": "value"}', force_type=ContentType.LOG)
        assert result.content_type == ContentType.LOG

    def test_detect_type(self):
        """测试类型检测。"""
        compressor = ContentCompressor()

        assert compressor._detect_type('{"key": "value"}') == ContentType.JSON
        assert compressor._detect_type('[1, 2, 3]') == ContentType.JSON
        assert compressor._detect_type('2024-01-01 ERROR: Something failed') == ContentType.LOG
        assert compressor._detect_type('diff --git a/file b/file') == ContentType.DIFF
        assert compressor._detect_type('import React from "react"') == ContentType.CODE
        assert compressor._detect_type('    import React from "react"') == ContentType.CODE


class TestSmartCompressor:
    """测试智能压缩器。"""

    def test_compress_to_budget(self):
        """测试按预算压缩。"""
        compressor = SmartCompressor()

        large_json = json.dumps({
            "items": [{"id": i, "name": f"Item {i}", "data": "x" * 100} for i in range(100)]
        })

        result = compressor.compress_to_budget(large_json, target_tokens=50)

        assert result.compressed_size < len(large_json)

    def test_already_small(self):
        """测试已经很小的内容。"""
        compressor = SmartCompressor()

        small_content = '{"key": "value"}'
        result = compressor.compress_to_budget(small_content, target_tokens=10)

        assert len(result.compressed) <= len(small_content)


class TestIntegration:
    """集成测试。"""

    def test_dynamic_skill_with_token_tracking(self):
        """测试动态 Skill 与 Token 追踪集成。"""
        manager = DynamicSkillManager()
        tracker = TokenTracker()

        skill = manager.register(
            name="tracked-skill",
            description="带追踪的 Skill",
            body="# Tracked\n\nContent here.",
        )

        tracker.start_task("integration-task")
        tracker.record(
            skill_name=skill.name,
            task_id="integration-task",
            input_tokens=500,
            output_tokens=300,
        )

        stats = tracker.get_statistics()
        assert stats.total_input == 500
        assert stats.total_output == 300

    def test_compression_in_skill_workflow(self):
        """测试压缩在工作流中的使用。"""
        compressor = ContentCompressor()
        tracker = TokenTracker()

        json_data = json.dumps({
            "results": [
                {"id": i, "content": f"Content {i}" * 50} for i in range(50)
            ]
        })

        result = compressor.compress(json_data)

        if result.compression_ratio > 0:
            saved_tokens = int(len(json_data) * result.compression_ratio / 4)
            assert saved_tokens > 0
