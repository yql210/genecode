"""Phase 6 集成测试"""
import pytest

class TestPhase6Integration:
    """Phase 6 集成测试"""

    def test_lsp_module_available(self):
        """测试 LSP 模块可用"""
        from genecode.extensions.lsp import LSPManager, get_lsp_manager, PythonLSPClient
        assert LSPManager is not None
        assert get_lsp_manager is not None

    def test_mcp_module_available(self):
        """测试 MCP 模块可用"""
        from genecode.extensions.mcp import MCPManager, get_mcp_manager, MCPClient, MCPServer
        assert MCPManager is not None
        assert get_mcp_manager is not None

    def test_pty_module_available(self):
        """测试 PTY 模块可用"""
        from genecode.extensions.pty import PTYManager, get_pty_manager, PTYSession
        assert PTYManager is not None
        assert get_pty_manager is not None

    def test_session_compactor_available(self):
        """测试会话压缩器可用"""
        from genecode.session.compactor import SessionCompactor
        assert SessionCompactor is not None

    def test_session_advanced_available(self):
        """测试会话高级功能可用"""
        from genecode.session.advanced import SessionAdvanced
        assert SessionAdvanced is not None

    def test_session_share_available(self):
        """测试会话分享可用"""
        from genecode.session.share import SessionShare, SessionShareManager
        assert SessionShare is not None

    def test_command_module_available(self):
        """测试命令模块可用"""
        from genecode.command import CommandRegistry, CommandExecutor
        assert CommandRegistry is not None

    def test_event_module_available(self):
        """测试事件模块可用"""
        from genecode.event import EventBus, get_event_bus
        assert EventBus is not None

if __name__ == "__main__":
    pytest.main([__file__, "-v"])
