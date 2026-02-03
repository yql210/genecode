"""
============================================================
GeneCode - LangGraph 工作流单元测试
============================================================

【测试范围】
    1. AgentState 状态定义
    2. 节点函数 (_llm_node, _tool_node)
    3. 条件边函数 (_should_continue)
    4. 图构建器 (build_agent_graph)

【测试框架】
    - pytest
"""

import pytest
from typing import Any, Dict, List, Optional
from unittest.mock import MagicMock, AsyncMock


# ============================================================
# 测试 AgentState (Test AgentState)
# ============================================================

class TestAgentState:
    """AgentState TypedDict 测试"""

    def test_agent_state_type(self):
        """测试 AgentState 是 TypedDict"""
        from genecode.core.graph import AgentState

        # AgentState 应该是 TypedDict 类型
        assert AgentState is not None

    def test_agent_state_structure(self):
        """测试 AgentState 结构 (Phase 2: LangGraph)"""
        from genecode.core.graph import AgentState

        # 创建一个符合新 AgentState 的字典
        state: AgentState = {
            "messages": [],
            "current_task": "测试任务",
            "next_action": "llm",
            "iteration": 0,
            "max_iterations": 10,
            "done": False
        }

        # 验证所有字段存在
        assert "messages" in state
        assert "current_task" in state
        assert "next_action" in state
        assert "iteration" in state
        assert "max_iterations" in state
        assert "done" in state

    def test_agent_state_with_messages(self):
        """测试带消息的 AgentState"""
        from genecode.core.graph import AgentState

        messages = [
            {"role": "user", "content": "你好"},
            {"role": "assistant", "content": "你好！"}
        ]

        state: AgentState = {
            "messages": messages,
            "current_task": "对话",
            "next_action": None,
            "iteration": 1,
            "max_iterations": 10,
            "done": False
        }

        assert len(state["messages"]) == 2
        assert state["messages"][0]["role"] == "user"

    def test_agent_state_with_iteration(self):
        """测试带迭代计数的 AgentState"""
        from genecode.core.graph import AgentState

        state: AgentState = {
            "messages": [],
            "current_task": None,
            "next_action": "llm",
            "iteration": 5,
            "max_iterations": 10,
            "done": False
        }

        assert state["iteration"] == 5
        assert state["max_iterations"] == 10
        assert state["done"] is False

    def test_agent_state_done(self):
        """测试完成状态的 AgentState"""
        from genecode.core.graph import AgentState

        state: AgentState = {
            "messages": [],
            "current_task": None,
            "next_action": "end",
            "iteration": 10,
            "max_iterations": 10,
            "done": True
        }

        assert state["done"] is True
        assert state["next_action"] == "end"


# ============================================================
# 测试节点函数 (Test Node Functions)
# ============================================================

class TestNodeFunctions:
    """节点函数测试"""

    def test_llm_node_exists(self):
        """测试 _llm_node 函数存在"""
        from genecode.core.graph import _llm_node
        assert callable(_llm_node)

    def test_llm_node_is_async(self):
        """测试 _llm_node 是异步函数"""
        import inspect
        from genecode.core.graph import _llm_node

        assert inspect.iscoroutinefunction(_llm_node)

    def test_tool_node_exists(self):
        """测试 _tool_node 函数存在"""
        from genecode.core.graph import _tool_node
        assert callable(_tool_node)

    def test_tool_node_is_async(self):
        """测试 _tool_node 是异步函数"""
        import inspect
        from genecode.core.graph import _tool_node

        assert inspect.iscoroutinefunction(_tool_node)

    def test_should_continue_exists(self):
        """测试 _should_continue 函数存在"""
        from genecode.core.graph import _should_continue
        assert callable(_should_continue)

    def test_should_continue_returns_route(self):
        """测试 _should_continue 返回路由"""
        from genecode.core.graph import _should_continue, AgentState

        state: AgentState = {
            "messages": [],
            "current_task": None,
            "next_action": "llm",
            "iteration": 1,
            "max_iterations": 10,
            "done": False
        }

        result = _should_continue(state)
        assert result in ["llm", "tools", "end"]


# ============================================================
# 测试图构建器 (Test Graph Builder)
# ============================================================

class TestGraphBuilder:
    """图构建器测试"""

    def test_build_agent_graph_exists(self):
        """测试 build_agent_graph 函数存在"""
        from genecode.core.graph import build_agent_graph

        assert callable(build_agent_graph)

    def test_build_agent_graph_returns_graph(self):
        """测试 build_agent_graph 返回 StateGraph"""
        if not pytest.importorskip("langgraph"):
            pytest.skip("LangGraph 未安装")

        from genecode.core.graph import build_agent_graph

        graph = build_agent_graph()
        assert graph is not None

    def test_get_agent_graph_exists(self):
        """测试 get_agent_graph 函数存在"""
        from genecode.core.graph import get_agent_graph

        assert callable(get_agent_graph)

    def test_get_agent_graph_singleton(self):
        """测试 get_agent_graph 返回单例"""
        if not pytest.importorskip("langgraph"):
            pytest.skip("LangGraph 未安装")

        from genecode.core.graph import get_agent_graph

        graph1 = get_agent_graph()
        graph2 = get_agent_graph()
        assert graph1 is graph2

    def test_check_langgraph_available_exists(self):
        """测试 check_langgraph_available 函数存在"""
        from genecode.core.graph import check_langgraph_available

        assert callable(check_langgraph_available)

    def test_check_langgraph_available_returns_bool(self):
        """测试 check_langgraph_available 返回布尔值"""
        from genecode.core.graph import check_langgraph_available

        result = check_langgraph_available()
        assert isinstance(result, bool)


# ============================================================
# 测试运行函数 (Test Run Functions)
# ============================================================

class TestRunFunctions:
    """运行函数测试"""

    def test_run_agent_graph_exists(self):
        """测试 run_agent_graph 函数存在"""
        from genecode.core.graph import run_agent_graph

        assert callable(run_agent_graph)

    def test_run_agent_graph_is_async(self):
        """测试 run_agent_graph 是异步函数"""
        import inspect
        from genecode.core.graph import run_agent_graph

        assert inspect.iscoroutinefunction(run_agent_graph)

    def test_graph_input_exists(self):
        """测试 GraphInput 类存在"""
        from genecode.core.graph import GraphInput

        assert GraphInput is not None

    def test_graph_output_exists(self):
        """测试 GraphOutput 类存在"""
        from genecode.core.graph import GraphOutput

        assert GraphOutput is not None

    def test_graph_input_creation(self):
        """测试 GraphInput 创建"""
        from genecode.core.graph import GraphInput

        input_obj = GraphInput(
            message="测试消息",
            session_id="test-123",
            max_iterations=15
        )

        assert input_obj.message == "测试消息"
        assert input_obj.session_id == "test-123"
        assert input_obj.max_iterations == 15

    def test_graph_output_creation(self):
        """测试 GraphOutput 创建"""
        from genecode.core.graph import GraphOutput

        messages = [
            {"role": "user", "content": "Hello"}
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
# 测试可视化函数 (Test Visualization Functions)
# ============================================================

class TestVisualizationFunctions:
    """可视化函数测试"""

    def test_visualize_graph_exists(self):
        """测试 visualize_graph 函数存在"""
        from genecode.core.graph import visualize_graph

        assert callable(visualize_graph)

    def test_get_graph_mermaid_exists(self):
        """测试 get_graph_mermaid 函数存在"""
        from genecode.core.graph import get_graph_mermaid

        assert callable(get_graph_mermaid)


# ============================================================
# 测试导出 (Test Exports)
# ============================================================

class TestExports:
    """测试模块导出"""

    def test_module_exports_agent_state(self):
        """测试模块导出 AgentState"""
        from genecode.core.graph import AgentState

        assert AgentState is not None

    def test_module_exports_graph_input(self):
        """测试模块导出 GraphInput"""
        from genecode.core.graph import GraphInput

        assert GraphInput is not None

    def test_module_exports_graph_output(self):
        """测试模块导出 GraphOutput"""
        from genecode.core.graph import GraphOutput

        assert GraphOutput is not None

    def test_module_exports_run_agent_graph(self):
        """测试模块导出 run_agent_graph"""
        from genecode.core.graph import run_agent_graph

        assert run_agent_graph is not None

    def test_module_exports_build_agent_graph(self):
        """测试模块导出 build_agent_graph"""
        from genecode.core.graph import build_agent_graph

        assert build_agent_graph is not None

    def test_module_exports_get_agent_graph(self):
        """测试模块导出 get_agent_graph"""
        from genecode.core.graph import get_agent_graph

        assert get_agent_graph is not None
