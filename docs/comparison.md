# GeneCode vs OpenCode 技术对比文档

## 概述

本文档对比了 GeneCode (Python 教育实现) 与 OpenCode (TypeScript 生产实现) 的技术差异。

### 项目定位

| 方面 | GeneCode | OpenCode |
|------|----------|----------|
| **定位** | 教学项目 | 生产级工具 |
| **目标受众** | 学习者、开发者 | 终端用户 |
| **代码风格** | 教育注释、中文文档 | 生产标准、英文文档 |
| **可扩展性** | 简化设计、易于理解 | 高度模块化、生产级 |

---

## 技术栈对比

### 语言和运行时

| 技术 | GeneCode | OpenCode |
|------|----------|----------|
| **语言** | Python 3.11+ | TypeScript 5.8 |
| **运行时** | CPython | Bun 1.3+ |
| **类型系统** | 类型注解 (PEP 484) + mypy | 静态类型检查 |
| **包管理** | pip + setuptools | Bun workspaces |
| **测试框架** | pytest | Bun test |

### AI 框架

| 组件 | GeneCode | OpenCode |
|------|----------|----------|
| **Agent 框架** | LangGraph | 自定义实现 |
| **工具系统** | 基于 LangChain Tool | 自定义 Tool 接口 |
| **状态管理** | TypedDict (LangGraph) | 自定义 State 类 |
| **消息格式** | LangChain Message | 自定义 Message 类型 |

### Web 框架

| 组件 | GeneCode | OpenCode |
|------|----------|----------|
| **后端框架** | FastAPI | Hono |
| **运行时** | Uvicorn | Bun 内置 |
| **WebSocket** | FastAPI WebSocket | Hono WebSocket |
| **前端 UI** | CLI (Rich) + 简单 Web | SolidJS + OpenTUI |

---

## 架构设计对比

### Agent 系统

#### GeneCode (Python + LangGraph)

```python
# 使用 LangGraph StateGraph 定义工作流
from langgraph.graph import StateGraph, START, END

class AgentState(TypedDict):
    messages: Annotated[Sequence, add_messages]
    current_task: str | None
    next_action: str | None
    iteration: int
    max_iterations: int
    done: bool

async def _llm_node(state: AgentState, config=None) -> AgentState:
    # LLM 调用逻辑
    ...

def build_agent_graph() -> StateGraph:
    workflow = StateGraph(AgentState)
    workflow.add_node("llm", _llm_node)
    workflow.add_node("tools", _tool_node)
    workflow.add_edge(START, "llm")
    workflow.add_conditional_edges("llm", _should_continue, {
        "tools": "tools",
        "end": END
    })
    return workflow.compile()
```

**特点：**
- 声明式图定义
- 内置状态管理
- 可视化图结构
- 易于调试

#### OpenCode (TypeScript 自定义)

```typescript
// 使用自定义 Agent 循环
class Agent {
  async run(sessionId: string, message: string): AsyncIterable<Chunk> {
    while (this.shouldContinue()) {
      const response = await this.llm.generate(messages, tools);
      for await (const chunk of response) {
        yield chunk;
      }

      const toolCalls = response.getToolCalls();
      if (toolCalls.length > 0) {
        const results = await this.executeTools(toolCalls);
        messages.push(...results);
      } else {
        break;
      }
    }
  }
}
```

**特点：**
- 命令式循环控制
- 完全自定义逻辑
- 性能优化空间大
- 灵活性高

### 工具系统

#### GeneCode

```python
from genecode.core.tool import Tool, ToolOutput, register_tool
from pydantic import BaseModel

class ReadInput(BaseModel):
    file_path: str

@register_tool("read")
class ReadTool(Tool[ReadInput]):
    async def execute(self, input: ReadInput, context: ToolContext) -> ToolOutput:
        content = await self._read_file(input.file_path)
        return ToolOutput.success_result(content)
```

**特点：**
- 基于 LangChain Tool 接口
- Pydantic 验证
- 装饰器注册
- 类型安全 (泛型)

#### OpenCode

```typescript
interface Tool<TInput = unknown> {
  name: string;
  description: string;
  inputSchema: JSONSchema;
  execute(input: TInput, context: ToolContext): Promise<ToolOutput>;
}

class ReadTool implements Tool<{filePath: string}> {
  name = "read";
  description = "Read a file";
  inputSchema = {
    type: "object",
    properties: {
      filePath: { type: "string" }
    }
  };

  async execute(input, context): Promise<ToolOutput> {
    const content = await fs.readFile(input.filePath);
    return { success: true, data: content };
  }
}
```

**特点：**
- 接口定义
- JSON Schema 验证
- 手动注册
- 类型推断

### 权限系统

| 特性 | GeneCode | OpenCode |
|------|----------|----------|
| **动作类型** | ALLOW/DENY/ASK | ALLOW/DENY/ASK |
| **匹配模式** | glob 通配符 | glob 通配符 |
| **优先级** | 顺序匹配 | 优先级排序 |
| **上下文感知** | 基础 | 高级（目录边界检测） |

---

## 关键差异

### 1. 状态管理

**GeneCode (LangGraph)**
```python
# 状态作为不可变记录传递
state: AgentState = {
    "messages": [...],
    "iteration": 1,
    "done": False
}

# 节点返回新状态
new_state = {**state, "iteration": state["iteration"] + 1}
```

**OpenCode (自定义)**
```typescript
// 状态作为可变对象维护
class Session {
  state: AgentState = {
    messages: [],
    iteration: 0
  };

  // 直接修改状态
  state.iteration++;
}
```

### 2. 错误处理

**GeneCode**
```python
# 结构化异常层次
class GeneCodeException(Exception):
    """基础异常"""
    pass

class AgentError(GeneCodeException):
    """Agent 相关错误"""
    pass

class ToolExecutionError(ToolError):
    """工具执行错误"""
    pass
```

**OpenCode**
```typescript
// Result 类型
type Result<T> =
  | { success: true; data: T }
  | { success: false; error: Error };

// 使用模式匹配处理
if (result.success) {
  console.log(result.data);
} else {
  console.error(result.error);
}
```

### 3. 并发处理

**GeneCode (asyncio)**
```python
import asyncio

async def process_tools(tool_calls):
    # 并发执行工具
    tasks = [tool.execute(call) for call in tool_calls]
    results = await asyncio.gather(*tasks)
    return results
```

**OpenCode (Promise)**
```typescript
async function processTools(toolCalls: ToolCall[]) {
  // 并发执行工具
  const results = await Promise.all(
    toolCalls.map(call => tool.execute(call))
  );
  return results;
}
```

---

## 性能对比

| 指标 | GeneCode | OpenCode |
|------|----------|----------|
| **启动时间** | ~500ms (Python 导入) | ~50ms (Bun) |
| **内存占用** | ~50MB 基础 | ~20MB 基础 |
| **LLM 调用延迟** | 相同 (网络限制) | 相同 (网络限制) |
| **工具执行速度** | 中等 (Python asyncio) | 快 (Bun 事件循环) |

**注**: 实际性能取决于具体用例和硬件环境。

---

## 生态系统

### 依赖管理

**GeneCode**
```toml
[project]
dependencies = [
    "pydantic>=2.0",
    "fastapi>=0.100",
    "anthropic>=0.18",
]

[project.optional-dependencies]
langgraph = [
    "langchain>=0.1.0",
    "langgraph>=0.1.0",
]
```

**OpenCode**
```json
{
  "dependencies": {
    "@anthropic-ai/sdk": "^0.18.0",
    "hono": "^4.0.0"
  },
  "devDependencies": {
    "bun-types": "latest"
  }
}
```

### 包大小

| 包 | GeneCode | OpenCode |
|---|---|---|---|
| **运行时** | Python (~30MB) | Bun (~10MB) |
| **node_modules** | N/A | ~200MB |
| **虚拟环境** | ~100MB | N/A |

---

## 学习路径建议

### 对于 Python 开发者

如果你熟悉 Python，学习 GeneCode 的路径：

1. **基础概念** (`genecode/core/`)
   - Agent 工作流
   - Tool 系统
   - 权限管理

2. **LangGraph 集成** (`genecode/core/graph/`)
   - StateGraph 使用
   - 节点和边
   - 条件路由

3. **LLM 集成** (`genecode/core/llm/`)
   - Provider 抽象
   - 流式响应
   - 工具调用

### 对于 TypeScript 开发者

如果你熟悉 TypeScript，学习 OpenCode 的路径：

1. **核心架构** (`packages/opencode/src/`)
   - Agent 类设计
   - Tool 接口
   - Session 管理

2. **多 Agent 系统** (`packages/opencode/src/agent/`)
   - Agent Router
   - Subagent 委托
   - 权限分级

3. **UI 集成** (`packages/opencode/src/client/`)
   - TUI 组件
   - Web Dashboard
   - 桌面应用

---

## 代码示例对比

### 实现"读取文件"工具

#### GeneCode (Python)

```python
from genecode.core.tool import Tool, register_tool, ToolContext, ToolOutput
from pydantic import BaseModel
from typing import Literal

class ReadInput(BaseModel):
    """读取文件输入"""
    file_path: str

@register_tool("read")
class ReadTool(Tool[ReadInput]):
    """文件读取工具

    【设计模式】策略模式
    【技术点】异步 I/O
    """

    permission_required = False  # 读取不需要权限

    async def execute(
        self,
        input: ReadInput,
        context: ToolContext
    ) -> ToolOutput:
        """执行文件读取"""
        try:
            async with aiofiles.open(input.file_path) as f:
                content = await f.read()

            return ToolOutput.success_result(
                f"读取成功，共 {len(content)} 字符",
                file_path=input.file_path,
                size=len(content)
            )
        except FileNotFoundError:
            return ToolOutput.error_result(
                f"文件不存在: {input.file_path}"
            )
```

#### OpenCode (TypeScript)

```typescript
import { Tool, ToolOutput, ToolContext } from '@opencode/core';

interface ReadInput {
  filePath: string;
}

export class ReadTool implements Tool<ReadInput> {
  name = 'read';
  description = 'Read a file from the workspace';

  inputSchema = {
    type: 'object',
    properties: {
      filePath: {
        type: 'string',
        description: 'Path to the file to read'
      }
    },
    required: ['filePath']
  } as const;

  permissionRequired = false;

  async execute(
    input: ReadInput,
    context: ToolContext
  ): Promise<ToolOutput> {
    try {
      const content = await fs.readFile(input.filePath, 'utf-8');

      return {
        success: true,
        data: {
          content,
          filePath: input.filePath,
          size: content.length
        }
      };
    } catch (error) {
      if (error.code === 'ENOENT') {
        return {
          success: false,
          error: `File not found: ${input.filePath}`
        };
      }
      throw error;
    }
  }
}
```

---

## 总结

### GeneCode 的优势

1. **教育友好**: 详细的中文注释和文档
2. **标准框架**: 使用 LangGraph 等成熟框架
3. **类型安全**: Pydantic + mypy 提供完整类型检查
4. **易于扩展**: 装饰器模式简化工具注册

### OpenCode 的优势

1. **性能优越**: Bun 运行时提供更快启动和执行
2. **完全控制**: 自定义实现允许深度优化
3. **生态成熟**: TypeScript/JavaScript 生态更丰富
4. **UI 完善**: 多前端支持（TUI、Web、Desktop）

### 选择建议

- **学习目的**: 选择 GeneCode，代码更易理解
- **生产使用**: 选择 OpenCode，性能和稳定性更好
- **Python 项目**: 基于 GeneCode 扩展
- **TypeScript 项目**: 基于 OpenCode 扩展

---

**相关文档:**
- [README.md](../README.md) - 项目概述
- [fix-plan.md](./fix-plan.md) - 修复计划
- [best-practices.md](./best-practices.md) - 最佳实践
