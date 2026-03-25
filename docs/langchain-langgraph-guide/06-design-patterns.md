# 06. 设计模式实战

`01 > 02 > 03 > 04 > 05 > [ 06 ] > 07 > 08 > 09`

> *"好的设计模式让代码自解释"* —— 可读性与可维护性兼得

---

## 为什么需要设计模式？

**问题**：没有设计模式的代码难以扩展和维护：

```
┌─────────────────────────────────────────────────────────────────┐
│                   无模式代码的痛点                               │
├─────────────────────────────────────────────────────────────────┤
│  ❌ if-else 地狱：大量条件判断切换不同行为                       │
│  ❌ 紧耦合：修改一处影响多处                                     │
│  ❌ 重复代码：相似逻辑散落各处                                   │
│  ❌ 难以测试：依赖关系复杂                                       │
└─────────────────────────────────────────────────────────────────┘
```

**答案**：设计模式提供经过验证的解决方案，让代码更优雅、更易维护。

---

## 目录

- [6.1 策略模式](#61-策略模式)
- [6.2 工厂模式](#62-工厂模式)
- [6.3 责任链模式](#63-责任链模式)
- [6.4 状态机模式](#64-状态机模式)
- [6.5 命令模式](#65-命令模式)
- [6.6 外观模式](#66-外观模式)
- [6.7 其他常用模式](#67-其他常用模式)
- [6.8 适配器模式](#68-适配器模式)
- [6.9 装饰器模式](#69-装饰器模式)
- [6.10 Phase 6 高级扩展模式](#610-phase-6-高级扩展模式)
- [6.11 ACP 模块设计模式总结](#611-acp-模块设计模式总结)

---

## 6.1 策略模式

### 定义

**策略模式**：定义一系列算法，把它们封装起来，并且使它们可以互相替换。

### 在 GeneCode 中的应用

```
┌─────────────────────────────────────────────────────────────────┐
│                  策略模式：LLM 提供商                            │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  LLMProvider (抽象策略)                                         │
│         │                                                       │
│         ├──> AnthropicProvider (具体策略 A)                     │
│         ├──> OpenAIProvider (具体策略 B)                        │
│         └──> GoogleProvider (具体策略 C)                        │
│                                                                 │
│  使用场景：根据配置动态切换 LLM 提供商                           │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

### 代码实现

```python
# 抽象策略
from abc import ABC, abstractmethod

class LLMProvider(ABC):
    """LLM 提供商抽象策略"""

    @abstractmethod
    async def generate(self, messages, tools, stream=True):
        """生成响应 - 策略方法"""
        pass

# 具体策略 A
class AnthropicProvider(LLMProvider):
    """Anthropic 提供商 - 具体策略"""

    async def generate(self, messages, tools, stream=True):
        # Anthropic 特定的实现
        async with self.client.messages.create(...) as response:
            async for event in response:
                yield Chunk(...)

# 具体策略 B
class OpenAIProvider(LLMProvider):
    """OpenAI 提供商 - 具体策略"""

    async def generate(self, messages, tools, stream=True):
        # OpenAI 特定的实现
        async with self.client.chat.completions.create(...) as response:
            async for chunk in response:
                yield Chunk(...)

# 使用策略
class Agent:
    def __init__(self, provider: LLMProvider):
        self.provider = provider  # 注入策略

    async def run(self, message):
        async for chunk in self.provider.generate(...):
            yield chunk
```

### 策略模式的优点

| 优点 | 说明 |
|------|------|
| **开闭原则** | 新增提供商无需修改现有代码 |
| **避免多重条件** | 不需要大量的 if-else 判断 |
| **易于测试** | 可以使用 Mock 策略进行测试 |
| **运行时切换** | 可以动态更换策略 |

### 应用场景

```
┌─────────────────────────────────────────────────────────────────┐
│                   策略模式适用场景                               │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  ✅ 多种算法可以互换                                            │
│     - LLM 提供商 (Anthropic/OpenAI/Google)                     │
│     - 数据存储 (内存/文件/数据库)                               │
│     - 缓存策略 (LRU/LFU/FIFO)                                   │
│                                                                 │
│  ✅ 算法需要频繁变化                                            │
│     - 提示词生成策略                                            │
│     - 权限检查策略                                              │
│                                                                 │
│  ✅ 需要隐藏算法实现细节                                        │
│     - 流式响应处理                                              │
│     - 消息序列化                                                │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

---

## 6.2 工厂模式

### 定义

**工厂模式**：定义创建对象的接口，让子类决定实例化哪个类。

### 在 GeneCode 中的应用

```
┌─────────────────────────────────────────────────────────────────┐
│                  工厂模式：对象创建                              │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  LLMProviderFactory.create("anthropic", config)                 │
│         │                                                       │
│         ├──> "anthropic" ──► AnthropicProvider()                │
│         ├──> "openai" ──────► OpenAIProvider()                  │
│         └──> "google" ──────► GoogleProvider()                  │
│                                                                 │
│  AgentFactory.create("build")                                   │
│         │                                                       │
│         ├──> "build" ──────► BuildAgent()                       │
│         ├──> "plan" ────────► PlanAgent()                       │
│         └──> "explore" ─────► ExploreAgent()                    │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

### 简单工厂实现

```python
class LLMProviderFactory:
    """LLM 提供商工厂

    【设计模式】简单工厂 + 工厂方法
    """

    # 产品注册表
    _providers = {
        "anthropic": AnthropicProvider,
        "openai": OpenAIProvider,
        "google": GoogleProvider,
    }

    @classmethod
    def create(cls, provider_type: str, config: dict) -> LLMProvider:
        """创建提供商实例

        【简单工厂】集中创建逻辑
        """
        provider_class = cls._providers.get(provider_type)

        if not provider_class:
            raise ValueError(
                f"未知的提供商类型: {provider_type}. "
                f"支持的类型: {list(cls._providers.keys())}"
            )

        return provider_class(**config)

    @classmethod
    def register(cls, name: str, provider_class: type) -> None:
        """注册新的提供商类型

        【扩展点】允许第三方扩展
        """
        cls._providers[name] = provider_class
```

### 工厂方法实现

```python
class AgentFactory:
    """代理工厂

    【设计模式】工厂方法模式
    """

    def create_agent(self, agent_type: str) -> Agent:
        """工厂方法：创建代理

        【核心】将对象创建延迟到子类
        """
        if agent_type == "build":
            return BuildAgent()
        elif agent_type == "plan":
            return PlanAgent()
        else:
            raise ValueError(f"未知的代理类型: {agent_type}")
```

### 抽象工厂实现

```python
class ComponentFactory(ABC):
    """抽象工厂：创建相关对象族"""

    @abstractmethod
    def create_llm_provider(self) -> LLMProvider:
        pass

    @abstractmethod
    def create_session_manager(self) -> SessionManager:
        pass


class CloudFactory(ComponentFactory):
    """云端工厂：创建云端服务组件"""

    def create_llm_provider(self) -> LLMProvider:
        return AnthropicProvider(api_key=os.getenv("API_KEY"))

    def create_session_manager(self) -> SessionManager:
        return CloudSessionManager()


class LocalFactory(ComponentFactory):
    """本地工厂：创建本地服务组件"""

    def create_llm_provider(self) -> LLMProvider:
        return LocalLLMProvider(model_path="./models")

    def create_session_manager(self) -> SessionManager:
        return MemorySessionManager()
```

### 工厂模式对比

| 模式 | 优点 | 缺点 | 适用场景 |
|------|------|------|---------|
| **简单工厂** | 简单直观 | 违反开闭原则 | 对象种类少且固定 |
| **工厂方法** | 符合开闭原则 | 类数量增多 | 需要扩展对象类型 |
| **抽象工厂** | 支持产品族 | 复杂度高 | 多系列相关对象 |

---

## 6.3 责任链模式

### 定义

**责任链模式**：为请求创建一个接收者对象链，每个接收者都处理它可以处理的请求。

### 在 GeneCode 中的应用

```
┌─────────────────────────────────────────────────────────────────┐
│                责任链模式：权限检查                              │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  请求: bash("rm -rf /")                                         │
│    │                                                            │
│    ▼                                                            │
│  ┌─────────────────┐                                           │
│  │ 规则 1           │                                           │
│  │ "rm -rf *"      │  DENY                                     │
│  │   pattern 不匹配 │                                           │
│  └────────┬────────┘                                           │
│           │ 传递给下一个                                        │
│           ▼                                                    │
│  ┌─────────────────┐                                           │
│  │ 规则 2           │                                           │
│  │ "rm *"          │  不匹配                                   │
│  └────────┬────────┘                                           │
│           │ 传递给下一个                                        │
│           ▼                                                    │
│  ┌─────────────────┐                                           │
│  │ 规则 3           │                                           │
│  │ "*"             │  匹配 ✓                                   │
│  │   ASK           │  ──► 返回 ASK                              │
│  └─────────────────┘                                           │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

### 代码实现

```python
class PermissionRule:
    """权限规则 - 责任链节点"""

    def __init__(self, permission: str, pattern: str, action: PermissionAction):
        self.permission = permission
        self.pattern = pattern
        self.action = action
        self.next_rule: Optional[PermissionRule] = None  # 下一个节点

    def set_next(self, rule: 'PermissionRule') -> 'PermissionRule':
        """设置下一个规则"""
        self.next_rule = rule
        return rule

    def check(self, permission: str, pattern: str) -> Optional[PermissionAction]:
        """检查权限

        【责任链】如果不匹配，传递给下一个
        """
        # 检查是否匹配
        if self._matches(permission, pattern):
            return self.action

        # 传递给下一个
        if self.next_rule:
            return self.next_rule.check(permission, pattern)

        return None  # 没有规则匹配

    def _matches(self, permission: str, pattern: str) -> bool:
        """检查是否匹配"""
        import fnmatch
        return (
            (self.permission == "*" or self.permission == permission) and
            fnmatch.fnmatch(pattern, self.pattern)
        )


# 使用示例
def create_permission_chain():
    """创建权限责任链"""

    # 创建规则
    deny_dangerous = PermissionRule("bash", "rm -rf *", PermissionAction.DENY)
    ask_destructive = PermissionRule("bash", "rm *", PermissionAction.ASK)
    default_ask = PermissionRule("bash", "*", PermissionAction.ASK)

    # 构建责任链
    deny_dangerous.set_next(ask_destructive).set_next(default_ask)

    return deny_dangerous


# 使用
chain = create_permission_chain()
action = chain.check("bash", "rm -rf /")
# action = PermissionAction.DENY
```

### 责任链 vs 列表遍历

```python
# 责任链方式
chain = rule1.set_next(rule2).set_next(rule3)
action = chain.check(permission, pattern)

# 列表遍历方式 (GeneCode 实际使用)
rules = [rule1, rule2, rule3]
for rule in reversed(rules):
    if rule.matches(permission, pattern):
        return rule.action
```

**对比**：

| 方式 | 优点 | 缺点 |
|------|------|------|
| **责任链** | 灵活，可动态添加/删除节点 | 需要维护链结构 |
| **列表遍历** | 简单，易于管理 | 遍历顺序固定 |

---

## 6.4 状态机模式

### 定义

**状态机模式**：允许对象在内部状态改变时改变它的行为。

### 在 GeneCode 中的应用

```
┌─────────────────────────────────────────────────────────────────┐
│              状态机：Agent 执行状态                              │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  ┌─────────┐                                                   │
│  │  IDLE   │ 空闲状态                                          │
│  │ (空闲)  │                                                  │
│  └────┬────┘                                                   │
│       │ on_message()                                           │
│       ▼                                                         │
│  ┌─────────┐                                                   │
│  │ RUNNING │ 运行状态                                          │
│  │ (运行)  │                                                  │
│  └────┬────┘                                                   │
│       │                                                         │
│       ├─────────────┬─────────────┐                            │
│       │             │             │                            │
│  on_tool_call() on_text()  on_error()                         │
│       │             │             │                            │
│       ▼             ▼             ▼                            │
│  ┌─────────┐  ┌─────────┐  ┌─────────┐                        │
│  │TOOL_EXEC │  │RESPONDING│  │  ERROR  │                        │
│  │(工具执行)│  │ (响应)   │  │ (错误)  │                        │
│  └────┬────┘  └────┬────┘  └────┬────┘                        │
│       │            │            │                             │
│       └────────────┴────────────┘                             │
│                    │                                           │
│                    ▼                                           │
│              ┌─────────┐                                      │
│              │  IDLE   │                                      │
│              └─────────┘                                      │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

### 代码实现

```python
from enum import Enum

class AgentState(Enum):
    """Agent 状态枚举"""
    IDLE = "idle"           # 空闲
    RUNNING = "running"     # 运行中
    TOOL_EXEC = "tool_exec" # 工具执行
    RESPONDING = "responding"  # 响应中
    ERROR = "error"         # 错误状态


class StatefulAgent:
    """有状态的 Agent

    【状态机】状态转换控制
    """

    def __init__(self):
        self.state = AgentState.IDLE
        self.state_transitions = {
            AgentState.IDLE: [AgentState.RUNNING],
            AgentState.RUNNING: [AgentState.TOOL_EXEC, AgentState.RESPONDING, AgentState.ERROR],
            AgentState.TOOL_EXEC: [AgentState.RUNNING, AgentState.ERROR],
            AgentState.RESPONDING: [AgentState.IDLE],
            AgentState.ERROR: [AgentState.IDLE],
        }

    def transition_to(self, new_state: AgentState):
        """转换到新状态

        【状态验证】检查转换是否合法
        """
        if new_state not in self.state_transitions[self.state]:
            raise ValueError(
                f"非法的状态转换: {self.state} -> {new_state}"
            )

        old_state = self.state
        self.state = new_state

        # 触发状态变化回调
        self._on_state_changed(old_state, new_state)

    def _on_state_changed(self, old_state: AgentState, new_state: AgentState):
        """状态变化回调"""
        print(f"状态转换: {old_state.value} -> {new_state.value}")

    async def run(self, message: str):
        """运行 Agent（带状态管理）"""
        try:
            # IDLE -> RUNNING
            self.transition_to(AgentState.RUNNING)

            # 处理消息
            async for chunk in self._process_message(message):
                if chunk.type == "tool_call":
                    # RUNNING -> TOOL_EXEC
                    self.transition_to(AgentState.TOOL_EXEC)
                    result = await self._handle_tool(chunk)
                    # TOOL_EXEC -> RUNNING
                    self.transition_to(AgentState.RUNNING)
                else:
                    # RUNNING -> RESPONDING
                    self.transition_to(AgentState.RESPONDING)
                    yield chunk

            # RESPONDING -> IDLE
            self.transition_to(AgentState.IDLE)

        except Exception as e:
            # 任何状态 -> ERROR
            self.transition_to(AgentState.ERROR)
            raise
```

### LangGraph 状态机

```python
from langgraph.graph import StateGraph, END

class AgentState(TypedDict):
    """LangGraph 状态定义"""
    messages: Annotated[list, add_messages]
    current_task: str | None
    next_action: str | None


def should_continue(state: AgentState) -> str:
    """条件边：决定下一步"""
    if state.get("needs_tool"):
        return "tools"
    else:
        return END


def build_workflow():
    """构建状态机工作流"""
    workflow = StateGraph(AgentState)

    # 添加节点
    workflow.add_node("agent", agent_node)
    workflow.add_node("tools", tool_node)

    # 设置入口
    workflow.set_entry_point("agent")

    # 添加条件边（状态转换）
    workflow.add_conditional_edges(
        "agent",
        should_continue,
        {
            "tools": "tools",
            END: END
        }
    )

    # 添加普通边
    workflow.add_edge("tools", "agent")

    # 编译为可运行状态机
    return workflow.compile()
```

---

## 6.5 命令模式

### 定义

**命令模式**：将请求封装成对象，从而允许用不同的请求对客户进行参数化。

### 在 CLI 客户端中的应用

```
┌─────────────────────────────────────────────────────────────────┐
│                  命令模式：CLI 命令系统                          │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  用户输入                                                        │
│     │                                                           │
│     ▼                                                           │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │                    Typer 应用                           │   │
│  │  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐      │   │
│  │  │ run_command │  │session_cmd  │  │config_cmd   │      │   │
│  │  │   (命令)    │  │   (命令)    │  │   (命令)    │      │   │
│  │  └──────┬──────┘  └──────┬──────┘  └──────┬──────┘      │   │
│  └─────────┼─────────────────┼─────────────────┼────────────┘   │
│            │                 │                 │                 │
│            ▼                 ▼                 ▼                 │
│      ┌──────────┐      ┌──────────┐      ┌──────────┐           │
│      │  Agent  │      │ Sessions │      │  Config  │           │
│      │  执行   │      │  管理    │      │  显示    │           │
│      └──────────┘      └──────────┘      └──────────┘           │
│                                                                 │
│  优势：每个命令独立封装，易于扩展和维护                            │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

### 代码实现

```python
import typer
from typing import Optional

# ============================================================
# 命令: 运行 (run)
# ============================================================

def run_command(
    message: Optional[str] = typer.Argument(None),
    session: Optional[str] = typer.Option(None, "--session", "-s"),
    agent: str = typer.Option("build", "--agent", "-a")
) -> None:
    """运行 GeneCode

    【设计模式】命令模式 (Command Pattern)
        将用户请求封装为命令对象

    【执行流程】
        ╔═══════════════════════════════════════════════════════════════╗
        ║ 输入: message?, session?, agent                               ║
        ╠═════════════════════════════════════════════════════════════════╣
        ║ Step 1: 获取 SessionManager (单例)                            ║
        ║ Step 2: 确定会话 (恢复或创建)                                 ║
        ║ Step 3: 选择执行模式 (单条消息或交互式)                        ║
        ║ Step 4: REPL 循环 (交互式模式)                                ║
        ╚═════════════════════════════════════════════════════════════════╝

    【技术点】异步 I/O
        使用 asyncio 处理流式输出，避免阻塞

    Args:
        message: 用户消息（可选）
        session: 会话 ID（可选）
        agent: 代理名称

    Examples:
        >>> genecode run "你好"
        >>> genecode run -a plan "分析项目"

    See Also:
        - AgentFactory: 代理工厂
        - SessionManager: 会话管理器
    """
    # 获取单例
    manager = get_session_manager()

    # 确定会话
    if session:
        sess = manager.get_session(session)
    else:
        sess = manager.create_session()

    # 选择执行模式
    if message:
        asyncio.run(send_message(sess, agent, message))
    else:
        asyncio.run(repl_loop(sess, agent))


# ============================================================
# 命令: 会话管理 (session)
# ============================================================

def session_command(
    list_sessions: bool = typer.Option(False, "--list", "-l"),
    delete: Optional[str] = typer.Option(None, "--delete", "-d")
) -> None:
    """会话管理命令

    【设计模式】命令模式
        封装会话管理操作
    """
    manager = get_session_manager()

    if list_sessions:
        for s in manager.list_sessions():
            print(f"{s.id}: {s.created_at}")
    elif delete:
        manager.delete_session(delete)


# 注册命令
app = typer.Typer()
app.command()(run_command)
app.command()(session_command)
```

### 命令模式的优点

| 优点 | 说明 |
|------|------|
| **解耦** | 命令调用者与接收者解耦 |
| **可扩展** | 新增命令无需修改现有代码 |
| **可组合** | 支持宏命令（组合命令） |
| **可撤销** | 支持命令的撤销和重做 |
| **延迟执行** | 命令可以排队、调度 |

### 应用场景

```
┌─────────────────────────────────────────────────────────────────┐
│                   命令模式适用场景                               │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  ✅ GUI 菜单和按钮                                              │
│     - 每个菜单项是一个命令                                      │
│     - 支持撤销/重做                                              │
│                                                                 │
│  ✅ CLI 应用                                                    │
│     - genecode run, session, config                            │
│     - 参数解析和路由                                            │
│                                                                 │
│  ✅ 事务操作                                                    │
│     - 数据库事务                                                │
│     - 多步操作的原子性                                          │
│                                                                 │
│  ✅ 任务调度                                                    │
│     - 异步任务队列                                              │
│     - 工作流引擎                                                │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

---

## 6.6 外观模式

### 定义

**外观模式**：为子系统中的一组接口提供一个统一的高层接口，使子系统更容易使用。

### 在 CLI 客户端中的应用

```
┌─────────────────────────────────────────────────────────────────┐
│                  外观模式：输出工具层                            │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  复杂的 Rich Console API                                         │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │  console.print(Markdown(content), style=...)             │   │
│  │  console.print(text, style=Style(color=...))             │   │
│  │  Panel(..., border_style=..., title=...)                 │   │
│  └─────────────────────────────────────────────────────────┘   │
│                         │                                       │
│                         ▼                                       │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │                    外观层                                │   │
│  │  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐      │   │
│  │  │print_markdown│ │ print_info  │ │print_error  │      │   │
│  │  │  (简化接口) │  │  (简化接口) │  │  (简化接口) │      │   │
│  │  └─────────────┘  └─────────────┘  └─────────────┘      │   │
│  └─────────────────────────────────────────────────────────┘   │
│                         │                                       │
│                         ▼                                       │
│  用户代码                                                       │
│  print_markdown("# Hello")  ← 简单调用                          │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

### 代码实现

```python
from rich.console import Console
from rich.markdown import Markdown
from rich.panel import Panel
from rich.text import Text

# ============================================================
# 外观模式: 输出工具
# ============================================================

# 创建全局 Console 实例 (单例)
_console: Optional[Console] = None

def get_console() -> Console:
    """获取全局 Console 实例（单例）

    【设计模式】单例模式
        全局共享一个 Console 实例，避免重复创建

    【设计模式】外观模式
        隐藏 Rich Console 的复杂性，提供简洁接口
    """
    global _console
    if _console is None:
        _console = Console()
    return _console


def print_markdown(content: str) -> None:
    """打印 Markdown 内容

    【设计模式】外观模式
        封装复杂的 Rich Markdown 渲染逻辑

    Args:
        content: Markdown 文本

    Examples:
        >>> print_markdown("# Hello\\nWorld")
    """
    console = get_console()
    console.print(Markdown(content))


def print_info(message: str) -> None:
    """打印信息提示

    【设计模式】外观模式
        统一的信息输出样式

    Args:
        message: 信息文本
    """
    console = get_console()
    console.print(f"[dim]ℹ[/dim] {message}")


def print_success(message: str) -> None:
    """打印成功提示

    【设计模式】外观模式
        统一的成功输出样式

    Args:
        message: 成功信息
    """
    console = get_console()
    console.print(f"[green]✓[/green] {message}")


def print_error(message: str) -> None:
    """打印错误提示

    【设计模式】外观模式
        统一的错误输出样式

    Args:
        message: 错误信息
    """
    console = get_console()
    console.print(f"[red]✗[/red] {message}")


def print_panel(title: str, content: str, style: str = "blue") -> None:
    """打印面板

    【设计模式】外观模式
        封装 Panel 创建的复杂性

    Args:
        title: 面板标题
        content: 面板内容
        style: 边框样式
    """
    console = get_console()
    console.print(Panel(content, title=title, border_style=style))


# 使用示例
def main():
    """主入口（外观模式）

    【设计模式】外观模式
        隐藏所有复杂性，提供简单的入口点
    """
    print_markdown("# GeneCode CLI")
    print_info("正在初始化...")
    print_success("初始化完成")
    print_panel("配置", "model: claude-sonnet-4")
```

### 外观模式的优点

| 优点 | 说明 |
|------|------|
| **简化接口** | 隐藏复杂的子系统 API |
| **解耦** | 客户代码与子系统解耦 |
| **统一风格** | 保证输出样式的一致性 |
| **易于维护** | 修改外观不影响调用者 |
| **减少依赖** | 客户端不需要了解子系统细节 |

### 外观 vs 适配器 vs 装饰器

```python
# 外观模式：简化接口
def print_markdown(content: str):
    console.print(Markdown(content))  # 隐藏复杂性


# 适配器模式：接口转换
class RichToMarkdownAdapter:
    def write(self, content: str):
        console.print(Markdown(content))  # 转换接口


# 装饰器模式：动态添加功能
@log_calls
def print_markdown(content: str):
    console.print(Markdown(content))  # 添加日志功能
```

| 模式 | 目的 | 例子 |
|------|------|------|
| **外观** | 简化接口 | `print_markdown()` 封装 Rich API |
| **适配器** | 接口转换 | 将 Rich 转换为 Markdown 接口 |
| **装饰器** | 添加功能 | 为输出添加日志、缓存等 |

### CLI 完整架构中的外观

```
┌─────────────────────────────────────────────────────────────────┐
│              CLI 客户端中的多重外观模式                          │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │                   main() 外观                            │   │
│  │  用户只需: genecode run                                   │   │
│  │  内部处理: Typer setup, error handling, etc.             │   │
│  └─────────────────────────────────────────────────────────┘   │
│                              │                                  │
│                              ▼                                  │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │              print_* 外观系列                            │   │
│  │  print_markdown, print_info, print_success, print_error  │   │
│  └─────────────────────────────────────────────────────────┘   │
│                              │                                  │
│                              ▼                                  │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │              Rich Console (子系统)                       │   │
│  │  Panel, Markdown, Syntax, Progress, Table, etc.          │   │
│  └─────────────────────────────────────────────────────────┘   │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

---

## 6.7 其他常用模式

### 单例模式

```python
# 全局会话管理器单例
_global_manager: Optional[SessionManager] = None

def get_session_manager() -> SessionManager:
    """获取全局会话管理器（单例）"""
    global _global_manager
    if _global_manager is None:
        _global_manager = SessionManager()
    return _global_manager


# 线程安全单例
import threading

class Singleton:
    _instance = None
    _lock = threading.Lock()

    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:  # 双重检查
                    cls._instance = super().__new__(cls)
        return cls._instance
```

### 观察者模式

```python
class EventEmitter:
    """事件发射器（观察者模式）"""

    def __init__(self):
        self._listeners: Dict[str, List[callable]] = {}

    def on(self, event: str, callback: callable):
        """注册事件监听器"""
        if event not in self._listeners:
            self._listeners[event] = []
        self._listeners[event].append(callback)

    def emit(self, event: str, *args, **kwargs):
        """触发事件"""
        if event in self._listeners:
            for callback in self._listeners[event]:
                callback(*args, **kwargs)


# 使用示例
class Agent(EventEmitter):
    def run(self, message: str):
        self.emit("start", message)
        try:
            result = self._process(message)
            self.emit("success", result)
        except Exception as e:
            self.emit("error", e)


agent = Agent()
agent.on("error", lambda e: print(f"错误: {e}"))
agent.on("success", lambda r: print(f"完成: {r}"))
```

### 装饰器模式

```python
def register_tool(tool_class: Type[Tool]) -> Type[Tool]:
    """工具注册装饰器

    【装饰器模式】在不修改类的情况下添加注册功能
    """
    registry = get_tool_registry()
    registry.register(tool_class())
    return tool_class


# 使用
@register_tool
class ReadTool(Tool):
    name = "read"
    # ...
```

### 模板方法模式

```python
class Tool(ABC):
    """工具基类（模板方法模式）"""

    async def execute(self, input: BaseModel, context: ToolContext) -> ToolOutput:
        """执行工具（模板方法）

        【模板方法】定义算法骨架，子类实现具体步骤
        """
        # Step 1: 前处理（钩子方法）
        await self._before_execute(input, context)

        # Step 2: 执行核心逻辑（抽象方法，子类实现）
        result = await self._do_execute(input, context)

        # Step 3: 后处理（钩子方法）
        await self._after_execute(input, context, result)

        return result

    async def _before_execute(self, input, context):
        """前处理钩子（可选覆盖）"""
        pass

    @abstractmethod
    async def _do_execute(self, input, context) -> ToolOutput:
        """核心执行逻辑（必须实现）"""
        pass

    async def _after_execute(self, input, context, result):
        """后处理钩子（可选覆盖）"""
        pass
```

---

## 6.8 适配器模式

### 定义

**适配器模式**：将一个类的接口转换成客户期望的另一个接口，使得原本不兼容的类可以一起工作。

### 在 ACP 模块中的应用

```
┌─────────────────────────────────────────────────────────────────┐
│              适配器模式：工具格式转换                              │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  内部工具接口                                                    │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │  class ReadTool(Tool):                                  │   │
│  │      name = "read"                                      │   │
│  │      async def execute(self, input, context):           │   │
│  │          return ToolOutput(...)                         │   │
│  └─────────────────────────────────────────────────────────┘   │
│                          │                                       │
│                          │ 适配器                                │
│                          ▼                                       │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │  ACPToolAdapter.to_acp_tool(tool)                       │   │
│  │    - 提取 name, description                             │   │
│  │    - 生成 input_schema (JSON Schema)                    │   │
│  │    - 映射 tool_kind (read/write/execute/...)            │   │
│  └─────────────────────────────────────────────────────────┘   │
│                          │                                       │
│                          ▼                                       │
│  ACP 标准格式                                                    │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │  {                                                       │   │
│  │    "name": "read",                                      │   │
│  │    "description": "...",                                │   │
│  │    "inputSchema": { "type": "object", ... },            │   │
│  │    "kind": "read"                                       │   │
│  │  }                                                       │   │
│  └─────────────────────────────────────────────────────────┘   │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

### 代码实现

```python
from genecode.core.tool import Tool
from genecode.acp.types import ACPTool, ToolKind

class ACPToolAdapter:
    """ACP 工具适配器

    【设计模式】适配器模式
        将内部 Tool 接口转换为 ACP 标准格式

    【职责】
        1. 接口转换：Tool → ACPTool
        2. Schema 生成：Pydantic → JSON Schema
        3. 类型映射：工具分类 → ToolKind

    【技术点】JSON Schema 生成
        使用 Pydantic 的 model_json_schema() 自动生成
    """

    def to_acp_tool(self, tool: Tool) -> ACPTool:
        """转换为 ACP 工具格式

        Args:
            tool: 内部工具实例

        Returns:
            ACPTool: ACP 标准格式的工具定义

        Examples:
            >>> adapter = ACPToolAdapter()
            >>> acp_tool = adapter.to_acp_tool(ReadTool())
            >>> print(acp_tool.kind)
            ToolKind.READ
        """
        # 提取基本信息
        name = tool.name
        description = tool.description

        # 生成输入 Schema
        input_schema = self._generate_input_schema(tool)

        # 映射工具类型
        kind = self._map_tool_kind(tool)

        return ACPTool(
            name=name,
            description=description,
            input_schema=input_schema,
            kind=kind
        )

    def _generate_input_schema(self, tool: Tool) -> dict:
        """生成输入 JSON Schema

        【技术点】Pydantic Schema 生成
            使用 Pydantic 内置方法自动生成符合 JSON Schema 的格式
        """
        # 获取工具的输入类型
        input_type = tool.get_input_type()

        # 生成 JSON Schema
        schema = input_type.model_json_schema()

        # 移除不需要的字段
        schema.pop("title", None)
        schema.pop("description", None)

        return schema

    def _map_tool_kind(self, tool: Tool) -> ToolKind:
        """映射工具类型

        【技术点】工具分类
            根据工具名称和权限类型推断 ACP 工具分类
        """
        # 读取类工具
        if tool.name in ("read", "glob", "grep"):
            return ToolKind.READ

        # 写入类工具
        if tool.name in ("write", "edit"):
            return ToolKind.EDIT

        # 执行类工具
        if tool.name in ("bash",):
            return ToolKind.EXECUTE

        # 搜索类工具
        if tool.name in ("search",):
            return ToolKind.SEARCH

        # 默认为执行类
        return ToolKind.EXECUTE


# 使用示例
def list_acp_tools() -> list[ACPTool]:
    """列出所有 ACP 工具

    【执行流程】
        ╔════════════════════════════════════════════════════════════╗
        ║ Step 1: 获取工具注册表                                     ║
        ║ Step 2: 创建适配器                                         ║
        ║ Step 3: 遍历所有工具                                       ║
        ║ Step 4: 转换为 ACP 格式                                     ║
        ╚════════════════════════════════════════════════════════════╝
    """
    from genecode.core.tool import get_tool_registry

    registry = get_tool_registry()
    adapter = ACPToolAdapter()

    acp_tools = []
    for tool in registry.list_tools():
        acp_tool = adapter.to_acp_tool(tool)
        acp_tools.append(acp_tool)

    return acp_tools
```

### 适配器模式的优点

| 优点 | 说明 |
|------|------|
| **解耦** | 内部实现与外部协议解耦 |
| **复用** | 现有类无需修改即可复用 |
| **灵活** | 可以适配多个目标接口 |
| **透明** | 客户端无需知道适配过程 |

### 类适配器 vs 对象适配器

```python
# 类适配器（多重继承）
class ClassAdapter(Tool, ACPTool):
    """类适配器

    【缺点】Python 不推荐多重继承
    """
    def __init__(self, tool: Tool):
        self._tool = tool

    def to_acp_format(self):
        # 直接访问内部实现
        return self._convert()


# 对象适配器（组合）- 推荐
class ObjectAdapter:
    """对象适配器

    【优点】使用组合，更灵活
    """
    def __init__(self, tool: Tool):
        self._tool = tool  # 组合

    def to_acp_format(self):
        # 通过公开接口访问
        return self._convert()
```

### 适配器 vs 桥接 vs 装饰器

| 模式 | 目的 | 时机 | ACP 中的应用 |
|------|------|------|-------------|
| **适配器** | 接口转换 | 接口不兼容 | Tool → ACPTool |
| **桥接** | 分离抽象与实现 | 需要独立变化 | Provider 抽象 |
| **装饰器** | 动态添加功能 | 运行时扩展 | ACPSession |

---

## 6.9 装饰器模式

### 定义

**装饰器模式**：动态地给对象添加额外的职责，比继承更灵活。

### 在 ACP 模块中的应用

```
┌─────────────────────────────────────────────────────────────────┐
│            装饰器模式：ACP 会话扩展                                │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  原始对象                                                        │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │  class Session:                                         │   │
│  │      id: str                                            │   │
│  │      messages: list[Message]                            │   │
│  │      add_message()                                      │   │
│  │      get_messages()                                     │   │
│  └─────────────────────────────────────────────────────────┘   │
│                          │                                       │
│                          │ 装饰                                  │
│                          ▼                                       │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │  class ACPSession:                                      │   │
│  │      _session: Session  ← 组合原对象                     │   │
│  │                                                          │   │
│  │      # 新增属性                                           │   │
│  │      mcp_servers: list[McpServerConfig]                 │   │
│  │      model: ModelConfig                                 │   │
│  │      mode_id: str                                       │   │
│  │                                                          │   │
│  │      # 代理方法                                           │   │
│  │      @property                                          │   │
│  │      def id(self): return self._session.id              │   │
│  └─────────────────────────────────────────────────────────┘   │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

### 代码实现

```python
from genecode.session import Session
from genecode.acp.types import McpServerConfig, ModelConfig

class ACPSession:
    """ACP 会话装饰器

    【设计模式】装饰器模式
        在不修改原 Session 类的情况下添加 ACP 特性

    【优势】
        - 保持原类不变（开闭原则）
        - 动态组合功能
        - 可以多层装饰

    【技术点】属性代理
        使用 @property 将属性访问代理到原对象
    """

    def __init__(self, session: Session):
        """初始化装饰器

        Args:
            session: 被装饰的原始会话
        """
        self._session = session

        # ACP 特有属性
        self._mcp_servers: list[McpServerConfig] = []
        self._model: ModelConfig | None = None
        self._mode_id: str | None = None

    # ========== 代理到原对象的属性 ==========

    @property
    def id(self) -> str:
        """会话 ID（代理）"""
        return self._session.id

    @property
    def messages(self) -> list[Message]:
        """消息列表（代理）"""
        return self._session.messages

    def add_message(self, message: Message) -> None:
        """添加消息（代理）"""
        self._session.add_message(message)

    def get_messages(self) -> list[Message]:
        """获取消息（代理）"""
        return self._session.get_messages()

    # ========== ACP 特有属性 ==========

    @property
    def mcp_servers(self) -> list[McpServerConfig]:
        """MCP 服务器配置"""
        return self._mcp_servers

    @mcp_servers.setter
    def mcp_servers(self, value: list[McpServerConfig]):
        self._mcp_servers = value

    @property
    def model(self) -> ModelConfig | None:
        """模型配置"""
        return self._model

    @model.setter
    def model(self, value: ModelConfig | None):
        self._model = value

    @property
    def mode_id(self) -> str | None:
        """Agent 模式 ID"""
        return self._mode_id

    @mode_id.setter
    def mode_id(self, value: str | None):
        self._mode_id = value

    # ========== ACP 特有方法 ==========

    def to_acp_state(self) -> ACPSessionState:
        """转换为 ACP 会话状态

        Returns:
            ACP 标准格式的会话状态
        """
        return ACPSessionState(
            session_id=self.id,
            cwd=self._session.cwd,  # 假设 Session 有 cwd 属性
            mcp_servers=self.mcp_servers,
            model=self.model,
            mode_id=self.mode_id
        )


# 使用示例
def create_acp_session() -> ACPSession:
    """创建 ACP 会话

    【执行流程】
        ╔════════════════════════════════════════════════════════════╗
        ║ Step 1: 创建原始 Session                                   ║
        ║ Step 2: 用 ACPSession 装饰                                ║
        ║ Step 3: 设置 ACP 属性                                      ║
        ║ Step 4: 可以同时使用原方法和 ACP 方法                       ║
        ╚════════════════════════════════════════════════════════════╝
    """
    from genecode.session import SessionManager

    # 创建原始会话
    manager = SessionManager()
    base_session = manager.create_session()

    # 装饰为 ACP 会话
    acp_session = ACPSession(base_session)

    # 设置 ACP 属性
    acp_session.model = ModelConfig(
        provider="anthropic",
        model="claude-sonnet-4"
    )
    acp_session.mode_id = "build"

    # 可以使用原方法
    acp_session.add_message(Message(
        role="user",
        content="Hello"
    ))

    # 也可以使用 ACP 方法
    acp_state = acp_session.to_acp_state()

    return acp_session
```

### 装饰器模式 vs 继承

```python
# 继承方式
class ACPSessionInheritance(Session):
    """通过继承扩展

    【缺点】
        - 静态绑定，编译时确定
        - 无法动态切换
        - 类爆炸（多重继承）
    """
    def __init__(self):
        super().__init__()
        self.mcp_servers = []


# 装饰器方式（推荐）
class ACPSession:
    """通过装饰器扩展

    【优点】
        - 动态组合，运行时决定
        - 可以多层装饰
        - 保持原类纯净
    """
    def __init__(self, session: Session):
        self._session = session
        self.mcp_servers = []
```

### 多层装饰器

```python
class LoggingSession:
    """日志装饰器"""
    def __init__(self, session: Session):
        self._session = session

    def add_message(self, message: Message):
        print(f"[LOG] Adding message: {message.content[:20]}...")
        self._session.add_message(message)


class CachedSession:
    """缓存装饰器"""
    def __init__(self, session: Session):
        self._session = session
        self._cache = {}

    def get_messages(self) -> list[Message]:
        if "messages" not in self._cache:
            self._cache["messages"] = self._session.get_messages()
        return self._cache["messages"]


# 多层装饰
def create_decorated_session():
    """创建多层装饰的会话"""
    base = Session()

    # 第一层：添加日志
    logged = LoggingSession(base)

    # 第二层：添加缓存
    cached = CachedSession(logged)

    # 第三层：添加 ACP 支持
    acp = ACPSession(cached)

    return acp
```

### Python 装饰器语法糖

```python
# 函数装饰器
def log_calls(func):
    """记录函数调用"""
    def wrapper(*args, **kwargs):
        print(f"Calling {func.__name__}")
        return func(*args, **kwargs)
    return wrapper


@log_calls
def my_function():
    """被装饰的函数"""
    pass


# 等价于
# my_function = log_calls(my_function)


# 类装饰器
def add_acp_support(cls):
    """为类添加 ACP 支持"""
    class ACPCls(cls):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            self.mcp_servers = []
    return ACPCls


@add_acp_support
class MySession(Session):
    pass
```

---

## 6.10 Phase 6 高级扩展模式

### 6.10.1 模板方法模式 (LSP 客户端)

#### 定义

**模板方法模式**：在父类中定义算法的骨架，将某些步骤延迟到子类实现。

#### 在 LSP 集成中的应用

```
┌─────────────────────────────────────────────────────────────────┐
│            模板方法模式：LSP 通信流程                             │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  LSPClient (抽象基类)                                            │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │  async def start()  ← 模板方法                           │   │
│  │      await self._spawn_process()    # 步骤1: 启动进程    │   │
│  │      await self._initialize()        # 步骤2: 初始化    │   │
│  │      await self._start_loops()       # 步骤3: 启动循环   │   │
│  └─────────────────────────────────────────────────────────┘   │
│                                                                 │
│  PythonLSPClient (具体实现)                                     │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │  def _spawn_process():                                  │   │
│  │      return ["pylsp"]  ← Python 特定                    │   │
│  └─────────────────────────────────────────────────────────┘   │
│                                                                 │
│  TypeScriptLSPClient (具体实现)                                 │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │  def _spawn_process():                                  │   │
│  │      return ["typescript-language-server"]  ← TS 特定   │   │
│  └─────────────────────────────────────────────────────────┘   │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

#### 代码实现

```python
# genecode/extensions/lsp/client.py

from abc import ABC, abstractmethod

class LSPClient(ABC):
    """LSP 客户端基类

    【设计模式】模板方法模式
        定义通信流程骨架，子类实现语言特定部分

    【执行流程】
        ╔════════════════════════════════════════════════════════════╗
        ║ start() 模板方法（算法骨架）                                ║
        ╠════════════════════════════════════════════════════════════╣
        ║ Step 1: _spawn_process()  ← 抽象方法，子类必须实现          ║
        ║ Step 2: _initialize()      ← 钩子方法，可覆盖               ║
        ║ Step 3: _start_loops()     ← 模板方法，固定实现             ║
        ╚════════════════════════════════════════════════════════════╝
    """

    async def start(self) -> None:
        """启动 LSP 客户端（模板方法）

        【模板方法】定义算法骨架
        """
        # Step 1: 启动进程（子类实现）
        self.process = await self._spawn_process()

        # Step 2: 初始化连接（钩子方法）
        await self._initialize()

        # Step 3: 启动读写循环（固定实现）
        await self._start_loops()

    @abstractmethod
    async def _spawn_process(self):
        """启动 LSP 服务器进程（抽象方法）

        【子类责任】每种语言实现自己的启动方式
        """
        pass

    async def _initialize(self) -> None:
        """初始化 LSP 连接（钩子方法）

        【可覆盖】子类可以自定义初始化参数
        """
        init_request = {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "initialize",
            "params": {
                "processId": os.getpid(),
                "rootUri": f"file://{self.project_path}",
                "capabilities": self._get_capabilities()
            }
        }
        response = await self._send_request(init_request)
        self._capabilities = response.get("result", {}).get("capabilities", {})

    async def _start_loops(self) -> None:
        """启动读写循环（模板方法）

        【固定实现】所有子类共享相同的循环逻辑
        """
        asyncio.create_task(self._read_loop())
        asyncio.create_task(self._write_loop())


# 具体实现 A
class PythonLSPClient(LSPClient):
    """Python LSP 客户端

    【模板方法模式】实现抽象方法
    """

    def __init__(self, project_path: str):
        super().__init__(project_path)
        self.project_path = project_path

    async def _spawn_process(self):
        """启动 pylsp 进程"""
        return await asyncio.create_subprocess_exec(
            "pylsp",
            stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE
        )

    def _get_capabilities(self) -> dict:
        """定义 Python 特定的能力"""
        return {
            "textDocument": {
                "hover": {"contentFormat": ["markdown", "plaintext"]},
                "completion": {},
                "definition": {},
                "diagnostic": {}
            }
        }


# 具体实现 B
class TypeScriptLSPClient(LSPClient):
    """TypeScript LSP 客户端"""

    async def _spawn_process(self):
        """启动 TypeScript 语言服务器"""
        return await asyncio.create_subprocess_exec(
            "typescript-language-server",
            "--stdio",
            stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE
        )

    def _get_capabilities(self) -> dict:
        """定义 TypeScript 特定的能力"""
        return {
            "textDocument": {
                "completion": {},
                "definition": {},
                "references": {},
                "rename": {}
            }
        }
```

### 6.10.2 对象池模式 (PTY 会话管理)

#### 定义

**对象池模式**：维护一组可重用对象，避免频繁创建销毁的开销。

#### 在 PTY 支持中的应用

```
┌─────────────────────────────────────────────────────────────────┐
│            对象池模式：PTY 会话复用                              │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  PTYManager (对象池)                                             │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │  _sessions: Dict[str, PTYSession]                       │   │
│  │  ┌─────────────────┐  ┌─────────────────┐              │   │
│  │  │ session-1       │  │ session-2       │  ...          │   │
│  │  │ (可用)          │  │ (使用中)        │               │   │
│  │  └─────────────────┘  └─────────────────┘              │   │
│  │                                                          │   │
│  │  acquire()  → 获取可用会话                               │   │
│  │  release()  → 释放会话回池                               │   │
│  └─────────────────────────────────────────────────────────┘   │
│                                                                 │
│  使用场景:                                                      │
│  - 避免频繁创建/销毁进程                                        │
│  - 限制并发会话数量                                             │
│  - 复用已有的交互式会话                                         │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

#### 代码实现

```python
# genecode/extensions/pty/manager.py

class PTYManager:
    """PTY 管理器

    【设计模式】对象池模式
        维护 PTY 会话池，避免频繁创建销毁进程

    【优势】
        - 进程创建开销大（~100ms）
        - 池化后可复用现有会话（~1ms）
        - 限制并发数量避免资源耗尽
    """

    def __init__(self, max_size: int = 10):
        self._sessions: Dict[str, PTYSession] = {}
        self._max_size = max_size
        self._lock = asyncio.Lock()

    async def acquire(
        self,
        session_id: str,
        command: List[str],
        cwd: Optional[str] = None
    ) -> PTYSession:
        """获取或创建会话

        【对象池获取流程】
        ╔════════════════════════════════════════════════════════════╗
        ║ Step 1: 检查池中是否已有该会话                               ║
        ║   → if session_id in _sessions: return existing            ║
        ╠════════════════════════════════════════════════════════════╣
        ║ Step 2: 检查池是否已满                                       ║
        ║   → if len(_sessions) >= max_size: 清理最旧的会话           ║
        ╠════════════════════════════════════════════════════════════╣
        ║ Step 3: 创建新会话                                          ║
        ║   → session = PTYSession(command, cwd)                     ║
        ╠════════════════════════════════════════════════════════════╣
        ║ Step 4: 放入池中                                            ║
        ║   → _sessions[session_id] = session                        ║
        ╠════════════════════════════════════════════════════════════╣
        ║ Step 5: 返回会话                                            ║
        ║   → return session                                         ║
        ╚════════════════════════════════════════════════════════════╝
        """
        async with self._lock:
            # Step 1: 检查是否已有会话
            if session_id in self._sessions:
                session = self._sessions[session_id]
                if session.is_alive():
                    return session
                else:
                    # 会话已死亡，清理
                    del self._sessions[session_id]

            # Step 2: 检查池是否已满
            if len(self._sessions) >= self._max_size:
                # 清理最旧的会话
                oldest_id = next(iter(self._sessions))
                await self.release(oldest_id)

            # Step 3-5: 创建并返回新会话
            session = PTYSession(command, cwd)
            await session.start()
            self._sessions[session_id] = session
            return session

    async def release(self, session_id: str) -> None:
        """释放会话

        【对象池释放策略】
            - 保持会话存活供复用
            - 如果会话已死，从池中移除
        """
        async with self._lock:
            if session_id in self._sessions:
                session = self._sessions[session_id]
                if not session.is_alive():
                    # 会话已死，清理资源
                    await session.close()
                    del self._sessions[session_id]

    async def close_all(self) -> None:
        """关闭所有会话（清空对象池）"""
        async with self._lock:
            for session in self._sessions.values():
                await session.close()
            self._sessions.clear()
```

### 6.10.3 原型模式 (会话分叉)

#### 定义

**原型模式**：通过复制现有对象创建新对象，而不是通过实例化。

#### 在会话分叉中的应用

```
┌─────────────────────────────────────────────────────────────────┐
│            原型模式：会话分叉                                    │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  原始会话 (Prototype)                                           │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │  Session(id="abc-123")                                  │   │
│  │    messages: [msg1, msg2, msg3]                         │   │
│  │    project_path: "/workspace"                           │   │
│  └─────────────────────────────────────────────────────────┘   │
│                          │                                       │
│                          │ clone()                               │
│                          ▼                                       │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │  forked_session = session.clone()                       │   │
│  │                                                          │   │
│  │  Session(id="def-456", parent_id="abc-123")             │   │
│  │    messages: [msg1.copy(), msg2.copy(), msg3.copy()]    │   │
│  │    project_path: "/workspace"                           │   │
│  └─────────────────────────────────────────────────────────┘   │
│                                                                 │
│  使用场景:                                                      │
│  - 探索不同实现方案                                             │
│  - 对比不同结果                                                 │
│  - 不影响原始会话                                               │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

#### 代码实现

```python
# genecode/session/advanced.py

class SessionAdvanced:
    """会话高级功能

    【设计模式】原型模式
        通过复制创建新会话（会话分叉）
    """

    async def fork(self, session: Session) -> Session:
        """分叉会话

        【原型模式】克隆现有会话创建新实例

        【执行流程】
        ╔════════════════════════════════════════════════════════════╗
        ║ Step 1: 深拷贝消息列表                                     ║
        ║   → new_messages = [msg.copy() for msg in messages]       ║
        ╠════════════════════════════════════════════════════════════╣
        ║ Step 2: 创建新会话（克隆）                                 ║
        ║   → child = Session(                                      ║
        ║       id=uuid4(),                                         ║
        ║       parent_id=session.id,  ← 记录来源                   ║
        ║       messages=new_messages,                              ║
        ║       ...                                                 ║
        ║   )                                                      ║
        ╠════════════════════════════════════════════════════════════╣
        ║ Step 3: 注册到管理器                                       ║
        ║   → session_manager._sessions[child.id] = child          ║
        ╠════════════════════════════════════════════════════════════╣
        ║ Step 4: 返回新会话                                         ║
        ║   → return child                                          ║
        ╚════════════════════════════════════════════════════════════╝
        """
        import uuid as uuid_module
        from genecode.session import get_session_manager

        manager = get_session_manager()

        # Step 1: 深拷贝消息列表
        cloned_messages = [
            Message(
                id=str(uuid_module.uuid4()),  # 新消息 ID
                role=msg.role,
                content=msg.content,
                created_at=msg.created_at,
                metadata=msg.metadata.copy()
            )
            for msg in session.messages
        ]

        # Step 2: 创建新会话（原型）
        child = Session(
            id=str(uuid_module.uuid4()),
            project_path=session.project_path,
            agent_name=session.agent_name,
            messages=cloned_messages,
            parent_id=session.id  # 记录父会话
        )

        # Step 3: 注册到管理器
        manager._sessions[child.id] = child

        # Step 4: 返回新会话
        return child
```

### 6.10.4 观察者模式 (事件总线)

#### 定义

**观察者模式**：定义对象间的一对多依赖关系，当一个对象状态改变时，所有依赖者都会收到通知。

#### 在事件总线中的应用

```
┌─────────────────────────────────────────────────────────────────┐
│            观察者模式：事件总线                                   │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  EventBus (Subject)                                              │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │  _listeners: Dict[str, List[Callable]]                  │   │
│  │                                                          │   │
│  │  subscribe(event, callback)  → 注册观察者                │   │
│  │  publish(event, data)       → 通知所有观察者              │   │
│  └─────────────────────────────────────────────────────────┘   │
│                          │                                       │
│                          │ publish("session.created", {...})    │
│                          ▼                                       │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │  观察者 A                                                 │   │
│  │  on_session_created(data)                               │   │
│  │    → 保存到数据库                                         │   │
│  └─────────────────────────────────────────────────────────┘   │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │  观察者 B                                                 │   │
│  │  on_session_created(data)                               │   │
│  │    → 发送通知                                             │   │
│  └─────────────────────────────────────────────────────────┘   │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

#### 代码实现

```python
# genecode/event/__init__.py

class EventBus:
    """事件总线

    【设计模式】观察者模式
        实现发布-订阅机制

    【优势】
        - 解耦事件发送者和接收者
        - 支持多个监听器
        - 异步事件处理
    """

    _instance: Optional["EventBus"] = None

    def __new__(cls) -> "EventBus":
        """单例模式"""
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._listeners: Dict[str, List[Callable]] = {}
        return cls._instance

    def subscribe(
        self,
        event: str,
        callback: Callable
    ) -> Callable:
        """订阅事件

        【观察者注册】
            将回调函数注册到事件监听器列表

        Args:
            event: 事件名称
            callback: 回调函数

        Returns:
            取消订阅的函数

        Examples:
            >>> bus = EventBus()
            >>> unsubscribe = bus.subscribe("session.created", my_handler)
            >>> # 取消订阅
            >>> unsubscribe()
        """
        if event not in self._listeners:
            self._listeners[event] = []

        self._listeners[event].append(callback)

        # 返回取消订阅函数
        def unsubscribe():
            self._listeners[event].remove(callback)

        return unsubscribe

    async def publish(
        self,
        event: str,
        **data
    ) -> None:
        """发布事件

        【观察者通知】
            通知所有订阅该事件的观察者

        Args:
            event: 事件名称
            **data: 事件数据

        Examples:
            >>> await bus.publish("session.created", session_id="abc-123")
        """
        if event not in self._listeners:
            return

        # 异步通知所有观察者
        tasks = []
        for callback in self._listeners[event]:
            if asyncio.iscoroutinefunction(callback):
                tasks.append(callback(**data))
            else:
                # 同步回调在线程池中执行
                tasks.append(asyncio.to_thread(callback, **data))

        # 并发执行所有回调
        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)


# 使用示例
async def setup_event_handlers():
    """设置事件处理器"""
    bus = EventBus()

    # 订阅会话创建事件
    async def on_session_created(session_id: str, project_path: str):
        print(f"[Handler 1] 会话创建: {session_id}")
        # 保存到数据库...

    # 订阅同一个事件的另一个处理器
    async def send_notification(session_id: str, **kwargs):
        print(f"[Handler 2] 发送通知: {session_id}")
        # 发送通知...

    # 注册观察者
    bus.subscribe("session.created", on_session_created)
    bus.subscribe("session.created", send_notification)

    # 发布事件（会通知所有观察者）
    await bus.publish("session.created", session_id="abc-123", project_path="/workspace")
```

### Phase 6 设计模式总结

| 模式 | 应用场景 | 文件 | 优势 |
|------|---------|------|------|
| **模板方法** | LSP 通信流程 | `extensions/lsp/client.py` | 代码复用，统一流程 |
| **对象池** | PTY 会话管理 | `extensions/pty/manager.py` | 避免频繁创建，提高性能 |
| **原型模式** | 会话分叉 | `session/advanced.py` | 快速复制对象，保留状态 |
| **观察者模式** | 事件总线 | `event/__init__.py` | 解耦事件，灵活扩展 |
| **策略模式** | MCP 传输层 | `extensions/mcp/transport.py` | 可互换的传输策略 |
| **外观模式** | PTYSession | `extensions/pty/session.py` | 简化复杂操作 |
| **单例模式** | LSP/MCP/PTY Manager | `extensions/*/manager.py` | 全局唯一实例 |

---

## 6.11 ACP 模块设计模式总结

### 模式应用全景图

```
┌─────────────────────────────────────────────────────────────────┐
│              ACP 模块设计模式全景图                               │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │         适配器模式 (Adapter)                             │   │
│  │   Tool → ACPTool | Session → ACPState                   │   │
│  │   genecode/acp/adapter.py                               │   │
│  └─────────────────────────────────────────────────────────┘   │
│                          │                                       │
│                          ▼                                       │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │         装饰器模式 (Decorator)                           │   │
│  │   Session → ACPSession (添加 ACP 属性)                  │   │
│  │   genecode/acp/session.py                               │   │
│  └─────────────────────────────────────────────────────────┘   │
│                          │                                       │
│                          ▼                                       │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │         外观模式 (Facade)                                │   │
│  │   GeneCodeACPAgent - 统一 ACP 接口                      │   │
│  │   genecode/acp/agent.py                                 │   │
│  └─────────────────────────────────────────────────────────┘   │
│                          │                                       │
│                          ▼                                       │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │         单例模式 (Singleton)                             │   │
│  │   get_acp_agent() | get_acp_session_manager()           │   │
│  │   genecode/acp/agent.py | session.py                    │   │
│  └─────────────────────────────────────────────────────────┘   │
│                          │                                       │
│                          ▼                                       │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │         工厂模式 (Factory)                               │   │
│  │   AgentFactory | SessionManager                         │   │
│  │   创建 Agent 和 Session                                 │   │
│  └─────────────────────────────────────────────────────────┘   │
│                          │                                       │
│                          ▼                                       │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │         策略模式 (Strategy)                              │   │
│  │   不同请求类型的处理策略                                 │   │
│  │   initialize | new_session | prompt | cancel            │   │
│  └─────────────────────────────────────────────────────────┘   │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

### ACP 模式快速参考

| 模式 | 文件 | 核心类/方法 | 用途 |
|------|------|------------|------|
| **适配器** | `adapter.py` | `ACPToolAdapter` | Tool → ACP 格式转换 |
| **装饰器** | `session.py` | `ACPSession` | 为 Session 添加 ACP 属性 |
| **外观** | `agent.py` | `GeneCodeACPAgent` | 统一 ACP 接口 |
| **单例** | `agent.py` | `get_acp_agent()` | 全局唯一 Agent 实例 |
| **工厂** | `agent.py` | `AgentFactory` | Agent 创建 |
| **策略** | `agent.py` | 请求处理方法 | 不同请求的处理策略 |

### 实战练习

1. **适配器模式实践**
   - 添加新的工具类型
   - 实现自定义 Schema 生成器
   - 扩展 ToolKind 映射

2. **装饰器模式实践**
   - 为 ACPSession 添加更多属性
   - 实现多层装饰器
   - 使用 Python 装饰器语法糖

3. **综合应用**
   - 实现 ACP 协议的扩展端点
   - 添加新的事件类型
   - 集成到 REST API

---

### 设计模式总结表

| 模式 | 定义 | GeneCode 应用 | 频率 |
|------|------|---------------|-----|
| **策略模式** | 封装算法，可互换 | LLM 提供商, MCP 传输层 | ⭐⭐⭐⭐⭐ |
| **工厂模式** | 解耦对象创建 | Agent/Provider/LSP 客户端创建 | ⭐⭐⭐⭐⭐ |
| **责任链模式** | 请求链式传递 | 权限检查 | ⭐⭐⭐⭐ |
| **状态机模式** | 状态决定行为 | Agent 执行状态 | ⭐⭐⭐⭐ |
| **命令模式** | 封装请求为对象 | CLI 命令, 命令系统 | ⭐⭐⭐⭐⭐ |
| **外观模式** | 简化子系统接口 | print_* 函数, PTYSession, ACPAgent | ⭐⭐⭐⭐⭐ |
| **单例模式** | 全局唯一实例 | SessionManager, Console, LSP/MCP/PTY Manager | ⭐⭐⭐⭐⭐ |
| **观察者模式** | 事件订阅/发布 | 日志、监控、ACP 事件、事件总线 | ⭐⭐⭐⭐⭐ |
| **装饰器模式** | 动态添加功能 | @register_tool, ACPSession | ⭐⭐⭐⭐⭐ |
| **适配器模式** | 接口转换 | ACPToolAdapter, ACP 类型转换 | ⭐⭐⭐⭐⭐ |
| **模板方法** | 算法骨架 | Tool.execute, LSPClient 通信流程 | ⭐⭐⭐⭐ |
| **对象池** | 复用昂贵对象 | PTYManager 会话池 | ⭐⭐⭐ |
| **原型模式** | 通过复制创建对象 | 会话分叉 (SessionAdvanced.fork) | ⭐⭐⭐ |

### 模式选择指南

```
┌─────────────────────────────────────────────────────────────────┐
│                  设计模式选择指南                                │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  需要切换算法？                                                 │
│  ──────────────                                                 │
│  Yes → 策略模式                                                 │
│  No  → 需要解耦创建？                                           │
│       Yes → 工厂模式                                           │
│       No  → 需要链式处理？                                      │
│            Yes → 责任链模式                                     │
│            No  → 需要状态管理？                                 │
│                 Yes → 状态机模式                               │
│                 No  → 需要封装操作？                            │
│                      Yes → 命令模式                            │
│                      No  → 需要简化接口？                       │
│                           Yes → 外观模式                       │
│                           No  → 需要全局唯一？                  │
│                                Yes → 单例模式                  │
│                                No  → 其他模式...               │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

### 面试准备要点

**基础问题：**
- 策略模式和工厂模式的区别？
- 责任链模式如何实现？
- 状态机在 LangGraph 中的应用？
- 如何选择合适的设计模式？
- 过度设计的问题？

**ACP 模式相关问题：**
- 适配器模式在 ACP 模块中如何应用？
- 装饰器模式相比继承有什么优势？
- ACPSession 为什么使用装饰器而不是继承？
- 如何实现多层装饰器？
- ACP 模块中使用了哪些设计模式？它们如何协同工作？

**实战场景：**
- 如何为 ACP 添加新的工具类型？
- 如何扩展 ACP 协议支持新的事件？
- 如何实现 ACP 会话的持久化？
- 如何测试 ACP 模块的适配器？

---

**[下一章：07. 面试题库](./07-interview-questions.md)**
