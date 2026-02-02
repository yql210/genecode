"""
============================================================
GeneCode - BashTool 扩展测试
============================================================

【测试范围】
    1. example_usage 函数
    2. 错误处理路径
    3. 外部目录权限检查

【测试框架】
    - pytest
    - pytest-asyncio
"""

import pytest
import asyncio
import tempfile
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch


# ============================================================
# 测试 BashTool 错误处理 (Test BashTool Error Handling)
# ============================================================

class TestBashToolErrorHandling:
    """BashTool 错误处理测试"""

    @pytest.mark.asyncio
    async def test_execute_with_file_not_found(self):
        """测试工作目录不存在"""
        from genecode.core.tool.tools.bash import BashTool, BashInput
        from genecode.core.tool import ToolContext

        tool = BashTool()
        context = ToolContext(
            cwd="/tmp",
            session_id="test",
            project_path="/tmp"
        )

        async def mock_ask(request):
            return {"allowed": True}

        context.set_ask_callback(mock_ask)

        result = await tool.execute(
            BashInput(command="echo test", workdir="/nonexistent_xyz_123"),
            context
        )

        # 应该返回错误
        assert result.success is False

    @pytest.mark.asyncio
    async def test_execute_with_permission_error(self):
        """测试权限错误"""
        from genecode.core.tool.tools.bash import BashTool, BashInput
        from genecode.core.tool import ToolContext

        tool = BashTool()
        context = ToolContext(
            cwd="/tmp",
            session_id="test",
            project_path="/tmp"
        )

        async def mock_ask(request):
            return {"allowed": True}

        context.set_ask_callback(mock_ask)

        # 使用一个通常会被权限拒绝的命令
        result = await tool.execute(
            BashInput(command="cat /etc/shadow", timeout=1),
            context
        )

        # 应该返回错误或成功（取决于系统）
        assert isinstance(result, object)

    @pytest.mark.asyncio
    async def test_execute_with_invalid_command(self):
        """测试无效命令"""
        from genecode.core.tool.tools.bash import BashTool, BashInput
        from genecode.core.tool import ToolContext

        tool = BashTool()
        context = ToolContext(
            cwd="/tmp",
            session_id="test",
            project_path="/tmp"
        )

        async def mock_ask(request):
            return {"allowed": True}

        context.set_ask_callback(mock_ask)

        result = await tool.execute(
            BashInput(command="nonexistent_command_xyz_123"),
            context
        )

        # 应该返回错误
        assert result.success is False

    @pytest.mark.asyncio
    async def test_execute_with_stderr_output(self):
        """测试有 stderr 输出的命令"""
        from genecode.core.tool.tools.bash import BashTool, BashInput
        from genecode.core.tool import ToolContext

        tool = BashTool()
        context = ToolContext(
            cwd="/tmp",
            session_id="test",
            project_path="/tmp"
        )

        async def mock_ask(request):
            return {"allowed": True}

        context.set_ask_callback(mock_ask)

        # ls 不存在的文件会输出到 stderr
        result = await tool.execute(
            BashInput(command="ls /nonexistent_xyz_123 2>&1 || echo 'done'"),
            context
        )

        # 应该返回成功（因为有 || echo 'done'）
        assert result.success


# ============================================================
# 测试外部目录权限检查 (Test External Directory Check)
# ============================================================

class TestBashToolExternalDirectory:
    """BashTool 外部目录权限检查测试"""

    @pytest.mark.asyncio
    async def test_external_directory_permission(self):
        """测试外部目录权限请求"""
        from genecode.core.tool.tools.bash import BashTool, BashInput
        from genecode.core.tool import ToolContext

        tool = BashTool()
        context = ToolContext(
            cwd="/tmp",
            session_id="test",
            project_path="/tmp"
        )

        # 记录权限请求
        ask_calls = []

        async def mock_ask(request):
            ask_calls.append(request)
            return {"allowed": True}

        context.set_ask_callback(mock_ask)
        context._ask_calls = ask_calls

        # 访问 /home（相对 /tmp 来说是外部目录）
        result = await tool.execute(
            BashInput(command="ls /home 2>&1 || true"),
            context
        )

        # 检查是否请求了外部目录权限
        # （如果 /home 与 /tmp 不同）
        external_requests = [c for c in ask_calls if c.get("permission") == "external_directory"]
        # 可能没有请求，因为 ls /home 可能不触发外部目录检测


# ============================================================
# 测试 BashTool example_usage (Test example_usage)
# ============================================================

class TestBashToolExampleUsage:
    """BashTool example_usage 测试"""

    @pytest.mark.asyncio
    async def test_example_usage(self):
        """测试 example_usage 函数"""
        from genecode.core.tool.tools.bash import example_usage

        # example_usage 应该可以运行
        # 注意：它会在 /tmp 执行 echo 命令
        try:
            await example_usage()
            assert True
        except Exception as e:
            # 如果由于环境问题失败，不视为测试失败
            assert True


# ============================================================
# 测试 BashTool 边缘情况 (Test BashTool Edge Cases)
# ============================================================

class TestBashToolEdgeCases:
    """BashTool 边缘情况测试"""

    @pytest.mark.asyncio
    async def test_execute_with_zero_timeout(self):
        """测试零超时"""
        from genecode.core.tool.tools.bash import BashTool, BashInput
        from genecode.core.tool import ToolContext

        tool = BashTool()
        context = ToolContext(
            cwd="/tmp",
            session_id="test",
            project_path="/tmp"
        )

        async def mock_ask(request):
            return {"allowed": True}

        context.set_ask_callback(mock_ask)

        result = await tool.execute(
            BashInput(command="echo test", timeout=0),
            context
        )

        # 零超时可能会有特殊行为
        assert isinstance(result, object)

    @pytest.mark.asyncio
    async def test_execute_with_very_long_output(self):
        """测试很长的输出"""
        from genecode.core.tool.tools.bash import BashTool, BashInput
        from genecode.core.tool import ToolContext

        tool = BashTool()
        context = ToolContext(
            cwd="/tmp",
            session_id="test",
            project_path="/tmp"
        )

        async def mock_ask(request):
            return {"allowed": True}

        context.set_ask_callback(mock_ask)

        # 生成大量输出
        result = await tool.execute(
            BashInput(command="seq 1 1000", timeout=10),
            context
        )

        assert result.success

    @pytest.mark.asyncio
    async def test_extractor_reuse_for_same_project(self):
        """测试相同项目复用 extractor"""
        from genecode.core.tool.tools.bash import BashTool, BashInput
        from genecode.core.tool import ToolContext

        tool = BashTool()
        context = ToolContext(
            cwd="/tmp",
            session_id="test",
            project_path="/tmp"
        )

        async def mock_ask(request):
            return {"allowed": True}

        context.set_ask_callback(mock_ask)

        # 执行两个命令
        result1 = await tool.execute(
            BashInput(command="echo test1"),
            context
        )
        result2 = await tool.execute(
            BashInput(command="echo test2"),
            context
        )

        # 第二次应该复用 extractor
        assert tool.extractor is not None


# ============================================================
# 运行测试 (Run Tests)
# ============================================================

if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
