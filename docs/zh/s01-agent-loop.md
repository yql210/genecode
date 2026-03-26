# s01: 智能体循环 (Agent Loop)

`[ s01 ] s02 > s03 > s04 > s05 > s06 | s07 > s08 > s09 > s10 > s11 > s12`

> *"一个工具 + 一个循环 = 一个智能体"* -- 最简智能体只需要循环调用 LLM。

## 问题

语言模型能推理代码，但碰不到真实世界 -- 不能读文件、跑测试、看报错。没有循环，每次工具调用你都得手动把结果粘回去。你自己就是那个循环。

关键洞察: **LLM 生成 → 执行工具 → 结果回传 → LLM 继续生成**，这个循环是所有智能体的核心。

## 解决方案

```
+--------+      +-------+      +---------+
|  User  | ---> |  LLM  | ---> |  Tool   |
| prompt |      |       |      | execute |
+--------+      +---+---+      +----+----+
                    ^                |
                    |   tool_result  |
                    +----------------+
                    (loop until stop_reason != "tool_use")
```

一个退出条件控制整个流程。循环持续运行，直到模型不再调用工具。

## 工作原理

GeneCode 的智能体循环在 `genecode/core/agent/__init__.py` 的 `_run_llm()` 方法中实现：

### 1. 准备消息列表

```python
def _prepare_messages(self, session: Session) -> List[LLMessage]:
    messages = []

    # 添加系统消息
    messages.append(LLMessage(role="system", content=self.config.system_prompt))

    # 添加历史消息
    for msg in session.messages:
        messages.append(LLMessage(role=msg.role, content=msg.content))

    return messages
```

### 2. 创建 LLM 提供商

```python
def _create_llm_provider(self) -> Any:
    config = get_config()

    # 解析模型名称获取提供商类型
    provider_name, model_name = parse_model_name(config.model)
    provider_config = config.provider.get(provider_name)

    return LLMProviderFactory().create(provider_name, provider_kwargs)
```

### 3. 循环调用 LLM 并处理工具

```python
async def _run_llm(self, session: Session, messages: List[LLMessage]) -> AsyncIterator[Chunk]:
    provider = self._create_llm_provider()
    tools = self._get_tools()

    max_iterations = 20  # 防止无限循环
    iteration = 0

    while iteration < max_iterations:
        iteration += 1

        current_response = ""
        tool_calls_this_round = []

        # 调用 LLM 生成响应
        async for chunk in provider.generate(messages, tools):
            if chunk.type == "text":
                current_response += chunk.content
                yield chunk
            elif chunk.type == "tool_call":
                tool_calls_this_round.append((chunk.tool_name, chunk.tool_args))

        # 没有工具调用，退出循环
        if not tool_calls_this_round:
            break

        # 执行所有工具调用
        for tool_name, tool_args in tool_calls_this_round:
            result = await self._handle_tool_call(session, tool_name, tool_args)
            messages.append(LLMessage(role="user", content=f"Tool {tool_name} returned:\n{result}"))
```

## 相对无智能体的变更

| 组件 | 之前 | 之后 |
|------|------|------|
| 循环 | 无 | `while iteration < max_iterations` |
| 退出条件 | 无 | `stop_reason != "tool_use"` |
| 消息 | 单次请求 | 累积式消息列表 |
| 工具 | 无 | 通过 `_handle_tool_call` 执行 |

## 试一试

```bash
cd genecode
pytest tests/unit/test_agent.py::TestBuildAgent -v
```

试试这些 prompt:

1. `你好，请介绍一下你自己`
2. `帮我列出当前目录的文件`
3. `读取 README.md 文件的前 10 行`

## 常见陷阱

### 陷阱 1: 忘记添加消息到历史

```python
# 错误示例
async for chunk in provider.generate(messages, tools):
    yield chunk
# 问题：没有把助手响应添加到 messages，下一轮 LLM 不知道之前说了什么
```

**问题**: 消息历史不完整，LLM 会丢失上下文
**解决**: 每次响应后都要 `messages.append(LLMessage(role="assistant", content=response))`

### 陷阱 2: 无限循环

```python
# 错误示例
while True:
    response = await llm.generate(messages)
    # 如果 LLM 一直调用工具，永远退出不了
```

**问题**: LLM 可能陷入工具调用循环
**解决**: 添加 `max_iterations` 限制，超过后强制退出

### 陷阱 3: 忘记处理 tool_call

```python
# 错误示例
async for chunk in provider.generate(messages, tools):
    if chunk.type == "text":
        yield chunk
    # 忽略了 tool_call 类型的 chunk
```

**问题**: 工具调用被忽略，LLM 无法获得工具结果
**解决**: 必须处理所有 chunk 类型，特别是 `tool_call`
