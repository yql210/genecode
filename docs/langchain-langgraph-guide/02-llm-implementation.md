# 02. LLM 抽象层实现

`01 > [ 02 ] > 03 > 04 > 05 > 06 > 07 > 08 > 09`

> *"抽象是应对多云的武器"* —— 一套接口，多厂商切换

---

## 为什么需要 LLM 抽象层？

**问题**：不同厂商的 API 格式不统一，切换成本高：

```python
# Anthropic API
import anthropic
client = anthropic.Anthropic(api_key="...")
response = client.messages.create(model="...", messages=...)

# OpenAI API
import openai
client = openai.OpenAI(api_key="...")
response = client.chat.completions.create(...)
```

**答案**：通过抽象基类 + 工厂模式，实现"配置切换，代码不变"。

---

## 目录

- [2.1 LLM 提供商抽象](#21-llm-提供商抽象)
- [2.2 流式响应处理](#22-流式响应处理)
- [2.3 工具调用机制](#23-工具调用机制)
- [2.4 代码实现分析](#24-代码实现分析)

---

## 2.1 LLM 提供商抽象

### 为什么需要抽象？

```
┌─────────────────────────────────────────────────────────────────┐
│                  直接调用各厂商 API 的问题                       │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  # Anthropic API                                               │
│  import anthropic                                               │
│  client = anthropic.Anthropic(api_key="...")                    │
│  response = client.messages.create(model="...", messages=...)   │
│                                                                 │
│  # OpenAI API                                                  │
│  import openai                                                  │
│  client = openai.OpenAI(api_key="...")                          │
│  response = client.chat.completions.create(...)                 │
│                                                                 │
│  # 问题：                                                       │
│  1. API 格式不统一                                              │
│  2. 切换厂商需要重写代码                                        │
│  3. 难以进行统一测试                                            │
│  4. 配置管理分散                                                │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

### 抽象层设计

```python
# genecode/core/llm/__init__.py

from abc import ABC, abstractmethod
from typing import AsyncIterator, List

class LLMProvider(ABC):
    """LLM 提供商抽象基类"""

    name: str = "base"
    model: str = "model"

    @abstractmethod
    async def generate(
        self,
        messages: List[LLMessage],
        tools: List[Any],
        stream: bool = True
    ) -> AsyncIterator[Chunk]:
        """生成响应 - 所有提供商必须实现"""
        pass
```

### 策略模式实现

```
┌─────────────────────────────────────────────────────────────────┐
│                    策略模式：多提供商支持                        │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│                     LLMProvider (ABC)                           │
│                           │                                     │
│         ┌─────────────────┼─────────────────┐                  │
│         ▼                 ▼                 ▼                  │
│  ┌─────────────┐   ┌─────────────┐   ┌─────────────┐          │
│  │ Anthropic   │   │   OpenAI    │   │   Google    │          │
│  │  Provider   │   │  Provider   │   │  Provider   │          │
│  │             │   │             │   │             │          │
│  │ - Claude    │   │ - GPT-4     │   │ - Gemini    │          │
│  └─────────────┘   └─────────────┘   └─────────────┘          │
│         │                 │                 │                  │
│         └─────────────────┼─────────────────┘                  │
│                           ▼                                     │
│                    ┌─────────────┐                             │
│                    │    Agent    │                             │
│                    │  (统一调用)  │                             │
│                    └─────────────┘                             │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

### 工厂模式创建

```python
class LLMProviderFactory:
    """提供商工厂"""

    _providers = {
        "anthropic": AnthropicProvider,
        # "openai": OpenAIProvider,      # Phase 2
        # "google": GoogleProvider,      # Phase 2
    }

    @classmethod
    def create(cls, provider_type: str, config: dict) -> LLMProvider:
        """创建提供商实例"""
        provider_class = cls._providers.get(provider_type)
        if not provider_class:
            raise ValueError(f"未知提供商: {provider_type}")
        return provider_class(**config)

# 使用示例
factory = LLMProviderFactory()
anthropic = factory.create("anthropic", {"api_key": "...", "model": "..."})
```

---

## 2.2 流式响应处理

### 流式 vs 非流式

```
┌─────────────────────────────────────────────────────────────────┐
│                      非流式响应                                  │
├─────────────────────────────────────────────────────────────────┤
│  用户输入 ──────► [处理中...] ──────► 完整响应                   │
│                                                                  │
│  用户体验：等待时间长，无法提前看到结果                           │
│  资源占用：需要缓存完整响应                                       │
└─────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────┐
│                      流式响应                                     │
├─────────────────────────────────────────────────────────────────┤
│  用户输入 ──► [我] ──► [想] ──► [要] ──► [帮] ──► [你] ...     │
│                                                                  │
│  用户体验：实时看到生成过程，降低等待感                           │
│  资源占用：逐块处理，内存效率高                                   │
└─────────────────────────────────────────────────────────────────┘
```

### 流式响应实现

```python
# 响应块模型
class Chunk(BaseModel):
    """流式响应块"""
    type: str           # "text" 或 "tool_call"
    content: str        # 文本内容
    tool_name: str | None      # 工具名称
    tool_args: dict | None     # 工具参数
    is_last: bool = False      # 是否最后一块
```

### Anthropic 流式实现

```python
# genecode/core/llm/__init__.py

class AnthropicProvider(LLMProvider):
    async def generate(
        self,
        messages: List[LLMessage],
        tools: List[Any],
        stream: bool = True
    ) -> AsyncIterator[Chunk]:
        """生成流式响应"""

        # 1. 转换消息格式
        api_messages = [m.to_dict() for m in messages]

        # 2. 构建工具定义
        tools_dict = self._build_tools(tools)

        # 3. 调用 Anthropic API（流式）
        response = await self.client.messages.create(
            model=self.model,
            messages=api_messages,
            tools=tools_dict or None,
            stream=True  # 关键：启用流式
        )

        # 4. 逐块返回
        async with response:
            async for event in response:
                if event.type == "content_block_delta":
                    # 文本内容块
                    yield Chunk(
                        type="text",
                        content=event.delta.text
                    )

                elif event.type == "content_block_stop":
                    # 检查工具调用
                    for block in response.content_blocks:
                        for tool_use in block.tool_use_blocks:
                            yield Chunk(
                                type="tool_call",
                                tool_name=tool_use.name,
                                tool_args=tool_use.input,
                                is_last=True
                            )
```

### 流式处理流程图

```
┌─────────────────────────────────────────────────────────────────┐
│                    流式响应处理流程                              │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  API 响应流                                                     │
│  ──────►                                                       │
│  ┌────────────────────────────────────────────────────┐        │
│  │ event.type="content_block_delta"                   │        │
│  │   event.delta.text="你"  ──► yield Chunk("你")      │        │
│  ├────────────────────────────────────────────────────┤        │
│  │ event.type="content_block_delta"                   │        │
│  │   event.delta.text="好"  ──► yield Chunk("好")      │        │
│  ├────────────────────────────────────────────────────┤        │
│  │ ... (更多文本块)                                    │        │
│  ├────────────────────────────────────────────────────┤        │
│  │ event.type="content_block_stop"                    │        │
│  │   tool_use_blocks=[{name: "read", input: {...}}]   │        │
│  │   ──► yield Chunk(tool_call, tool_name="read", ...) │        │
│  └────────────────────────────────────────────────────┘        │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

---

## 2.3 工具调用机制

### 什么是工具调用？

```
┌─────────────────────────────────────────────────────────────────┐
│                  工具调用（Tool Calling）                        │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  用户: "帮我读取 config.yaml 文件"                               │
│    │                                                            │
│    ▼                                                            │
│  LLM 推理: "需要使用 read 工具"                                  │
│    │                                                            │
│    ▼                                                            │
│  返回: tool_call(name="read", args={"file_path": "config.yaml"})│
│    │                                                            │
│    ▼                                                            │
│  系统执行: 运行 read 工具                                        │
│    │                                                            │
│    ▼                                                            │
│  返回结果: tool_result(content="...")                           │
│    │                                                            │
│    ▼                                                            │
│  LLM 继续处理: 基于文件内容生成响应                               │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

### Anthropic 工具调用格式

```python
# 工具定义（发送给 LLM）
tools = [{
    "name": "read",
    "description": "读取文件内容",
    "input_schema": {
        "type": "object",
        "properties": {
            "file_path": {
                "type": "string",
                "description": "文件路径"
            }
        },
        "required": ["file_path"]
    }
}]

# LLM 返回的工具调用
tool_use_block = {
    "type": "tool_use",
    "id": "toolu_01...",
    "name": "read",
    "input": {"file_path": "config.yaml"}
}

# 工具结果（发回给 LLM）
tool_result = {
    "type": "tool_result",
    "tool_use_id": "toolu_01...",
    "content": "文件内容..."
}
```

### 工具调用处理

```python
# genecode/core/agent/__init__.py

async def _handle_tool_call(
    self,
    session: Session,
    tool_name: str,
    tool_args: dict
) -> str:
    """处理工具调用"""

    # 1. 获取工具
    registry = get_tool_registry()
    tool = registry.get(tool_name)

    # 2. 检查权限
    action = self.permission_engine.check(tool_name, str(tool_args))
    if action == PermissionAction.DENY:
        return f"权限不足: {tool_name}"

    # 3. 验证输入
    input_obj = tool.validate_input(tool_args)

    # 4. 执行工具
    context = ToolContext(
        cwd=session.project_path,
        session_id=session.id
    )
    result = await tool.execute(input_obj, context)

    # 5. 返回结果
    return result.data if result.success else result.error
```

---

## 2.4 代码实现分析

### 完整的数据流

```
┌─────────────────────────────────────────────────────────────────┐
│                    LLM 调用完整数据流                            │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  用户消息                                                        │
│    │                                                            │
│    ▼                                                            │
│  ┌─────────────────────────────────────────┐                   │
│  │  Agent.run()                            │                   │
│  │  1. session.add_message(user_msg)       │                   │
│  │  2. messages = _prepare_messages()      │                   │
│  └─────────────────┬───────────────────────┘                   │
│                    │                                           │
│                    ▼                                           │
│  ┌─────────────────────────────────────────┐                   │
│  │  LLMProvider.generate()                 │                   │
│  │  - 转换消息格式                          │                   │
│  │  - 构建工具定义                          │                   │
│  │  - 调用 Anthropic API                   │                   │
│  └─────────────────┬───────────────────────┘                   │
│                    │                                           │
│                    ▼                                           │
│  ┌─────────────────────────────────────────┐                   │
│  │  Anthropic API Response                 │                   │
│  │  - content_block_delta (文本块)         │                   │
│  │  - content_block_stop (工具调用)        │                   │
│  └─────────────────┬───────────────────────┘                   │
│                    │                                           │
│         ┌──────────┴──────────┐                                │
│         ▼                     ▼                                │
│  ┌─────────────┐       ┌─────────────┐                         │
│  │  yield文本  │       │ tool_call?  │                         │
│  │  Chunk      │       │    是       │                         │
│  └─────────────┘       └──────┬──────┘                         │
│                               │                                 │
│                               ▼                                 │
│                    ┌─────────────────────┐                     │
│                    │  _handle_tool_call() │                     │
│                    │  - 权限检查          │                     │
│                    │  - 执行工具          │                     │
│                    │  - 返回结果          │                     │
│                    └─────────────────────┘                     │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

### 关键代码片段解析

#### 1. 消息模型

```python
class LLMessage(BaseModel):
    """LLM 通用消息格式"""
    role: str      # "system" | "user" | "assistant"
    content: str   # 消息内容

    def to_dict(self) -> Dict[str, str]:
        """转换为各厂商 API 格式"""
        return {"role": self.role, "content": self.content}
```

#### 2. 工具定义转换

```python
def _build_tools(self, tools: List[Any]) -> List[Dict]:
    """将内部工具格式转换为 Anthropic 格式"""
    result = []
    for tool in tools:
        schema = tool.get_schema()
        result.append({
            "name": schema["name"],
            "description": schema["description"],
            "input_schema": schema["inputSchema"]
        })
    return result
```

#### 3. 异步生成器

```python
async def generate(...) -> AsyncIterator[Chunk]:
    """异步生成器 - 流式返回"""
    async for event in response:
        if event.type == "content_block_delta":
            yield Chunk(type="text", content=event.delta.text)
```

---

## 小结与思考

### 关键要点

1. **抽象层**：通过 ABC 定义接口，使用策略模式支持多提供商
2. **工厂模式**：集中管理提供商创建逻辑
3. **流式响应**：使用 AsyncIterator 逐块返回，提升用户体验
4. **工具调用**：LLM 返回结构化工具调用，系统执行后将结果返回

### 设计权衡

| 决策 | 优势 | 劣势 |
|------|------|------|
| 异步设计 | 高并发，不阻塞 | 代码复杂度增加 |
| 流式响应 | 更好的用户体验 | 难以缓存完整响应 |
| 抽象接口 | 易于扩展 | 轻微性能开销 |

### 面试准备要点

- 为什么需要 LLM 抽象层？
- AsyncIterator 的工作原理
- 流式响应的实现方式
- 工具调用的完整流程
- 如何设计支持多厂商的架构

---

## 试一试

### 运行命令
```sh
cd genecode

# 运行 LLM 提供商测试
pytest tests/unit/test_llm_provider.py -v

# 测试流式响应
python -c "
import asyncio
from genecode.core.llm import AnthropicProvider, LLMProviderFactory

async def test():
    # 使用工厂创建提供商
    factory = LLMProviderFactory()
    provider = factory.create('anthropic', {'api_key': 'your-key', 'model': 'claude-sonnet-4'})

    # 流式生成
    async for chunk in provider.generate([], []):
        print(chunk.content, end='', flush=True)

asyncio.run(test())
"
```

### 示例 Prompt
1. `测试流式输出：让 AI 从 1 数到 10，观察输出是否逐字显示`
2. `测试工具调用：问 AI "当前目录有哪些文件？" 观察是否调用 bash 工具`
3. `测试多轮对话：先问 "你好"，然后问 "我刚才说了什么" 验证上下文保持`

### 预期输出
```
tests/unit/test_llm_provider.py::test_anthropic_provider PASSED
tests/unit/test_llm_provider.py::test_streaming PASSED
tests/unit/test_llm_provider.py::test_tool_calling PASSED
```

### 验证方法
- [ ] 测试全部通过
- [ ] 流式输出能看到逐字显示效果
- [ ] 工具调用能正确触发并返回结果

---

**[下一章：03. 工具系统实现](./03-tool-system.md)**
