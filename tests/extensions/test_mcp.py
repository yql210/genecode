"""
MCP 模块单元测试

测试覆盖:
- MCP 传输层
- MCPClient 客户端
- MCPServer 服务器
- MCPManager 管理器

使用 pytest 和 pytest-asyncio 运行测试
"""

import asyncio
import json
from unittest.mock import AsyncMock, MagicMock, Mock, patch

import pytest

from genecode.extensions.mcp.client import MCPClient, MCPError, create_client
from genecode.extensions.mcp.manager import MCPManager, get_mcp_manager
from genecode.extensions.mcp.server import MCPServer
from genecode.extensions.mcp.transport import (
    MCPTransport,
    StdioTransport,
    SSETransport,
    create_transport,
)


# ============================================================
# Mock Transport for Testing
# ============================================================

class MockTransport(MCPTransport):
    """用于测试的模拟传输层"""

    def __init__(self, config=None):
        super().__init__(config or {})
        self.started = False
        self.messages = []
        self.responses = []

    async def start(self):
        self.started = True

    async def send(self, message):
        self.messages.append(message)

    async def receive(self):
        for response in self.responses:
            yield response

    async def close(self):
        self.started = False


# ============================================================
# Transport 测试
# ============================================================

class TestTransportFactory:
    """传输层工厂测试"""

    def test_create_stdio_transport(self):
        """测试创建 stdio 传输层"""
        config = {
            "type": "stdio",
            "command": "test",
            "args": ["--verbose"]
        }
        transport = create_transport(config)

        assert isinstance(transport, StdioTransport)
        assert transport.command == "test"
        assert transport.args == ["--verbose"]

    def test_create_sse_transport(self):
        """测试创建 SSE 传输层"""
        config = {
            "type": "sse",
            "url": "https://example.com/mcp"
        }
        transport = create_transport(config)

        assert isinstance(transport, SSETransport)
        assert transport.url == "https://example.com/mcp"

    def test_create_transport_invalid_type(self):
        """测试创建无效类型的传输层"""
        config = {"type": "invalid"}

        with pytest.raises(ValueError, match="不支持的传输类型"):
            create_transport(config)

    def test_create_transport_default_stdio(self):
        """测试默认创建 stdio 传输层"""
        config = {"command": "test"}
        transport = create_transport(config)

        assert isinstance(transport, StdioTransport)


class TestStdioTransport:
    """Stdio 传输层测试"""

    def test_init(self):
        """测试初始化"""
        transport = StdioTransport({
            "command": "test",
            "args": ["--verbose"],
            "env": {"TEST": "value"}
        })

        assert transport.command == "test"
        assert transport.args == ["--verbose"]
        assert transport.env == {"TEST": "value"}
        assert transport.started is False

    @pytest.mark.asyncio
    async def test_start_already_started(self):
        """测试重复启动"""
        transport = StdioTransport({"command": "test"})
        transport.started = True

        with pytest.raises(RuntimeError, match="Transport 已启动"):
            await transport.start()

    @pytest.mark.asyncio
    async def test_send_not_started(self):
        """测试未启动时发送"""
        transport = StdioTransport({"command": "test"})

        with pytest.raises(RuntimeError, match="Transport 未启动"):
            await transport.send({})

    @pytest.mark.asyncio
    async def test_receive_not_started(self):
        """测试未启动时接收"""
        transport = StdioTransport({"command": "test"})

        with pytest.raises(RuntimeError, match="Transport 未启动"):
            async for _ in transport.receive():
                pass


class TestSSETransport:
    """SSE 传输层测试"""

    def test_init(self):
        """测试初始化"""
        transport = SSETransport({
            "url": "https://example.com/mcp",
            "headers": {"Authorization": "Bearer token"}
        })

        assert transport.url == "https://example.com/mcp"
        assert transport.headers == {"Authorization": "Bearer token"}

    def test_start_not_implemented(self):
        """测试 start 未实现"""
        transport = SSETransport({"url": "https://example.com"})

        with pytest.raises(NotImplementedError, match="SSE 传输层尚未实现"):
            asyncio.run(transport.start())

    def test_send_not_implemented(self):
        """测试 send 未实现"""
        transport = SSETransport({"url": "https://example.com"})

        with pytest.raises(NotImplementedError, match="SSE 传输层尚未实现"):
            asyncio.run(transport.send({}))


# ============================================================
# MCPClient 测试
# ============================================================

class TestMCPClient:
    """MCP 客户端测试"""

    def test_init(self):
        """测试初始化"""
        transport = MockTransport()
        client = MCPClient("test", transport)

        assert client.name == "test"
        assert client.transport is transport
        assert client.initialized is False
        assert client.tools == {}

    @pytest.mark.asyncio
    async def test_start_already_initialized(self):
        """测试重复初始化"""
        transport = MockTransport()
        client = MCPClient("test", transport)
        client.initialized = True

        with pytest.raises(RuntimeError, match="MCP 客户端已启动"):
            await client.start()

    @pytest.mark.asyncio
    async def test_list_tools_not_initialized(self):
        """测试未初始化时列出工具"""
        transport = MockTransport()
        client = MCPClient("test", transport)

        with pytest.raises(RuntimeError, match="MCP 客户端未初始化"):
            await client.list_tools()

    @pytest.mark.asyncio
    async def test_call_tool_not_initialized(self):
        """测试未初始化时调用工具"""
        transport = MockTransport()
        client = MCPClient("test", transport)

        with pytest.raises(RuntimeError, match="MCP 客户端未初始化"):
            await client.call_tool("test", {})

    def test_next_id(self):
        """测试请求 ID 生成"""
        transport = MockTransport()
        client = MCPClient("test", transport)

        assert client._next_id() == 1
        assert client._next_id() == 2
        assert client._next_id() == 3


class TestMCPError:
    """MCP 错误测试"""

    def test_mcp_error_without_code(self):
        """测试不带错误码的 MCP 错误"""
        error = MCPError("Test error")

        assert str(error) == "Test error"
        assert error.code is None

    def test_mcp_error_with_code(self):
        """测试带错误码的 MCP 错误"""
        error = MCPError("Test error", code=100)

        assert str(error) == "[MCP Error 100] Test error"
        assert error.code == 100


class TestCreateClient:
    """创建客户端工厂测试"""

    def test_create_client(self):
        """测试创建客户端"""
        config = {
            "type": "stdio",
            "command": "test",
            "args": []
        }

        client = create_client("test", config)

        assert isinstance(client, MCPClient)
        assert client.name == "test"
        assert isinstance(client.transport, StdioTransport)


# ============================================================
# MCPServer 测试
# ============================================================

class TestMCPServer:
    """MCP 服务器测试"""

    def test_init(self):
        """测试初始化"""
        server = MCPServer("test", "0.1.0")

        assert server.name == "test"
        assert server.version == "0.1.0"
        assert server.tools == {}
        assert server._running is False

    def test_init_defaults(self):
        """测试默认参数初始化"""
        server = MCPServer()

        assert server.name == "genecode"
        assert server.version == "0.1.0"

    def test_register_tool(self):
        """测试注册工具"""
        server = MCPServer()

        def test_tool(args):
            return "result"

        server.register_tool("test_tool", test_tool, "Test tool")

        assert "test_tool" in server.tools
        assert server.tools["test_tool"]["func"] is test_tool
        assert server.tools["test_tool"]["description"] == "Test tool"

    async def test_handle_initialize(self):
        """测试处理 initialize 请求"""
        server = MCPServer()
        response = await server.handle_message({
            "jsonrpc": "2.0",
            "id": 1,
            "method": "initialize",
            "params": {}
        })

        assert response is not None
        assert response["id"] == 1
        assert "result" in response
        assert response["result"]["serverInfo"]["name"] == "genecode"

    async def test_handle_tools_list(self):
        """测试处理 tools/list 请求"""
        server = MCPServer()

        def test_tool(args):
            return "result"

        server.register_tool("test_tool", test_tool, "Test tool")

        response = await server.handle_message({
            "jsonrpc": "2.0",
            "id": 2,
            "method": "tools/list",
            "params": {}
        })

        assert response is not None
        assert "result" in response
        tools = response["result"]["tools"]
        assert len(tools) == 1
        assert tools[0]["name"] == "test_tool"

    async def test_handle_tools_call(self):
        """测试处理 tools/call 请求"""
        server = MCPServer()

        async def test_tool(args):
            return f"Called with: {args}"

        server.register_tool("test_tool", test_tool, "Test tool")

        response = await server.handle_message({
            "jsonrpc": "2.0",
            "id": 3,
            "method": "tools/call",
            "params": {
                "name": "test_tool",
                "arguments": {"arg1": "value1"}
            }
        })

        assert response is not None
        assert "result" in response
        assert "content" in response["result"]

    async def test_handle_unknown_method(self):
        """测试处理未知方法"""
        server = MCPServer()

        response = await server.handle_message({
            "jsonrpc": "2.0",
            "id": 4,
            "method": "unknown_method",
            "params": {}
        })

        assert response is not None
        assert "error" in response
        assert response["error"]["code"] == -32601

    async def test_handle_notification(self):
        """测试处理通知"""
        server = MCPServer()

        response = await server.handle_message({
            "jsonrpc": "2.0",
            "method": "notifications/initialized",
            "params": {}
        })

        # 通知没有响应
        assert response is None

    def test_stop(self):
        """测试停止服务器"""
        server = MCPServer()
        server._running = True

        server.stop()

        assert server._running is False


# ============================================================
# MCPManager 测试
# ============================================================

class TestMCPManager:
    """MCP 管理器测试"""

    def test_singleton(self):
        """测试单例模式"""
        manager1 = MCPManager.get_instance()
        manager2 = MCPManager.get_instance()

        assert manager1 is manager2

    def test_init(self):
        """测试初始化"""
        manager = MCPManager()

        assert manager._clients == {}
        assert manager._server is None

    def test_get_server(self):
        """测试获取服务器"""
        manager = MCPManager()

        server1 = manager.get_server()
        server2 = manager.get_server()

        assert server1 is server2
        assert isinstance(server1, MCPServer)

    def test_register_server_tool(self):
        """测试注册服务器工具"""
        manager = MCPManager()

        def test_tool(args):
            return "result"

        manager.register_server_tool("test_tool", test_tool, "Test tool")

        server = manager.get_server()
        assert "test_tool" in server.tools

    def test_list_clients(self):
        """测试列出客户端"""
        manager = MCPManager()

        # 添加模拟客户端
        mock_client = Mock(spec=MCPClient)
        manager._clients["test"] = mock_client

        clients = manager.list_clients()
        assert clients == ["test"]

    def test_list_server_tools(self):
        """测试列出服务器工具"""
        manager = MCPManager()

        def test_tool(args):
            return "result"

        manager.register_server_tool("test_tool", test_tool)

        tools = manager.list_server_tools()
        assert "test_tool" in tools

    @pytest.mark.asyncio
    async def test_unload_server(self):
        """测试卸载服务器"""
        manager = MCPManager()

        # 添加模拟客户端
        mock_client = Mock(spec=MCPClient)
        mock_client.stop = AsyncMock()
        manager._clients["test"] = mock_client

        await manager.unload_server("test")

        assert "test" not in manager._clients
        mock_client.stop.assert_called_once()

    @pytest.mark.asyncio
    async def test_close_all_clients(self):
        """测试关闭所有客户端"""
        manager = MCPManager()

        # 添加模拟客户端
        mock_client1 = Mock(spec=MCPClient)
        mock_client1.stop = AsyncMock()
        mock_client2 = Mock(spec=MCPClient)
        mock_client2.stop = AsyncMock()

        manager._clients = {"test1": mock_client1, "test2": mock_client2}

        await manager.close_all_clients()

        assert manager._clients == {}
        mock_client1.stop.assert_called_once()
        mock_client2.stop.assert_called_once()

    def test_stop_server(self):
        """测试停止服务器"""
        manager = MCPManager()

        # 获取服务器
        server = manager.get_server()
        server._running = True

        manager.stop_server()

        assert manager._server is None


class TestGetMCPManager:
    """获取 MCP 管理器测试"""

    def test_get_mcp_manager(self):
        """测试获取 MCP 管理器"""
        manager = get_mcp_manager()

        assert isinstance(manager, MCPManager)
        assert manager is get_mcp_manager()


# ============================================================
# 集成测试
# ============================================================

class TestMCPIntegration:
    """MCP 集成测试"""

    def test_manager_server_integration(self):
        """测试管理器服务器集成"""
        manager = get_mcp_manager()

        # 注册工具
        async def test_tool(args):
            return f"Result: {args}"

        manager.register_server_tool("integration_test", test_tool)

        # 验证工具已注册
        tools = manager.list_server_tools()
        assert "integration_test" in tools

        # 获取服务器
        server = manager.get_server()
        assert "integration_test" in server.tools


# ============================================================
# 运行测试
# ============================================================

if __name__ == "__main__":
    pytest.main([__file__, "-v"])
