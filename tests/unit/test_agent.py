"""
============================================================
GeneCode - 代理系统模块测试
============================================================

【测试范围】
    1. 代理状态
    2. 代理配置
    3. 代理基类
    4. Build 代理
    5. 代理工厂

【测试框架】
    - pytest
    - pytest-asyncio
"""

import pytest
from typing import Any, AsyncIterator, Dict, List, Optional
from unittest.mock import AsyncMock, MagicMock, patch
from abc import ABC, abstractmethod

from genecode.core.agent import (
    AgentState,
    AgentConfig,
    Agent,
    BuildAgent,
    AgentFactory,
)
from genecode.core.llm import LLMessage, Chunk
from genecode.session import Session, Message, get_session_manager
from genecode.permission import PermissionEngine, PermissionAction


# ============================================================
# 测试代理状态 (Test Agent State)
# ============================================================

class TestAgentState:
    """AgentState 测试"""

    def test_create_state(self):
        """测试创建状态

        【测试目标】验证状态模型创建
        """
        state = AgentState(
            session_id="sess-123",
            agent_name="build"
        )

        assert state.session_id == "sess-123"
        assert state.agent_name == "build"
        assert state.messages == []
        assert state.current_task is None
        assert state.is_running is False

    def test_state_with_task(self):
        """测试带任务的状态

        【测试场景】
            - 设置当前任务
            - 任务应该被存储
        """
        state = AgentState(
            session_id="sess-123",
            agent_name="build",
            current_task="Write a function"
        )

        assert state.current_task == "Write a function"

    def test_state_running(self):
        """测试运行状态

        【测试场景】
            - 设置运行标志
            - 状态应该正确反映
        """
        state = AgentState(
            session_id="sess-123",
            agent_name="build",
            is_running=True
        )

        assert state.is_running is True


# ============================================================
# 测试代理配置 (Test Agent Config)
# ============================================================

class TestAgentConfig:
    """AgentConfig 测试"""

    def test_create_config(self):
        """测试创建配置

        【测试目标】验证配置模型创建
        """
        config = AgentConfig(
            name="build",
            description="Build agent"
        )

        assert config.name == "build"
        assert config.description == "Build agent"
        assert config.model is None
        assert config.permission == {}

    def test_config_with_model(self):
        """测试带模型的配置

        【测试场景】
            - 指定自定义模型
            - 模型应该被存储
        """
        config = AgentConfig(
            name="build",
            model="claude-opus-4"
        )

        assert config.model == "claude-opus-4"

    def test_config_with_permission(self):
        """测试带权限规则的配置

        【测试场景】
            - 设置权限规则
            - 规则应该被存储
        """
        config = AgentConfig(
            name="build",
            permission={
                "bash": "ask",
                "write": {
                    "patterns": {"*.env": "ask"}
                }
            }
        )

        assert config.permission["bash"] == "ask"
        assert config.permission["write"]["patterns"]["*.env"] == "ask"

    def test_config_with_system_prompt(self):
        """测试带系统提示词的配置

        【测试场景】
            - 自定义系统提示词
            - 提示词应该被存储
        """
        config = AgentConfig(
            name="build",
            system_prompt="You are a helpful assistant."
        )

        assert config.system_prompt == "You are a helpful assistant."

    def test_config_defaults(self):
        """测试默认值

        【测试目标】验证默认系统提示词
        """
        config = AgentConfig(name="test")

        assert "AI 编程助手" in config.system_prompt


# ============================================================
# 测试代理基类 (Test Agent Base Class)
# ============================================================

class MockAgent(Agent):
    """测试用的代理实现"""

    def __init__(self, config: AgentConfig):
        super().__init__(config)

    async def run(
        self,
        session_id: str,
        user_message: str
    ) -> AsyncIterator[Chunk]:
        """运行代理"""
        yield Chunk(type="text", content="Mock response")


class TestAgent:
    """Agent 基类测试"""

    def test_init(self):
        """测试初始化

        【测试目标】验证代理正确初始化
        """
        config = AgentConfig(name="test")
        agent = MockAgent(config)

        assert agent.config is config
        assert isinstance(agent.permission_engine, PermissionEngine)

    def test_init_with_permission(self):
        """测试带权限规则的初始化

        【测试目标】验证权限规则被加载
        """
        config = AgentConfig(
            name="test",
            permission={
                "bash": "ask",
                "write": "allow"
            }
        )
        agent = MockAgent(config)

        # 检查权限规则被加载
        action = agent.permission_engine.check("bash", "any")
        assert action == PermissionAction.ASK

    def test_prepare_messages(self):
        """测试准备 LLM 消息

        【测试目标】验证消息格式正确
        """
        config = AgentConfig(
            name="test",
            system_prompt="You are helpful."
        )
        agent = MockAgent(config)

        # 创建测试会话
        session = Session(project_path="/tmp")
        session.add_message(Message(role="user", content="Hello"))
        session.add_message(Message(role="assistant", content="Hi there"))

        messages = agent._prepare_messages(session)

        # 验证消息结构
        assert len(messages) == 3  # system + 2 messages
        assert messages[0].role == "system"
        assert "You are helpful" in messages[0].content
        assert messages[1].role == "user"
        assert messages[1].content == "Hello"
        assert messages[2].role == "assistant"
        assert messages[2].content == "Hi there"


# ============================================================
# 测试 Build 代理 (Test Build Agent)
# ============================================================

class TestBuildAgent:
    """BuildAgent 测试"""

    def test_init(self):
        """测试初始化

        【测试目标】验证 Build 代理配置正确
        """
        agent = BuildAgent()

        assert agent.config.name == "build"
        assert "完全访问权限" in agent.config.description
        assert "AI 编程助手" in agent.config.system_prompt

    @pytest.mark.asyncio
    async def test_run_with_mock_llm(self):
        """测试运行代理（使用 Mock）

        【测试目标】验证代理执行流程
        """
        agent = BuildAgent()

        # 创建会话
        session_manager = get_session_manager()
        session = session_manager.create_session(
            project_path="/tmp/test",
            agent_name="build"
        )

        # Mock LLM 提供商
        mock_chunks = [
            Chunk(type="text", content="Hello! "),
            Chunk(type="text", content="How can I help?"),
        ]

        async def mock_generate(messages, tools, stream=True):
            for chunk in mock_chunks:
                yield chunk

        with patch('genecode.core.agent.LLMProviderFactory') as mock_factory_class:
            # Mock the factory instance and its create method
            mock_factory_instance = MagicMock()
            mock_provider = MagicMock()
            mock_provider.generate = mock_generate
            mock_factory_instance.create.return_value = mock_provider
            mock_factory_class.return_value = mock_factory_instance

            with patch('genecode.core.agent.get_config') as mock_get_config:
                mock_config = MagicMock()
                mock_config.model = "claude-sonnet-4"
                mock_provider_config = MagicMock()
                mock_provider_config.api_key = "test"
                mock_config.provider = {"anthropic": mock_provider_config}
                mock_get_config.return_value = mock_config

                # 运行代理
                chunks = []
                async for chunk in agent.run(session.id, "Hello"):
                    chunks.append(chunk)

                # 验证响应
                assert len(chunks) == 2
                assert chunks[0].content == "Hello! "
                assert chunks[1].content == "How can I help?"

    @pytest.mark.asyncio
    async def test_handle_tool_call_deny(self):
        """测试工具调用 - 拒绝

        【测试场景】
            - 权限设置为拒绝
            - 应该返回错误消息
        """
        from genecode.permission import PermissionRule
        agent = BuildAgent()

        # 设置权限为拒绝
        agent.permission_engine.add_rule(PermissionRule(
            permission="bash",
            pattern="*",
            action=PermissionAction.DENY
        ))

        session = Session(project_path="/tmp")

        result = await agent._handle_tool_call(
            session,
            "bash",
            {"command": "ls"}
        )

        assert "权限不足" in result or "错误" in result

    @pytest.mark.asyncio
    async def test_handle_tool_call_not_found(self):
        """测试工具调用 - 工具不存在

        【测试场景】
            - 调用不存在的工具
            - 应该返回错误消息
        """
        agent = BuildAgent()
        session = Session(project_path="/tmp")

        result = await agent._handle_tool_call(
            session,
            "nonexistent_tool",
            {}
        )

        assert "不存在" in result or "错误" in result


# ============================================================
# 测试代理工厂 (Test Agent Factory)
# ============================================================

class TestAgentFactory:
    """AgentFactory 测试"""

    def test_create_build_agent(self):
        """测试创建 Build 代理

        【测试目标】验证工厂创建正确类型
        """
        factory = AgentFactory()
        agent = factory.create("build")

        assert isinstance(agent, BuildAgent)
        assert agent.config.name == "build"

    def test_create_unknown_agent(self):
        """测试创建未知代理

        【测试目标】验证抛出 ValueError
        """
        factory = AgentFactory()

        with pytest.raises(ValueError, match="未知的代理类型"):
            factory.create("unknown")

    def test_register_custom_agent(self):
        """测试注册自定义代理

        【测试目标】验证可以添加新代理类型
        """
        # 创建自定义代理
        class CustomAgent(Agent):
            def __init__(self):
                config = AgentConfig(name="custom")
                super().__init__(config)

            async def run(self, session_id, user_message):
                yield Chunk(type="text", content="Custom")

        # 注册
        AgentFactory.register("custom", CustomAgent)

        # 创建
        factory = AgentFactory()
        agent = factory.create("custom")

        assert isinstance(agent, CustomAgent)


# ============================================================
# 测试 Plan 代理 (Test Plan Agent)
# ============================================================

class TestPlanAgent:
    """PlanAgent 测试"""

    def test_create_plan_agent(self):
        """测试创建 Plan 代理

        【测试目标】验证 Plan 代理正确初始化
        """
        factory = AgentFactory()
        agent = factory.create("plan")

        from genecode.core.agent import PlanAgent
        assert isinstance(agent, PlanAgent)
        assert agent.config.name == "plan"

    def test_plan_agent_permissions(self):
        """测试 Plan 代理权限

        【测试目标】验证 Plan 代理只读权限
        """
        from genecode.core.agent import PlanAgent
        agent = PlanAgent()

        # 检查权限配置
        assert agent.permission_engine.check("read", "any") == PermissionAction.ALLOW
        assert agent.permission_engine.check("write", "any") == PermissionAction.DENY
        assert agent.permission_engine.check("bash", "any") == PermissionAction.DENY

    def test_plan_agent_system_prompt(self):
        """测试 Plan 代理系统提示词

        【测试目标】验证包含规划相关内容
        """
        from genecode.core.agent import PlanAgent
        agent = PlanAgent()

        assert "规划" in agent.config.system_prompt or "plan" in agent.config.system_prompt.lower()


# ============================================================
# 测试 Explore 代理 (Test Explore Agent)
# ============================================================

class TestExploreAgent:
    """ExploreAgent 测试"""

    def test_create_explore_agent(self):
        """测试创建 Explore 代理

        【测试目标】验证 Explore 代理正确初始化
        """
        factory = AgentFactory()
        agent = factory.create("explore")

        from genecode.core.agent import ExploreAgent
        assert isinstance(agent, ExploreAgent)
        assert agent.config.name == "explore"

    def test_explore_agent_permissions(self):
        """测试 Explore 代理权限

        【测试目标】验证 Explore 代理只读权限
        """
        from genecode.core.agent import ExploreAgent
        agent = ExploreAgent()

        # 检查权限配置
        assert agent.permission_engine.check("read", "any") == PermissionAction.ALLOW
        assert agent.permission_engine.check("write", "any") == PermissionAction.DENY
        assert agent.permission_engine.check("bash", "any") == PermissionAction.DENY


# ============================================================
# 测试 Debug 代理 (Test Debug Agent)
# ============================================================

class TestDebugAgent:
    """DebugAgent 测试"""

    def test_create_debug_agent(self):
        """测试创建 Debug 代理

        【测试目标】验证 Debug 代理正确初始化
        """
        factory = AgentFactory()
        agent = factory.create("debug")

        from genecode.core.agent import DebugAgent
        assert isinstance(agent, DebugAgent)
        assert agent.config.name == "debug"

    def test_debug_agent_permissions(self):
        """测试 Debug 代理权限

        【测试目标】验证 Debug 代理权限配置
        """
        from genecode.core.agent import DebugAgent
        agent = DebugAgent()

        # 检查权限配置
        assert agent.permission_engine.check("read", "any") == PermissionAction.ALLOW
        # write 和 bash 应该是 ASK


# ============================================================
# 测试 General 代理 (Test General Agent)
# ============================================================

class TestGeneralAgent:
    """GeneralAgent 测试"""

    def test_create_general_agent(self):
        """测试创建 General 代理

        【测试目标】验证 General 代理正确初始化
        """
        factory = AgentFactory()
        agent = factory.create("general")

        from genecode.core.agent import GeneralAgent
        assert isinstance(agent, GeneralAgent)
        assert agent.config.name == "general"

    def test_general_agent_permissions(self):
        """测试 General 代理权限

        【测试目标】验证 General 代理完全访问权限
        """
        from genecode.core.agent import GeneralAgent
        agent = GeneralAgent()

        # 检查权限配置
        assert agent.permission_engine.check("read", "any") == PermissionAction.ALLOW
        # write 和 bash 应该是 ALLOW 或 ASK

    def test_general_agent_system_prompt(self):
        """测试 General 代理系统提示词

        【测试目标】验证包含多步骤任务相关内容
        """
        from genecode.core.agent import GeneralAgent
        agent = GeneralAgent()

        # 验证提示词包含任务分解或执行相关内容
        prompt = agent.config.system_prompt
        assert "多步骤" in prompt or "任务" in prompt or "general" in prompt.lower()


# ============================================================
# 测试所有代理类型 (Test All Agent Types)
# ============================================================

class TestAllAgentTypes:
    """所有代理类型测试"""

    def test_all_available_agents(self):
        """测试所有可用代理类型

        【测试目标】验证所有代理都能正确创建
        """
        factory = AgentFactory()

        agent_types = ["build", "plan", "explore", "debug", "general"]
        for agent_type in agent_types:
            agent = factory.create(agent_type)
            assert agent is not None
            assert agent.config.name == agent_type

    def test_factory_has_five_agents(self):
        """测试工厂有5个代理

        【测试目标】验证工厂注册了5种代理
        """
        factory = AgentFactory()
        # 检查至少包含5个内置代理（可能有更多，因为其他测试可能注册了自定义代理）
        built_in_agents = ["build", "plan", "explore", "debug", "general"]
        for agent_type in built_in_agents:
            assert agent_type in factory._agents, f"缺少代理: {agent_type}"
        # 验证内置代理都存在
        assert len(factory._agents) >= 5


    @pytest.mark.asyncio
    async def test_run_session_not_found(self):
        """测试运行代理时会话不存在"""
        agent = BuildAgent()

        with pytest.raises(ValueError, match="会话不存在"):
            async for _ in agent.run("nonexistent_session", "Hello"):
                pass

    @pytest.mark.asyncio
    async def test_run_with_text_chunks(self):
        """测试运行代理时返回文本块

        【测试场景】
            - LLM 返回多个文本块
            - 所有文本块都应该被 yield
        """
        agent = BuildAgent()

        # 创建会话
        session_manager = get_session_manager()
        session = session_manager.create_session(
            project_path="/tmp/test",
            agent_name="build"
        )

        # Mock LLM 返回多个文本块
        async def mock_generate(messages, tools, stream=True):
            yield Chunk(type="text", content="Hello, ")
            yield Chunk(type="text", content="World!")

        with patch('genecode.core.agent.LLMProviderFactory') as mock_factory_class:
            mock_factory_instance = MagicMock()
            mock_provider = MagicMock()
            mock_provider.generate = mock_generate
            mock_factory_instance.create.return_value = mock_provider
            mock_factory_class.return_value = mock_factory_instance

            with patch('genecode.core.agent.get_config') as mock_get_config:
                mock_config = MagicMock()
                mock_config.model = "claude-sonnet-4"
                mock_provider_config = MagicMock()
                mock_provider_config.api_key = "test"
                mock_config.provider = {"anthropic": mock_provider_config}
                mock_get_config.return_value = mock_config

                # 运行代理
                chunks = []
                async for chunk in agent.run(session.id, "Hello"):
                    chunks.append(chunk)

                # 验证
                assert len(chunks) == 2
                assert chunks[0].content == "Hello, "
                assert chunks[1].content == "World!"


# ============================================================
# 测试 PlanAgent 运行 (Test PlanAgent Run)
# ============================================================

class TestPlanAgentRun:
    """PlanAgent 运行测试"""

    @pytest.mark.asyncio
    async def test_plan_agent_run_session_not_found(self):
        """测试 PlanAgent 会话不存在"""
        from genecode.core.agent import PlanAgent

        agent = PlanAgent()

        with pytest.raises(ValueError, match="会话不存在"):
            async for _ in agent.run("nonexistent_session", "Plan this"):
                pass


# ============================================================
# 测试 ExploreAgent 运行 (Test ExploreAgent Run)
# ============================================================

class TestExploreAgentRun:
    """ExploreAgent 运行测试"""

    @pytest.mark.asyncio
    async def test_explore_agent_run_session_not_found(self):
        """测试 ExploreAgent 会话不存在"""
        from genecode.core.agent import ExploreAgent

        agent = ExploreAgent()

        with pytest.raises(ValueError, match="会话不存在"):
            async for _ in agent.run("nonexistent_session", "Explore this"):
                pass


# ============================================================
# 测试 _prepare_messages (Test _prepare_messages)
# ============================================================

class TestPrepareMessages:
    """_prepare_messages 方法测试"""

    def test_prepare_messages_empty_session(self):
        """测试空会话的消息准备"""
        from genecode.core.agent import AgentConfig

        config = AgentConfig(
            name="test",
            system_prompt="Custom prompt"
        )
        agent = MockAgent(config)

        session = Session(project_path="/tmp")

        messages = agent._prepare_messages(session)

        # 应该只有系统消息
        assert len(messages) == 1
        assert messages[0].role == "system"
        assert "Custom prompt" in messages[0].content

    def test_prepare_messages_with_history(self):
        """测试带历史记录的消息准备"""
        from genecode.core.agent import AgentConfig

        config = AgentConfig(name="test")
        agent = MockAgent(config)

        session = Session(project_path="/tmp")
        session.add_message(Message(role="user", content="First message"))
        session.add_message(Message(role="assistant", content="First response"))
        session.add_message(Message(role="user", content="Second message"))

        messages = agent._prepare_messages(session)

        # 系统消息 + 3条历史消息
        assert len(messages) == 4
        assert messages[0].role == "system"
        assert messages[1].role == "user"
        assert messages[1].content == "First message"
        assert messages[2].role == "assistant"
        assert messages[3].role == "user"
        assert messages[3].content == "Second message"


# ============================================================
# 测试 AgentFactory 所有代理 (Test AgentFactory All Agents)
# ============================================================

class TestAgentFactoryAllAgents:
    """AgentFactory 所有代理测试"""

    def test_factory_contains_all_built_in_agents(self):
        """测试工厂包含所有内置代理"""
        factory = AgentFactory()

        # 验证所有内置代理都已注册
        built_in_agents = [
            "build",
            "plan",
            "explore",
            "debug",
            "general"
        ]

        for agent_name in built_in_agents:
            assert agent_name in factory._agents, f"缺少代理: {agent_name}"

        # 验证可以创建所有代理
        for agent_name in built_in_agents:
            agent = factory.create(agent_name)
            assert agent is not None
            assert agent.config.name == agent_name


# ============================================================
# 运行测试 (Run Tests)
# ============================================================

if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
