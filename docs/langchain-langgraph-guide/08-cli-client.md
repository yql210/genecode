# 08. CLI 客户端实现

`01 > 02 > 03 > 04 > 05 > 06 > 07 > [ 08 ] > 09`

> *"好的 CLI 让用户忘记底层复杂性"* —— 简单接口，强大功能

---

## 为什么需要 CLI 客户端？

**问题**：直接使用 Python API 对用户不友好：

```
┌─────────────────────────────────────────────────────────────────┐
│                直接使用 API 的痛点                               │
├─────────────────────────────────────────────────────────────────┤
│  ❌ 门槛高：需要 Python 编程基础                                 │
│  ❌ 交互差：无法实时看到 AI 响应                                 │
│  ❌ 效率低：每次都要写重复的初始化代码                            │
│  ❌ 无提示：没有自动补全和帮助信息                                │
└─────────────────────────────────────────────────────────────────┘
```

**答案**：CLI 提供友好的命令行界面，让用户专注于与 AI 交互。

---

## 目录

- [8.1 CLI 架构设计](#81-cli-架构设计)
- [8.2 Typer 框架](#82-typer-框架)
- [8.3 Rich 终端美化](#83-rich-终端美化)
- [8.4 命令模式实战](#84-命令模式实战)
- [8.5 外观模式实战](#85-外观模式实战)
- [8.6 流式输出处理](#86-流式输出处理)
- [8.7 完整实现](#87-完整实现)

---

## 8.1 CLI 架构设计

### 整体架构

```
┌─────────────────────────────────────────────────────────────────┐
│                    GeneCode CLI 架构                             │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  用户命令                                                        │
│     │                                                           │
│     ▼                                                           │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │                   Typer 应用层                           │   │
│  │  【设计模式】命令模式                                     │   │
│  │  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐      │   │
│  │  │ run_command │  │session_cmd  │  │config_cmd   │      │   │
│  │  │   (命令)    │  │   (命令)    │  │   (命令)    │      │   │
│  │  └──────┬──────┘  └──────┬──────┘  └──────┬──────┘      │   │
│  └─────────┼─────────────────┼─────────────────┼────────────┘   │
│            │                 │                 │                 │
│            ▼                 ▼                 ▼                 │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │                    外观层                                │   │
│  │  【设计模式】外观模式                                     │   │
│  │  ┌─────────────────────────────────────────────────┐    │   │
│  │  │           print_* 函数 (输出工具)                │    │   │
│  │  │  print_markdown, print_info, print_success, etc.  │    │   │
│  │  └─────────────────────────────────────────────────┘    │   │
│  └─────────────────────────────────────────────────────────┘   │
│                          │                                      │
│                          ▼                                      │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │                  Rich Console (子系统)                   │   │
│  │  Panel, Markdown, Syntax, Progress, Table, Status       │   │
│  └─────────────────────────────────────────────────────────┘   │
│                          │                                      │
│                          ▼                                      │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │                    GeneCode 核心层                       │   │
│  │  AgentFactory, SessionManager, Agent, PermissionEngine  │   │
│  └─────────────────────────────────────────────────────────┘   │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

### 设计模式清单

```
┌─────────────────────────────────────────────────────────────────┐
│                   CLI 中的设计模式                               │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  【命令模式】                                                    │
│  ────────────                                                    │
│  • run_command() - 运行代理                                      │
│  • session_command() - 会话管理                                  │
│  • config_command() - 配置显示                                   │
│                                                                 │
│  【外观模式】                                                    │
│  ────────────                                                    │
│  • print_markdown() - Markdown 输出                              │
│  • print_info() - 信息提示                                       │
│  • print_success() - 成功提示                                    │
│  • print_error() - 错误提示                                      │
│  • main() - 统一入口                                             │
│                                                                 │
│  【单例模式】                                                    │
│  ────────────                                                    │
│  • get_session_manager() - 会话管理器单例                       │
│  • get_console() - Console 单例                                  │
│                                                                 │
│  【工厂模式】                                                    │
│  ────────────                                                    │
│  • AgentFactory().create() - 创建代理                           │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

---

## 8.2 Typer 框架

### 什么是 Typer？

**Typer** 是一个基于 Python 类型注解的命令行界面库，提供：

- 类型安全的参数解析
- 自动生成帮助信息
- 子命令支持
- 丰富的输入验证

### 基础用法

```python
import typer

app = typer.Typer()

@app.command()
def hello(name: str = typer.Argument(...)):
    """打招呼命令"""
    print(f"Hello, {name}!")

@app.command()
def goodbye(name: str, formal: bool = False):
    """告别命令"""
    if formal:
        print(f"Goodbye, {name}. Have a nice day.")
    else:
        print(f"Bye, {name}!")

if __name__ == "__main__":
    app()
```

### Typer 参数类型

| 参数类型 | 代码示例 | 说明 |
|---------|---------|------|
| **位置参数** | `name: str = typer.Argument(...)` | 必填，按位置传递 |
| **可选参数** | `name: str = typer.Argument(None)` | 可选 |
| **选项标志** | `verbose: bool = typer.Option(False, "-v", "--verbose")` | 短/长选项 |
| **枚举选项** | `agent: AgentType = typer.Option(AgentType.BUILD)` | 限定值 |

### GeneCode 中的 Typer 应用

```python
# client/cli/__init__.py

import typer
from typing import Optional

# 创建 Typer 应用
app = typer.Typer(
    name="genecode",
    help="GeneCode AI 编程代理",
    add_completion=True,
)


@app.command()
def run(
    message: Optional[str] = typer.Argument(
        None,
        help="用户消息（不提供则进入交互模式）",
        show_default=False
    ),
    session: Optional[str] = typer.Option(
        None,
        "--session", "-s",
        help="会话 ID（恢复已有会话）",
        metavar="SESSION_ID"
    ),
    agent: str = typer.Option(
        "build",
        "--agent", "-a",
        help="代理类型",
        show_default=True
    )
) -> None:
    """运行 GeneCode

    【设计模式】命令模式
        将用户请求封装为命令对象

    Examples:
        # 交互式会话
        $ genecode run

        # 单条消息
        $ genecode run "帮我写一个函数"

        # 使用特定代理
        $ genecode run -a plan "分析这个项目"
    """
    run_command(message, session, agent)


@app.command()
def session(
    list_sessions: bool = typer.Option(False, "--list", "-l", help="列出所有会话"),
    delete: Optional[str] = typer.Option(None, "--delete", "-d", help="删除指定会话")
) -> None:
    """会话管理命令"""
    session_command(list_sessions, delete)


@app.command()
def config(
    show: bool = typer.Option(False, "--show", "-s", help="显示当前配置")
) -> None:
    """配置管理命令"""
    config_command(show)
```

---

## 8.3 Rich 终端美化

### 什么是 Rich？

**Rich** 是一个 Python 终端美化库，提供：

- Markdown 渲染
- 语法高亮
- 进度条和状态
- 表格和面板
- 彩色输出

### Rich 基础组件

```python
from rich.console import Console
from rich.markdown import Markdown
from rich.panel import Panel
from rich.syntax import Syntax
from rich.progress import Progress

console = Console()

# Markdown 渲染
markdown = Markdown("# Hello\n**Bold** text")
console.print(markdown)

# 面板
console.print(Panel("内容", title="标题", border_style="blue"))

# 语法高亮
code = Syntax("print('hello')", "python", theme="monokai")
console.print(code)

# 进度条
with Progress() as progress:
    task = progress.add_task("Processing", total=100)
    for i in range(100):
        progress.update(task, advance=1)
```

### 外观模式：简化 Rich API

```python
# client/cli/__init__.py

from rich.console import Console
from rich.markdown import Markdown
from rich.panel import Panel
from typing import Optional

# ============================================================
# 单例: 全局 Console
# ============================================================

_console: Optional[Console] = None

def get_console() -> Console:
    """获取全局 Console 实例

    【设计模式】单例模式
        全局共享一个 Console，避免重复创建

    【技术点】延迟初始化
        首次调用时才创建实例
    """
    global _console
    if _console is None:
        _console = Console()
    return _console


# ============================================================
# 外观模式: 输出工具
# ============================================================

def print_markdown(content: str, end: str = "\n") -> None:
    """打印 Markdown 内容

    【设计模式】外观模式
        封装复杂的 Rich Markdown 渲染逻辑

    Args:
        content: Markdown 文本
        end: 结尾字符（默认换行）

    Examples:
        >>> print_markdown("# Hello\\nWorld")
        >>> print_markdown("流式输出", end="")  # 不换行
    """
    console = get_console()
    console.print(Markdown(content), end=end)


def print_info(message: str) -> None:
    """打印信息提示

    【设计模式】外观模式
        统一的信息输出样式

    Args:
        message: 信息文本

    Examples:
        >>> print_info("正在初始化...")
    """
    console = get_console()
    console.print(f"[dim]ℹ[/dim] {message}")


def print_success(message: str) -> None:
    """打印成功提示

    【设计模式】外观模式
        统一的成功输出样式

    Args:
        message: 成功信息

    Examples:
        >>> print_success("任务完成")
    """
    console = get_console()
    console.print(f"[green]✓[/green] {message}")


def print_error(message: str) -> None:
    """打印错误提示

    【设计模式】外观模式
        统一的错误输出样式

    Args:
        message: 错误信息

    Examples:
        >>> print_error("操作失败")
    """
    console = get_console()
    console.print(f"[red]✗[/red] {message}")


def print_warning(message: str) -> None:
    """打印警告提示

    【设计模式】外观模式
        统一的警告输出样式

    Args:
        message: 警告信息

    Examples:
        >>> print_warning("配置文件不存在")
    """
    console = get_console()
    console.print(f"[yellow]⚠[/yellow] {message}")


def print_panel(title: str, content: str, style: str = "blue") -> None:
    """打印面板

    【设计模式】外观模式
        封装 Panel 创建的复杂性

    Args:
        title: 面板标题
        content: 面板内容
        style: 边框样式颜色

    Examples:
        >>> print_panel("配置", "model: claude-sonnet-4")
    """
    console = get_console()
    console.print(Panel(content, title=title, border_style=style))
```

---

## 8.4 命令模式实战

### 命令模式结构

```
┌─────────────────────────────────────────────────────────────────┐
│                    命令模式组成                                  │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  ┌─────────────┐                                               │
│  │   Invoker   │  调用者 (Typer)                                │
│  │  (调用者)   │                                               │
│  └──────┬──────┘                                               │
│         │                                                      │
│         ▼                                                      │
│  ┌─────────────┐                                               │
│  │  Command    │  命令接口                                      │
│  │  (接口)     │                                               │
│  └──────┬──────┘                                               │
│         │                                                      │
│         ├──> run_command (具体命令 A)                           │
│         ├──> session_command (具体命令 B)                       │
│         └──> config_command (具体命令 C)                        │
│                   │                                             │
│                   ▼                                             │
│         ┌─────────────┐                                        │
│         │  Receiver   │  接收者 (Agent, SessionManager)         │
│         │  (接收者)   │                                        │
│         └─────────────┘                                        │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

### run_command 实现

```python
# client/cli/__init__.py

import asyncio
from typing import Optional
import typer

from genecode.core.agent.factory import AgentFactory
from genecode.session import get_session_manager


def run_command(
    message: Optional[str] = None,
    session: Optional[str] = None,
    agent: str = "build"
) -> None:
    """运行 GeneCode

    【设计模式】命令模式 (Command Pattern)
        将用户请求封装为命令对象，解耦调用者和接收者

    【执行流程】
        ╔═══════════════════════════════════════════════════════════════╗
        ║ 输入: message?, session?, agent                               ║
        ╠═════════════════════════════════════════════════════════════════╣
        ║ Step 1: 获取 SessionManager (单例模式)                        ║
        ║ Step 2: 确定会话 (恢复现有或创建新会话)                       ║
        ║ Step 3: 选择执行模式                                         ║
        ║   - 有 message: 单条消息模式                                  ║
        ║   - 无 message: 交互式 REPL 模式                             ║
        ║ Step 4: 执行并处理结果                                      ║
        ╚═════════════════════════════════════════════════════════════════╝

    【技术点】异步 I/O
        使用 asyncio 处理流式输出，避免阻塞

    Args:
        message: 用户消息（可选）。提供则进入单条消息模式
        session: 会话 ID（可选）。提供则恢复现有会话
        agent: 代理名称。默认 "build"

    Raises:
        ValueError: 无效的代理类型

    Examples:
        >>> # 交互式会话
        >>> run_command()
        >>>
        >>> # 单条消息
        >>> run_command(message="你好")
        >>>
        >>> # 使用特定代理
        >>> run_command(agent="plan", message="分析项目")

    See Also:
        - AgentFactory: 代理工厂，创建不同类型的代理
        - SessionManager: 会话管理器，管理会话生命周期
        - send_message: 发送单条消息的函数
        - repl_loop: 交互式循环函数
    """
    # Step 1: 获取单例
    manager = get_session_manager()

    # Step 2: 确定会话
    if session:
        # 恢复现有会话
        sess = manager.get_session(session)
        if not sess:
            print_error(f"会话不存在: {session}")
            raise typer.Exit(1)
    else:
        # 创建新会话
        sess = manager.create_session()

    # Step 3: 选择执行模式
    if message:
        # 单条消息模式
        asyncio.run(send_message(sess, agent, message))
    else:
        # 交互式模式
        asyncio.run(repl_loop(sess, agent))


async def send_message(session: Session, agent_name: str, message: str) -> None:
    """发送单条消息

    【设计模式】策略模式
        根据代理名称选择不同的执行策略

    【执行流程】
        ╔════════════════════════════════════════════════════════════╗
        ║ Step 1: 创建 Agent (工厂模式)                             ║
        ║ Step 2: 遍历响应流                                        ║
        ║   - text 块: 实时输出 Markdown                           ║
        ║   - tool_call 块: 显示并执行工具                        ║
        ║ Step 3: 输出完成提示                                      ║
        ╚════════════════════════════════════════════════════════════╝

    Args:
        session: 会话对象
        agent_name: 代理名称
        message: 用户消息

    See Also:
        - AgentFactory: 代理工厂
        - print_markdown: Markdown 输出函数
    """
    # Step 1: 创建 Agent
    agent = AgentFactory().create(agent_name)

    # Step 2: 流式处理响应
    async for chunk in agent.run(session.id, message):
        if chunk.type == "text":
            # 实时输出文本（流式）
            print_markdown(chunk.content, end="")
        elif chunk.type == "tool_call":
            # 显示工具调用
            print_info(f"\n调用工具: {chunk.tool_name}")
        elif chunk.type == "error":
            print_error(f"\n错误: {chunk.content}")

    # Step 3: 完成
    print_success("\n完成")
```

### session_command 实现

```python

def session_command(
    list_sessions: bool = False,
    delete: Optional[str] = None
) -> None:
    """会话管理命令

    【设计模式】命令模式
        封装会话管理操作

    【执行流程】
        ╔════════════════════════════════════════════════════════════╗
        ║ 操作: list?, delete?                                       ║
        ╠════════════════════════════════════════════════════════════╣
        ║ list=True → 列出所有会话                                   ║
        ║ delete=ID → 删除指定会话                                   ║
        ║ 无参数 → 显示帮助                                          ║
        ╚════════════════════════════════════════════════════════════╝

    Args:
        list_sessions: 是否列出会话
        delete: 要删除的会话 ID

    Examples:
        >>> session_command(list_sessions=True)
        >>> session_command(delete="abc-123")
    """
    manager = get_session_manager()

    if list_sessions:
        sessions = manager.list_sessions()
        if not sessions:
            print_info("没有活动会话")
            return

        print_markdown("## 活动会话\n")
        for s in sessions:
            created = s.created_at.strftime("%Y-%m-%d %H:%M")
            print_markdown(f"- **{s.id}** - {created}")

    elif delete:
        if manager.delete_session(delete):
            print_success(f"已删除会话: {delete}")
        else:
            print_error(f"会话不存在: {delete}")
            raise typer.Exit(1)

    else:
        print_info("使用 --list 列出会话，或 --delete <ID> 删除会话")
```

### config_command 实现

```python

def config_command(show: bool = False) -> None:
    """配置管理命令

    【设计模式】命令模式
        封装配置查询操作

    Args:
        show: 是否显示当前配置

    Examples:
        >>> config_command(show=True)
    """
    if not show:
        print_info("使用 --show 显示当前配置")
        return

    from genecode.config import get_config

    config = get_config()

    # 使用面板显示配置
    content = f"""
模型: {config.model}

提供商:
{chr(10).join(f'  - {k}: {v.get("api_key", "***")[:8]}...' for k, v in config.provider.items())}

权限:
  bash: {config.permission.get("bash", "allow")}
  write: {config.permission.get("write", {}).get("patterns", {})}
    """.strip()

    print_panel("当前配置", content)
```

---

## 8.5 外观模式实战

### 外观模式的价值

```
┌─────────────────────────────────────────────────────────────────┐
│               外观模式解决的问题                                 │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  问题：Rich Console API 复杂                                      │
│  ────────────────────────────────                               │
│  console.print(                                                │
│      Markdown(                                                │
│          content,                                              │
│          justify="left",                                       │
│          style=Style.combine(...)                               │
│      ),                                                        │
│      sep="\n"                                                  │
│  )                                                             │
│                                                                 │
│  解决：外观层简化                                               │
│  ──────────────────                                            │
│  print_markdown(content)  # 简单直接                            │
│                                                                 │
│  附加价值：                                                     │
│  • 统一输出样式                                                 │
│  • 集中管理样式                                                 │
│  • 易于修改主题                                                 │
│  • 支持切换底层库                                               │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

### 主入口外观

```python
def main() -> None:
    """主入口点

    【设计模式】外观模式
        隐藏所有复杂性，提供简单的入口点

    【执行流程】
        ╔════════════════════════════════════════════════════════════╗
        ║ Step 1: 初始化 Rich Console                               ║
        ║ Step 2: 设置全局异常处理                                  ║
        ║ Step 3: 启动 Typer 应用                                   ║
        ╚════════════════════════════════════════════════════════════╝

    【技术点】全局异常处理
        捕获所有异常，友好显示给用户

    Examples:
        直接作为入口点被调用：
        $ genecode run
    """
    # 初始化
    console = get_console()

    # 全局异常处理
    def handle_exception(exc: Exception) -> None:
        """处理未捕获的异常"""
        if isinstance(exc, typer.Exit):
            return  # Typer 正常退出
        console.print_exception()

    # 启动应用
    app()
```

---

## 8.6 流式输出处理

### 为什么需要流式输出？

```
┌─────────────────────────────────────────────────────────────────┐
│               流式 vs 非流式输出                                 │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  非流式输出（等待完整响应）                                       │
│  ─────────────────────────────────                               │
│  用户: "写一个快速排序"                                          │
│         [等待 10 秒...]                                         │
│  AI: 完整代码输出                                               │
│                                                                 │
│  流式输出（逐字显示）                                            │
│  ────────────────────────                                       │
│  用户: "写一个快速排序"                                          │
│  AI: def  [0.1s]                                               │
│      quick_sort( [0.2s]                                        │
│          arr: [0.3s]                                           │
│          List) -> ...                                          │
│                                                                 │
│  优势：                                                         │
│  • 更好的用户体验                                               │
│  • 及早发现错误                                                 │
│  • 感知更快                                                     │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

### 流式输出实现

```python
async def send_message(session: Session, agent_name: str, message: str) -> None:
    """发送消息（流式输出）

    【技术点】异步生成器
        使用 async for 遍历流式响应

    【技术点】非阻塞输出
        边接收边输出，不等待完整响应

    Args:
        session: 会话对象
        agent_name: 代理名称
        message: 用户消息
    """
    agent = AgentFactory().create(agent_name)

    # 【关键】使用 async for 遍历流式响应
    async for chunk in agent.run(session.id, message):
        if chunk.type == "text":
            # 【关键】end="" 保持流式效果
            print_markdown(chunk.content, end="")

        elif chunk.type == "tool_call":
            # 工具调用需要换行显示
            print_info(f"\n🔧 {chunk.tool_name}")

    # 流式输出完成后换行
    print()  # 添加最终换行
```

### REPL 循环实现

```python
async def repl_loop(session: Session, agent_name: str) -> None:
    """交互式 REPL 循环

    【技术点】REPL (Read-Eval-Print Loop)
        读取-求值-输出 循环

    【执行流程】
        ╔════════════════════════════════════════════════════════════╗
        ║                       持续循环                             ║
        ╠════════════════════════════════════════════════════════════╣
        ║ Step 1: 显示提示符 (genecode>)                           ║
        ║ Step 2: 读取用户输入                                      ║
        ║ Step 3: 检查退出命令 (exit/quit/q)                        ║
        ║ Step 4: 发送消息并流式输出                                ║
        ║ Step 5: 返回 Step 1                                       ║
        ╚════════════════════════════════════════════════════════════╝

    Args:
        session: 会话对象
        agent_name: 代理名称

    Note:
        支持的退出命令: exit, quit, q
    """
    from rich.prompt import Prompt

    console = get_console()

    while True:
        try:
            # Step 1: 显示提示符并读取输入
            user_input = Prompt.ask(
                "[bold blue]genecode[/bold blue]",
                console=console
            ).strip()

            # Step 2: 检查空输入
            if not user_input:
                continue

            # Step 3: 检查退出命令
            if user_input.lower() in ("exit", "quit", "q"):
                print_info("再见！")
                break

            # Step 4: 发送消息
            await send_message(session, agent_name, user_input)

        except KeyboardInterrupt:
            print_info("\n使用 exit/quit/q 退出")
        except EOFError:
            break
```

---

## 8.7 完整实现

### 项目结构

```
genecode/
└── client/
    └── cli/
        └── __init__.py         # 完整 CLI 实现
```

### 完整代码清单

```python
# ============================================================
# GeneCode CLI Client
# ============================================================
# 【设计模式】
#   - 命令模式 (Command Pattern): run/session/config 命令
#   - 外观模式 (Facade Pattern): print_* 函数, main()
#   - 单例模式 (Singleton Pattern): get_session_manager(), get_console()
#   - 工厂模式 (Factory Pattern): AgentFactory().create()
#
# 【技术点】
#   - Typer: 类型安全的 CLI 框架
#   - Rich: 终端美化库
#   - asyncio: 异步 I/O 和流式输出
#
# 【相关文件】
#   - genecode/core/agent/factory.py: AgentFactory
#   - genecode/session/: SessionManager
#   - genecode/config/: 配置管理
# ============================================================

from __future__ import annotations

import asyncio
from typing import Optional

import typer
from rich.console import Console
from rich.markdown import Markdown
from rich.panel import Panel
from rich.prompt import Prompt

# ============================================================
# 单例: 全局 Console
# ============================================================

_console: Optional[Console] = None

def get_console() -> Console:
    """获取全局 Console 实例"""
    global _console
    if _console is None:
        _console = Console()
    return _console


# ============================================================
# 外观模式: 输出工具
# ============================================================

def print_markdown(content: str, end: str = "\n") -> None:
    """打印 Markdown 内容"""
    get_console().print(Markdown(content), end=end)


def print_info(message: str) -> None:
    """打印信息提示"""
    get_console().print(f"[dim]ℹ[/dim] {message}")


def print_success(message: str) -> None:
    """打印成功提示"""
    get_console().print(f"[green]✓[/green] {message}")


def print_error(message: str) -> None:
    """打印错误提示"""
    get_console().print(f"[red]✗[/red] {message}")


def print_panel(title: str, content: str, style: str = "blue") -> None:
    """打印面板"""
    get_console().print(Panel(content, title=title, border_style=style))


# ============================================================
# 命令: run
# ============================================================

def run_command(
    message: Optional[str] = typer.Argument(None),
    session: Optional[str] = typer.Option(None, "--session", "-s"),
    agent: str = typer.Option("build", "--agent", "-a")
) -> None:
    """运行 GeneCode"""
    from genecode.session import get_session_manager
    from genecode.core.agent.factory import AgentFactory

    manager = get_session_manager()

    if session:
        sess = manager.get_session(session)
        if not sess:
            print_error(f"会话不存在: {session}")
            raise typer.Exit(1)
    else:
        sess = manager.create_session()

    if message:
        asyncio.run(send_message(sess, agent, message))
    else:
        asyncio.run(repl_loop(sess, agent))


async def send_message(session: Session, agent_name: str, message: str) -> None:
    """发送单条消息"""
    from genecode.core.agent.factory import AgentFactory

    agent = AgentFactory().create(agent_name)

    async for chunk in agent.run(session.id, message):
        if chunk.type == "text":
            print_markdown(chunk.content, end="")
        elif chunk.type == "tool_call":
            print_info(f"\n调用工具: {chunk.tool_name}")

    print()


async def repl_loop(session: Session, agent_name: str) -> None:
    """交互式 REPL 循环"""
    console = get_console()

    while True:
        try:
            user_input = Prompt.ask(
                "[bold blue]genecode[/bold blue]",
                console=console
            ).strip()

            if not user_input:
                continue

            if user_input.lower() in ("exit", "quit", "q"):
                print_info("再见！")
                break

            await send_message(session, agent_name, user_input)

        except KeyboardInterrupt:
            print_info("\n使用 exit/quit/q 退出")
        except EOFError:
            break


# ============================================================
# 命令: session
# ============================================================

def session_command(
    list_sessions: bool = typer.Option(False, "--list", "-l"),
    delete: Optional[str] = typer.Option(None, "--delete", "-d")
) -> None:
    """会话管理命令"""
    from genecode.session import get_session_manager

    manager = get_session_manager()

    if list_sessions:
        sessions = manager.list_sessions()
        if not sessions:
            print_info("没有活动会话")
            return

        print_markdown("## 活动会话\n")
        for s in sessions:
            created = s.created_at.strftime("%Y-%m-%d %H:%M")
            print_markdown(f"- **{s.id}** - {created}")

    elif delete:
        if manager.delete_session(delete):
            print_success(f"已删除会话: {delete}")
        else:
            print_error(f"会话不存在: {delete}")
            raise typer.Exit(1)

    else:
        print_info("使用 --list 列出会话，或 --delete <ID> 删除会话")


# ============================================================
# 命令: config
# ============================================================

def config_command(
    show: bool = typer.Option(False, "--show", "-s")
) -> None:
    """配置管理命令"""
    if not show:
        print_info("使用 --show 显示当前配置")
        return

    from genecode.config import get_config

    config = get_config()

    content = f"""
模型: {config.model}

提供商:
{chr(10).join(f'  - {k}' for k in config.provider.keys())}
    """.strip()

    print_panel("当前配置", content)


# ============================================================
# Typer 应用
# ============================================================

app = typer.Typer(
    name="genecode",
    help="GeneCode AI 编程代理"
)

app.command()(run_command)
app.command()(session_command)
app.command()(config_command)


# ============================================================
# 主入口
# ============================================================

def main() -> None:
    """主入口点"""
    app()


if __name__ == "__main__":
    main()
```

---

## 小结与思考

### 关键要点

1. **Typer** 提供类型安全的 CLI 框架
2. **Rich** 提供强大的终端美化能力
3. **命令模式** 解耦命令调用和执行
4. **外观模式** 简化复杂的子系统 API
5. **流式输出** 提供更好的用户体验

### 面试准备要点

- 命令模式的实现方式？
- 外观模式的应用场景？
- 如何处理流式输出？
- Typer 和 Rich 的优势？
- 单例模式在 CLI 中的应用？

---

## 试一试

### 运行命令
```sh
cd genecode

# 安装后运行 CLI
pip install -e .
genecode --help

# 交互式会话
genecode run

# 单条消息模式
genecode run "帮我列出当前目录的文件"

# 使用特定代理
genecode run -a plan "分析这个项目的结构"

# 会话管理
genecode session -l          # 列出会话
genecode session -d <id>     # 删除会话

# 查看配置
genecode config -s
```

### 示例 Prompt
1. `genecode run "你好，介绍一下你自己"`
2. `genecode run "用 Python 写一个斐波那契数列函数"`
3. `genecode run -a plan "设计一个用户认证系统"`

### 预期输出
```
$ genecode run "列出当前目录的文件"

🔍 正在处理...

当前目录包含以下文件:
- README.md
- pyproject.toml
- genecode/
- tests/
...

✓ 完成
```

### 验证方法
- [ ] `genecode --help` 显示帮助信息
- [ ] 交互式模式能正常对话
- [ ] 流式输出能看到逐字显示
- [ ] 会话管理命令正常工作

---

**[下一章：09. 面试题库](./07-interview-questions.md)** | **[返回: README](./README.md)**
