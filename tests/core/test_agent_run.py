"""
============================================================
GeneCode - 代理运行方法测试
============================================================

【测试范围】
    1. BuildAgent.run 方法
    2. PlanAgent.run 方法
    3. ExploreAgent.run 方法
    4. DebugAgent.run 方法
    5. GeneralAgent.run 方法

【测试框架】
    - pytest
    - pytest-asyncio
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from genecode.core.agent import (
    BuildAgent,
    PlanAgent,
    ExploreAgent,
    DebugAgent,
    GeneralAgent,
)
from genecode.core.llm import Chunk
from genecode.session import get_session_manager
from genecode.core.tool.tools.read import ReadTool
from genecode.core.tool.tools.write import WriteTool
from genecode.core.tool.tools.bash import BashTool
from genecode.core.tool.tools.glob import GlobTool
from genecode.core.tool.tools.grep import GrepTool


# ============================================================
# 辅助函数 (Helper Functions)
# ============================================================

def create_mock_provider():
    """创建 mock LLM provider"""
    provider = MagicMock()

    async def mock_generate(messages, tools):
        """模拟生成响应"""
        # 返回文本块
        yield Chunk(type="text", content="Hello, this is a test response.")
        yield Chunk(type="text", content=" Here is more text.")

    provider.generate = mock_generate
    return provider


def create_mock_config():
    """创建 mock 配置"""
    config = MagicMock()
    config.model = "test-model"
    config.provider = {
        "anthropic": MagicMock(
            api_key="test-key",
            base_url="https://api.test.com"
        )
    }
    return config


def create_mock_provider_with_tool_call():
    """创建带工具调用的 mock LLM provider"""
    provider = MagicMock()

    async def mock_generate(messages, tools):
        """模拟生成响应"""
        # 返回文本块
        yield Chunk(type="text", content="I'll help you with that.")
        # 返回工具调用
        yield Chunk(type="tool_call", tool_name="read", tool_args={"file_path": "/tmp/test.txt"})
        # 返回更多文本
        yield Chunk(type="text", content="Done!")

    provider.generate = mock_generate
    return provider


# ============================================================
# 测试 BuildAgent.run (Test BuildAgent.run)
# ============================================================

class TestBuildAgentRun:
    """BuildAgent.run 方法测试"""

    @pytest.mark.asyncio
    async def test_run_with_text_only(self):
        """测试只返回文本的运行"""
        session_manager = get_session_manager()
        session = session_manager.create_session(
            project_path="/tmp/test",
            agent_name="build"
        )

        agent = BuildAgent()

        with patch("genecode.core.agent.LLMProviderFactory") as mock_factory:
            with patch("genecode.core.agent.get_config") as mock_get_config:
                mock_factory_instance = MagicMock()
                mock_factory.return_value = mock_factory_instance
                mock_factory_instance.create = MagicMock(return_value=create_mock_provider())
                mock_get_config.return_value = create_mock_config()

                chunks = []
                async for chunk in agent.run(session.id, "Hello"):
                    chunks.append(chunk)

                assert len(chunks) == 2
                assert chunks[0].type == "text"
                assert "test response" in chunks[0].content

    @pytest.mark.asyncio
    async def test_run_with_tool_call(self):
        """测试包含工具调用的运行"""
        import tempfile
        from pathlib import Path

        with tempfile.TemporaryDirectory() as tmpdir:
            test_file = Path(tmpdir, "test.txt")
            test_file.write_text("Test content")

            session_manager = get_session_manager()
            session = session_manager.create_session(
                project_path=tmpdir,
                agent_name="build"
            )

            agent = BuildAgent()

            with patch("genecode.core.agent.LLMProviderFactory") as mock_factory:
                with patch("genecode.core.agent.get_config") as mock_get_config:
                    mock_factory_instance = MagicMock()
                    mock_factory.return_value = mock_factory_instance
                    mock_factory_instance.create = MagicMock(return_value=create_mock_provider_with_tool_call())
                    mock_get_config.return_value = create_mock_config()

                    chunks = []
                    async for chunk in agent.run(session.id, "Read the file"):
                        chunks.append(chunk)

                    # 应该包含文本
                    assert any(c.type == "text" for c in chunks)


# ============================================================
# 测试 PlanAgent.run (Test PlanAgent.run)
# ============================================================

class TestPlanAgentRun:
    """PlanAgent.run 方法测试"""

    @pytest.mark.asyncio
    async def test_run_with_read_only_tools(self):
        """测试使用只读工具运行"""
        session_manager = get_session_manager()
        session = session_manager.create_session(
            project_path="/tmp/test",
            agent_name="plan"
        )

        agent = PlanAgent()

        with patch("genecode.core.agent.LLMProviderFactory") as mock_factory:
            with patch("genecode.core.agent.get_config") as mock_get_config:
                mock_factory_instance = MagicMock()
                mock_factory.return_value = mock_factory_instance
                mock_factory_instance.create = MagicMock(return_value=create_mock_provider())
                mock_get_config.return_value = create_mock_config()

                chunks = []
                async for chunk in agent.run(session.id, "Analyze this project"):
                    chunks.append(chunk)

                assert len(chunks) >= 1
                assert chunks[0].type == "text"


# ============================================================
# 测试 ExploreAgent.run (Test ExploreAgent.run)
# ============================================================

class TestExploreAgentRun:
    """ExploreAgent.run 方法测试"""

    @pytest.mark.asyncio
    async def test_run_for_exploration(self):
        """测试探索式运行"""
        session_manager = get_session_manager()
        session = session_manager.create_session(
            project_path="/tmp/test",
            agent_name="explore"
        )

        agent = ExploreAgent()

        with patch("genecode.core.agent.LLMProviderFactory") as mock_factory:
            with patch("genecode.core.agent.get_config") as mock_get_config:
                mock_factory_instance = MagicMock()
                mock_factory.return_value = mock_factory_instance
                mock_factory_instance.create = MagicMock(return_value=create_mock_provider())
                mock_get_config.return_value = create_mock_config()

                chunks = []
                async for chunk in agent.run(session.id, "Find all Python files"):
                    chunks.append(chunk)

                assert len(chunks) >= 1


# ============================================================
# 测试 DebugAgent.run (Test DebugAgent.run)
# ============================================================

class TestDebugAgentRun:
    """DebugAgent.run 方法测试"""

    @pytest.mark.asyncio
    async def test_run_with_debugging(self):
        """测试调试运行"""
        session_manager = get_session_manager()
        session = session_manager.create_session(
            project_path="/tmp/test",
            agent_name="debug"
        )

        agent = DebugAgent()

        with patch("genecode.core.agent.LLMProviderFactory") as mock_factory:
            with patch("genecode.core.agent.get_config") as mock_get_config:
                mock_factory_instance = MagicMock()
                mock_factory.return_value = mock_factory_instance
                mock_factory_instance.create = MagicMock(return_value=create_mock_provider())
                mock_get_config.return_value = create_mock_config()

                chunks = []
                async for chunk in agent.run(session.id, "Help debug this error"):
                    chunks.append(chunk)

                assert len(chunks) >= 1


# ============================================================
# 测试 GeneralAgent.run (Test GeneralAgent.run)
# ============================================================

class TestGeneralAgentRun:
    """GeneralAgent.run 方法测试"""

    @pytest.mark.asyncio
    async def test_run_multi_step_task(self):
        """测试多步骤任务运行"""
        session_manager = get_session_manager()
        session = session_manager.create_session(
            project_path="/tmp/test",
            agent_name="general"
        )

        agent = GeneralAgent()

        with patch("genecode.core.agent.LLMProviderFactory") as mock_factory:
            with patch("genecode.core.agent.get_config") as mock_get_config:
                mock_factory_instance = MagicMock()
                mock_factory.return_value = mock_factory_instance
                mock_factory_instance.create = MagicMock(return_value=create_mock_provider())
                mock_get_config.return_value = create_mock_config()

                chunks = []
                async for chunk in agent.run(session.id, "Complete this complex task"):
                    chunks.append(chunk)

                assert len(chunks) >= 1


# ============================================================
# 测试权限配置 (Test Permission Configuration)
# ============================================================

class TestAgentPermissionConfig:
    """代理权限配置测试"""

    def test_build_agent_permissions(self):
        """测试 BuildAgent 权限配置"""
        agent = BuildAgent()

        # BuildAgent 默认没有特殊权限限制
        # 权限主要通过 permission_engine 控制
        assert agent.permission_engine is not None

    def test_plan_agent_permissions(self):
        """测试 PlanAgent 权限配置"""
        agent = PlanAgent()

        # PlanAgent 有只读权限
        assert agent.config.permission.get("read") == "allow"
        assert agent.config.permission.get("write") == "deny"
        assert agent.config.permission.get("bash") == "deny"

    def test_explore_agent_permissions(self):
        """测试 ExploreAgent 权限配置"""
        agent = ExploreAgent()

        # ExploreAgent 有只读权限
        assert agent.config.permission.get("read") == "allow"
        assert agent.config.permission.get("write") == "deny"
        assert agent.config.permission.get("bash") == "deny"

    def test_debug_agent_permissions(self):
        """测试 DebugAgent 权限配置"""
        agent = DebugAgent()

        # DebugAgent 需要询问权限
        assert agent.config.permission.get("read") == "allow"
        assert agent.config.permission.get("write") == "ask"
        assert agent.config.permission.get("bash") == "ask"

    def test_general_agent_permissions(self):
        """测试 GeneralAgent 权限配置"""
        agent = GeneralAgent()

        # GeneralAgent 有读写权限，bash 需要询问
        assert agent.config.permission.get("read") == "allow"
        assert agent.config.permission.get("write") == "allow"
        assert agent.config.permission.get("bash") == "ask"


# ============================================================
# 测试系统提示词 (Test System Prompts)
# ============================================================

class TestAgentSystemPrompts:
    """代理系统提示词测试"""

    def test_build_agent_system_prompt(self):
        """测试 BuildAgent 系统提示词"""
        agent = BuildAgent()

        assert "GeneCode" in agent.config.system_prompt
        assert "编程助手" in agent.config.system_prompt or "assistant" in agent.config.system_prompt.lower()

    def test_plan_agent_system_prompt(self):
        """测试 PlanAgent 系统提示词"""
        agent = PlanAgent()

        assert "规划" in agent.config.system_prompt
        assert "只读" in agent.config.system_prompt

    def test_explore_agent_system_prompt(self):
        """测试 ExploreAgent 系统提示词"""
        agent = ExploreAgent()

        assert "探索" in agent.config.system_prompt
        assert "快速" in agent.config.system_prompt

    def test_debug_agent_system_prompt(self):
        """测试 DebugAgent 系统提示词"""
        agent = DebugAgent()

        assert "调试" in agent.config.system_prompt

    def test_general_agent_system_prompt(self):
        """测试 GeneralAgent 系统提示词"""
        agent = GeneralAgent()

        assert "通用" in agent.config.system_prompt or "general" in agent.config.name


# ============================================================
# 运行测试 (Run Tests)
# ============================================================

if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
