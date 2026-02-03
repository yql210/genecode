# LangGraph 最佳实践指南

## 概述

本文档介绍在使用 LangGraph 构建 AI Agent 时的最佳实践和常见模式。

### 目标读者

- 正在学习 LangGraph 的开发者
- 希望基于 GeneCode 扩展功能的贡献者
- 需要集成 LangGraph 到现有项目的架构师

---

## 目录

1. [状态设计](#状态设计)
2. [节点实现](#节点实现)
3. [边和路由](#边和路由)
4. [错误处理](#错误处理)
5. [测试策略](#测试策略)
6. [性能优化](#性能优化)
7. [调试技巧](#调试技巧)

---

## 状态设计

### 原则 1: 保持状态最小化

```python
# ❌ 不好：状态过大，包含冗余信息
class AgentState(TypedDict):
    messages: List[Dict]  # 完整消息历史
    user_id: str
    username: str
    user_email: str
    user_settings: Dict
    project_path: str
    project_name: str
    # ... 更多字段

# ✅ 好：状态精简，只包含必要信息
class AgentState(TypedDict):
    messages: Annotated[Sequence, add_messages]  # 使用 reducer
    user_context: Dict  # 聚合用户信息
    current_task: str | None
    iteration: int
    done: bool
```

### 原则 2: 使用 Reducer 管理集合

```python
from langgraph.graph.message import add_messages

class AgentState(TypedDict):
    # 使用 add_messages reducer 自动处理消息追加
    messages: Annotated[Sequence, add_messages]

    # 对于其他集合，自定义 reducer
    errors: Annotated[List[str], lambda x, y: x + y[-10:]]  # 只保留最近 10 个
```

### 原则 3: 分离持久状态和临时状态

```python
# 持久状态（保存在数据库）
class PersistentState(TypedDict):
    session_id: str
    user_id: str
    created_at: str

# 临时状态（仅存在于内存）
class TemporaryState(TypedDict):
    temp_files: List[str]
    cache: Dict[str, Any]

# 组合使用
class AgentState(PersistentState, TemporaryState):
    messages: Annotated[Sequence, add_messages]
```

---

## 节点实现

### 原则 1: 节点应该是纯函数

```python
# ❌ 不好：节点依赖外部状态
global_counter = 0

async def bad_node(state: AgentState) -> AgentState:
    global global_counter
    global_counter += 1
    return {**state, "count": global_counter}

# ✅ 好：节点是纯函数
async def good_node(state: AgentState) -> AgentState:
    return {
        **state,
        "count": state.get("count", 0) + 1
    }
```

### 原则 2: 节点应该处理错误

```python
from genecode.core.exceptions import ToolExecutionError

async def robust_tool_node(state: AgentState) -> AgentState:
    """健壮的工具节点，包含错误处理"""
    tool_calls = state.get("tool_calls", [])
    results = []
    errors = []

    for call in tool_calls:
        try:
            result = await execute_tool(call)
            results.append(result)
        except ToolExecutionError as e:
            errors.append(str(e))
            # 继续处理其他工具
        except Exception as e:
            logger.error(f"意外错误: {e}")
            errors.append("工具执行失败")

    return {
        **state,
        "tool_results": results,
        "errors": errors
    }
```

### 原则 3: 节点应该幂等

```python
# ❌ 不好：多次调用会产生不同结果
async def non_idempotent_node(state: AgentState):
    timestamp = datetime.now().isoformat()
    return {**state, "timestamp": timestamp}

# ✅ 好：基于状态计算结果
async def idempotent_node(state: AgentState):
    if "timestamp" not in state:
        timestamp = datetime.now().isoformat()
    else:
        timestamp = state["timestamp"]
    return {**state, "timestamp": timestamp}
```

---

## 边和路由

### 原则 1: 条件边应该简单明确

```python
# ❌ 不好：复杂的嵌套逻辑
def confusing_route(state: AgentState):
    if state.get("done"):
        if state.get("errors"):
            if len(state["errors"]) > 3:
                return "error"
            else:
                return "retry"
        else:
            return "end"
    else:
        if state.get("tool_calls"):
            return "tools"
        else:
            return "llm"

# ✅ 好：清晰的单一职责
def should_continue(state: AgentState) -> Literal["llm", "tools", "end", "error"]:
    if state.get("done", False):
        return "end"
    if state.get("errors") and len(state["errors"]) > 3:
        return "error"
    if state.get("tool_calls"):
        return "tools"
    return "llm"
```

### 原则 2: 使用类型字面量

```python
from typing import Literal

# ✅ 类型安全，IDE 支持更好
def route(state: AgentState) -> Literal["node_a", "node_b", "end"]:
    if state.get("condition"):
        return "node_a"
    return "node_b"
```

### 原则 3: 避免循环依赖

```python
# ❌ 不好：A 和 B 互相依赖
workflow.add_conditional_edges("a", lambda s: "b", {"b": "b"})
workflow.add_conditional_edges("b", lambda s: "a", {"a": "a"})

# ✅ 好：使用中间节点或共同目标
workflow.add_conditional_edges("a", route_from_a, {
    "b": "b",
    "merge": "merge"
})
workflow.add_conditional_edges("b", route_from_b, {
    "a": "a",
    "merge": "merge"
})
```

---

## 错误处理

### 模式 1: 状态标记模式

```python
class AgentState(TypedDict):
    error: str | None
    error_count: int
    # ...

async def error_handler_node(state: AgentState) -> AgentState:
    """错误处理节点"""
    if state.get("error"):
        # 记录错误
        logger.error(f"发生错误: {state['error']}")
        # 增加错误计数
        new_count = state.get("error_count", 0) + 1

        if new_count > 3:
            # 错误过多，终止
            return {
                **state,
                "error_count": new_count,
                "done": True
            }
        else:
            # 清除错误，继续
            return {
                **state,
                "error": None,
                "error_count": new_count
            }
    return state
```

### 模式 2: 回退模式

```python
async def llm_node_with_fallback(state: AgentState) -> AgentState:
    """带回退的 LLM 节点"""
    try:
        # 尝试主要模型
        response = await call_llm(primary_model, state["messages"])
    except LLMError:
        try:
            # 回退到备用模型
            response = await call_llm(fallback_model, state["messages"])
        except LLMError:
            # 最终回退
            return {
                **state,
                "error": "LLM 调用失败",
                "done": True
            }

    return {
        **state,
        "messages": [response],
        "done": False
    }
```

### 模式 3: 重试模式

```python
from genecode.core.llm.retry import call_with_retry, RetryConfig

async def retrying_llm_node(state: AgentState) -> AgentState:
    """带重试的 LLM 节点"""
    config = RetryConfig(
        max_attempts=3,
        min_wait=1.0,
        max_wait=10.0,
        exponential_base=2
    )

    try:
        response = await call_with_retry(
            call_llm,
            state["messages"],
            config=config
        )
    except MaxRetriesExceededError:
        return {
            **state,
            "error": "达到最大重试次数",
            "done": True
        }

    return {
        **state,
        "messages": [response]
    }
```

---

## 测试策略

### 单元测试节点

```python
import pytest
from unittest.mock import AsyncMock, patch

@pytest.mark.asyncio
async def test_llm_node_success():
    """测试 LLM 节点成功场景"""
    # 准备状态
    state: AgentState = {
        "messages": [{"role": "user", "content": "Hello"}],
        "iteration": 0,
        "max_iterations": 10,
        "done": False
    }

    # Mock LLM 调用
    with patch('genecode.core.llm.LLMProviderFactory') as mock_factory:
        mock_provider = AsyncMock()
        async def mock_generate(messages, tools):
            from genecode.core.llm import Chunk
            yield Chunk(type="text", content="Hi there!")
        mock_provider_instance = MagicMock()
        mock_provider_instance.generate = mock_generate
        mock_factory.return_value.create.return_value = mock_provider_instance

        # Mock 配置
        with patch('genecode.config.get_config') as mock_config:
            mock_cfg = MagicMock()
            mock_cfg.provider = {"anthropic": MagicMock(api_key="test")}
            mock_cfg.model = "test-model"
            mock_config.return_value = mock_cfg

            # 执行节点
            result = await _llm_node(state, config=None)

    # 验证结果
    assert result["done"] is True
    assert len(result["messages"]) == 1
```

### 集成测试图

```python
@pytest.mark.asyncio
async def test_graph_execution_flow():
    """测试图执行流程"""
    # 初始状态
    initial_state: AgentState = {
        "messages": [{"role": "user", "content": "Test"}],
        "iteration": 0,
        "max_iterations": 5,
        "done": False
    }

    # Mock 所有依赖
    with patch('genecode.core.llm.LLMProviderFactory'), \
         patch('genecode.config.get_config'), \
         patch('genecode.core.tool.get_tool_registry'):

        # 运行图
        result = await run_agent_graph(
            message="Test",
            session_id="test-123",
            max_iterations=5
        )

    # 验证结果
    assert isinstance(result, GraphOutput)
    assert result.iterations >= 1
    assert result.final_response
```

### 测试条件边

```python
def test_should_continue_routes():
    """测试条件边路由"""
    state: AgentState = {
        "messages": [],
        "iteration": 1,
        "max_iterations": 10,
        "done": False,
        "next_action": "tools"
    }

    result = _should_continue(state)
    assert result == "tools"
```

---

## 性能优化

### 优化 1: 并行工具执行

```python
import asyncio

async def parallel_tool_node(state: AgentState) -> AgentState:
    """并行执行工具调用"""
    tool_calls = state.get("tool_calls", [])

    # 创建并发任务
    tasks = [
        execute_tool(call)
        for call in tool_calls
    ]

    # 并行执行
    results = await asyncio.gather(*tasks, return_exceptions=True)

    # 处理结果
    successful = []
    errors = []

    for i, result in enumerate(results):
        if isinstance(result, Exception):
            errors.append(f"{tool_calls[i]['name']}: {str(result)}")
        else:
            successful.append(result)

    return {
        **state,
        "tool_results": successful,
        "errors": errors
    }
```

### 优化 2: 消息压缩

```python
async def compress_messages_node(state: AgentState) -> AgentState:
    """压缩消息历史以节省 Token"""
    messages = state["messages"]

    if len(messages) > 100:  # 阈值
        # 保留最近 50 条和最早的 10 条
        compressed = messages[:10] + messages[-50:]

        # 添加摘要
        summary = await summarize_messages(messages[10:-50])
        compressed.insert(10, {
            "role": "system",
            "content": f"[省略 {len(messages) - 60} 条消息的摘要]\n{summary}"
        })

        return {**state, "messages": compressed}

    return state
```

### 优化 3: 缓存 LLM 响应

```python
from functools import lru_cache

def get_cache_key(messages: List[Dict]) -> str:
    """生成缓存键"""
    import hashlib
    import json

    content = json.dumps(messages, sort_keys=True)
    return hashlib.md5(content.encode()).hexdigest()

@lru_cache(maxsize=100)
async def cached_llm_call(cache_key: str, messages: List[Dict]):
    """带缓存的 LLM 调用"""
    return await call_llm(messages)

async def caching_llm_node(state: AgentState) -> AgentState:
    """使用缓存的 LLM 节点"""
    messages = state["messages"]
    cache_key = get_cache_key(messages)

    response = await cached_llm_call(cache_key, tuple(m for m in messages))

    return {
        **state,
        "messages": [response]
    }
```

---

## 调试技巧

### 技巧 1: 启用 LangGraph 日志

```python
import logging

# 设置详细日志
logging.basicConfig(level=logging.DEBUG)
logging.getLogger("langgraph").setLevel(logging.DEBUG)
```

### 技巧 2: 可视化图结构

```python
from genecode.core.graph import visualize_graph, get_graph_mermaid

# ASCII 可视化
print(visualize_graph())

# Mermaid 图（复制到 https://mermaid.live）
mermaid_code = get_graph_mermaid()
print(mermaid_code)
```

### 技巧 3: 追踪执行

```python
from genecode.core.debug import ExecutionTrace, format_trace_debug

# 创建追踪器
trace = ExecutionTrace("session-123", "graph")

# 在节点中添加追踪
async def traced_llm_node(state: AgentState) -> AgentState:
    trace.add_step("llm_call", {
        "iteration": state["iteration"],
        "message_count": len(state["messages"])
    })

    result = await _llm_node(state)

    trace.add_step("llm_response", {
        "tokens_used": estimate_tokens(result["messages"][-1])
    })

    # 检查循环
    if trace.check_looping(max_iterations=10):
        logger.warning("检测到潜在循环!")
        print(format_trace_debug(trace))

    return result
```

### 技巧 4: 使用 LangSmith

```python
import os

# 设置环境变量
os.environ["LANGCHAIN_TRACING_V2"] = "true"
os.environ["LANGCHAIN_API_KEY"] = "your-api-key"

# 图执行会自动追踪
result = await run_agent_graph("Hello", "session-123")
# 在 LangSmith UI 查看追踪
```

---

## 常见模式

### 模式 1: 人机协作循环

```python
class AgentState(TypedDict):
    messages: Annotated[Sequence, add_messages]
    awaiting_user_input: bool
    user_input: str | None

async def request_input_node(state: AgentState) -> AgentState:
    """请求用户输入"""
    # 发送消息给用户
    return {
        **state,
        "awaiting_user_input": True,
        "messages": [{"role": "assistant", "content": "请确认..."}]
    }

async def process_input_node(state: AgentState) -> AgentState:
    """处理用户输入"""
    if state.get("user_input"):
        return {
            **state,
            "awaiting_user_input": False,
            "messages": [{"role": "user", "content": state["user_input"]}]
        }
    return state

def should_wait_for_user(state: AgentState) -> Literal["wait", "continue"]:
    if state.get("awaiting_user_input"):
        return "wait"
    return "continue"
```

### 模式 2: 多 Agent 协作

```python
# Agent A: 分析任务
async def analyzer_agent(state: AgentState) -> AgentState:
    analysis = await analyze_task(state["messages"])
    return {**state, "analysis": analysis}

# Agent B: 执行任务
async def executor_agent(state: AgentState) -> AgentState:
    execution = await execute_task(state["analysis"])
    return {**state, "execution": execution}

# Agent C: 验证结果
async def validator_agent(state: AgentState) -> AgentState:
    validation = await validate_result(state["execution"])
    return {**state, "validation": validation}

def route_by_role(state: AgentState) -> Literal["analyzer", "executor", "validator", "end"]:
    if not state.get("analysis"):
        return "analyzer"
    if not state.get("execution"):
        return "executor"
    if not state.get("validation"):
        return "validator"
    return "end"
```

### 模式 3: 分支处理

```python
async def task_classifier(state: AgentState) -> AgentState:
    """分类任务类型"""
    task_type = classify_task(state["messages"])
    return {**state, "task_type": task_type}

def route_by_task_type(state: AgentState) -> Literal["code", "analysis", "general"]:
    task_type = state.get("task_type", "general")
    return {
        "code": "code_agent",
        "analysis": "analysis_agent",
        "general": "general_agent"
    }.get(task_type, "general_agent")
```

---

## 安全考虑

### 1. 输入验证

```python
from pydantic import BaseModel, validator

class UserInput(BaseModel):
    message: str

    @validator("message")
    def validate_message(cls, v):
        if len(v) > 10000:
            raise ValueError("消息过长")
        # 检查恶意内容
        if "<script>" in v.lower():
            raise ValueError("检测到潜在恶意内容")
        return v
```

### 2. 工具沙箱

```python
async def safe_bash_tool(command: str) -> ToolOutput:
    """安全的 Bash 工具"""
    # 白名单命令
    allowed_commands = {"ls", "cat", "grep", "find"}

    # 解析命令
    cmd_parts = command.split()
    if cmd_parts[0] not in allowed_commands:
        return ToolOutput.error_result("命令不在允许列表中")

    # 执行
    try:
        result = await subprocess(command)
        return ToolOutput.success_result(result)
    except Exception as e:
        return ToolOutput.error_result(str(e))
```

### 3. 权限检查

```python
async def permission_check_node(state: AgentState) -> AgentState:
    """权限检查节点"""
    user_id = state.get("user_id")
    action = state.get("requested_action")

    if not has_permission(user_id, action):
        return {
            **state,
            "error": f"权限不足: {action}",
            "done": True
        }

    return state
```

---

## 总结

### 关键要点

1. **状态设计**: 保持最小化，使用 Reducer
2. **节点实现**: 纯函数，错误处理，幂等性
3. **边和路由**: 简单明确，类型安全
4. **错误处理**: 状态标记，回退，重试
5. **测试**: 单元测试节点，集成测试图
6. **性能**: 并行执行，消息压缩，缓存
7. **调试**: 日志，可视化，追踪

### 推荐阅读

- [LangGraph 官方文档](https://python.langchain.com/docs/langgraph)
- [GeneCode 源码](../genecode/core/graph/)
- [comparison.md](./comparison.md) - GeneCode vs OpenCode

---

**相关文档:**
- [README.md](../README.md) - 项目概述
- [comparison.md](./comparison.md) - 技术对比
- [debugging.md](./debugging.md) - 调试指南
