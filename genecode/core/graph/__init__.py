"""
============================================================
GeneCode - LangGraph 工作流模块
============================================================

【模块状态】Phase 2 - LangGraph 集成

【依赖】
    pip install -e ".[langgraph]"

【核心概念】
    1. State: 状态定义 (TypedDict)
    2. Nodes: 处理节点 (函数)
    3. Edges: 状态转换边
    4. Graph: 编译后的可执行图

【相关文件】
    - 状态定义: 本文件 AgentState (TypedDict)
    - Agent 逻辑: genecode/core/agent/__init__.py
    - 工具系统: genecode/core/tool/
    - LLM 集成: genecode/core/llm/

【使用示例】
    >>> from genecode.core.graph import run_agent_graph
    >>>
    >>> result = await run_agent_graph(
    ...     message="帮我读取 config.yaml",
    ...     session_id="test-123"
    ... )
"""

# ============================================================
# 导入和类型定义
# ============================================================

from typing import TypedDict, Annotated, Literal, Sequence, Any, Dict, List, Optional, Callable
from datetime import datetime
import logging

# Phase 2: LangGraph 导入
try:
    from langgraph.graph import StateGraph, END, START
    from langgraph.graph.message import add_messages
    LANGGRAPH_AVAILABLE = True
except ImportError:
    LANGGRAPH_AVAILABLE = False
    StateGraph = None
    END = None
    START = None
    add_messages = None

logger = logging.getLogger(__name__)


# ============================================================
# 状态定义 (TypedDict for LangGraph)
# ============================================================

class AgentState(TypedDict):
    """Agent 状态定义 (LangGraph 格式)

    【技术点】TypedDict + Annotated
        LangGraph 要求状态使用 TypedDict 格式
        Annotated 用于指定 reducer 函数

    【字段说明】
        messages: 消息历史 (使用 add_messages reducer)
        current_task: 当前任务描述
        next_action: 下一步动作
        iteration: 当前迭代次数 (防止无限循环)
        max_iterations: 最大迭代次数
        done: 是否完成
    """

    # 消息历史 (带 reducer)
    messages: Annotated[Sequence, add_messages]

    # 任务相关
    current_task: str | None
    next_action: str | None

    # 循环控制
    iteration: int
    max_iterations: int
    done: bool


# ============================================================
# 输入/输出模型
# ============================================================

class GraphInput:
    """图输入模型

    Attributes:
        message: 用户消息
        session_id: 会话 ID
        max_iterations: 最大迭代次数
    """

    def __init__(
        self,
        message: str,
        session_id: str,
        max_iterations: int = 10
    ):
        self.message = message
        self.session_id = session_id
        self.max_iterations = max_iterations


class GraphOutput:
    """图输出模型

    Attributes:
        messages: 完整消息历史
        final_response: 最终响应内容
        iterations: 实际迭代次数
    """

    def __init__(
        self,
        messages: List[Dict[str, Any]],
        final_response: str,
        iterations: int
    ):
        self.messages = messages
        self.final_response = final_response
        self.iterations = iterations


# ============================================================
# 节点函数
# ============================================================

async def _llm_node(state: AgentState, config=None) -> AgentState:
    """LLM 生成节点

    【职责】
        1. 准备 LLM 消息
        2. 调用 LLM API
        3. 处理流式响应
        4. 更新状态

    【输入状态】
        - messages: 消息历史
        - iteration: 当前迭代次数
        - max_iterations: 最大迭代次数

    【输出状态】
        - messages: 追加 LLM 响应
        - next_action: "tools" 或 "end"
        - iteration: 迭代次数 + 1

    Args:
        state: 当前状态
        **kwargs: LangGraph 传递的额外参数（包含 config）

    Returns:
        更新后的状态
    """
    from genecode.core.llm import LLMProviderFactory, LLMessage
    from genecode.core.tool import get_tool_registry
    from genecode.config import get_config

    # 获取 session_id
    session_id = None

    if config is not None:
        # RunnableConfig 有一个 configurable 属性
        if hasattr(config, "configurable"):
            session_id = config.configurable.get("session_id")
        elif isinstance(config, dict):
            session_id = config.get("configurable", {}).get("session_id")

    if not session_id:
        raise ValueError("缺少 session_id")

    # 准备消息
    messages_list = list(state.get("messages", []))

    # 获取 LLM Provider
    cfg = get_config()
    provider_config = cfg.provider.get("anthropic")
    if not provider_config:
        raise ValueError("未配置 Anthropic 提供商")

    provider = LLMProviderFactory().create(
        "anthropic",
        {"api_key": provider_config.api_key, "model": cfg.model}
    )

    # 获取工具
    registry = get_tool_registry()
    tool_names = registry.list_tools()
    tools = [registry.get(name) for name in tool_names]
    tools = [t for t in tools if t is not None]

    # 调用 LLM (简化实现，不使用流式)
    response_content = ""
    tool_calls = []

    try:
        async for chunk in provider.generate(messages_list, tools):
            if chunk.type == "text":
                response_content += chunk.content
            elif chunk.type == "tool_call":
                tool_calls.append({
                    "name": chunk.tool_name,
                    "args": chunk.tool_args or {}
                })
    except Exception as e:
        logger.error(f"LLM 调用失败: {e}")
        response_content = f"错误: {str(e)}"

    # 构建返回状态
    new_state: AgentState = {
        **state,
        "messages": [{
            "role": "assistant",
            "content": response_content
        }],
        "iteration": state.get("iteration", 0) + 1
    }

    # 决定下一步
    if tool_calls and not state.get("done", False):
        new_state["next_action"] = "tools"
        new_state["tool_calls"] = tool_calls  # 临时存储
    else:
        new_state["next_action"] = "end"
        new_state["done"] = True

    return new_state


async def _tool_node(state: AgentState, config=None) -> AgentState:
    """工具执行节点

    【职责】
        1. 获取待执行的工具调用
        2. 依次执行工具
        3. 收集工具结果
        4. 更新状态

    Args:
        state: 当前状态
        **kwargs: LangGraph 传递的额外参数（包含 config）

    Returns:
        更新后的状态
    """
    from genecode.core.agent import BuildAgent
    from genecode.session import get_session_manager

    # 获取工具调用
    tool_calls = state.get("tool_calls", [])

    # 获取 session_id
    session_id = None
    if config is not None:
        if hasattr(config, "configurable"):
            session_id = config.configurable.get("session_id")
        elif isinstance(config, dict):
            session_id = config.get("configurable", {}).get("session_id")

    if not session_id:
        raise ValueError("缺少 session_id")

    # 获取会话
    session_manager = get_session_manager()
    session = session_manager.get_session(session_id)
    if not session:
        raise ValueError(f"会话不存在: {session_id}")

    # 创建临时 Agent 用于工具调用
    agent = BuildAgent()

    tool_results = []

    for tool_call in tool_calls:
        result = await agent._handle_tool_call(
            session,
            tool_call["name"],
            tool_call["args"]
        )
        tool_results.append({
            "tool": tool_call["name"],
            "result": result
        })

    # 构建返回状态
    new_state: AgentState = {
        **state,
        "messages": [{
            "role": "user",
            "content": f"工具执行结果:\n" + "\n".join([
                f"- {r['tool']}: {r['result']}"
                for r in tool_results
            ])
        }],
        "next_action": "llm"
    }

    # 检查是否超过最大迭代次数
    iteration = state.get("iteration", 0)
    max_iterations = state.get("max_iterations", 10)

    if iteration >= max_iterations:
        new_state["done"] = True
        new_state["next_action"] = "end"

    return new_state


def _should_continue(state: AgentState) -> Literal["llm", "tools", "end"]:
    """条件边函数

    【职责】决定下一步路由

    【路由逻辑】
        - 如果 done=True → end
        - 如果 next_action="tools" → tools
        - 如果 next_action="llm" → llm
        - 否则 → end

    Args:
        state: 当前状态

    Returns:
        下一个节点名称
    """
    if state.get("done", False):
        return "end"

    next_action = state.get("next_action", "end")

    if next_action == "tools":
        return "tools"
    elif next_action == "llm":
        return "llm"

    return "end"


# ============================================================
# 图构建器
# ============================================================

def build_agent_graph() -> StateGraph:
    """构建 Agent 工作流图

    【图结构】
    ┌─────────┐
    │  START  │
    └────┬────┘
         │
         ▼
    ┌─────────┐     ┌─────────┐
    │   LLM   │────▶│  Tools  │◀┐
    └────┬────┘     └─────────┘  │
         │             ▲            │
         └─────────────┘            │
               │                   │
               ▼                   │
         ┌─────────┐                  │
         │   END   │◀─────────────────┘
         └─────────┘

    【执行流程】
        1. START → llm_node
        2. llm_node → should_continue
        3. should_continue → tools / llm / end
        4. tools → llm_node (循环)

    Returns:
        编译后的 StateGraph

    Raises:
        RuntimeError: 如果 LangGraph 未安装
    """
    if not LANGGRAPH_AVAILABLE:
        raise RuntimeError(
            "LangGraph 未安装。请运行: pip install -e '.[langgraph]'"
        )

    # 创建图
    workflow = StateGraph(AgentState)

    # 添加节点
    workflow.add_node("llm", _llm_node)
    workflow.add_node("tools", _tool_node)

    # 设置入口点
    workflow.add_edge(START, "llm")

    # 添加条件边
    workflow.add_conditional_edges(
        "llm",
        _should_continue,
        {
            "tools": "tools",
            "llm": "llm",
            "end": END
        }
    )

    workflow.add_edge("tools", "llm")

    return workflow


# ============================================================
# 全局实例
# ============================================================

_agent_graph = None


def get_agent_graph():
    """获取编译后的 Agent 图

    Returns:
        编译后的 StateGraph

    Raises:
        RuntimeError: 如果 LangGraph 未安装
    """
    global _agent_graph

    if not LANGGRAPH_AVAILABLE:
        raise RuntimeError(
            "LangGraph 未安装。请运行: pip install -e '.[langgraph]'"
        )

    if _agent_graph is None:
        workflow = build_agent_graph()
        _agent_graph = workflow.compile()

    return _agent_graph


# ============================================================
# 运行函数
# ============================================================

async def run_agent_graph(
    message: str,
    session_id: str,
    max_iterations: int = 10
) -> GraphOutput:
    """运行 Agent 图

    Args:
        message: 用户消息
        session_id: 会话 ID
        max_iterations: 最大迭代次数

    Returns:
        图执行结果

    Raises:
        RuntimeError: 如果 LangGraph 未安装

    Examples:
        >>> result = await run_agent_graph(
        ...     "帮我读取 README.md 文件",
        ...     session_id="test-session"
        ... )
        >>> print(result.final_response)
    """
    # 获取图
    graph = get_agent_graph()

    # 初始状态
    initial_state: AgentState = {
        "messages": [
            {"role": "user", "content": message}
        ],
        "max_iterations": max_iterations,
        "iteration": 0,
        "done": False,
        "current_task": None,
        "next_action": "llm"
    }

    # 配置
    config = {
        "configurable": {
            "session_id": session_id
        }
    }

    # 运行图
    logger.info(f"运行 Agent 图: session={session_id}, max_iterations={max_iterations}")
    result = await graph.ainvoke(initial_state, config)

    # 提取最终响应
    # LangGraph 使用 AIMessage 对象而不是字典
    final_message = result["messages"][-1]
    # 检查是否是 AIMessage 对象（有 content 属性）
    if hasattr(final_message, "content"):
        final_response = final_message.content
    elif isinstance(final_message, dict):
        final_response = final_message.get("content", "")
    else:
        final_response = str(final_message)
    iterations = result.get("iteration", 0)

    logger.info(f"Agent 图执行完成: iterations={iterations}, done={result.get('done')}")

    return GraphOutput(
        messages=result["messages"],
        final_response=final_response,
        iterations=iterations
    )


# ============================================================
# 工具函数
# ============================================================

def visualize_graph() -> str:
    """可视化图结构

    Returns:
        ASCII 格式的图结构

    Raises:
        RuntimeError: 如果 LangGraph 未安装
    """
    graph = get_agent_graph()
    return graph.get_graph().print_ascii()


def get_graph_mermaid() -> str:
    """获取 Mermaid 格式的图定义

    Returns:
        Mermaid 格式字符串

    Raises:
        RuntimeError: 如果 LangGraph 未安装

    Examples:
        >>> mermaid_code = get_graph_mermaid()
        >>> # 复制到 https://mermaid.live 可视化
    """
    graph = get_agent_graph()
    return graph.mermaid_ascii()


def check_langgraph_available() -> bool:
    """检查 LangGraph 是否可用

    Returns:
        True 如果 LangGraph 已安装，False 否则
    """
    return LANGGRAPH_AVAILABLE


# ============================================================
# 使用示例
# ============================================================

async def example_usage():
    """使用示例"""

    print("=" * 60)
    print("GeneCode LangGraph 工作流模块")
    print("=" * 60)

    if not LANGGRAPH_AVAILABLE:
        print("\n❌ LangGraph 未安装")
        print("请运行: pip install -e '.[langgraph]'")
        return

    # 1. 可视化图结构
    print("\n=== 图结构 (ASCII) ===")
    print(visualize_graph())

    print("\n=== Mermaid 定义 ===")
    print(get_graph_mermaid())

    # 2. 运行图 (需要有效的 session_id)
    print("\n=== 运行示例 ===")
    print("await run_agent_graph(")
    print("    message='你好',")
    print("    session_id='test-session'")
    print(")")


if __name__ == "__main__":
    import asyncio
    asyncio.run(example_usage())


# ============================================================
# 导出
# ============================================================

__all__ = [
    # 类型
    "AgentState",
    "GraphInput",
    "GraphOutput",

    # 函数
    "run_agent_graph",
    "build_agent_graph",
    "get_agent_graph",

    # 工具
    "visualize_graph",
    "get_graph_mermaid",
    "check_langgraph_available",
]
