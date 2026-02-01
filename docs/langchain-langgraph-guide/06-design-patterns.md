# 06. 设计模式实战

## 目录

- [6.1 策略模式](#61-策略模式)
- [6.2 工厂模式](#62-工厂模式)
- [6.3 责任链模式](#63-责任链模式)
- [6.4 状态机模式](#64-状态机模式)
- [6.5 命令模式](#65-命令模式)
- [6.6 外观模式](#66-外观模式)
- [6.7 其他常用模式](#67-其他常用模式)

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

## 小结与思考

### 设计模式总结表

| 模式 | 定义 | GeneCode 应用 | 频率 |
|------|------|---------------|-----|
| **策略模式** | 封装算法，可互换 | LLM 提供商 | ⭐⭐⭐⭐⭐ |
| **工厂模式** | 解耦对象创建 | Agent/Provider 创建 | ⭐⭐⭐⭐⭐ |
| **责任链模式** | 请求链式传递 | 权限检查 | ⭐⭐⭐⭐ |
| **状态机模式** | 状态决定行为 | Agent 执行状态 | ⭐⭐⭐⭐ |
| **命令模式** | 封装请求为对象 | CLI 命令 (run/session/config) | ⭐⭐⭐⭐⭐ |
| **外观模式** | 简化子系统接口 | print_* 函数, main() | ⭐⭐⭐⭐⭐ |
| **单例模式** | 全局唯一实例 | SessionManager, Console | ⭐⭐⭐⭐ |
| **观察者模式** | 事件订阅/发布 | 日志、监控 | ⭐⭐⭐ |
| **装饰器模式** | 动态添加功能 | @register_tool | ⭐⭐⭐⭐ |
| **模板方法** | 算法骨架 | Tool.execute | ⭐⭐⭐ |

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

- 策略模式和工厂模式的区别？
- 责任链模式如何实现？
- 状态机在 LangGraph 中的应用？
- 如何选择合适的设计模式？
- 过度设计的问题？

---

**[下一章：08. CLI 客户端实现](./08-cli-client.md)**
