"""
LSP 模块单元测试

测试覆盖:
- LSP 协议消息编解码
- LSPClient 基类功能
- LSPManager 单例和路由
- PythonLSPClient 具体实现

使用 pytest 和 pytest-asyncio 运行测试
"""

import asyncio
import json
from unittest.mock import AsyncMock, MagicMock, Mock, patch

import pytest

from genecode.extensions.lsp.client import LSPClient, LSPError
from genecode.extensions.lsp.manager import LSPManager
from genecode.extensions.lsp.python import PythonLSPClient
from genecode.extensions.lsp.protocol import (
    DiagnosticSeverity,
    encode_lsp_message,
    LSPMethod,
    LSPNotification,
    LSPRequest,
    LSPResponse,
    Position,
    Range,
    decode_lsp_message,
)


# ============================================================
# LSP 协议测试 (LSP Protocol Tests)
# ============================================================

class TestLSPProtocol:
    """LSP 协议测试"""

    def test_lsp_request_to_dict(self):
        """测试 LSP 请求转换为字典"""
        request = LSPRequest(
            id=1,
            method="initialize",
            params={"processId": None}
        )
        result = request.to_dict()

        assert result["jsonrpc"] == "2.0"
        assert result["id"] == 1
        assert result["method"] == "initialize"
        assert result["params"]["processId"] is None

    def test_lsp_request_to_json(self):
        """测试 LSP 请求序列化为 JSON"""
        request = LSPRequest(
            id=1,
            method="initialize",
            params={}
        )
        json_str = request.to_json()

        data = json.loads(json_str)
        assert data["jsonrpc"] == "2.0"
        assert data["id"] == 1
        assert data["method"] == "initialize"

    def test_lsp_notification_to_dict(self):
        """测试 LSP 通知转换为字典"""
        notification = LSPNotification(
            method="initialized",
            params={}
        )
        result = notification.to_dict()

        assert result["jsonrpc"] == "2.0"
        assert result["method"] == "initialized"
        assert "id" not in result

    def test_encode_lsp_message(self):
        """测试 LSP 消息编码"""
        request = LSPRequest(
            id=1,
            method="test",
            params={"key": "value"}
        )
        encoded = encode_lsp_message(request)

        # 检查格式
        encoded_str = encoded.decode('utf-8')
        assert encoded_str.startswith("Content-Length:")
        assert "\r\n\r\n" in encoded_str

        # 提取并验证 JSON 部分
        parts = encoded_str.split("\r\n\r\n", 1)
        json_str = parts[1]
        data = json.loads(json_str)
        assert data["id"] == 1
        assert data["method"] == "test"

    def test_decode_lsp_message_single(self):
        """测试解码单条 LSP 消息"""
        json_data = {"jsonrpc": "2.0", "id": 1, "result": {}}
        json_str = json.dumps(json_data)
        message = f"Content-Length: {len(json_str)}\r\n\r\n{json_str}"

        messages = decode_lsp_message(message.encode('utf-8'))

        assert len(messages) == 1
        assert messages[0]["id"] == 1

    def test_decode_lsp_message_multiple(self):
        """测试解码多条 LSP 消息"""
        json1 = {"jsonrpc": "2.0", "id": 1, "result": {}}
        json2 = {"jsonrpc": "2.0", "id": 2, "result": {}}

        msg1 = f"Content-Length: {len(json.dumps(json1))}\r\n\r\n{json.dumps(json1)}"
        msg2 = f"Content-Length: {len(json.dumps(json2))}\r\n\r\n{json.dumps(json2)}"

        messages = decode_lsp_message((msg1 + msg2).encode('utf-8'))

        assert len(messages) == 2
        assert messages[0]["id"] == 1
        assert messages[1]["id"] == 2

    def test_lsp_response_success(self):
        """测试成功响应"""
        response = LSPResponse(
            id=1,
            result={"status": "success"}
        )

        assert response.is_success() is True
        assert response.is_error() is False

    def test_lsp_response_error(self):
        """测试错误响应"""
        response = LSPResponse(
            id=1,
            error={"code": -32600, "message": "Invalid Request"}
        )

        assert response.is_success() is False
        assert response.is_error() is True

    def test_lsp_position(self):
        """测试位置类型"""
        pos = Position(line=5, character=10)
        result = pos.to_dict()

        assert result["line"] == 5
        assert result["character"] == 10

    def test_lsp_range(self):
        """测试范围类型"""
        range_obj = Range(
            start=Position(line=0, character=0),
            end=Position(line=5, character=10)
        )
        result = range_obj.to_dict()

        assert result["start"]["line"] == 0
        assert result["end"]["line"] == 5

    def test_diagnostic_severity(self):
        """测试诊断严重程度"""
        assert DiagnosticSeverity.ERROR == 1
        assert DiagnosticSeverity.WARNING == 2
        assert DiagnosticSeverity.INFORMATION == 3
        assert DiagnosticSeverity.HINT == 4


# ============================================================
# LSPClient 测试
# ============================================================

class MockLSPClient(LSPClient):
    """用于测试的 LSP 客户端"""

    def get_file_extensions(self):
        return [".mock"]


class TestLSPClient:
    """LSP 客户端测试"""

    def test_init(self):
        """测试初始化"""
        client = MockLSPClient(command="mock-lsp", args=["--verbose"])

        assert client.command == "mock-lsp"
        assert client.args == ["--verbose"]
        assert client.process is None
        assert client.request_id == 0
        assert client.initialized is False

    def test_next_id(self):
        """测试请求 ID 生成"""
        client = MockLSPClient(command="mock-lsp")

        assert client._next_id() == 1
        assert client._next_id() == 2
        assert client._next_id() == 3

    @pytest.mark.asyncio
    async def test_start_already_started(self):
        """测试重复启动"""
        client = MockLSPClient(command="mock-lsp")

        # Mock 进程
        mock_process = AsyncMock()
        mock_process.stdin = AsyncMock()
        mock_process.stdout = AsyncMock()
        client.process = mock_process
        client.initialized = True

        with pytest.raises(RuntimeError, match="进程已启动"):
            await client.start("/path/to/project")

    @pytest.mark.asyncio
    async def test_send_request_not_started(self):
        """测试未启动时发送请求"""
        client = MockLSPClient(command="mock-lsp")

        with pytest.raises(RuntimeError, match="进程未启动"):
            await client._send_request("test", {})

    @pytest.mark.asyncio
    async def test_read_response_not_started(self):
        """测试未启动时读取响应"""
        client = MockLSPClient(command="mock-lsp")

        with pytest.raises(RuntimeError, match="进程未启动"):
            await client._read_response(1)


# ============================================================
# LSPManager 测试
# ============================================================

class TestLSPManager:
    """LSP 管理器测试"""

    def test_singleton(self):
        """测试单例模式"""
        manager1 = LSPManager.get_instance()
        manager2 = LSPManager.get_instance()

        assert manager1 is manager2

    def test_register_client_class(self):
        """测试注册客户端类"""
        LSPManager.register_client_class([".test"], MockLSPClient)

        assert ".test" in LSPManager._client_classes
        assert LSPManager._client_classes[".test"] is MockLSPClient

    def test_list_supported_extensions(self):
        """测试列出支持的扩展名"""
        LSPManager.register_client_class([".xyz"], MockLSPClient)

        manager = LSPManager()
        extensions = manager.list_supported_extensions()

        assert ".xyz" in extensions

    def test_is_supported(self):
        """测试检查文件是否支持"""
        # 使用一个不太可能被其他测试注册的扩展名
        test_ext = ".unittest_mock_xyz"

        manager = LSPManager()
        # 注册后应该支持
        LSPManager.register_client_class([test_ext], MockLSPClient)
        assert manager.is_supported(f"test{test_ext}") is True
        # 未注册的扩展名不应该支持
        assert manager.is_supported("test.never_registered_ext") is False

    def test_get_project_root(self):
        """测试获取项目根目录"""
        manager = LSPManager()

        # 创建临时目录结构进行测试
        import tempfile
        import os

        with tempfile.TemporaryDirectory() as tmpdir:
            # 测试文件所在目录
            test_file = os.path.join(tmpdir, "test.py")
            root = manager._get_project_root(test_file)
            assert root == tmpdir

    @pytest.mark.asyncio
    async def test_get_client_unsupported(self):
        """测试获取不支持的文件类型"""
        manager = LSPManager()

        # 清空注册表以确保不支持测试文件
        original = LSPManager._client_classes.copy()
        LSPManager._client_classes.clear()

        try:
            client = await manager.get_client("test.unsupported")
            assert client is None
        finally:
            # 恢复注册表
            LSPManager._client_classes = original


# ============================================================
# PythonLSPClient 测试
# ============================================================

class TestPythonLSPClient:
    """Python LSP 客户端测试"""

    def test_init(self):
        """测试初始化"""
        client = PythonLSPClient()

        assert client.command == "pylsp"
        assert client.args == []

    def test_get_file_extensions(self):
        """测试获取支持的文件扩展名"""
        client = PythonLSPClient()
        extensions = client.get_file_extensions()

        assert ".py" in extensions
        assert ".pyi" in extensions

    def test_auto_register(self):
        """测试自动注册到 LSPManager"""
        # PythonLSPClient 在模块导入时自动注册
        assert ".py" in LSPManager._client_classes
        assert LSPManager._client_classes[".py"] is PythonLSPClient


# ============================================================
# 集成测试 (Integration Tests)
# ============================================================

class TestLSPIntegration:
    """LSP 集成测试"""

    @pytest.mark.asyncio
    async def test_full_workflow_mock(self):
        """测试完整工作流（模拟）"""
        # 这个测试使用 mock 来模拟 LSP 服务器
        # 实际测试需要安装 pylsp

        manager = LSPManager.get_instance()

        # 检查支持 Python 文件
        assert manager.is_supported("test.py") is True

        # 获取客户端（由于 pylsp 可能未安装，这里只测试注册）
        client_class = LSPManager._client_classes.get(".py")
        assert client_class is PythonLSPClient


# ============================================================
# 运行测试 (Run Tests)
# ============================================================

if __name__ == "__main__":
    pytest.main([__file__, "-v"])
