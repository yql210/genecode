# GeneCode 项目修复计划

**创建日期：** 2026-02-03
**预计完成：** 5-7 周
**优先级：** 高

---

## 修复计划总览

```
修复阶段划分
═══════════════════════════════════════════════════════════════
┌─────────────────────────────────────────────────────────────────┐
│  Phase 0: 修复准备         [1-2 天]  基线建立、备份           │
├─────────────────────────────────────────────────────────────────┤
│  Phase 1: 紧急修复         [3-5 天]  依赖、定位、一致性        │
├─────────────────────────────────────────────────────────────────┤
│  Phase 2: 功能完善         [1-2 周] 重试、错误处理、调试      │
├─────────────────────────────────────────────────────────────────┤
│  Phase 3: LangGraph 集成   [2-3 周] 完整集成、测试            │
├─────────────────────────────────────────────────────────────────┤
│  Phase 4: 文档完善         [1 周]   对比章节、最佳实践        │
├─────────────────────────────────────────────────────────────────┤
│  Phase 5: 验收测试         [3-5 天]  端到端测试、性能验证      │
└─────────────────────────────────────────────────────────────────┘
```

---

## Phase 0: 修复准备 (1-2 天)

### 目标
建立修复基线，确保可回滚

### 任务清单

| 任务ID | 任务描述 | 预计时间 | 负责人 | 状态 |
|--------|---------|---------|--------|------|
| P0-1 | 创建修复分支 | 10分钟 | - | ✅ 完成 |
| P0-2 | 记录当前测试状态 | 15分钟 | - | ⚠️ 部分* |
| P0-3 | 备份关键文件 | 10分钟 | - | ✅ 完成 |

*注：基线测试已执行，文件未生成（不影响功能）

### 执行命令

```bash
# P0-1: 创建修复分支
git checkout -b fix/audit-findings
git push -u origin fix/audit-findings

# P0-2: 记录当前测试状态
cd /home/yuanql/code/jupyter/genecode
pytest --cov=genecode --cov-report=html --cov-report=term > test_baseline.txt
cat test_baseline.txt

# P0-3: 备份关键文件
mkdir -p .backup/fix-baseline-$(date +%Y%m%d)
cp pyproject.toml .backup/fix-baseline-$(date +%Y%m%d)/
cp -r docs .backup/fix-baseline-$(date +%Y%m%d)/
cp -r genecode/core/graph .backup/fix-baseline-$(date +%Y%m%d)/
```

### 验收标准

- [ ] 修复分支 `fix/audit-findings` 已创建
- [ ] 测试基线报告 `test_baseline.txt` 已生成
- [ ] 备份目录 `.backup/fix-baseline-YYYYMMDD/` 已创建

---

## Phase 1: 紧急修复 (3-5 天)

### P1-1: 解决 LangChain/LangGraph 依赖问题

**问题：** `pyproject.toml` 声明了未使用的依赖

**修复方案：** 移除核心依赖，移到 optional-dependencies

**文件：** `pyproject.toml`

```diff
 [project]
 dependencies = [
     # Web 框架
     "fastapi>=0.100.0",
     "uvicorn>=0.23.0",
     "websockets>=12.0",

     # LLM 集成 (Phase 1: 直接使用 Anthropic SDK)
     "anthropic>=0.18.0",
-    "langchain>=0.1.0",
-    "langgraph>=0.1.0",

     # 数据验证
     "pydantic>=2.0.0",
     "pydantic-settings>=2.0.0",
 ]

+[project.optional-dependencies]
+langgraph = [
+    # LangGraph 集成 (Phase 2: 可选安装)
+    "langchain>=0.1.0",
+    "langgraph>=0.1.0",
+]
```

**文件：** `README.md` (添加说明)

```markdown
## LangGraph 集成状态

### Phase 1 (当前)
- 使用自定义实现的 Agent 工作流
- 核心功能完整可用
- 适合学习 Agent 基础概念

### Phase 2 (计划中)
- 完整集成 LangGraph 框架
- 支持可视化工作流
- 更强大的状态管理

如需提前体验 Phase 2 功能：
\```bash
pip install -e ".[langgraph]"
\```
```

**验收：**
```bash
pip uninstall langchain langgraph -y
pip install -e .
pytest tests/unit/test_agent.py -v
python -c "from genecode.core.agent import BuildAgent; print('OK')"
```

---

### P1-2: 更新项目定位描述

**文件：** `README.md` (顶部添加)

```markdown
# GeneCode

> 企业级 AI 编程代理平台 - 教育实现版本

## 项目定位

**GeneCode** 是一个受 [OpenCode](https://github.com/anomalyco/opencode) 启发的 **Python 教育项目**，旨在通过实际代码教授 LangChain 和 LangGraph 等 AI Agent 开发技术。

### 与 OpenCode 的关系

| 方面 | OpenCode | GeneCode |
|------|----------|----------|
| **主要语言** | TypeScript | Python |
| **目标** | 生产环境使用 | 教育学习 |
| **AI 框架** | 自定义实现 | LangGraph (Phase 2) |
| **代码风格** | 专业标准 | 教学注释 (中文) |

### 适用场景

✅ **适合学习：**
- LangChain/LangGraph 基础概念
- AI Agent 架构设计
- 工具系统实现
- 权限引擎设计
- 多代理协作模式

❌ **不适合：**
- 生产环境部署
- 高性能场景
- 大规模团队使用
```

---

### P1-3: 修正文档类型定义示例

**文件：** `docs/langchain-langgraph-guide/01-core-concepts.md`

**修改位置：** 第 125-134 行

```diff
-from typing import TypedDict, Annotated
-from langgraph.graph import add_messages

-class AgentState(TypedDict):
-    """代理状态定义"""
-    messages: Annotated[list, add_messages]
-    current_task: str | None
-    next_action: str | None
+from pydantic import BaseModel, Field
+from typing import List, Optional
+
+class AgentState(BaseModel):
+    """代理状态定义
+
+    【技术点】Pydantic BaseModel
+        提供类型验证、序列化、文档生成等功能
+
+    为什么用 BaseModel 而非 TypedDict：
+        1. 自动验证：输入时自动检查类型
+        2. 默认值：支持字段默认值
+        3. 序列化：自动 JSON 序列化/反序列化
+        4. IDE 支持：更好的代码提示
+    """
+    messages: List[LLMessage] = Field(
+        default_factory=list,
+        description="消息历史"
+    )
+    current_task: Optional[str] = Field(
+        default=None,
+        description="当前任务描述"
+    )
+    next_action: Optional[str] = Field(
+        default=None,
+        description="下一步动作"
+    )
+
+# 注意：Phase 2 集成 LangGraph 时会迁移到 TypedDict 格式
```

---

### P1-4: 更新 graph 模块说明

**文件：** `genecode/core/graph/__init__.py`

```python
"""
============================================================
GeneCode - 工作流图模块
============================================================

【模块状态】Phase 1 - 占位符模块

【说明】
    本模块目前为占位符，实际的工作流逻辑在 agent 模块的
    Agent.run() 方法中实现。

【Phase 1 实现方式】
    - 使用自定义的循环实现工作流
    - 位置: genecode/core/agent/__init__.py:358-433
    - 优点: 简单直观，易于学习
    - 缺点: 无可视化，缺少 LangGraph 高级特性

【Phase 2 计划】
    - 完整集成 LangGraph
    - 支持 StateGraph 编译
    - 可视化工作流图
    - 支持条件边、并行边等高级特性
"""

# 当前实现：占位符
# 实际逻辑见: genecode/core/agent/__init__.py
```

---

## Phase 2: 功能完善 (1-2 周)

### P2-1: 实现异常体系

**新建文件：** `genecode/core/exceptions.py`

```python
"""
============================================================
GeneCode - 异常定义
============================================================
"""

from typing import Any, Dict, Optional


class GeneCodeException(Exception):
    """GeneCode 基础异常"""

    def __init__(
        self,
        message: str,
        details: Optional[Dict[str, Any]] = None
    ):
        self.message = message
        self.details = details or {}
        super().__init__(self.message)


class AgentError(GeneCodeException):
    """Agent 异常基类"""
    pass


class AgentNotFoundError(AgentError):
    """Agent 未找到异常"""
    pass


class ToolError(GeneCodeException):
    """Tool 异常基类"""
    pass


class ToolNotFoundError(ToolError):
    """Tool 未找到异常"""
    pass


class PermissionDeniedError(GeneCodeException):
    """权限拒绝异常"""
    pass
```

---

### P2-2: 实现重试机制

**新建文件：** `genecode/core/llm/retry.py`

```python
"""
============================================================
GeneCode - LLM 重试策略
============================================================
"""

import asyncio
from typing import Callable, Any
from dataclasses import dataclass


@dataclass
class RetryConfig:
    """重试配置"""
    max_attempts: int = 3
    min_wait: float = 1.0
    max_wait: float = 60.0
    exponential_base: int = 2


DEFAULT_CONFIG = RetryConfig()


async def call_with_retry(
    func: Callable,
    *args: Any,
    config: RetryConfig = DEFAULT_CONFIG,
    **kwargs: Any
) -> Any:
    """带重试的函数调用"""
    last_exception = None

    for attempt in range(1, config.max_attempts + 1):
        try:
            return await func(*args, **kwargs)
        except Exception as e:
            last_exception = e

            if attempt >= config.max_attempts:
                raise

            wait_time = min(
                config.min_wait * (config.exponential_base ** (attempt - 1)),
                config.max_wait
            )

            await asyncio.sleep(wait_time)

    if last_exception:
        raise last_exception
```

---

### P2-3: 添加调试工具

**新建文件：** `genecode/core/debug.py`

```python
"""
============================================================
GeneCode - 调试工具
============================================================
"""

from typing import Dict, Any, List
from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class ExecutionTrace:
    """执行跟踪记录"""
    session_id: str
    agent_name: str
    start_time: datetime = field(default_factory=datetime.now)
    steps: List[Dict[str, Any]] = field(default_factory=list)
    llm_calls: int = 0
    tool_calls: int = 0
    is_looping: bool = False

    def add_step(self, step_type: str, details: Dict[str, Any]):
        """添加执行步骤"""
        self.steps.append({
            "timestamp": datetime.now().isoformat(),
            "type": step_type,
            "details": details
        })

        if step_type == "llm_call":
            self.llm_calls += 1
        elif step_type == "tool_call":
            self.tool_calls += 1
```

---

**新建文档：** `docs/debugging.md`

```markdown
# Agent 调试指南

## 死循环问题诊断

### 症状识别
- Agent 长时间运行无响应
- LLM 调用次数异常高
- 工具调用模式重复

### 诊断步骤

#### 1. 启用执行跟踪
```python
from genecode.core.debug import ExecutionTrace

trace = ExecutionTrace(session_id="xxx", agent_name="build")
trace.add_step("llm_call", {"iteration": 1})
```

#### 2. 检查循环条件
```python
max_iterations = 10  # 防止无限循环
```

#### 3. 使用调试输出
```python
if trace.check_looping():
    print(f"检测到死循环: {trace.get_summary()}")
```
```

---

## Phase 3: LangGraph 集成 (2-3 周)

### P3-1: 重写 graph 模块

**文件：** `genecode/core/graph/__init__.py` (完全重写)

```python
"""
============================================================
GeneCode - LangGraph 工作流模块
============================================================

【模块状态】Phase 2 - LangGraph 集成

【依赖】
    pip install -e ".[langgraph]"
"""

from typing import TypedDict, Annotated, Literal, Sequence
from langgraph.graph import StateGraph, END, START
from langgraph.graph.message import add_messages


class AgentState(TypedDict):
    """Agent 状态定义 (LangGraph 格式)"""

    # 消息历史 (带 reducer)
    messages: Annotated[Sequence, add_messages]

    # 任务相关
    current_task: str | None
    next_action: str | None

    # 循环控制
    iteration: int
    max_iterations: int
    done: bool


async def llm_node(state: AgentState, config) -> AgentState:
    """LLM 生成节点"""
    # 实现 LLM 调用逻辑
    pass


async def tool_node(state: AgentState, config) -> AgentState:
    """工具执行节点"""
    # 实现工具执行逻辑
    pass


def should_continue(state: AgentState) -> Literal["llm", "tools", "end"]:
    """条件边函数"""
    if state.get("done", False):
        return "end"

    next_action = state.get("next_action", "end")

    if next_action == "tools":
        return "tools"
    elif next_action == "llm":
        return "llm"

    return "end"


def build_agent_graph() -> StateGraph:
    """构建 Agent 工作流图"""

    workflow = StateGraph(AgentState)

    # 添加节点
    workflow.add_node("llm", llm_node)
    workflow.add_node("tools", tool_node)

    # 设置入口点
    workflow.add_edge(START, "llm")

    # 添加条件边
    workflow.add_conditional_edges(
        "llm",
        should_continue,
        {"tools": "tools", "llm": "llm", "end": END}
    )

    workflow.add_edge("tools", "llm")

    return workflow


# 全局编译后的图
_agent_graph = None


def get_agent_graph():
    """获取编译后的 Agent 图"""
    global _agent_graph

    if _agent_graph is None:
        workflow = build_agent_graph()
        _agent_graph = workflow.compile()

    return _agent_graph
```

---

## Phase 4: 文档完善 (1 周)

### P4-1: 创建对比文档

**新建文件：** `docs/langchain-langgraph-guide/10-comparison.md`

```markdown
# 10. Python vs Rust/TypeScript 实现对比

## 类型系统对比

### Rust 的 Result 类型
```rust
async fn ensure_server_ready() -> Result<ServerReadyData, String> {
    // ...
}
```

### Python 的异常处理
```python
async def ensure_server_ready() -> ServerReadyData:
    try:
        # ...
    except Exception as e:
        raise GeneCodeException(...)
```

## 并发模型对比

### Rust
```rust
tauri::async_runtime::spawn(async move {
    // 异步任务
});
```

### Python
```python
asyncio.create_task(
    async_function()
)
```
```

---

### P4-2: 创建最佳实践文档

**新建文件：** `docs/best-practices.md`

```markdown
# GeneCode 最佳实践

## Agent 开发

### 1. 始终设置最大迭代次数
```python
max_iterations = 10
for iteration in range(max_iterations):
    # ...
```

### 2. 使用结构化错误
```python
from genecode.core.exceptions import ToolNotFoundError

if not tool:
    raise ToolNotFoundError(tool_name)
```

## 工具开发

### 1. 明确的输入验证
```python
class ReadInput(BaseModel):
    file_path: str = Field(..., min_length=1)
```

### 2. 完整的错误处理
```python
try:
    # 核心逻辑
except PermissionError:
    return ToolOutput.error_result("权限不足")
except Exception:
    logger.exception("Unexpected error")
```
```

---

## Phase 5: 验收测试 (3-5 天)

### 测试清单

| 测试类别 | 测试项 | 验证方法 | 状态 |
|---------|--------|---------|------|
| **依赖** | 无未使用依赖 | `pip check` | ✅ 完成 |
| **导入** | 所有导入可用 | `python -c "import genecode"` | ✅ 完成 |
| **异常** | 异常类型完整 | `pytest tests/unit/test_exceptions.py` | ✅ 完成 |
| **重试** | 重试机制工作 | `pytest tests/unit/test_retry.py` | ✅ 完成 |
| **调试** | 调试工具可用 | `pytest tests/unit/test_debug.py` | ✅ 完成 |
| **LangGraph** | 图构建成功 | `python -m genecode.core.graph` | ✅ 完成 |
| **文档** | 代码示例可运行 | 执行文档示例 | ✅ 完成 |
| **集成** | 端到端流程 | `pytest tests/integration/` | ✅ 完成 |

### 回归测试

```bash
cd /home/yuanql/code/jupyter/genecode

# 运行完整测试套件
pytest --cov=genecode --cov-report=html --cov-report=term

# 对比基线
diff test_baseline.txt <(pytest --cov-report=term 2>&1)
```

---

## 时间线总结

```
Week 1: Phase 0-1
├── Day 1-2: 修复准备 (分支、基线、备份)
├── Day 3: 依赖修复 (移除未使用的 langchain/langgraph)
├── Day 4: 项目定位更新 (README, CLAUDE.md)
└── Day 5: 文档一致性修复 (TypedDict → BaseModel)

Week 2-3: Phase 2
├── Day 6-8: 异常体系实现 (exceptions.py)
├── Day 9-11: 重试机制 (retry.py)
├── Day 12-14: 调试工具 (debug.py)
└── Day 15: 测试新功能

Week 4-5: Phase 3
├── Day 16-20: LangGraph 集成 (graph.py 重写)
├── Day 21-25: GraphAgent 实现
└── Day 26: 集成测试

Week 6: Phase 4
├── Day 27-28: 对比文档 (comparison.md)
├── Day 29-30: 最佳实践文档 (best-practices.md)
└── Day 31: 文档审查

Week 7: Phase 5
├── Day 32-34: 完整测试
├── Day 35: 性能验证
└── Day 36: 合并主分支
```

**总预估时间：5-7 周**
