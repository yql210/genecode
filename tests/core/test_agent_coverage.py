"""
============================================================
GeneCode - 代理模块扩展测试
============================================================

【测试范围】
    1. AgentState 数据模型
    2. AgentConfig 数据模型
    3. Agent 基类方法
    4. _handle_tool_call 路径
    5. AgentFactory 工厂方法

【测试框架】
    - pytest
    - pytest-asyncio
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from genecode.core.agent import (
    AgentState,
    AgentConfig,
    Agent,
    BuildAgent,
    PlanAgent,
    ExploreAgent,
    DebugAgent,
    GeneralAgent,
    AgentFactory
)
from genecode.core.llm import Chunk
from genecode.session import get_session_manager
from genecode.permission import PermissionAction

# 导入工具以确保它们被注册
from genecode.core.tool.tools.read import ReadTool
from genecode.core.tool.tools.write import WriteTool
from genecode.core.tool.tools.bash import BashTool
from genecode.core.tool.tools.glob import GlobTool
from genecode.core.tool.tools.grep import GrepTool


# ============================================================
# 测试 AgentState (Test AgentState)
# ============================================================

class TestAgentState:
    """AgentState 测试"""

    def test_agent_state_creation(self):
        """测试创建代理状态"""
        state = AgentState(
            session_id="test_session",
            agent_name="build"
        )

        assert state.session_id == "test_session"
        assert state.agent_name == "build"
        assert state.messages == []
        assert state.current_task is None
        assert state.is_running is False

    def test_agent_state_with_all_fields(self):
        """测试包含所有字段的状态"""
        from genecode.core.llm import LLMessage

        state = AgentState(
            session_id="test_session",
            agent_name="plan",
            messages=[LLMessage(role="user", content="Hello")],
            current_task="Analyze code",
            is_running=True
        )

        assert state.current_task == "Analyze code"
        assert state.is_running is True
        assert len(state.messages) == 1


# ============================================================
# 测试 AgentConfig (Test AgentConfig)
# ============================================================

class TestAgentConfig:
    """AgentConfig 测试"""

    def test_agent_config_defaults(self):
        """测试默认配置"""
        config = AgentConfig(name="test")

        assert config.name == "test"
        assert config.description == "AI 编程代理"
        assert config.model is None
        assert config.permission == {}
        assert config.system_prompt == "你是一个 AI 编程助手，可以帮助用户完成各种编程任务。"

    def test_agent_config_with_custom_fields(self):
        """测试自定义配置"""
        config = AgentConfig(
            name="custom",
            description="Custom agent",
            model="claude-3",
            permission={"read": "allow"},
            system_prompt="Custom prompt"
        )

        assert config.name == "custom"
        assert config.description == "Custom agent"
        assert config.model == "claude-3"
        assert config.permission == {"read": "allow"}


# ============================================================
# 测试 Agent 基类 (Test Agent Base Class)
# ============================================================

class TestAgentBaseClass:
    """Agent 基类测试"""

    def test_agent_init_with_permission(self):
        """测试代理初始化时加载权限"""
        # 使用 BuildAgent 作为具体实现
        agent = BuildAgent()

        # 验证权限引擎加载了规则
        assert agent.permission_engine is not None

    def test_agent_init_without_permission(self):
        """测试代理初始化时不加载权限"""
        # 使用 ExploreAgent 作为具体实现（无自定义权限）
        agent = ExploreAgent()

        # 验证权限引擎存在
        assert agent.permission_engine is not None

    @pytest.mark.asyncio
    async def test_prepare_messages_with_system_prompt(self):
        """测试准备消息包含系统提示"""
        from genecode.session import Session

        agent = BuildAgent()
        session = Session(
            id="test",
            project_path="/tmp",
            agent_name="build"
        )

        messages = agent._prepare_messages(session)

        assert len(messages) == 1
        assert messages[0].role == "system"
        # BuildAgent 有自己的系统提示
        assert "GeneCode" in messages[0].content

    @pytest.mark.asyncio
    async def test_prepare_messages_with_history(self):
        """测试准备消息包含历史记录"""
        from genecode.session import Session, Message

        agent = BuildAgent()

        session = Session(
            id="test",
            project_path="/tmp",
            agent_name="build"
        )
        session.add_message(Message(role="user", content="Hello"))
        session.add_message(Message(role="assistant", content="Hi there"))

        messages = agent._prepare_messages(session)

        # 系统消息 + 2条历史消息
        assert len(messages) == 3
        assert messages[0].role == "system"
        assert messages[1].role == "user"
        assert messages[2].role == "assistant"


# ============================================================
# 测试 _handle_tool_call (Test _handle_tool_call)
# ============================================================

class TestHandleToolCall:
    """_handle_tool_call 方法测试"""

    @pytest.mark.asyncio
    async def test_handle_tool_call_nonexistent_tool(self):
        """测试处理不存在的工具"""
        from genecode.session import Session
        from genecode.core.agent import BuildAgent

        agent = BuildAgent()
        session = Session(
            id="test",
            project_path="/tmp",
            agent_name="build"
        )

        result = await agent._handle_tool_call(
            session,
            "nonexistent_tool",
            {}
        )

        assert "错误: 工具不存在" in result

    @pytest.mark.asyncio
    async def test_handle_tool_call_permission_denied(self):
        """测试权限拒绝"""
        from genecode.session import Session
        from genecode.core.agent import PlanAgent

        agent = PlanAgent()
        session = Session(
            id="test",
            project_path="/tmp",
            agent_name="plan"
        )

        result = await agent._handle_tool_call(
            session,
            "write",
            {"file_path": "/tmp/test.txt", "content": "test"}
        )

        assert "错误: 权限不足" in result

    @pytest.mark.asyncio
    async def test_handle_tool_call_invalid_input(self):
        """测试无效输入参数"""
        from genecode.session import Session
        from genecode.core.agent import BuildAgent

        agent = BuildAgent()
        session = Session(
            id="test",
            project_path="/tmp",
            agent_name="build"
        )

        # 传递无效参数
        result = await agent._handle_tool_call(
            session,
            "read",
            {}  # 缺少 file_path
        )

        assert "错误: 参数验证失败" in result

    @pytest.mark.asyncio
    async def test_handle_tool_call_success(self):
        """测试成功执行工具"""
        import tempfile
        from pathlib import Path
        from genecode.session import Session
        from genecode.core.agent import BuildAgent

        with tempfile.TemporaryDirectory() as tmpdir:
            test_file = Path(tmpdir, "test.txt")
            test_file.write_text("Hello, world!")

            agent = BuildAgent()
            session = Session(
                id="test",
                project_path=tmpdir,
                agent_name="build"
            )

            result = await agent._handle_tool_call(
                session,
                "read",
                {"file_path": str(test_file)}
            )

            assert "Hello, world!" in result


# ============================================================
# 测试各代理初始化 (Test Agent Initialization)
# ============================================================

class TestAgentInitialization:
    """各代理初始化测试"""

    def test_build_agent_init(self):
        """测试 BuildAgent 初始化"""
        agent = BuildAgent()

        assert agent.config.name == "build"
        assert agent.config.description == "完全访问权限的开发代理"

    def test_plan_agent_init(self):
        """测试 PlanAgent 初始化"""
        agent = PlanAgent()

        assert agent.config.name == "plan"
        assert agent.config.description == "只读规划代理"
        assert agent.config.permission["write"] == "deny"
        assert agent.config.permission["bash"] == "deny"

    def test_explore_agent_init(self):
        """测试 ExploreAgent 初始化"""
        agent = ExploreAgent()

        assert agent.config.name == "explore"
        assert agent.config.description == "只读快速分析代理"
        assert agent.config.permission["write"] == "deny"
        assert agent.config.permission["bash"] == "deny"

    def test_debug_agent_init(self):
        """测试 DebugAgent 初始化"""
        agent = DebugAgent()

        assert agent.config.name == "debug"
        assert agent.config.description == "调试专用代理"
        assert agent.config.permission["write"] == "ask"
        assert agent.config.permission["bash"] == "ask"

    def test_general_agent_init(self):
        """测试 GeneralAgent 初始化"""
        agent = GeneralAgent()

        assert agent.config.name == "general"
        assert agent.config.description == "多步骤任务执行代理"
        assert agent.config.permission["read"] == "allow"
        assert agent.config.permission["write"] == "allow"
        assert agent.config.permission["bash"] == "ask"


# ============================================================
# 测试 AgentFactory (Test AgentFactory)
# ============================================================

class TestAgentFactory:
    """AgentFactory 测试"""

    def test_factory_create_build_agent(self):
        """测试创建 build 代理"""
        agent = AgentFactory.create("build")

        assert isinstance(agent, BuildAgent)
        assert agent.config.name == "build"

    def test_factory_create_plan_agent(self):
        """测试创建 plan 代理"""
        agent = AgentFactory.create("plan")

        assert isinstance(agent, PlanAgent)
        assert agent.config.name == "plan"

    def test_factory_create_explore_agent(self):
        """测试创建 explore 代理"""
        agent = AgentFactory.create("explore")

        assert isinstance(agent, ExploreAgent)
        assert agent.config.name == "explore"

    def test_factory_create_debug_agent(self):
        """测试创建 debug 代理"""
        agent = AgentFactory.create("debug")

        assert isinstance(agent, DebugAgent)
        assert agent.config.name == "debug"

    def test_factory_create_general_agent(self):
        """测试创建 general 代理"""
        agent = AgentFactory.create("general")

        assert isinstance(agent, GeneralAgent)
        assert agent.config.name == "general"

    def test_factory_create_unknown_agent(self):
        """测试创建未知代理类型"""
        with pytest.raises(ValueError) as exc_info:
            AgentFactory.create("unknown")

        assert "未知的代理类型" in str(exc_info.value)
        assert "unknown" in str(exc_info.value)

    def test_factory_register_custom_agent(self):
        """测试注册自定义代理"""
        class CustomAgent(Agent):
            def __init__(self):
                config = AgentConfig(name="custom")
                super().__init__(config)

            async def run(self, session_id, user_message):
                yield Chunk(type="text", content="custom")

        AgentFactory.register("custom", CustomAgent)

        agent = AgentFactory.create("custom")
        assert isinstance(agent, CustomAgent)
        assert agent.config.name == "custom"


# ============================================================
# 测试代理运行错误处理 (Test Agent Error Handling)
# ============================================================

class TestAgentErrorHandling:
    """代理错误处理测试"""

    @pytest.mark.asyncio
    async def test_build_run_session_not_found(self):
        """测试 BuildAgent 会话不存在"""
        agent = BuildAgent()

        with pytest.raises(ValueError) as exc_info:
            async for _ in agent.run("nonexistent_session", "Hello"):
                pass

        assert "会话不存在" in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_plan_run_session_not_found(self):
        """测试 PlanAgent 会话不存在"""
        agent = PlanAgent()

        with pytest.raises(ValueError) as exc_info:
            async for _ in agent.run("nonexistent_session", "Hello"):
                pass

        assert "会话不存在" in str(exc_info.value)


# ============================================================
# 运行测试 (Run Tests)
# ============================================================

if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
