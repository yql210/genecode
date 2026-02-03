"""
============================================================
GeneCode - LangGraph 模块集成测试
============================================================

【测试范围】
    - 图构建和编译
    - 图执行流程
    - 条件边路由
    - 循环终止条件
    - 与原始 Agent 的兼容性

【测试标记】
    @pytest.mark.integration - 标记为集成测试
"""

import pytest
from unittest.mock import MagicMock, AsyncMock, patch
from typing import Dict, Any


# ============================================================
# 导入测试目标
# ============================================================

from genecode.core.graph import (
    AgentState,
    GraphInput,
    GraphOutput,
    build_agent_graph,
    get_agent_graph,
    run_agent_graph,
    visualize_graph,
    get_graph_mermaid,
    check_langgraph_available,
    _llm_node,
    _tool_node,
    _should_continue,
)


# ============================================================
# 测试类: LangGraph 可用性检查
# ============================================================

class TestLangGraphAvailability:
    """LangGraph 可用性检查测试

    【测试目标】
        验证 check_langgraph_available() 函数
    """

    def test_check_langgraph_available(self):
        """测试 LangGraph 可用性检查"""
        result = check_langgraph_available()
        # 结果是布尔值
        assert isinstance(result, bool)


# ============================================================
# 测试类: 状态定义
# ============================================================

class TestAgentState:
    """AgentState 状态定义测试

    【测试目标】
        验证 TypedDict 格式的状态定义
    """

    def test_state_structure(self):
        """测试状态结构"""
        state: AgentState = {
            "messages": [],
            "current_task": "test task",
            "next_action": "llm",
            "iteration": 0,
            "max_iterations": 10,
            "done": False
        }

        assert state["current_task"] == "test task"
        assert state["next_action"] == "llm"
        assert state["iteration"] == 0
        assert state["max_iterations"] == 10
        assert state["done"] is False


# ============================================================
# 测试类: 条件边函数
# ============================================================

class TestShouldContinue:
    """条件边函数测试

    【测试目标】
        验证 _should_continue() 路由逻辑
    """

    def test_should_continue_when_done(self):
        """测试完成状态路由"""
        state: AgentState = {
            "messages": [],
            "current_task": None,
            "next_action": "llm",
            "iteration": 1,
            "max_iterations": 10,
            "done": True
        }

        result = _should_continue(state)
        assert result == "end"

    def test_should_continue_to_tools(self):
        """测试路由到工具节点"""
        state: AgentState = {
            "messages": [],
            "current_task": None,
            "next_action": "tools",
            "iteration": 1,
            "max_iterations": 10,
            "done": False
        }

        result = _should_continue(state)
        assert result == "tools"

    def test_should_continue_to_llm(self):
        """测试路由到 LLM 节点"""
        state: AgentState = {
            "messages": [],
            "current_task": None,
            "next_action": "llm",
            "iteration": 1,
            "max_iterations": 10,
            "done": False
        }

        result = _should_continue(state)
        assert result == "llm"

    def test_should_continue_default(self):
        """测试默认路由到结束"""
        state: AgentState = {
            "messages": [],
            "current_task": None,
            "next_action": None,
            "iteration": 1,
            "max_iterations": 10,
            "done": False
        }

        result = _should_continue(state)
        assert result == "end"


# ============================================================
# 测试类: 图构建
# ============================================================

@pytest.mark.integration
class TestGraphBuilding:
    """图构建测试

    【测试目标】
        验证 StateGraph 的构建和编译

    【测试前提】
        LangGraph 已安装
    """

    def test_build_agent_graph_structure(self):
        """测试图结构构建"""
        if not check_langgraph_available():
            pytest.skip("LangGraph 未安装")

        graph = build_agent_graph()

        # 验证图对象
        assert graph is not None

        # 验证图可以编译
        compiled = graph.compile()
        assert compiled is not None

    def test_get_agent_graph_singleton(self):
        """测试图单例获取"""
        if not check_langgraph_available():
            pytest.skip("LangGraph 未安装")

        # 第一次获取
        graph1 = get_agent_graph()
        assert graph1 is not None

        # 第二次获取（应该是同一个实例）
        graph2 = get_agent_graph()
        assert graph1 is graph2

    def test_visualize_graph(self):
        """测试图可视化"""
        if not check_langgraph_available():
            pytest.skip("LangGraph 未安装")

        # visualize_graph 需要 grandalf 包
        try:
            import grandalf  # noqa: F401
            result = visualize_graph()
            assert isinstance(result, str)
            assert len(result) > 0
        except ImportError:
            pytest.skip("grandalf 未安装，跳过可视化测试")

    def test_get_graph_mermaid(self):
        """测试 Mermaid 格式导出"""
        if not check_langgraph_available():
            pytest.skip("LangGraph 未安装")

        # 获取 mermaid 格式（使用 draw_mermaid 方法）
        graph = get_agent_graph()
        try:
            result = graph.get_graph().draw_mermaid()
            assert isinstance(result, str)
            assert len(result) > 0
        except AttributeError:
            # 如果方法不存在，跳过此测试
            pytest.skip("draw_mermaid 方法不可用")


# ============================================================
# 测试类: LLM 节点
# ============================================================

@pytest.mark.integration
class TestLLMNode:
    """LLM 节点测试

    【测试目标】
        验证 _llm_node() 的行为

    【测试策略】
        使用 Mock 模拟 LLM 调用
    """

    @pytest.mark.asyncio
    async def test_llm_node_without_tools(self, clean_cache):
        """测试无工具调用的 LLM 节点"""
        if not check_langgraph_available():
            pytest.skip("LangGraph 未安装")

        # Mock LLM Provider - 在实际导入位置打补丁
        with patch('genecode.core.llm.LLMProviderFactory') as mock_factory:
            mock_provider_instance = MagicMock()

            # 模拟返回文本响应 - 使用真实的异步生成器函数
            async def mock_generate_async(messages, tools):
                from genecode.core.llm import Chunk
                yield Chunk(type="text", content="Hello, world!")

            mock_provider_instance.generate = mock_generate_async

            mock_factory.return_value.create.return_value = mock_provider_instance

            # Mock 配置
            with patch('genecode.config.get_config') as mock_get_config:
                mock_cfg = MagicMock()
                mock_cfg.provider = {"anthropic": MagicMock(api_key="test-key")}
                mock_cfg.model = "test-model"
                mock_get_config.return_value = mock_cfg

                # Mock 工具注册表
                with patch('genecode.core.tool.get_tool_registry') as mock_registry:
                    mock_registry.return_value.list_tools.return_value = []
                    mock_registry.return_value.get.return_value = None

                    # 输入状态
                    state: AgentState = {
                        "messages": [{"role": "user", "content": "Hello"}],
                        "current_task": None,
                        "next_action": "llm",
                        "iteration": 0,
                        "max_iterations": 10,
                        "done": False
                    }

                    config = {
                        "configurable": {"session_id": "test-session"}
                    }

                    # 执行节点 - config 作为第二参数
                    # 创建一个类似 RunnableConfig 的对象
                    class MockConfig:
                        def __init__(self, configurable):
                            self.configurable = configurable

                    mock_config = MockConfig(configurable={"session_id": "test-session"})
                    result = await _llm_node(state, mock_config)

                    # 验证结果
                    assert result["iteration"] == 1
                    assert result["next_action"] == "end"
                    assert result["done"] is True
                    assert len(result["messages"]) == 1
                    assert result["messages"][0]["role"] == "assistant"

    @pytest.mark.asyncio
    async def test_llm_node_with_tool_calls(self, clean_cache):
        """测试带工具调用的 LLM 节点"""
        if not check_langgraph_available():
            pytest.skip("LangGraph 未安装")

        # Mock LLM Provider
        with patch('genecode.core.llm.LLMProviderFactory') as mock_factory:
            mock_provider_instance = MagicMock()

            # 模拟返回工具调用 - 使用真实的异步生成器函数
            async def mock_generate_async(messages, tools):
                from genecode.core.llm import Chunk
                yield Chunk(type="tool_call", tool_name="read", tool_args={"file_path": "test.txt"})

            mock_provider_instance.generate = mock_generate_async

            mock_factory.return_value.create.return_value = mock_provider_instance

            # Mock 配置
            with patch('genecode.config.get_config') as mock_get_config:
                mock_cfg = MagicMock()
                mock_cfg.provider = {"anthropic": MagicMock(api_key="test-key")}
                mock_cfg.model = "test-model"
                mock_get_config.return_value = mock_cfg

                # Mock 工具注册表
                with patch('genecode.core.tool.get_tool_registry') as mock_registry:
                    mock_registry.return_value.list_tools.return_value = ["read"]
                    mock_registry.return_value.get.return_value = MagicMock()

                    # 输入状态
                    state: AgentState = {
                        "messages": [{"role": "user", "content": "Read file"}],
                        "current_task": None,
                        "next_action": "llm",
                        "iteration": 0,
                        "max_iterations": 10,
                        "done": False
                    }

                    config = {
                        "configurable": {"session_id": "test-session"}
                    }

                    # 执行节点 - config 作为第二参数
                    # 创建一个类似 RunnableConfig 的对象
                    class MockConfig:
                        def __init__(self, configurable):
                            self.configurable = configurable

                    mock_config = MockConfig(configurable={"session_id": "test-session"})
                    result = await _llm_node(state, mock_config)

                    # 验证结果
                    assert result["iteration"] == 1
                    assert result["next_action"] == "tools"
                    assert result["done"] is False
                    assert "tool_calls" in result
                    assert len(result["tool_calls"]) == 1


# ============================================================
# 测试类: 工具节点
# ============================================================

@pytest.mark.integration
class TestToolNode:
    """工具节点测试

    【测试目标】
        验证 _tool_node() 的行为
    """

    @pytest.mark.asyncio
    async def test_tool_node_execution(self, clean_cache):
        """测试工具节点执行"""
        if not check_langgraph_available():
            pytest.skip("LangGraph 未安装")

        # Mock Session Manager
        with patch('genecode.session.get_session_manager') as mock_sm:
            mock_session = MagicMock()
            mock_sm.return_value.get_session.return_value = mock_session

            # Mock BuildAgent
            with patch('genecode.core.agent.BuildAgent') as mock_agent_cls:
                mock_agent = AsyncMock()
                mock_agent._handle_tool_call = AsyncMock(return_value="File content")
                mock_agent_cls.return_value = mock_agent

                # 输入状态
                state: AgentState = {
                    "messages": [],
                    "current_task": None,
                    "next_action": "tools",
                    "iteration": 1,
                    "max_iterations": 10,
                    "done": False,
                    "tool_calls": [
                        {"name": "read", "args": {"file_path": "test.txt"}}
                    ]
                }

                config = {
                    "configurable": {"session_id": "test-session"}
                }

                # 执行节点 - config 作为第二参数
                # 创建一个类似 RunnableConfig 的对象
                class MockConfig:
                    def __init__(self, configurable):
                        self.configurable = configurable

                mock_config = MockConfig(configurable={"session_id": "test-session"})
                result = await _tool_node(state, mock_config)

                # 验证结果
                assert result["next_action"] == "llm"
                assert len(result["messages"]) == 1
                assert result["messages"][0]["role"] == "user"
                assert "工具执行结果" in result["messages"][0]["content"]

    @pytest.mark.asyncio
    async def test_tool_node_max_iterations(self, clean_cache):
        """测试达到最大迭代次数时的终止"""
        if not check_langgraph_available():
            pytest.skip("LangGraph 未安装")

        # Mock Session Manager
        with patch('genecode.session.get_session_manager') as mock_sm:
            mock_session = MagicMock()
            mock_sm.return_value.get_session.return_value = mock_session

            # Mock BuildAgent
            with patch('genecode.core.agent.BuildAgent') as mock_agent_cls:
                mock_agent = AsyncMock()
                mock_agent._handle_tool_call = AsyncMock(return_value="Done")
                mock_agent_cls.return_value = mock_agent

                # 输入状态（已达到最大迭代次数）
                state: AgentState = {
                    "messages": [],
                    "current_task": None,
                    "next_action": "tools",
                    "iteration": 10,
                    "max_iterations": 10,
                    "done": False,
                    "tool_calls": [
                        {"name": "read", "args": {"file_path": "test.txt"}}
                    ]
                }

                config = {
                    "configurable": {"session_id": "test-session"}
                }

                # 执行节点 - config 作为第二参数
                # 创建一个类似 RunnableConfig 的对象
                class MockConfig:
                    def __init__(self, configurable):
                        self.configurable = configurable

                mock_config = MockConfig(configurable={"session_id": "test-session"})
                result = await _tool_node(state, mock_config)

                # 验证结果（应该终止）
                assert result["done"] is True
                assert result["next_action"] == "end"


# ============================================================
# 测试类: 图执行流程
# ============================================================

@pytest.mark.integration
class TestGraphExecution:
    """图执行流程测试

    【测试目标】
        验证 run_agent_graph() 的端到端执行

    【测试策略】
        使用 Mock 模拟整个执行流程
    """

    @pytest.mark.asyncio
    async def test_run_agent_graph_simple(self, clean_cache):
        """测试简单图执行（无工具调用）"""
        if not check_langgraph_available():
            pytest.skip("LangGraph 未安装")

        # Mock LLM Provider
        with patch('genecode.core.llm.LLMProviderFactory') as mock_factory:
            mock_provider_instance = MagicMock()

            # 模拟返回文本响应（无工具调用）- 使用真实的异步生成器函数
            async def mock_generate_async(messages, tools):
                from genecode.core.llm import Chunk
                yield Chunk(type="text", content="Response text")

            mock_provider_instance.generate = mock_generate_async

            mock_factory.return_value.create.return_value = mock_provider_instance

            # Mock 配置
            with patch('genecode.config.get_config') as mock_get_config:
                mock_cfg = MagicMock()
                mock_cfg.provider = {"anthropic": MagicMock(api_key="test-key")}
                mock_cfg.model = "test-model"
                mock_get_config.return_value = mock_cfg

                # Mock 工具注册表
                with patch('genecode.core.tool.get_tool_registry') as mock_registry:
                    mock_registry.return_value.list_tools.return_value = []
                    mock_registry.return_value.get.return_value = None

                    # 运行图
                    result = await run_agent_graph(
                        message="Hello",
                        session_id="test-session",
                        max_iterations=5
                    )

                    # 验证结果
                    assert isinstance(result, GraphOutput)
                    assert result.final_response == "Response text"
                    assert result.iterations == 1
                    assert len(result.messages) > 0


# ============================================================
# 测试类: 输入输出模型
# ============================================================

class TestGraphModels:
    """图输入输出模型测试

    【测试目标】
        验证 GraphInput 和 GraphOutput 模型
    """

    def test_graph_input_creation(self):
        """测试 GraphInput 创建"""
        input_obj = GraphInput(
            message="Test message",
            session_id="test-session",
            max_iterations=15
        )

        assert input_obj.message == "Test message"
        assert input_obj.session_id == "test-session"
        assert input_obj.max_iterations == 15

    def test_graph_output_creation(self):
        """测试 GraphOutput 创建"""
        messages = [
            {"role": "user", "content": "Hello"},
            {"role": "assistant", "content": "Hi there!"}
        ]

        output = GraphOutput(
            messages=messages,
            final_response="Hi there!",
            iterations=2
        )

        assert output.messages == messages
        assert output.final_response == "Hi there!"
        assert output.iterations == 2


# ============================================================
# 测试类: 错误处理
# ============================================================

@pytest.mark.integration
class TestGraphErrorHandling:
    """图错误处理测试

    【测试目标】
        验证错误情况的处理
    """

    def test_build_graph_without_langgraph(self):
        """测试未安装 LangGraph 时的错误"""
        # 临时禁用 LangGraph
        import genecode.core.graph as graph_module
        original_available = graph_module.LANGGRAPH_AVAILABLE
        graph_module.LANGGRAPH_AVAILABLE = False

        try:
            with pytest.raises(RuntimeError, match="LangGraph 未安装"):
                build_agent_graph()
        finally:
            graph_module.LANGGRAPH_AVAILABLE = original_available

    def test_get_graph_without_langgraph(self):
        """测试未安装 LangGraph 时的获取图错误"""
        import genecode.core.graph as graph_module
        original_available = graph_module.LANGGRAPH_AVAILABLE
        graph_module.LANGGRAPH_AVAILABLE = False

        try:
            with pytest.raises(RuntimeError, match="LangGraph 未安装"):
                get_agent_graph()
        finally:
            graph_module.LANGGRAPH_AVAILABLE = original_available

    @pytest.mark.asyncio
    async def test_llm_node_missing_session_id(self, clean_cache):
        """测试缺少 session_id 时的错误"""
        if not check_langgraph_available():
            pytest.skip("LangGraph 未安装")

        state: AgentState = {
            "messages": [],
            "current_task": None,
            "next_action": "llm",
            "iteration": 0,
            "max_iterations": 10,
            "done": False
        }

        # Mock config 没有 session_id
        class MockConfig:
            def __init__(self, configurable):
                self.configurable = configurable

        config = MockConfig(configurable={})  # 没有 session_id

        # 应该抛出 ValueError
        with pytest.raises(ValueError, match="缺少 session_id"):
            await _llm_node(state, config)


# ============================================================
# 测试类: 与原始 Agent 的兼容性
# ============================================================

@pytest.mark.integration
class TestAgentCompatibility:
    """与原始 Agent 的兼容性测试

    【测试目标】
        验证图模块可以与现有的 Agent 系统协作
    """

    def test_graph_agent_in_factory(self):
        """测试 GraphAgent 在工厂中注册"""
        from genecode.core.agent import AgentFactory

        # 检查 "graph" agent 类型是否在工厂中
        # 注意：如果 GraphAgent 未实现，此测试会失败

        # 通过 _agents 属性检查可用的代理类型
        available_agents = AgentFactory._agents

        # 此测试取决于 GraphAgent 的实现状态
        # 如果已实现，应该包含 "graph"
        # 如果未实现，测试跳过
        if "graph" in available_agents:
            agent = AgentFactory.create("graph")
            assert agent is not None
        else:
            pytest.skip("GraphAgent 尚未在工厂中注册")


# ============================================================
# Pytest 标记
# ============================================================

if __name__ == "__main__":
    pytest.main([__file__, "-v", "-m", "integration"])
