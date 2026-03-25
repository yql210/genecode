# 07. 面试题库

`01 > 02 > 03 > 04 > 05 > 06 > [ 07 ] > 08 > 09`

> *"理解本质比记住答案更重要"* —— 掌握原理，举一反三

---

## 如何使用本题库？

本章节涵盖 GeneCode 项目的核心知识点，按难度和类型分类：

| 类别 | 题目数 | 重点考察 |
|------|--------|---------|
| 基础概念 | 20 道 | LangChain/LangGraph 核心理念 |
| 架构设计 | 15 道 | 系统设计能力 |
| 代码实现 | 10 道 | 实际编码能力 |
| 场景分析 | 10 道 | 问题解决思路 |
| 高级扩展 | 15 道 | Phase 6 功能深度 |

**建议**：先尝试自己回答，再看参考答案。理解"为什么"比记住"是什么"更重要。

---

## 目录

- [7.1 基础概念题（20 道）](#71-基础概念题)
- [7.2 架构设计题（15 道）](#72-架构设计题)
- [7.3 代码实现题（10 道）](#73-代码实现题)
- [7.4 场景分析题（10 道）](#74-场景分析题)
- [7.5 Phase 6 高级扩展题（15 道）](#75-phase-6-高级扩展题)

---

## 7.1 基础概念题

### LangChain 基础

**Q1: 什么是 LangChain？它解决了什么问题？**

> **参考答案**：
>
> LangChain 是一个用于开发由大语言模型（LLM）驱动的应用程序的框架。
>
> **解决的问题**：
> 1. **API 碎片化**：不同 LLM 提供商（OpenAI、Anthropic、Google）的 API 格式不统一
> 2. **上下文管理**：难以维护多轮对话的历史记录
> 3. **功能集成**：LLM 无法直接访问外部工具和数据
> 4. **可复用性**：缺少标准化的组件和接口
>
> **核心价值**：提供统一的抽象层，让开发者专注于业务逻辑而非底层实现。

---

**Q2: LangChain 的六大核心模块是什么？**

> **参考答案**：
>
> 1. **Models（模型）**：统一不同 LLM 提供商的接口
> 2. **Prompts（提示词）**：管理和优化提示词模板
> 3. **Memory（记忆）**：维护对话历史和上下文
> 4. **Chains（链）**：组合多个 LLM 调用
> 5. **Agents（代理）**：智能决策和工具调用
> 6. **Tools（工具）**：外部功能接口

---

**Q3: Chain 和 Agent 的区别是什么？**

> **参考答案**：
>
> | 特性 | Chain | Agent |
> |------|-------|-------|
> | **执行方式** | 预定义的线性流程 | 动态决策 |
> | **工具使用** | 固定的工具调用顺序 | 根据需要选择工具 |
> | **灵活性** | 低，流程固定 | 高，自主决策 |
> | **适用场景** | 简单任务 | 复杂、多步骤任务 |
> | **示例** | 读取文件→总结→翻译 | 分析需求→决定工具→执行 |
>
> **核心区别**：Chain 是"按部就班"，Agent 是"随机应变"。

---

**Q4: 什么是 LangGraph？它与 LangChain 的关系？**

> **参考答案**：
>
> **LangGraph** 是 LangChain 的扩展，专门用于构建有状态、多行为的 AI 应用。
>
> **关系**：
> - LangChain 提供**组件**（LLM、Tools、Memory 等）
> - LangGraph 提供**编排方式**（图结构的工作流）
>
> **解决的问题**：
> - Chain 只能处理线性流程
> - LangGraph 支持循环、条件分支、多路径
>
> **使用场景**：
> - 需要 Agent 循环执行工具
> - 需要多代理协作
> - 需要复杂的状态管理

---

**Q5: 解释 LangGraph 中的 State、Node、Edge**

> **参考答案**：
>
> ```
> State（状态）
> ──────────
> - 定义：在整个工作流中共享的数据结构
> - 类型：TypedDict，使用 Annotated 添加 reducer
> - 示例：messages（消息列表）、current_task（当前任务）
>
> Node（节点）
> ─────────
> - 定义：处理状态的函数
> - 输入：当前状态
> - 输出：更新后的状态
> - 示例：llm_node（调用 LLM）、tool_node（执行工具）
>
> Edge（边）
> ─────────
> - 定义：节点之间的连接
> - 类型：普通边、条件边
> - 示例：llm → tool（有工具调用时）、llm → end（完成时）
> ```

---

### LLM & 工具调用

**Q6: 什么是工具调用（Tool Calling）？**

> **参考答案**：
>
> **工具调用**是指 LLM 能够主动请求使用外部工具的能力。
>
> **流程**：
> 1. 用户发送请求
> 2. LLM 分析并决定需要使用哪个工具
> 3. LLM 返回工具调用请求（包含工具名和参数）
> 4. 系统执行工具，获取结果
> 5. 将结果返回给 LLM 继续处理
> 6. LLM 基于工具结果生成最终响应
>
> **示例**：
> ```
> 用户: "读取 config.yaml 文件"
> LLM: tool_call(name="read", args={"file_path": "config.yaml"})
> 系统: [执行 read 工具，返回文件内容]
> LLM: "我已读取文件，内容是..."
> ```

---

**Q7: 流式响应和非流式响应有什么区别？**

> **参考答案**：
>
> | 特性 | 非流式 | 流式 |
> |------|--------|------|
> | **响应方式** | 等待完整响应后返回 | 逐块返回响应 |
> | **用户体验** | 等待时间长 | 实时看到生成过程 |
> | **内存占用** | 需要缓存完整响应 | 逐块处理，内存效率高 |
> | **适用场景** | 短文本、API 调用 | 长文本、交互式应用 |
> | **实现** | `await client.generate()` | `async for chunk in client.stream()` |

---

**Q8: 如何实现多 LLM 提供商支持？**

> **参考答案**：
>
> **策略模式 + 工厂模式**：
>
> ```python
> # 1. 定义抽象接口
> class LLMProvider(ABC):
>     @abstractmethod
>     async def generate(self, messages, tools):
>         pass
>
> # 2. 实现具体策略
> class AnthropicProvider(LLMProvider):
>     async def generate(self, messages, tools):
>         # Anthropic 特定实现
>
> class OpenAIProvider(LLMProvider):
>     async def generate(self, messages, tools):
>         # OpenAI 特定实现
>
> # 3. 工厂创建
> class LLMProviderFactory:
>     _providers = {
>         "anthropic": AnthropicProvider,
>         "openai": OpenAIProvider,
>     }
>
>     @classmethod
>     def create(cls, provider_type, config):
>         return cls._providers[provider_type](**config)
> ```

---

### Agent & 架构

**Q9: Agent 的核心执行流程是什么？**

> **参考答案**：
>
> ```
> ┌─────────────────────────────────────────┐
> │           Agent 执行循环                  │
> └─────────────────────────────────────────┘
>
> 1. 接收用户输入
>    │
>    ▼
> 2. 添加到会话历史
>    │
>    ▼
> 3. 准备 LLM 消息（系统提示 + 历史）
>    │
>    ▼
> 4. 调用 LLM 生成响应
>    │
>    ├─→ 返回文本 → 直接输出
>    │
>    └─→ 返回工具调用
>         │
>         ▼
>       5. 检查权限
>         │
>         ▼
>       6. 执行工具
>         │
>         ▼
>       7. 将结果返回 LLM（回到步骤 3）
> ```

---

**Q10: 什么是 Agent 的"认知循环"？**

> **参考答案**：
>
> **认知循环**：感知 → 决策 → 行动 → 反馈
>
> ```
> 感知 (Perceive)
> ──────────────
> - 接收用户输入
> - 理解上下文
> - 识别当前状态
>
> 决策 (Think)
> ────────────
> - LLM 推理分析
> - 决定下一步行动
> - 选择合适的工具
>
> 行动 (Act)
> ──────────
> - 调用工具
> - 执行操作
> - 获取结果
>
> 反馈 (Feedback)
> ──────────────
> - 更新状态
> - 调整策略
> - 返回结果给用户
> ```

---

### 会话 & 权限

**Q11: 为什么需要会话管理？**

> **参考答案**：
>
> **核心原因**：LLM 是无状态的，需要外部维护对话历史。
>
> **解决的问题**：
> 1. **上下文连贯**：AI 记住之前的对话内容
> 2. **多轮对话**：支持连续的交互
> 3. **状态恢复**：可以断点续接对话
> 4. **并发隔离**：不同用户的会话互不干扰
>
> **实现方式**：
> - Phase 1：内存存储（字典）
> - Phase 2：文件持久化
> - Phase 3：数据库存储

---

**Q12: 权限系统的三级控制是什么？**

> **参考答案**：
>
> ```
> ALLOW（允许）
> ──────────
> - 无需询问，直接执行
> - 适用：安全操作（读取项目文件、查看信息）
>
> DENY（拒绝）
> ──────────
> - 禁止执行
> - 适用：危险操作（删除系统文件、破坏性命令）
>
> ASK（询问）
> ─────────
> - 请求用户确认
> - 适用：需要判断的操作（执行 bash 命令、写入敏感文件）
> ```

---

### 设计模式

**Q13: 策略模式在项目中如何应用？**

> **参考答案**：
>
> **应用场景**：LLM 提供商切换
>
> ```python
> # 抽象策略
> class LLMProvider(ABC):
>     @abstractmethod
>     async def generate(self, messages, tools):
>         pass
>
> # 具体策略
> class AnthropicProvider(LLMProvider):
>     async def generate(self, messages, tools):
>         # Anthropic 实现
>
> # 使用
> agent = Agent(provider=AnthropicProvider())
> # 切换策略
> agent.provider = OpenAIProvider()
> ```
>
> **优点**：开闭原则、避免多重条件、易于测试

---

**Q14: 工厂模式在项目中如何应用？**

> **参考答案**：
>
> **应用场景**：Agent 和 Provider 的创建
>
> ```python
> class AgentFactory:
>     _agents = {
>         "build": BuildAgent,
>         "plan": PlanAgent,
>         "explore": ExploreAgent,
>     }
>
>     @classmethod
>     def create(cls, agent_type):
>         return cls._agents[agent_type]()
>
> # 使用
> agent = AgentFactory.create("build")
> ```
>
> **优点**：解耦对象创建、集中管理、易于扩展

---

**Q15: 责任链模式在权限检查中的应用？**

> **参考答案**：
>
> ```python
> # 规则链
> deny_dangerous = PermissionRule("bash", "rm -rf *", DENY)
> ask_destructive = PermissionRule("bash", "rm *", ASK)
> default_ask = PermissionRule("bash", "*", ASK)
>
> # 构建链
> deny_dangerous.set_next(ask_destructive).set_next(default_ask)
>
> # 检查
> action = deny_dangerous.check("bash", "rm -rf /")
> # action = DENY
> ```
>
> **优点**：灵活的规则组合、易于扩展、符合开闭原则

---

### Python & 异步

**Q16: AsyncIterator 和 Iterator 的区别？**

> **参考答案**：
>
> | 特性 | Iterator | AsyncIterator |
> |------|----------|---------------|
> | **关键字** | `for x in iterator` | `async for x in async_iterator` |
> | **返回方法** | `__next__` | `__anext__` |
> | **阻塞** | 同步，可能阻塞 | 异步，不阻塞事件循环 |
> | **用途** | 普通迭代 | 异步 I/O 操作 |
>
> **示例**：
> ```python
> # 同步
> for chunk in response:
>     print(chunk)
>
> # 异步
> async for chunk in response:
>     print(chunk)
> ```

---

**Q17: Pydantic 在项目中的作用？**

> **参考答案**：
>
> **核心作用**：数据验证和序列化
>
> **应用场景**：
> 1. **输入验证**：自动验证工具输入参数
> 2. **配置管理**：类型安全的配置对象
> 3. **API 契约**：定义清晰的数据结构
> 4. **文档生成**：自动生成 JSON Schema
>
> ```python
> class ReadInput(BaseModel):
>     file_path: str  # 必填
>     encoding: str = "utf-8"  # 默认值
>
> # 自动验证
> try:
>     input = ReadInput(file_path="test.txt")
> except ValidationError as e:
>     print(f"验证失败: {e}")
> ```

---

**Q18: 如何实现线程安全的单例？**

> **参考答案**：
>
> ```python
> import threading
>
> class Singleton:
>     _instance = None
>     _lock = threading.Lock()
>
>     def __new__(cls):
>         if cls._instance is None:
>             with cls._lock:
>                 if cls._instance is None:  # 双重检查
>                     cls._instance = super().__new__(cls)
>         return cls._instance
> ```
>
> **要点**：双重检查锁定（DCL）

---

### 项目实战

**Q19: GeneCode 的架构分层是什么？**

> **参考答案**：
>
> ```
> ┌─────────────────────────────────────┐
> │         CLI 客户端层                  │
> │      (user interface)                │
> └─────────────────┬───────────────────┘
>                   │
> ┌─────────────────▼───────────────────┐
> │         业务逻辑层                    │
> │    (Agent, Session, Permission)     │
> └─────────────────┬───────────────────┘
>                   │
> ┌─────────────────▼───────────────────┐
> │         核心组件层                    │
> │    (LLM, Tool, Config)              │
> └─────────────────────────────────────┘
> ```

---

**Q20: Phase 1 的设计原则是什么？**

> **参考答案**：
>
> **MVP 原则**：最小可行产品
>
> **包含**：
> - 核心功能（LLM 调用、工具执行、会话管理）
> - 单一代理（BuildAgent）
> - 内存存储（简化实现）
>
> **不包含**：
> - Web 服务器
> - 多代理系统
> - 持久化存储
> - 插件系统
>
> **设计理念**：渐进增强，先做核心，再扩展

---

## 7.2 架构设计题

**Q21: 设计一个支持多 LLM 提供商的系统**

> **参考答案**：
>
> **架构设计**：
> ```
> ┌─────────────────────────────────────┐
> │         Agent (统一接口)             │
> └─────────────────┬───────────────────┘
>                   │
> ┌─────────────────▼───────────────────┐
> │      LLMProviderFactory              │
> │  (根据配置创建具体 Provider)          │
> └─────────────────┬───────────────────┘
>                   │
>         ┌─────────┼─────────┐
>         ▼         ▼         ▼
>    ┌────────┐ ┌────────┐ ┌────────┐
>    │Anthropic│ │ OpenAI │ │ Google │
>    │Provider│ │Provider│ │Provider│
>    └────────┘ └────────┘ └────────┘
> ```
>
> **关键点**：
> 1. 抽象基类定义统一接口
> 2. 工厂模式创建实例
> 3. 配置驱动选择提供商
> 4. 统一的响应格式（Chunk）

---

**Q22: 设计一个灵活的工具系统**

> **参考答案**：
>
> **核心组件**：
> ```
> Tool (抽象基类)
> ├── name: 工具名称
> ├── description: 工具描述
> ├── input_schema: 输入模型
> └── execute(input, context): 执行方法
>
> ToolRegistry (注册表)
> ├── register(tool): 注册工具
> ├── get(name): 获取工具
> └── get_all_schemas(): 获取所有 Schema
>
> ToolOutput (结果封装)
> ├── success: 是否成功
> ├── data: 返回数据
> └── error: 错误信息
> ```
>
> **扩展方式**：
> ```python
> @register_tool
> class CustomTool(Tool):
>     name = "custom"
>     description = "自定义工具"
>     input_schema = CustomInput
>
>     async def execute(self, input, context):
>         # 实现逻辑
>         return ToolOutput.success_result(...)
> ```

---

**Q23: 设计一个权限控制系统**

> **参考答案**：
>
> **三级控制**：
> ```
> PermissionAction(Enum)
> ├── ALLOW: 直接允许
> ├── DENY: 直接拒绝
> └── ASK: 询问用户
>
> PermissionRule
> ├── permission: 权限名称
> ├── pattern: 匹配模式
> └── action: 权限操作
>
> PermissionEngine
> ├── rules: 规则列表
> ├── check(tool, args): 检查权限
> └── approve_pattern(tool, pattern): 批准模式
> ```
>
> **匹配流程**：
> 1. 检查已批准的模式（缓存）
> 2. 遍历规则（倒序，后添加优先）
> 3. 返回匹配的操作，默认 ASK

---

**Q24: 如何设计会话的生命周期？**

> **参考答案**：
>
> **生命周期**：
> ```
> Created (创建)
>   │
>   ├─→ Active (活跃) - 持续添加消息
>   │        │
>   │        └─→ Archived (归档) - 用户退出或超时
>   │                 │
>   │                 └─→ Persisted (持久化) - 保存到磁盘
>   │
>   └─→ Deleted (删除) - 用户主动删除
> ```
>
> **状态管理**：
> ```python
> class Session:
>     created_at: datetime
>     updated_at: datetime
>     last_activity: datetime
>
>     def is_expired(self, timeout: int) -> bool:
>         return (now - self.last_activity).seconds > timeout
> ```

---

**Q25: 如何实现配置的热重载？**

> **参考答案**：
>
> **方案 1：文件监听**
> ```python
> from watchdog.observers import Observer
>
> class ConfigWatcher:
>     def on_modified(self, event):
>         if event.src_path.endswith("config.yaml"):
>             get_config(reload=True)
> ```
>
> **方案 2：定时检查**
> ```python
> async def watch_config():
>     last_mtime = os.path.getmtime(config_path)
>     while True:
>         await asyncio.sleep(5)
>         mtime = os.path.getmtime(config_path)
>         if mtime > last_mtime:
>             get_config(reload=True)
>             last_mtime = mtime
> ```

---

**Q26: 设计一个多代理协作系统**

> **参考答案**：
>
> **协作模式**：
> ```
> ┌─────────────────────────────────────┐
> │         协调器 (Coordinator)          │
> └─────────────────┬───────────────────┘
>                   │
>    ┌──────────────┼──────────────┐
>    ▼              ▼              ▼
> ┌──────┐     ┌──────┐     ┌──────┐
> │ Plan │     │Build │     │Explore│
> │Agent │     │Agent │     │ Agent │
> └───┬──┘     └───┬──┘     └───┬──┘
>     │            │            │
>     └────────────┼────────────┘
>                  ▼
>         ┌──────────────┐
>         │  共享状态     │
>         │ SharedState  │
>         └──────────────┘
> ```
>
> **通信方式**：
> - 共享状态（Shared State）
> - 消息传递（Message Passing）
> - 事件总线（Event Bus）

---

**Q27: 如何防止 Agent 无限循环？**

> **参考答案**：
>
> **方法 1：最大迭代次数**
> ```python
> max_iterations = 10
> iteration = 0
> while iteration < max_iterations:
>     iteration += 1
>     # 执行逻辑
>     if not needs_tool:
>         break
> ```
>
> **方法 2：重复检测**
> ```python
> seen_states = set()
> while True:
>     state = get_state()
>     if state in seen_states:
>         break  # 检测到循环
>     seen_states.add(state)
> ```
>
> **方法 3：超时控制**
> ```python
> async with asyncio.timeout(300):  # 5 分钟超时
>     await agent.run(message)
> ```

---

**Q28: 设计一个插件系统**

> **参考答案**：
>
> **插件接口**：
> ```python
> class Plugin(ABC):
>     name: str
>     version: str
>
>     @abstractmethod
>     def on_load(self):
>         pass
>
>     @abstractmethod
>     def on_unload(self):
>         pass
> ```
>
> **插件管理器**：
> ```python
> class PluginManager:
>     def __init__(self):
>         self.plugins: Dict[str, Plugin] = {}
>
>     def load_plugin(self, plugin_path: str):
>         # 动态导入
>         spec = importlib.util.spec_from_file_location("plugin", plugin_path)
>         module = importlib.util.module_from_spec(spec)
>         spec.loader.exec_module(module)
>
>         # 注册插件
>         plugin = module.Plugin()
>         plugin.on_load()
>         self.plugins[plugin.name] = plugin
> ```

---

**Q29: 如何实现流式输出的同时收集完整响应？**

> **参考答案**：
>
> ```python
> async def stream_and_collect(agent, message):
>     """流式输出并收集完整响应"""
>     full_response = ""
>
>     async for chunk in agent.run(message):
>         if chunk.type == "text":
>             # 实时输出
>             print(chunk.content, end="")
>             # 同时收集
>             full_response += chunk.content
>
>     return full_response
> ```
>
> **应用场景**：
> - CLI：实时显示 + 保存到会话
> - Web：Server-Sent Events + 数据库存储

---

**Q30: 设计一个可观测性系统**

> **参考答案**：
>
> **三大支柱**：
> ```
> 1. 日志 (Logging)
>    ├── 结构化日志
>    ├── 日志级别
>    └── 上下文信息
>
> 2. 指标 (Metrics)
>    ├── 计数器 (Counter)
>    ├── 测量值 (Gauge)
>    └── 直方图 (Histogram)
>
> 3. 追踪 (Tracing)
>    ├── 请求链路
>    ├── 工具调用
>    └── 性能分析
> ```
>
> **实现**：
> ```python
> import logging
> from prometheus_client import Counter, Histogram
>
> # 指标
> tool_calls = Counter('tool_calls_total', 'Total tool calls', ['tool_name'])
> tool_duration = Histogram('tool_duration_seconds', 'Tool execution time')
>
> # 追踪
> @tool_duration.time()
> async def execute_tool(tool_name, args):
>     tool_calls.labels(tool_name=tool_name).inc()
>     logging.info(f"Executing {tool_name}", extra={'args': args})
>     # 执行逻辑
> ```

---

**Q31: 如何实现优雅的降级策略？**

> **参考答案**：
>
> **场景**：主 LLM 服务不可用时
>
> ```python
> class Agent:
>     def __init__(self):
>         self.primary_provider = AnthropicProvider()
>         self.fallback_provider = OpenAIProvider()
>
>     async def run(self, message):
>         try:
>             async for chunk in self.primary_provider.generate(...):
>                 yield chunk
>         except Exception as e:
>             logging.warning(f"Primary provider failed: {e}")
>             # 降级到备用提供商
>             async for chunk in self.fallback_provider.generate(...):
>                 yield chunk
> ```
>
> **降级策略**：
> 1. 主服务故障 → 备用服务
> 2. 高级功能故障 → 基础功能
> 3. 实时计算故障 → 缓存结果

---

**Q32: 设计一个测试策略**

> **参考答案**：
>
> **测试金字塔**：
> ```
> ┌─────────────────────────────┐
> │     E2E 测试 (少量)          │
> │  - 完整工作流                │
> │  - 真实 LLM API             │
> └─────────────────────────────┘
>            ▲
> ┌─────────────────────────────┐
> │    集成测试 (中等)           │
> │  - 模块交互                  │
> │  - Mock LLM                 │
> └─────────────────────────────┘
>            ▲
> ┌─────────────────────────────┐
> │    单元测试 (大量)           │
> │  - 单个函数/类              │
> │  - 完全隔离                  │
> └─────────────────────────────┘
> ```
>
> **Mock 策略**：
> ```python
> @pytest.fixture
> def mock_llm():
>     async def mock_generate(messages, tools):
>         yield Chunk(type="text", content="Mock response")
>     return mock_generate
> ```

---

**Q33: 如何实现并发工具执行？**

> **参考答案**：
>
> ```python
> async def execute_tools_parallel(tool_calls):
>     """并发执行多个工具"""
>     tasks = [
>         execute_tool(call.tool_name, call.args)
>         for call in tool_calls
>     ]
>     results = await asyncio.gather(*tasks, return_exceptions=True)
>     return results
> ```
>
> **注意**：
> - 只有独立的工具可以并发
> - 有依赖关系的工具需要串行
> - 需要限制并发数量（使用 Semaphore）

---

**Q34: 设计一个缓存策略**

> **参考答案**：
>
> **多级缓存**：
> ```
> 1. 内存缓存 (LRU)
>    └── 快速访问，容量有限
>
> 2. 文件缓存
>    └── 持久化，启动时加载
>
> 3. Redis 缓存
>    └── 分布式，跨进程共享
> ```
>
> **实现**：
> ```python
> from functools import lru_cache
>
> @lru_cache(maxsize=1000)
> def get_file_content(file_path: str) -> str:
>     with open(file_path) as f:
>         return f.read()
> ```
>
> **缓存失效**：
> - TTL（时间过期）
> - LRU（最近最少使用）
> - 主动失效（文件修改时）

---

**Q35: 如何实现增量更新？**

> **参考答案**：
>
> **场景**：大文件变更检测
>
> ```python
> class FileWatcher:
>     def __init__(self):
>         self.file_hashes = {}
>
>     def check_changes(self, file_path: str) -> bool:
>         """检查文件是否有变化"""
>         current_hash = self._compute_hash(file_path)
>         last_hash = self.file_hashes.get(file_path)
>
>         if current_hash != last_hash:
>             self.file_hashes[file_path] = current_hash
>             return True
>         return False
>
>     def _compute_hash(self, file_path: str) -> str:
>         import hashlib
>         with open(file_path, 'rb') as f:
>             return hashlib.md5(f.read()).hexdigest()
> ```
>
> **增量策略**：
> - 文件级：只处理变化的文件
> - 行级：只处理变化的行
> - AST 级：只处理变化的函数

---

## 7.3 代码实现题

**Q36: 实现一个简单的 LLM 提供商抽象**

> **参考答案**：
>
> ```python
> from abc import ABC, abstractmethod
> from typing import AsyncIterator, List
> from pydantic import BaseModel
>
> class Message(BaseModel):
>     role: str
>     content: str
>
> class Chunk(BaseModel):
>     type: str
>     content: str = ""
>
> class LLMProvider(ABC):
>     @abstractmethod
>     async def generate(
>         self,
>         messages: List[Message],
>         stream: bool = True
>     ) -> AsyncIterator[Chunk]:
>         pass
>
> # 使用示例
> class MockProvider(LLMProvider):
>     async def generate(self, messages, stream=True):
>         for word in "Hello World".split():
>             yield Chunk(type="text", content=word + " ")
> ```

---

**Q37: 实现一个工具注册表**

> **参考答案**：
>
> ```python
> from typing import Dict, Optional, Type
>
> class Tool:
>     name: str = "base"
>
> class ToolRegistry:
>     def __init__(self):
>         self._tools: Dict[str, Tool] = {}
>
>     def register(self, tool: Tool) -> None:
>         if tool.name in self._tools:
>             raise ValueError(f"Tool {tool.name} already registered")
>         self._tools[tool.name] = tool
>
>     def get(self, name: str) -> Optional[Tool]:
>         return self._tools.get(name)
>
>     def list_tools(self) -> list[str]:
>         return list(self._tools.keys())
>
> # 装饰器注册
> registry = ToolRegistry()
>
> def register_tool(cls: Type[Tool]) -> Type[Tool]:
>     registry.register(cls())
>     return cls
> ```

---

**Q38: 实现会话管理器**

> **参考答案**：
>
> ```python
> from datetime import datetime
> from typing import Dict, Optional, List
> from pydantic import BaseModel
> from uuid import uuid4
>
> class Message(BaseModel):
>     id: str = Field(default_factory=lambda: str(uuid4()))
>     role: str
>     content: str
>     created_at: datetime = Field(default_factory=datetime.now)
>
> class Session(BaseModel):
>     id: str = Field(default_factory=lambda: str(uuid4()))
>     messages: List[Message] = []
>
>     def add_message(self, message: Message) -> None:
>         self.messages.append(message)
>
> class SessionManager:
>     def __init__(self):
>         self._sessions: Dict[str, Session] = {}
>
>     def create_session(self) -> Session:
>         session = Session()
>         self._sessions[session.id] = session
>         return session
>
>     def get_session(self, session_id: str) -> Optional[Session]:
>         return self._sessions.get(session_id)
> ```

---

**Q39: 实现权限检查**

> **参考答案**：
>
> ```python
> from enum import Enum
> import fnmatch
>
> class PermissionAction(Enum):
>     ALLOW = "allow"
>     DENY = "deny"
>     ASK = "ask"
>
> class PermissionRule:
>     def __init__(self, permission: str, pattern: str, action: PermissionAction):
>         self.permission = permission
>         self.pattern = pattern
>         self.action = action
>
>     def matches(self, permission: str, pattern: str) -> bool:
>         if self.permission != "*" and self.permission != permission:
>             return False
>         return fnmatch.fnmatch(pattern, self.pattern)
>
> class PermissionEngine:
>     def __init__(self):
>         self.rules: List[PermissionRule] = []
>
>     def add_rule(self, rule: PermissionRule) -> None:
>         self.rules.append(rule)
>
>     def check(self, permission: str, pattern: str) -> PermissionAction:
>         for rule in reversed(self.rules):
>             if rule.matches(permission, pattern):
>                 return rule.action
>         return PermissionAction.ASK
> ```

---

**Q40: 实现一个简单的 Agent**

> **参考答案**：
>
> ```python
> import asyncio
> from typing import AsyncIterator
>
> class SimpleAgent:
>     def __init__(self, llm_provider, tool_registry):
>         self.llm = llm_provider
>         self.tools = tool_registry
>
>     async def run(self, message: str) -> AsyncIterator[str]:
>         # 准备消息
>         messages = [{"role": "user", "content": message}]
>
>         # 调用 LLM
>         async for chunk in self.llm.generate(messages):
>             if chunk.type == "tool_call":
>                 # 执行工具
>                 tool = self.tools.get(chunk.tool_name)
>                 result = await tool.execute(chunk.tool_args)
>                 # 将结果返回给 LLM
>                 messages.append({"role": "assistant", "content": str(result)})
>                 # 继续生成
>                 async for response_chunk in self.llm.generate(messages):
>                     yield response_chunk.content
>             else:
>                 yield chunk.content
> ```

---

**Q41: 实现流式响应处理**

> **参考答案**：
>
> ```python
> async def stream_response(agent, message: str):
>     """处理流式响应"""
>     full_response = ""
>     is_first_chunk = True
>
>     async for chunk in agent.run(message):
>         if is_first_chunk:
>             print("AI: ", end="", flush=True)
>             is_first_chunk = False
>
>         if chunk.type == "text":
>             print(chunk.content, end="", flush=True)
>             full_response += chunk.content
>
>     print()  # 换行
>     return full_response
> ```

---

**Q42: 实现 LangGraph 工作流**

> **参考答案**：
>
> ```python
> from typing import TypedDict, Annotated
> from langgraph.graph import StateGraph, END
>
> class AgentState(TypedDict):
>     messages: Annotated[list, "add_messages"]
>     next_action: str | None
>
> def agent_node(state: AgentState) -> AgentState:
>     """LLM 节点"""
>     # 调用 LLM
>     response = llm.invoke(state["messages"])
>     return {"messages": [response]}
>
> def should_continue(state: AgentState) -> str:
>     """条件边"""
>     if state.get("needs_tool"):
>         return "tools"
>     return END
>
> # 构建工作流
> workflow = StateGraph(AgentState)
> workflow.add_node("agent", agent_node)
> workflow.add_node("tools", tool_node)
> workflow.set_entry_point("agent")
> workflow.add_conditional_edges("agent", should_continue, {"tools": "tools", END: END})
> workflow.add_edge("tools", "agent")
>
> app = workflow.compile()
> ```

---

**Q43: 实现配置加载**

> **参考答案**：
>
> ```python
> import yaml
> from pathlib import Path
> from pydantic import BaseModel
>
> class Config(BaseModel):
>     model: str = "gpt-4"
>     api_key: str
>
> class ConfigLoader:
>     def __init__(self):
>         self.paths = [
>             Path.home() / ".config" / "app" / "config.yaml",
>             Path.cwd() / "config.yaml",
>         ]
>
>     def load(self) -> Config:
>         config = {}
>         for path in self.paths:
>             if path.exists():
>                 with open(path) as f:
>                     config.update(yaml.safe_load(f))
>         return Config(**config)
> ```

---

**Q44: 实现工具调用解析**

> **参考答案**：
>
> ```python
> import json
> import re
>
> def parse_tool_call(text: str) -> dict | None:
>     """从文本中解析工具调用
>
>     示例输入: "使用 read 工具读取文件 config.yaml"
>     示例输出: {"tool": "read", "args": {"file_path": "config.yaml"}}
>     """
>     # 方式1: JSON 格式
>     if "```json" in text:
>         match = re.search(r'```json\n(.*?)\n```', text, re.DOTALL)
>         if match:
>             return json.loads(match.group(1))
>
>     # 方式2: 自然语言解析
>     pattern = r'使用\s+(\w+)\s*工具'
>     match = re.search(pattern, text)
>     if match:
>         tool_name = match.group(1)
>         # 简化：从文本中提取参数
>         return {"tool": tool_name, "args": {}}
>
>     return None
> ```

---

**Q45: 实现一个简单的记忆系统**

> **参考答案**：
>
> ```python
> from typing import List, Dict
> from collections import deque
>
> class Memory:
>     def __init__(self, max_messages: int = 100):
>         self.messages = deque(maxlen=max_messages)
>         self.metadata: Dict = {}
>
>     def add_message(self, role: str, content: str) -> None:
>         self.messages.append({"role": role, "content": content})
>
>     def get_messages(self, last_n: int = None) -> List[dict]:
>         if last_n:
>             return list(self.messages)[-last_n:]
>         return list(self.messages)
>
>     def summarize(self) -> str:
>         """生成对话摘要"""
>         # 简化实现：返回最近几条消息
>         recent = self.get_messages(5)
>         return "\n".join([f"{m['role']}: {m['content']}" for m in recent])
>
>     def clear(self) -> None:
>         self.messages.clear()
> ```

---

## 7.4 场景分析题

**Q46: 用户请求删除系统文件，如何处理？**

> **参考答案**：
>
> **处理流程**：
> 1. LLM 分析请求，决定使用 `bash` 工具
> 2. 权限检查：`bash("rm -rf /etc/passwd")`
> 3. 规则匹配：
>    - `PermissionRule("bash", "rm -rf *", DENY)` → 匹配
> 4. 返回 `DENY`
> 5. 系统拒绝执行，返回安全提示
>
> **代码示例**：
> ```python
> action = permission_engine.check("bash", "rm -rf /etc/passwd")
> if action == PermissionAction.DENY:
>     return "错误：此操作具有危险性，已被系统阻止"
> ```

---

**Q47: 如何处理 LLM 返回无效的工具调用？**

> **参考答案**：
>
> **处理策略**：
> 1. **验证工具存在**
> ```python
> tool = registry.get(tool_name)
> if not tool:
>     return f"错误：工具 {tool_name} 不存在"
> ```
>
> 2. **验证参数格式**
> ```python
> try:
>     input_obj = tool.validate_input(tool_args)
> except ValidationError as e:
>     return f"参数错误：{e}"
> ```
>
> 3. **超时保护**
> ```python
> try:
>     result = await asyncio.wait_for(tool.execute(input, context), timeout=30)
> except asyncio.TimeoutError:
>     return "错误：工具执行超时"
> ```

---

**Q48: 用户发送 "上一个问题" 时如何处理？**

> **参考答案**：
>
> **解决方案**：
> 1. **会话历史查询**
> ```python
> # 获取倒数第三条消息（上一问）
> messages = session.get_messages()
> if len(messages) >= 3:
>     previous_question = messages[-3]
>     return f"上一个问题是：{previous_question.content}"
> ```
>
> 2. **系统提示词增强**
> ```python
> system_prompt = """
> 你可以参考对话历史：
> - 如果用户说"上一个问题"，查看历史记录
> - 如果用户说"继续之前的工作"，查看最近的任务
> """
> ```
>
> 3. **特殊命令处理**
> ```python
> if user_input.lower() == "上一个问题":
>     return handle_previous_question()
> ```

---

**Q49: LLM 幻觉（Hallucination）如何处理？**

> **参考答案**：
>
> **定义**：LLM 生成虚假或不存在的信息
>
> **处理策略**：
> 1. **工具验证**
>    - LLM 声称文件存在 → 用 read 工具验证
>    - LLM 声称代码可运行 → 用 bash 工具执行
>
> 2. **源码引用**
> ```python
> system_prompt = """
> 在回答时，请引用具体的代码位置：
> - 文件名和行号
> - 函数名称
> """
> ```
>
> 3. **置信度评分**
> ```python
> class Response(BaseModel):
>     content: str
>     confidence: float  # LLM 自己评估的置信度
>
> if response.confidence < 0.7:
>     return "我不太确定，让我先检查一下..."
> ```

---

**Q50: 如何实现"继续生成"功能？**

> **参考答案**：
>
> **方案 1：保留生成状态**
> ```python
> class Agent:
>     def __init__(self):
>         self._pending_generation = None
>
>     async def run(self, message, continue_generation=False):
>         if continue_generation and self._pending_generation:
>             # 继续之前的生成
>             async for chunk in self._pending_generation:
>                 yield chunk
>         else:
>             # 新的生成
>             self._pending_generation = self._generate(message)
>             async for chunk in self._pending_generation:
>                 yield chunk
> ```
>
> **方案 2：使用 LLM 的 continue 接口**
> ```python
> # 某些 LLM 提供商支持继续生成
> response = await client.messages.create(...)
> continued = await client.messages.continue(response.id)
> ```

---

**Q51-55: 更多场景分析题**

> **Q51: 大文件读取如何优化？**
> - 分块读取
> - 按需读取（只读取需要的部分）
> - 建立索引
>
> **Q52: 如何处理并发请求？**
> - 会话隔离
> - 任务队列
> - 限流保护
>
> **Q53: 敏感信息如何过滤？**
> - 输入检查（检测 API 密钥、密码）
> - 输出过滤（脱敏处理）
> - 工具权限控制
>
> **Q54: 如何实现"撤销"功能？**
> - 会话历史回滚
> - 操作日志记录
> - 逆操作支持
>
> **Q55: 如何处理网络断线？**
> - 重连机制
> - 本地缓存
> - 断点续传

---

## 7.5 Phase 6 高级扩展题

**Q56: 什么是 LSP（Language Server Protocol）？它解决了什么问题？**

> **参考答案**：
>
> **LSP（语言服务器协议）**是一种标准化的协议，用于开发工具（如编辑器）和语言服务器之间的通信。
>
> **解决的问题**：
> 1. **代码智能碎片化**：每种语言需要为每种编辑器实现单独的插件
> 2. **重复开发**：相同的功能（代码补全、跳转定义）需要为每种组合重复开发
> 3. **维护成本**：N 种语言 × M 种编辑器 = N × M 个插件
>
> **LSP 方案**：N 种语言服务器 + M 种 LSP 客户端 = N + M 个实现
>
> **在 GeneCode 中的应用**：
> - 为 LLM 提供代码智能功能（诊断、补全、定义跳转）
> - 通过 `PythonLSPClient` 与 `pylsp` 进程通信
> - 使用 JSON-RPC 2.0 协议进行消息交换

---

**Q57: LSP 通信使用的是什么协议？如何处理消息边界？**

> **参考答案**：
>
> **协议**：JSON-RPC 2.0（基于 stdin/stdout 管道）
>
> **消息边界处理**：
> ```
> Content-Length: 123\r\n
> \r\n
> {"jsonrpc":"2.0","method":"initialize",...}
> ```
>
> **关键点**：
> 1. **Content-Length 头**：指定 JSON 消息的字节数
> 2. **双换行符**：头部和消息之间用 `\r\n\r\n` 分隔
> 3. **顺序读取**：先读取头部，解析长度，再读取对应长度的消息
>
> **代码示例**：
> ```python
> async def _read_loop(self):
>     while True:
>         # 读取 Content-Length
>         header = await self.process.stdout.readline()
>         length = int(header.decode().split(":")[1].strip())
>
>         # 读取空行
>         await self.process.stdout.readline()
>
>         # 读取消息体
>         body = await self.process.stdout.readexactly(length)
>         message = json.loads(body.decode())
> ```

---

**Q58: 什么是 MCP（Model Context Protocol）？**

> **参考答案**：
>
> **MCP（模型上下文协议）** 是 AI 工具调用的标准化协议。
>
> **特点**：
> 1. **双向支持**：可以作为客户端调用外部工具，也可以作为服务器暴露自己的工具
> 2. **多种传输**：支持 stdio（子进程）和 SSE（HTTP Server-Sent Events）
> 3. **工具发现**：通过 `tools/list` 动态发现可用工具
> 4. **标准化格式**：工具定义、请求/响应格式统一
>
> **在 GeneCode 中的应用**：
> - **客户端模式**：调用外部 MCP 服务器提供的工具（如文件系统工具）
> - **服务器模式**：将 GeneCode 的工具暴露给外部 AI 应用
>
> **关键组件**：
> - `MCPTransport`：传输层抽象（策略模式）
> - `MCPClient`：调用外部工具
> - `MCPServer`：暴露内部工具

---

**Q59: MCP 传输层有哪些实现？区别是什么？**

> **参考答案**：
>
> | 传输方式 | 实现类 | 优点 | 缺点 | 适用场景 |
> |---------|--------|------|------|---------|
> | **stdio** | `StdioTransport` | 简单、可靠 | 阻塞式、一对一 | 本地工具、子进程 |
> | **SSE** | `SSETransport` | 非阻塞、一对多 | 需要 HTTP 服务器 | 远程工具、Web 集成 |
>
> **stdio 流程**：
> ```
> GeneCode → subprocess.stdin → MCP Server
>            ← subprocess.stdout ←
> ```
>
> **SSE 流程**：
> ```
> GeneCode → HTTP POST → MCP Server
>            ← SSE Stream ←
> ```

---

**Q60: 什么是 PTY（伪终端）？为什么需要它？**

> **参考答案**：
>
> **PTY（Pseudo-Terminal）** 是一种伪终端设备，允许程序与交互式命令通信。
>
> **为什么需要 PTY**：
> 1. **交互式命令**：`vim`、`git rebase -i`、`top` 等需要终端
> 2. **颜色输出**：程序检测到终端时会输出彩色内容
> 3. **信号处理**：支持 Ctrl+C、Ctrl+D 等信号
> 4. **窗口大小**：支持动态调整终端大小
>
> **vs 普通子进程**：
> | 特性 | subprocess | PTY |
> |------|-----------|-----|
> | 交互式命令 | ✗ 无法工作 | ✓ 可以工作 |
> | 颜色输出 | ✗ 无颜色 | ✓ 有颜色 |
> | 信号处理 | ✗ 不支持 | ✓ 支持 |
> | 复杂度 | 低 | 高 |
>
> **在 GeneCode 中的应用**：
> - `PTYSession`：封装 `ptyprocess` 库
> - `PTYManager`：对象池模式，复用会话
> - 非阻塞 I/O：使用 `asyncio.to_thread` 避免阻塞

---

**Q61: 如何实现会话压缩？为什么需要压缩？**

> **参考答案**：
>
> **为什么需要压缩**：
> - Token 成本：100 条消息 ≈ 15,000 tokens（每次请求都发送）
> - 响应速度：更多 tokens = 更长的处理时间
> - 上下文限制：超出模型的最大上下文长度
>
> **压缩算法（滑动窗口）**：
> ```
> 输入：100 条消息
>       │
>       ├─ 分割
>       ▼
> ┌─────────────┬─────────────┐
> │ 旧消息 1-50  │ 最近 51-100 │
> └─────────────┴─────────────┘
>       │
>       ▼
> ┌─────────────────┐
> │ LLM 生成摘要     │
> │ "用户要求..."    │
> └─────────────────┘
>       │
>       ▼
> ┌─────────────┬─────────────┐
> │ [系统: 摘要] │ 最近 51-100 │
> └─────────────┴─────────────┘
>       │
>       ▼
> 输出：~8,000 tokens（压缩 47%）
> ```
>
> **实现关键点**：
> ```python
> # 1. 检查是否需要压缩
> if len(messages) > keep_recent:
>     old = messages[:-keep_recent]
>     recent = messages[-keep_recent:]
>
> # 2. LLM 生成摘要
> summary = await llm.generate(f"请摘要以下对话:\n{old}")
>
> # 3. 重建历史
> session.messages = [
>     Message(role="system", content=f"[摘要] {summary}"),
>     *recent
> ]
> ```

---

**Q62: 会话回滚和分叉有什么区别？**

> **参考答案**：
>
> | 操作 | 会话回滚 (revert) | 会话分叉 (fork) |
> |------|------------------|----------------|
> | **目的** | 撤销错误操作 | 探索不同方案 |
> | **原会话** | 修改（删除消息） | 不变 |
> | **新会话** | 无 | 创建副本 |
> | **使用场景** | AI 生成错误代码 | 对比不同实现 |
>
> **回滚实现**：
> ```python
> # 删除指定消息之后的所有内容
> session.messages = session.messages[:message_index + 1]
> ```
>
> **分叉实现**（原型模式）：
> ```python
> child = Session(
>     id=uuid4(),
>     parent_id=session.id,  # 记录来源
>     messages=session.messages.copy()  # 深拷贝
> )
> ```

---

**Q63: 会话分享如何实现？如何控制过期和访问次数？**

> **参考答案**：
>
> **架构**：
> ```
> 用户 A 创建分享 → 生成 share_id (UUID)
>       │
>       ▼
> ┌─────────────────┐
> │ ShareDatabase   │
> │ (SQLite)        │
> │ ┌─────────────┐ │
> │ │ share_id    │ │
> │ │ session_id  │ │
> │ │ expires_at  │ │ ← 过期时间
> │ │ max_access  │ │ ← 最大访问次数
> │ │ access_count│ │ ← 已访问次数
> │ └─────────────┘ │
> └─────────────────┘
>       ▲
>       │ 用户 B 访问
>       │
>       ▼
> 验证分享 → 增加计数 → 加载会话
> ```
>
> **过期控制**：
> ```python
> if expires_at and datetime.now() > datetime.fromisoformat(expires_at):
>     await db.delete(share_id)  # 清理过期分享
>     return None
> ```
>
> **访问次数控制**：
> ```python
> if max_access and access_count >= max_access:
>     return None  # 达到最大访问次数
>
> await db.increment_access(share_id)
> ```

---

**Q64: 对象池模式在 PTY 管理中如何应用？**

> **参考答案**：
>
> **对象池模式**：维护一组可重用对象，避免频繁创建销毁。
>
> **为什么需要对象池**：
> - 进程创建开销大（~100ms）
> - PTY 进程可以复用（~1ms 获取）
> - 限制并发数量避免资源耗尽
>
> **实现关键**：
> ```python
> class PTYManager:
>     def __init__(self, max_size=10):
>         self._sessions = {}  # 对象池
>         self._max_size = max_size
>
>     async def acquire(self, session_id, command):
>         # 1. 检查池中是否已有
>         if session_id in self._sessions:
>             return self._sessions[session_id]
>
>         # 2. 检查池是否已满
>         if len(self._sessions) >= self._max_size:
>             await self.release(oldest_id)
>
>         # 3. 创建新会话
>         session = PTYSession(command)
>         await session.start()
>         self._sessions[session_id] = session
>         return session
>
>     async def release(self, session_id):
>         # 保持会话存活供复用
>         if not self._sessions[session_id].is_alive():
>             await self.close(session_id)
> ```

---

**Q65: 观察者模式在事件总线中如何实现？**

> **参考答案**：
>
> **观察者模式**：定义对象间的一对多依赖关系。
>
> **事件总线实现**：
> ```python
> class EventBus:
>     def __init__(self):
>         self._listeners = {}  # event -> [callbacks]
>
>     def subscribe(self, event, callback):
>         """注册观察者"""
>         if event not in self._listeners:
>             self._listeners[event] = []
>         self._listeners[event].append(callback)
>
>     async def publish(self, event, **data):
>         """通知所有观察者"""
>         if event not in self._listeners:
>             return
>
>         # 并发通知所有观察者
>         tasks = [
>             callback(**data)
>             for callback in self._listeners[event]
>         ]
>         await asyncio.gather(*tasks)
>
> # 使用示例
> bus = EventBus()
> bus.subscribe("session.created", handler1)
> bus.subscribe("session.created", handler2)
> await bus.publish("session.created", session_id="abc-123")
> # handler1 和 handler2 都会被调用
> ```

---

**Q66-70: Phase 6 设计模式问题**

> **Q66: 模板方法模式在 LSP 客户端中如何应用？**
> - 父类定义通信流程骨架（start 方法）
> - 子类实现语言特定的步骤（_spawn_process）
> - 钩子方法提供扩展点（_initialize）
>
> **Q67: 原型模式在会话分叉中如何应用？**
> - 通过复制（深拷贝）创建新会话
> - 保留 parent_id 追踪来源
> - 不影响原始会话
>
> **Q68: 如何选择使用继承还是装饰器？**
> - **继承**：静态绑定，编译时确定，适用于"is-a"关系
> - **装饰器**：动态组合，运行时决定，适用于"has-a"关系
> - **ACP 会话**：使用装饰器（ACPSession）避免类爆炸
>
> **Q69: 对象池模式 vs 单例模式的区别？**
> - **单例**：全局唯一一个实例（SessionManager）
> - **对象池**：维护多个可复用对象（PTYManager 的多个会话）
> - **选择**：需要多个实例时用对象池，只需要一个时用单例
>
> **Q70: 如何处理 MCP 客户端的并发请求？**
> - 每个请求独立的 JSON-RPC ID
> - 异步等待响应（使用字典存储 pending requests）
> - 支持请求和响应乱序到达

---

## 附录：答题技巧

### 面试答题框架

```
STAR 法则
─────────
S (Situation): 描述背景
    "在 GeneCode 项目中..."

T (Task): 说明任务
    "需要实现一个多 LLM 提供商系统..."

A (Action): 采取行动
    "我使用了策略模式 + 工厂模式..."

R (Result): 展示结果
    "最终支持了 3 个提供商，代码扩展性良好..."
```

### 常见追问准备

| 问题 | 准备方向 |
|------|---------|
| "为什么用这个设计模式？" | 对比其他方案，说明优劣 |
| "有没有更好的方案？" | 展示思考深度 |
| "这个设计有什么问题？" | 诚实地指出局限性 |
| "如何测试这个功能？" | 测试策略和用例 |
| "性能如何优化？" | 性能瓶颈和优化方案 |

---

**[文档结束]**

恭喜你完成了所有章节的学习！祝你面试顺利！
