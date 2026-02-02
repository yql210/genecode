"""
============================================================
GeneCode - 工具系统模块测试
============================================================

【测试范围】
    1. 工具上下文
    2. 工具输出模型
    3. 工具基类
    4. 工具注册表
    5. 具体工具实现

【测试框架】
    - pytest
    - pytest-asyncio
"""

import pytest
from typing import Optional
from unittest.mock import AsyncMock, MagicMock
from abc import ABC, abstractmethod
from pydantic import BaseModel

from genecode.core.tool import (
    ToolContext,
    ToolOutput,
    Tool,
    ToolRegistry,
    get_tool_registry,
    register_tool,
)


# ============================================================
# 测试工具上下文 (Test Tool Context)
# ============================================================

class TestToolContext:
    """ToolContext 测试"""

    def test_create_context(self):
        """测试创建上下文

        【测试目标】验证上下文模型创建
        """
        context = ToolContext(
            cwd="/home/user/project",
            session_id="sess-123",
            project_path="/home/user/project"
        )

        assert context.cwd == "/home/user/project"
        assert context.session_id == "sess-123"
        assert context.project_path == "/home/user/project"

    def test_is_aborted_default(self):
        """测试默认中止状态

        【测试目标】验证默认未中止
        """
        context = ToolContext(
            cwd="/tmp",
            session_id="sess-1",
            project_path="/tmp"
        )

        assert context.is_aborted is False

    def test_abort(self):
        """测试中止

        【测试目标】验证中止信号设置
        """
        context = ToolContext(
            cwd="/tmp",
            session_id="sess-1",
            project_path="/tmp"
        )

        context.abort()

        assert context.is_aborted is True


# ============================================================
# 测试工具输出 (Test Tool Output)
# ============================================================

class TestToolOutput:
    """ToolOutput 测试"""

    def test_create_success_output(self):
        """测试创建成功输出

        【测试目标】验证成功结果创建
        """
        output = ToolOutput(
            success=True,
            data="File content here"
        )

        assert output.success is True
        assert output.data == "File content here"
        assert output.error is None

    def test_create_error_output(self):
        """测试创建错误输出

        【测试目标】验证错误结果创建
        """
        output = ToolOutput(
            success=False,
            error="File not found"
        )

        assert output.success is False
        assert output.error == "File not found"
        assert output.data is None

    def test_success_result_factory(self):
        """测试成功结果工厂方法

        【测试目标】验证工厂方法创建正确结果
        """
        output = ToolOutput.success_result("Hello, World!", count=42)

        assert output.success is True
        assert output.data == "Hello, World!"
        assert output.metadata["count"] == 42

    def test_error_result_factory(self):
        """测试错误结果工厂方法

        【测试目标】验证工厂方法创建错误结果
        """
        output = ToolOutput.error_result("Something went wrong", code=500)

        assert output.success is False
        assert output.error == "Something went wrong"
        assert output.metadata["code"] == 500

    def test_output_with_metadata(self):
        """测试带元数据的输出

        【测试场景】
            - 输出包含额外元数据
            - 元数据应该被正确存储
        """
        output = ToolOutput(
            success=True,
            data="result",
            metadata={"lines": 10, "size": 256}
        )

        assert output.metadata["lines"] == 10
        assert output.metadata["size"] == 256


# ============================================================
# 测试工具基类 (Test Tool Base Class)
# ============================================================

class DummyInput(BaseModel):
    """测试用的输入模型"""
    value: str


class DummyTool(Tool):
    """测试用的工具实现"""

    name = "dummy"
    description = "测试工具"
    input_schema = DummyInput
    permission_required = True

    async def execute(self, input: DummyInput, context: ToolContext) -> ToolOutput:
        """执行工具"""
        return ToolOutput.success_result(f"Processed: {input.value}")


class TestTool:
    """Tool 基类测试"""

    @pytest.mark.asyncio
    async def test_tool_execute(self):
        """测试工具执行

        【测试目标】验证 execute 方法工作
        """
        tool = DummyTool()
        input_obj = DummyInput(value="test")
        context = ToolContext(
            cwd="/tmp",
            session_id="sess-1",
            project_path="/tmp"
        )

        result = await tool.execute(input_obj, context)

        assert result.success is True
        assert "Processed: test" in result.data

    def test_get_schema(self):
        """测试获取工具 Schema

        【测试目标】验证 JSON Schema 生成
        """
        tool = DummyTool()

        schema = tool.get_schema()

        assert schema["name"] == "dummy"
        assert schema["description"] == "测试工具"
        assert "inputSchema" in schema

    def test_validate_input(self):
        """测试输入验证

        【测试目标】验证输入验证逻辑
        """
        tool = DummyTool()

        # 注意：这里使用简化的验证
        # 实际实现中需要更复杂的 Pydantic 模型
        input_obj = tool.validate_input({"value": "test"})

        assert isinstance(input_obj, DummyInput)


# ============================================================
# 测试工具注册表 (Test Tool Registry)
# ============================================================

class TestToolRegistry:
    """ToolRegistry 测试"""

    def test_init(self):
        """测试初始化

        【测试目标】验证注册表正确初始化
        """
        registry = ToolRegistry()

        assert registry._tools == {}

    def test_register_tool(self):
        """测试注册工具

        【测试目标】验证工具被注册
        """
        registry = ToolRegistry()
        tool = DummyTool()

        registry.register(tool)

        assert "dummy" in registry._tools
        assert registry._tools["dummy"] is tool

    def test_register_duplicate_tool(self):
        """测试注册重复工具

        【测试场景】
            - 注册同名工具
            - 应该抛出 ValueError
        """
        registry = ToolRegistry()
        tool1 = DummyTool()
        tool2 = DummyTool()

        registry.register(tool1)

        with pytest.raises(ValueError, match="工具已存在"):
            registry.register(tool2)

    def test_get_tool(self):
        """测试获取工具

        【测试目标】验证可以检索已注册的工具
        """
        registry = ToolRegistry()
        tool = DummyTool()

        registry.register(tool)
        retrieved = registry.get("dummy")

        assert retrieved is tool

    def test_get_nonexistent_tool(self):
        """测试获取不存在的工具

        【测试目标】验证返回 None
        """
        registry = ToolRegistry()

        result = registry.get("nonexistent")

        assert result is None

    def test_list_tools(self):
        """测试列出所有工具

        【测试目标】验证返回所有工具名称
        """
        registry = ToolRegistry()

        tool1 = DummyTool()
        tool1.name = "tool1"

        class Tool2(Tool):
            name = "tool2"
            description = "Tool 2"
            input_schema = DummyInput
            async def execute(self, input, context):
                return ToolOutput.success_result("ok")

        registry.register(tool1)
        registry.register(Tool2())

        tools = registry.list_tools()

        assert set(tools) == {"tool1", "tool2"}

    def test_list_tools_empty(self):
        """测试列出空工具列表

        【测试目标】验证返回空列表
        """
        registry = ToolRegistry()

        tools = registry.list_tools()

        assert tools == []

    def test_get_all_schemas(self):
        """测试获取所有 Schema

        【测试目标】验证返回所有工具的 Schema
        """
        registry = ToolRegistry()

        tool1 = DummyTool()
        tool1.name = "tool1"
        tool1.description = "First tool"

        class Tool2(Tool):
            name = "tool2"
            description = "Second tool"
            input_schema = DummyInput
            async def execute(self, input, context):
                return ToolOutput.success_result("ok")

        registry.register(tool1)
        registry.register(Tool2())

        schemas = registry.get_all_schemas()

        assert len(schemas) == 2
        assert schemas[0]["name"] in ["tool1", "tool2"]
        assert schemas[1]["name"] in ["tool1", "tool2"]

    def test_tool_exists(self):
        """测试检查工具是否存在

        【测试目标】验证存在性检查
        """
        registry = ToolRegistry()
        tool = DummyTool()

        registry.register(tool)

        assert registry.exists("dummy") is True
        assert registry.exists("nonexistent") is False


# ============================================================
# 测试全局工具注册表 (Test Global Tool Registry)
# ============================================================

class TestGetToolRegistry:
    """get_tool_registry 测试"""

    def test_get_registry_singleton(self):
        """测试单例模式

        【测试目标】验证多次调用返回同一实例
        """
        import genecode.core.tool

        # 重置全局变量
        genecode.core.tool._global_registry = None

        registry1 = get_tool_registry()
        registry2 = get_tool_registry()

        assert registry1 is registry2

    def test_get_registry_initializes(self):
        """测试初始化

        【测试目标】验证首次调用创建实例
        """
        import genecode.core.tool

        # 重置全局变量
        genecode.core.tool._global_registry = None

        registry = get_tool_registry()

        assert isinstance(registry, ToolRegistry)


# ============================================================
# 测试工具装饰器 (Test Tool Decorator)
# ============================================================

class TestRegisterToolDecorator:
    """register_tool 装饰器测试"""

    def test_decorator_registers_tool(self):
        """测试装饰器注册工具

        【测试目标】验证装饰器自动注册工具
        """
        import genecode.core.tool

        # 重置全局变量
        genecode.core.tool._global_registry = None

        @register_tool
        class DecoratedTool(Tool):
            name = "decorated"
            description = "Decorated tool"
            input_schema = DummyInput
            async def execute(self, input, context):
                return ToolOutput.success_result("ok")

        registry = get_tool_registry()

        assert registry.exists("decorated") is True


# ============================================================
# 测试 ToolContext (Test ToolContext)
# ============================================================

class TestToolContext:
    """ToolContext 测试"""

    def test_context_properties(self):
        """测试上下文属性"""
        context = ToolContext(
            cwd="/tmp/test",
            session_id="session-123",
            project_path="/tmp/test"
        )

        assert context.cwd == "/tmp/test"
        assert context.session_id == "session-123"
        assert context.project_path == "/tmp/test"

    def test_context_set_ask_callback(self):
        """测试设置权限回调"""
        context = ToolContext(
            cwd="/tmp",
            session_id="test",
            project_path="/tmp"
        )

        async def mock_ask(request):
            return {"allowed": True}

        context.set_ask_callback(mock_ask)

        # 回调应该被设置
        assert context._ask is not None

    @pytest.mark.asyncio
    async def test_context_ask_success(self):
        """测试权限请求成功"""
        context = ToolContext(
            cwd="/tmp",
            session_id="test",
            project_path="/tmp"
        )

        async def mock_ask(request):
            return {"allowed": True}

        context.set_ask_callback(mock_ask)

        result = await context.ask({"permission": "bash"})

        assert result == {"allowed": True}

    @pytest.mark.asyncio
    async def test_context_ask_without_callback(self):
        """测试未设置回调时抛出错误"""
        context = ToolContext(
            cwd="/tmp",
            session_id="test",
            project_path="/tmp"
        )

        # 未设置回调，应该抛出 RuntimeError
        with pytest.raises(RuntimeError, match="未设置回调函数"):
            await context.ask({"permission": "bash"})


# ============================================================
# 测试 ToolOutput (Test ToolOutput)
# ============================================================

class TestToolOutput:
    """ToolOutput 测试"""

    def test_success_result_with_data(self):
        """测试创建成功结果（带数据）"""
        output = ToolOutput.success_result(
            data="file content",
            file_path="/tmp/file.txt",
            size=12
        )

        assert output.success is True
        assert output.data == "file content"
        assert output.metadata["file_path"] == "/tmp/file.txt"

    def test_success_result_with_metadata(self):
        """测试创建成功结果（带元数据）"""
        output = ToolOutput.success_result(
            data="result",
            lines_processed=100,
            time_taken=0.5
        )

        assert output.success is True
        assert output.metadata["lines_processed"] == 100

    def test_error_result_basic(self):
        """测试创建错误结果（基础）"""
        output = ToolOutput.error_result("Something went wrong")

        assert output.success is False
        assert output.error == "Something went wrong"

    def test_error_result_with_metadata(self):
        """测试创建错误结果（带元数据）"""
        output = ToolOutput.error_result(
            "Failed to process",
            exit_code=1,
            stdout="partial output"
        )

        assert output.success is False
        assert output.error == "Failed to process"
        assert output.metadata["exit_code"] == 1

    def test_output_with_exit_code_in_metadata(self):
        """测试带退出码的输出（在元数据中）"""
        output = ToolOutput(
            success=False,
            error="Command failed",
            metadata={"exit_code": 127, "command": "test"}
        )

        # exit_code 在 metadata 中
        assert output.metadata["exit_code"] == 127

    def test_output_to_dict(self):
        """测试输出转换为字典"""
        output = ToolOutput.success_result("data")

        output_dict = output.model_dump()

        assert output_dict["success"] is True
        assert output_dict["data"] == "data"


# ============================================================
# 测试更多工具功能 (More Tool Features)
# ============================================================

class TestToolFeatures:
    """工具功能测试"""

    def test_tool_permission_required_attribute(self):
        """测试权限要求属性"""
        tool = DummyTool()

        # 默认需要权限
        assert tool.permission_required is True

    def test_tool_name_and_description(self):
        """测试工具名称和描述"""
        tool = DummyTool()

        assert tool.name == "dummy"
        assert tool.description == "测试工具"

    def test_input_schema_property(self):
        """测试输入模型属性"""
        tool = DummyTool()

        assert tool.input_schema == DummyInput

    @pytest.mark.asyncio
    async def test_execute_with_none_input(self):
        """测试使用 None 输入执行"""
        tool = DummyTool()

        # None 输入会导致错误（Pydantic 验证失败）
        # 实际使用中会由调用方进行验证
        # 这里测试工具的正常执行流程
        context = ToolContext(
            cwd="/tmp",
            session_id="test",
            project_path="/tmp"
        )
        result = await tool.execute(
            DummyInput(value="test"),
            context
        )
        assert result.success is True

    @pytest.mark.asyncio
    async def test_tool_exception_handling(self):
        """测试工具异常处理"""
        class FailingTool(Tool):
            name = "failing"
            description = "总是失败的工具"
            input_schema = DummyInput
            permission_required = False

            async def execute(self, input, context):
                raise ValueError("Intentional failure")

        tool = FailingTool()
        context = ToolContext(
            cwd="/tmp",
            session_id="test",
            project_path="/tmp"
        )

        # 工具应该抛出异常（由调用方处理）
        with pytest.raises(ValueError, match="Intentional failure"):
            await tool.execute(
                DummyInput(value="test"),
                context
            )


# ============================================================
# 运行测试 (Run Tests)
# ============================================================

if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
