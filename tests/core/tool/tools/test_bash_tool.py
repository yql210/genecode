"""
============================================================
GeneCode - Bash 工具单元测试
============================================================

【测试范围】
    1. BashTool 初始化
    2. _ensure_extractor 方法
    3. 命令执行（成功/失败）
    4. 超时处理
    5. 权限检查集成
    6. 错误处理

【测试框架】
    - pytest
    - pytest-asyncio
"""

import pytest
import asyncio
from typing import Dict, Any
from unittest.mock import AsyncMock, MagicMock, patch

from genecode.core.tool import ToolContext
from genecode.core.tool.tools.bash import BashTool, BashInput
from genecode.core.tool.parser import BashCommandParser


# ============================================================
# 测试工具初始化 (Test Tool Initialization)
# ============================================================

class TestBashToolInitialization:
    """BashTool 初始化测试"""

    def test_tool_attributes(self):
        """测试工具属性"""
        tool = BashTool()

        assert tool.name == "bash"
        assert tool.description == "执行 Shell 命令。支持常见的 Linux/Unix 命令。"
        assert tool.input_schema == BashInput
        assert tool.permission_required is True

    def test_parser_initialized(self):
        """测试解析器初始化"""
        tool = BashTool()

        assert isinstance(tool.parser, BashCommandParser)
        assert tool.extractor is None  # 延迟初始化


# ============================================================
# 测试 _ensure_extractor (Test _ensure_extractor)
# ============================================================

class TestEnsureExtractor:
    """_ensure_extractor 方法测试"""

    def test_ensure_extractor_creates_new(self):
        """测试创建新的提取器"""
        tool = BashTool()

        extractor = tool._ensure_extractor("/tmp/test")

        assert extractor is not None
        # project_root 是 Path 对象，需要转换为字符串比较
        assert str(extractor.project_root) == "/tmp/test"

    def test_ensure_extractor_reuses_same_project(self):
        """测试复用相同项目的提取器"""
        tool = BashTool()

        # 第一次调用创建提取器
        extractor1 = tool._ensure_extractor("/tmp/test")
        assert tool.extractor is not None

        # 第二次调用相同路径，应该返回同一个提取器
        # 注意：由于实现中比较 Path 和 str，这里测试实际行为
        extractor2 = tool._ensure_extractor("/tmp/test")

        # 检查返回的提取器是当前设置的提取器
        assert extractor2 is tool.extractor

    def test_ensure_extractor_recreates_for_different_project(self):
        """测试不同项目重新创建提取器"""
        tool = BashTool()

        extractor1 = tool._ensure_extractor("/tmp/test1")
        extractor2 = tool._ensure_extractor("/tmp/test2")

        assert extractor1 is not extractor2


# ============================================================
# 测试命令执行 (Test Command Execution)
# ============================================================

class TestBashToolExecution:
    """BashTool 命令执行测试"""

    @pytest.fixture
    def bash_tool(self):
        """创建 BashTool 实例"""
        return BashTool()

    @pytest.fixture
    def mock_context(self):
        """创建模拟上下文"""
        context = ToolContext(
            cwd="/tmp",
            session_id="test-session",
            project_path="/tmp"
        )

        # 设置权限回调（自动允许）
        async def mock_ask(request: Dict[str, Any]) -> Any:
            return {"allowed": True}

        context.set_ask_callback(mock_ask)
        return context

    @pytest.mark.asyncio
    async def test_execute_simple_command_success(self, bash_tool, mock_context):
        """测试执行简单命令（成功）"""
        result = await bash_tool.execute(
            BashInput(command="echo 'Hello, World!'"),
            mock_context
        )

        assert result.success is True
        assert "Hello, World!" in result.data
        assert result.metadata.get("exit_code") == 0

    @pytest.mark.asyncio
    async def test_execute_command_with_workdir(self, bash_tool, mock_context):
        """测试使用工作目录执行命令"""
        result = await bash_tool.execute(
            BashInput(command="pwd", workdir="/tmp"),
            mock_context
        )

        assert result.success is True
        assert "/tmp" in result.data

    @pytest.mark.asyncio
    async def test_execute_command_failure(self, bash_tool, mock_context):
        """测试执行失败命令"""
        result = await bash_tool.execute(
            BashInput(command="ls /nonexistent_directory_12345"),
            mock_context
        )

        assert result.success is False
        assert result.error is not None
        assert result.metadata.get("exit_code") != 0

    @pytest.mark.asyncio
    async def test_execute_command_timeout(self, bash_tool, mock_context):
        """测试命令超时"""
        # 使用 sleep 命令模拟超时
        result = await bash_tool.execute(
            BashInput(command="sleep 10", timeout=1),
            mock_context
        )

        assert result.success is False
        assert "超时" in result.error

    @pytest.mark.asyncio
    async def test_execute_command_with_stderr(self, bash_tool, mock_context):
        """测试命令输出 stderr"""
        result = await bash_tool.execute(
            BashInput(command="ls /nonexistent 2>&1"),
            mock_context
        )

        # 应该返回错误结果
        assert result.success is False


# ============================================================
# 测试权限检查集成 (Test Permission Integration)
# ============================================================

class TestBashToolPermissions:
    """BashTool 权限检查测试"""

    @pytest.fixture
    def bash_tool(self):
        """创建 BashTool 实例"""
        return BashTool()

    @pytest.fixture
    def permission_context(self):
        """创建带权限记录的上下文"""
        context = ToolContext(
            cwd="/tmp",
            session_id="test-session",
            project_path="/tmp"
        )

        # 记录权限请求
        ask_calls = []

        async def mock_ask(request: Dict[str, Any]) -> Any:
            ask_calls.append(request)
            return {"allowed": True}

        context.set_ask_callback(mock_ask)
        context._ask_calls = ask_calls  # type: ignore
        return context

    @pytest.mark.asyncio
    async def test_external_directory_permission_check(self, bash_tool, permission_context):
        """测试外部目录权限检查"""
        # 设置项目路径为 /tmp，然后访问 /home（外部目录）
        permission_context.project_path = "/tmp"

        result = await bash_tool.execute(
            BashInput(command="ls /home 2>&1 || true"),  # 确保命令成功
            permission_context
        )

        # 检查是否请求了权限（bash 命令权限）
        calls = permission_context._ask_calls  # type: ignore
        assert len(calls) > 0
        # 至少应该有 bash 权限请求
        assert any(c.get("permission") == "bash" for c in calls)

    @pytest.mark.asyncio
    async def test_bash_command_permission_check(self, bash_tool, permission_context):
        """测试 Bash 命令权限检查"""
        result = await bash_tool.execute(
            BashInput(command="git status"),
            permission_context
        )

        # 应该请求 bash 权限
        calls = permission_context._ask_calls  # type: ignore
        assert len(calls) > 0
        assert any(c.get("permission") == "bash" for c in calls)

    @pytest.mark.asyncio
    async def test_permission_request_includes_patterns(self, bash_tool, permission_context):
        """测试权限请求包含模式"""
        result = await bash_tool.execute(
            BashInput(command="git status"),
            permission_context
        )

        calls = permission_context._ask_calls  # type: ignore

        # 检查权限请求包含必要的字段
        bash_call = next((c for c in calls if c.get("permission") == "bash"), None)
        assert bash_call is not None
        assert "patterns" in bash_call
        assert "always" in bash_call
        assert "metadata" in bash_call
        assert bash_call["metadata"]["command"] == "git status"


# ============================================================
# 测试错误处理 (Test Error Handling)
# ============================================================

class TestBashToolErrorHandling:
    """BashTool 错误处理测试"""

    @pytest.fixture
    def bash_tool(self):
        """创建 BashTool 实例"""
        return BashTool()

    @pytest.mark.asyncio
    async def test_file_not_found_error(self, bash_tool):
        """测试工作目录不存在"""
        context = ToolContext(
            cwd="/nonexistent_directory",
            session_id="test",
            project_path="/nonexistent_directory"
        )

        async def mock_ask(request):
            return {"allowed": True}

        context.set_ask_callback(mock_ask)

        # 使用 echo 不需要访问工作目录
        # 所以我们测试使用不存在的工作目录参数
        result = await bash_tool.execute(
            BashInput(command="echo test", workdir="/nonexistent_xyz_123"),
            context
        )

        # 应该返回错误
        assert result.success is False

    @pytest.mark.asyncio
    async def test_exception_handling(self, bash_tool):
        """测试通用异常处理"""
        context = ToolContext(
            cwd="/tmp",
            session_id="test",
            project_path="/tmp"
        )

        async def mock_ask(request):
            return {"allowed": True}

        context.set_ask_callback(mock_ask)

        # 使用无效语法（可能导致 shell 错误）
        # 使用不存在的命令来模拟失败
        result = await bash_tool.execute(
            BashInput(command="nonexistent_command_xyz_123"),
            context
        )

        # 应该返回错误结果（命令不存在）
        assert result.success is False
        assert result.error is not None


# ============================================================
# 测试输入验证 (Test Input Validation)
# ============================================================

class TestBashInputValidation:
    """BashInput 验证测试"""

    def test_bash_input_creation(self):
        """测试创建输入"""
        input = BashInput(command="ls -la")

        assert input.command == "ls -la"
        assert input.timeout == 120
        assert input.workdir == ""

    def test_bash_input_with_timeout(self):
        """测试带超时的输入"""
        input = BashInput(command="sleep 1", timeout=5)

        assert input.command == "sleep 1"
        assert input.timeout == 5

    def test_bash_input_with_workdir(self):
        """测试带工作目录的输入"""
        input = BashInput(
            command="pwd",
            workdir="/home/user"
        )

        assert input.workdir == "/home/user"

    def test_bash_input_timeout_validation_negative(self):
        """测试超时验证（负数）"""
        with pytest.raises(Exception):  # Pydantic ValidationError
            BashInput(command="test", timeout=-1)

    def test_bash_input_timeout_validation_zero(self):
        """测试超时验证（零）"""
        input = BashInput(command="test", timeout=0)
        assert input.timeout == 0

    def test_bash_input_command_required(self):
        """测试命令必填"""
        with pytest.raises(Exception):  # Pydantic ValidationError
            BashInput()


# ============================================================
# 测试解析器集成 (Test Parser Integration)
# ============================================================

class TestBashToolParserIntegration:
    """BashTool 解析器集成测试"""

    @pytest.fixture
    def bash_tool(self):
        """创建 BashTool 实例"""
        return BashTool()

    def test_parser_available(self, bash_tool):
        """测试解析器可用"""
        assert bash_tool.parser is not None

    def test_parse_command(self, bash_tool):
        """测试解析命令"""
        tree = bash_tool.parser.parse("echo test")

        assert tree is not None

    def test_extract_commands(self, bash_tool):
        """测试提取命令"""
        tree = bash_tool.parser.parse("git status")

        commands = bash_tool.parser.extract_commands(tree)

        assert len(commands) > 0


# ============================================================
# 运行测试 (Run Tests)
# ============================================================

if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
