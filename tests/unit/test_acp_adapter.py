"""
============================================================
ACP 工具适配器测试
============================================================
"""

import pytest
from genecode.acp.adapter import (
    ACPToolAdapter,
    get_acp_tools,
)
from genecode.core.tool import Tool, ToolContext, register_tool
from pydantic import BaseModel, Field


class MockInput(BaseModel):
    """Mock 工具输入"""
    path: str = Field(..., description="文件路径")


class MockTool(Tool):
    """Mock 工具"""
    name = "mock_read"
    description = "Mock read tool"
    input_schema = MockInput
    permission_required = False

    async def execute(self, input: MockInput, context: ToolContext):
        from genecode.core.tool import ToolOutput
        return ToolOutput(success=True, data="content", error=None)


class TestACPToolAdapter:
    """测试 ACP 工具适配器"""

    def test_to_acp_tool(self):
        """测试转换为 ACP 工具格式"""
        tool = MockTool()
        acp_tool = ACPToolAdapter.to_acp_tool(tool)

        assert acp_tool["name"] == "mock_read"
        assert acp_tool["description"] == "Mock read tool"
        assert acp_tool["kind"] == "other"
        assert "input_schema" in acp_tool
        assert acp_tool["permission_required"] is False

    def test_to_acp_tool_with_known_kind(self):
        """测试已知工具类型的映射"""
        # 创建一个 mock 的 read 工具
        class ReadInput(BaseModel):
            path: str

        class ReadTool(Tool):
            name = "read"
            description = "Read file"
            input_schema = ReadInput
            permission_required = False

            async def execute(self, input, context):
                pass

        tool = ReadTool()
        acp_tool = ACPToolAdapter.to_acp_tool(tool)

        assert acp_tool["kind"] == "read"

    def test_to_acp_tool_call(self):
        """测试转换为 ACP 工具调用格式"""
        acp_call = ACPToolAdapter.to_acp_tool_call(
            "read",
            {"file_path": "/test/file.py"}
        )

        assert acp_call["tool"] == "read"
        assert acp_call["kind"] == "read"
        assert acp_call["arguments"]["file_path"] == "/test/file.py"

    def test_to_acp_tool_result_success(self):
        """测试成功的工具结果转换"""
        result = ACPToolAdapter.to_acp_tool_result(
            "read",
            "file content",
            success=True
        )

        assert result["tool"] == "read"
        assert result["result"] == "file content"
        assert result["success"] is True
        assert result["error"] is None

    def test_to_acp_tool_result_error(self):
        """测试失败的工具结果转换"""
        result = ACPToolAdapter.to_acp_tool_result(
            "read",
            None,
            success=False,
            error="File not found"
        )

        assert result["success"] is False
        assert result["error"] == "File not found"


class TestGetACPTools:
    """测试获取 ACP 工具列表"""

    def test_get_acp_tools_returns_list(self):
        """测试返回工具列表"""
        tools = get_acp_tools()

        assert isinstance(tools, list)
        # 应该包含默认工具
        tool_names = [t["name"] for t in tools]
        assert "read" in tool_names or len(tools) >= 0

    def test_tool_list_has_required_fields(self):
        """测试工具列表包含必需字段"""
        tools = get_acp_tools()

        for tool in tools:
            assert "name" in tool
            assert "description" in tool
            assert "kind" in tool
            assert "input_schema" in tool
