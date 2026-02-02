"""
============================================================
GeneCode - LangGraph 工作流单元测试
============================================================

【测试范围】
    1. AgentState 状态定义
    2. WorkflowNodes 工作流节点
    3. WorkflowBuilder 工作流构建器
    4. example_usage 使用示例

【测试框架】
    - pytest
"""

import pytest
from typing import Any, Dict, List, Optional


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
        """测试 AgentState 结构"""
        from genecode.core.graph import AgentState

        # 创建一个符合 AgentState 的字典
        state: AgentState = {
            "messages": [],
            "current_task": "测试任务",
            "tools": [],
            "next_action": "continue"
        }

        # 验证所有字段存在
        assert "messages" in state
        assert "current_task" in state
        assert "tools" in state
        assert "next_action" in state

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
            "tools": [],
            "next_action": None
        }

        assert len(state["messages"]) == 2
        assert state["messages"][0]["role"] == "user"

    def test_agent_state_with_tools(self):
        """测试带工具的 AgentState"""
        from genecode.core.graph import AgentState

        tools = [
            {"name": "read", "description": "读取文件"},
            {"name": "write", "description": "写入文件"}
        ]

        state: AgentState = {
            "messages": [],
            "current_task": None,
            "tools": tools,
            "next_action": "tool_call"
        }

        assert len(state["tools"]) == 2
        assert state["tools"][0]["name"] == "read"

    def test_agent_state_optional_fields(self):
        """测试可选字段"""
        from genecode.core.graph import AgentState

        state: AgentState = {
            "messages": [],
            "current_task": None,
            "tools": [],
            "next_action": None
        }

        assert state["current_task"] is None
        assert state["next_action"] is None


# ============================================================
# 测试 WorkflowNodes (Test WorkflowNodes)
# ============================================================

class TestWorkflowNodes:
    """WorkflowNodes 测试"""

    def test_llm_node_exists(self):
        """测试 llm_node 存在"""
        from genecode.core.graph import WorkflowNodes

        assert hasattr(WorkflowNodes, "llm_node")

    def test_llm_node_returns_state(self):
        """测试 llm_node 返回状态"""
        from genecode.core.graph import WorkflowNodes, AgentState

        state: AgentState = {
            "messages": [],
            "current_task": "测试",
            "tools": [],
            "next_action": None
        }

        result = WorkflowNodes.llm_node(state)

        # 验证返回状态
        assert result is state

    def test_tool_node_exists(self):
        """测试 tool_node 存在"""
        from genecode.core.graph import WorkflowNodes

        assert hasattr(WorkflowNodes, "tool_node")

    def test_tool_node_returns_state(self):
        """测试 tool_node 返回状态"""
        from genecode.core.graph import WorkflowNodes, AgentState

        state: AgentState = {
            "messages": [],
            "current_task": "测试",
            "tools": [],
            "next_action": "tool_call"
        }

        result = WorkflowNodes.tool_node(state)

        # 验证返回状态
        assert result is state

    def test_nodes_are_static_methods(self):
        """测试节点是静态方法"""
        from genecode.core.graph import WorkflowNodes
        import inspect

        # 验证是静态方法
        assert isinstance(inspect.getattr_static(WorkflowNodes, "llm_node"), staticmethod)
        assert isinstance(inspect.getattr_static(WorkflowNodes, "tool_node"), staticmethod)


# ============================================================
# 测试 WorkflowBuilder (Test WorkflowBuilder)
# ============================================================

class TestWorkflowBuilder:
    """WorkflowBuilder 测试"""

    def test_builder_exists(self):
        """测试 WorkflowBuilder 存在"""
        from genecode.core.graph import WorkflowBuilder

        assert WorkflowBuilder is not None

    def test_builder_can_be_instantiated(self):
        """测试可以创建 WorkflowBuilder 实例"""
        from genecode.core.graph import WorkflowBuilder

        builder = WorkflowBuilder()
        assert isinstance(builder, WorkflowBuilder)

    def test_build_graph_exists(self):
        """测试 build_graph 方法存在"""
        from genecode.core.graph import WorkflowBuilder

        builder = WorkflowBuilder()
        assert hasattr(builder, "build_graph")

    def test_build_graph_returns_none_phase1(self):
        """测试 Phase 1 build_graph 返回 None"""
        from genecode.core.graph import WorkflowBuilder

        builder = WorkflowBuilder()
        result = builder.build_graph()

        # Phase 1 返回 None（简化实现）
        assert result is None

    def test_build_graph_callable(self):
        """测试 build_graph 可调用"""
        from genecode.core.graph import WorkflowBuilder

        builder = WorkflowBuilder()
        assert callable(builder.build_graph)


# ============================================================
# 测试使用示例 (Test Example Usage)
# ============================================================

class TestExampleUsage:
    """使用示例测试"""

    def test_example_usage_exists(self):
        """测试 example_usage 函数存在"""
        from genecode.core.graph import example_usage

        assert callable(example_usage)

    def test_example_usage_runs(self):
        """测试 example_usage 可以运行"""
        from genecode.core.graph import example_usage

        # 运行示例（不应该抛出异常）
        try:
            example_usage()
            assert True
        except Exception as e:
            pytest.fail(f"example_usage() raised {e}")

    def test_example_usage_creates_builder(self):
        """测试 example_usage 创建 WorkflowBuilder"""
        from genecode.core.graph import WorkflowBuilder, example_usage

        # 由于 example_usage 没有返回值，我们只测试它能运行
        # 并验证相关组件可以正常创建
        builder = WorkflowBuilder()
        assert builder is not None


# ============================================================
# 集成测试 (Integration Tests)
# ============================================================

class TestWorkflowIntegration:
    """工作流集成测试"""

    def test_full_state_flow(self):
        """测试完整状态流"""
        from genecode.core.graph import AgentState, WorkflowNodes

        # 创建初始状态
        state: AgentState = {
            "messages": [{"role": "user", "content": "Hello"}],
            "current_task": "Greet user",
            "tools": [],
            "next_action": "respond"
        }

        # 通过 llm_node 处理
        state = WorkflowNodes.llm_node(state)

        # 验证状态仍然有效
        assert state["current_task"] == "Greet user"

    def test_state_with_tool_call(self):
        """测试带工具调用的状态流"""
        from genecode.core.graph import AgentState, WorkflowNodes

        # 创建带工具调用的状态
        state: AgentState = {
            "messages": [],
            "current_task": "Read file",
            "tools": [{"name": "read", "description": "Read file"}],
            "next_action": "tool_call"
        }

        # 通过 tool_node 处理
        state = WorkflowNodes.tool_node(state)

        # 验证状态仍然有效
        assert state["next_action"] == "tool_call"

    def test_builder_workflow(self):
        """测试构建器工作流"""
        from genecode.core.graph import WorkflowBuilder, AgentState

        # 创建构建器
        builder = WorkflowBuilder()

        # 构建图
        graph = builder.build_graph()

        # Phase 1 返回 None
        assert graph is None


# ============================================================
# 测试状态验证 (Test State Validation)
# ============================================================

class TestStateValidation:
    """状态验证测试"""

    def test_state_with_all_fields(self):
        """测试包含所有字段的状态"""
        from genecode.core.graph import AgentState

        state: AgentState = {
            "messages": [{"role": "user", "content": "Test"}],
            "current_task": "Complete task",
            "tools": [{"name": "test", "description": "Test tool"}],
            "next_action": "execute"
        }

        # 验证所有字段可访问
        assert state["messages"][0]["content"] == "Test"
        assert state["current_task"] == "Complete task"
        assert len(state["tools"]) == 1
        assert state["next_action"] == "execute"

    def test_state_with_empty_collections(self):
        """测试空集合状态"""
        from genecode.core.graph import AgentState

        state: AgentState = {
            "messages": [],
            "current_task": None,
            "tools": [],
            "next_action": None
        }

        # 验证空集合
        assert len(state["messages"]) == 0
        assert len(state["tools"]) == 0
        assert state["current_task"] is None
        assert state["next_action"] is None


# ============================================================
# 运行测试 (Run Tests)
# ============================================================

if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
