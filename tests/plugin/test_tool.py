"""
============================================================
工具系统测试 (Tool System Tests)
============================================================

【模块说明】
    测试工具系统的功能

【测试覆盖】
    - ToolInput/ToolOutput 模型
    - Tool 基类
    - @tool 装饰器
    - create_input_schema
"""

import pytest
from pydantic import BaseModel
from genecode.plugin import (
    Tool,
    ToolInput,
    ToolOutput,
    ToolContext,
    tool,
    create_input_schema,
)


# ============================================================
# 测试工具类
# ============================================================

class ReadInput(ToolInput):
    """读取工具的输入模型"""
    file_path: str
    offset: int = 0


class ReadTool(Tool[ReadInput]):
    """测试用的读取工具"""

    name = "read"
    description = "读取文件"
    input_schema = ReadInput

    async def execute(self, input: ReadInput, context: ToolContext) -> ToolOutput:
        return ToolOutput.success_result(f"读取: {input.file_path}")


# ============================================================
# ToolInput/ToolOutput 测试
# ============================================================

class TestToolModels:
    """工具模型测试"""

    def test_tool_input(self):
        """测试 ToolInput 模型"""
        input = ReadInput(file_path="/test.txt")

        assert input.file_path == "/test.txt"
        assert input.offset == 0

    def test_tool_output_success(self):
        """测试成功输出"""
        output = ToolOutput.success_result("test data")

        assert output.success is True
        assert output.data == "test data"
        assert output.error is None

    def test_tool_output_error(self):
        """测试错误输出"""
        output = ToolOutput.error_result("test error")

        assert output.success is False
        assert output.data is None
        assert output.error == "test error"

    def test_tool_output_direct(self):
        """测试直接创建输出"""
        output = ToolOutput(success=True, data="result")

        assert output.success is True
        assert output.data == "result"


# ============================================================
# Tool 基类测试
# ============================================================

class TestTool:
    """工具基类测试"""

    @pytest.mark.asyncio
    async def test_tool_execute(self):
        """测试工具执行"""
        tool = ReadTool()
        input = ReadInput(file_path="/test.txt")
        context = ToolContext(
            cwd="/tmp",
            session_id="test",
            project_path="/tmp"
        )

        result = await tool.execute(input, context)

        assert result.success is True
        assert "读取: /test.txt" in result.data

    def test_tool_metadata(self):
        """测试工具元数据"""
        tool = ReadTool()

        assert tool.name == "read"
        assert tool.description == "读取文件"
        assert tool.input_schema == ReadInput


# ============================================================
# @tool 装饰器测试
# ============================================================

class TestToolDecorator:
    """工具装饰器测试"""

    def test_tool_decorator_basic(self):
        """测试基本装饰器功能"""
        @tool({
            "name": "greet",
            "description": "打招呼",
            "parameters": {"name": str},
            "execute": lambda args, ctx: f"Hello, {args['name']}!"
        })
        class GreetTool:
            pass

        tool_instance = GreetTool()

        assert tool_instance.name == "greet"
        assert tool_instance.description == "打招呼"

    @pytest.mark.asyncio
    async def test_tool_decorator_execute(self):
        """测试装饰器工具执行"""
        executed = []

        @tool({
            "name": "test",
            "description": "测试",
            "parameters": {"value": str},
            "execute": lambda args, ctx: executed.append(args['value'])
        })
        class TestTool:
            pass

        tool_instance = TestTool()

        # 创建输入
        from genecode.plugin import create_input_schema
        input_schema = create_input_schema({"value": str})
        input_obj = input_schema(value="test_value")

        context = ToolContext(cwd="/", session_id="test", project_path="/")

        result = await tool_instance.execute(input_obj, context)

        assert result.success is True
        assert executed == ["test_value"]

    def test_tool_decorator_no_parameters(self):
        """测试无参数装饰器"""
        @tool({
            "name": "noparam",
            "description": "无参数",
            "parameters": {},
            "execute": lambda args, ctx: "ok"
        })
        class NoParamTool:
            pass

        tool_instance = NoParamTool()

        assert tool_instance.name == "noparam"


# ============================================================
# create_input_schema 测试
# ============================================================

class TestCreateInputSchema:
    """动态输入模型创建测试"""

    def test_create_with_parameters(self):
        """测试带参数的模型创建"""
        schema = create_input_schema({"name": str, "age": int})

        # 可以实例化
        obj = schema(name="Alice", age=30)

        assert obj.name == "Alice"
        assert obj.age == 30

    def test_create_empty(self):
        """测试空参数模型创建"""
        schema = create_input_schema({})

        # 可以实例化
        obj = schema()

        assert isinstance(obj, ToolInput)
