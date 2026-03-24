"""
============================================================
GeneCode - CLI 客户端
============================================================

【模块说明】
    GeneCode 的命令行界面客户端，提供交互式会话和单条消息功能

【架构说明】
    ╔═══════════════════════════════════════════════════════════════════╗
    ║                      CLI 客户端架构                               ║
    ╠═══════════════════════════════════════════════════════════════════╣
    ║                                                                 ║
    ║   用户输入                                                        ║
    ║      │                                                           ║
    ║      ▼                                                           ║
    ║   ┌─────────────────────────────────────┐                       ║
    ║   │      Typer 命令解析器                │                       ║
    ║   │  (run/prompt/session/config)        │                       ║
    ║   └──────────────┬──────────────────────┘                       ║
    ║                  │                                               ║
    ║      ┌───────────┴───────────┐                                 ║
    ║      ▼                       ▼                                 ║
    ║   ┌─────────┐           ┌─────────────┐                        ║
    ║   │ 业务逻辑 │           │  输出渲染    │                        ║
    ║   │         │           │  (Rich)     │                        ║
    ║   └────┬────┘           └─────────────┘                        ║
    ║        │                                                         ║
    ║        ▼                                                         ║
    ║   ┌─────────────────────────────────────────┐                   ║
    ║   │            核心层                       │                   ║
    ║   │  ┌─────────┐  ┌──────────┐  ┌────────┐ │                   ║
    ║   │  │ Session │  │  Agent   │  │ Config │ │                   ║
    ║   │  │ Manager │  │ Factory  │  │        │ │                   ║
    ║   │  └─────────┘  └──────────┘  └────────┘ │                   ║
    ║   └─────────────────────────────────────────┘                   ║
    ║                                                                 ║
    ╚═══════════════════════════════════════════════════════════════════╝

【设计模式】
    - 命令模式 (Command Pattern): Typer 命令封装用户请求
    - 单例模式 (Singleton Pattern): get_session_manager() 全局唯一实例
    - 工厂模式 (Factory Pattern): AgentFactory().create() 创建代理
    - 策略模式 (Strategy Pattern): 不同代理有不同的执行策略
    - 外观模式 (Facade Pattern): print_* 函数封装输出复杂性

【技术点】
    - 异步 I/O: asyncio 处理流式输出，避免阻塞
    - 惰性求值: Optional[T] 处理可选参数
    - 上下文管理: Rich Console 管理终端状态
    - 流式处理: async for 迭代器处理 LLM 响应流
    - 装饰器模式: typer.Option/Argument 装饰参数
    - 回调函数: 内嵌函数作为命令处理器

【功能】
    - 启动交互式会话 (REPL)
    - 发送单条消息
    - 管理会话（列表、删除）
    - 查看配置

【依赖】
    - Typer >= 0.9.0: CLI 框架，类型安全的命令行解析
    - Rich >= 13.0.0: 终端美化，支持 Markdown 和颜色
    - asyncio: Python 异步 I/O 库

【使用方式】
    # 交互式会话
    $ genecode run

    # 单条消息
    $ genecode run "帮我写一个函数"

    # 恢复会话
    $ genecode run -s <session-id>

    # 列出会话
    $ genecode session -l

【相关文件】
    - 核心代理: genecode/core/agent/__init__.py
    - 会话管理: genecode/session/__init__.py
    - 配置管理: genecode/config/__init__.py
    - 工具系统: genecode/core/tool/__init__.py
    - 权限引擎: genecode/permission/__init__.py
"""

import asyncio
from typing import Optional
from pathlib import Path
import sys

# ============================================================
# 依赖导入 (Dependency Import)
# ============================================================
# 【技术点】惰性导入
#   使用 try/except 处理可选依赖，提供友好的错误提示

try:
    import typer
    from rich.console import Console
    from rich.markdown import Markdown
    from rich.prompt import Prompt
    has_deps = True
except ImportError:
    has_deps = False
    typer = None

from genecode.core import AgentFactory
from genecode.session import Message, get_session_manager
from genecode.config import get_config


# ============================================================
# Rich Console (Rich 终端)
# ============================================================
# 【设计模式】单例模式 (Singleton Pattern)
#   全局共享一个 Console 实例，统一管理终端输出状态

if has_deps:
    console = Console()
else:
    console = None


# ============================================================
# 输出工具函数 (Output Utilities)
# ============================================================
# 【设计模式】外观模式 (Facade Pattern)
#   提供统一的输出接口，隐藏 Rich Console 的复杂性


def print_markdown(text: str) -> None:
    """打印 Markdown 格式的文本

    【技术点】Rich Markdown 渲染
        Rich 库支持渲染 Markdown 格式，包括：
        - 标题 (# ## ###)
        - 列表 (- * 1.)
        - 代码块 (``` 或    )
        - 链接 ([text](url))
        - 粗体斜体 (**bold** *italic*)

    Args:
        text: Markdown 格式的文本

    Examples:
        >>> print_markdown("# 标题\\n\\n- 列表项1\\n- 列表项2")
    """
    if console:
        console.print(Markdown(text))
    else:
        print(text)


def print_info(text: str) -> None:
    """打印信息（蓝色）

    【技术点】Rich 标签语法
        [color]文本[/color] 使用 Rich 的标签语法设置颜色
        支持颜色: red, green, blue, yellow, cyan, magenta, white
        支持样式: bold, dim, italic, underline, blink, reverse

    Args:
        text: 信息文本

    Examples:
        >>> print_info("正在处理...")
        [blue]正在处理...[/blue]
    """
    if console:
        console.print(f"[blue]{text}[/blue]")
    else:
        print(f"[INFO] {text}")


def print_success(text: str) -> None:
    """打印成功信息（绿色）

    Args:
        text: 信息文本

    Examples:
        >>> print_success("操作成功")
        ✓ 操作成功
    """
    if console:
        console.print(f"[green]✓ {text}[/green]")
    else:
        print(f"[OK] {text}")


def print_error(text: str) -> None:
    """打印错误信息（红色）

    Args:
        text: 错误文本

    Examples:
        >>> print_error("操作失败")
        ✗ 操作失败
    """
    if console:
        console.print(f"[red]✗ {text}[/red]")
    else:
        print(f"[ERROR] {text}")


# ============================================================
# Typer 应用 (Typer App)
# ============================================================
# 【技术点】Typer 应用初始化
#   Typer 是一个基于类型的命令行界面库，自动生成帮助信息

if has_deps:
    app = typer.Typer(
        name="genecode",
        help="GeneCode AI 编程代理",
        add_completion=False
    )
else:
    app = None


# ============================================================
# 命令: 运行 (run)
# ============================================================

def run_command(
    message: Optional[str] = typer.Argument(None),
    session: Optional[str] = typer.Option(None, "--session", "-s", help="恢复指定会话"),
    agent: str = typer.Option("build", "--agent", "-a", help="使用的代理")
) -> None:
    """运行 GeneCode

    【设计模式】命令模式 (Command Pattern)
        将用户请求封装为命令对象，支持：
        - 参数验证
        - 帮助生成
        - 类型检查

    【执行流程】
        ╔═══════════════════════════════════════════════════════════════════╗
        ║ 输入: message?, session?, agent                                  ║
        ╠═══════════════════════════════════════════════════════════════════╣
        ║ Step 1: 获取 SessionManager (单例)                               ║
        ║   → session_manager = get_session_manager()                      ║
        ╠═══════════════════════════════════════════════════════════════════╣
        ║ Step 2: 确定会话                                                ║
        ║   if session:                                                    ║
        ║     → 恢复现有会话                                              ║
        ║     → get_session(session_id)                                   ║
        ║   else:                                                         ║
        ║     → 创建新会话                                                ║
        ║     → create_session(project_path, agent_name)                  ║
        ╠═══════════════════════════════════════════════════════════════════╣
        ║ Step 3: 选择执行模式                                            ║
        ║   if message:                                                   ║
        ║     → 单条消息模式                                              ║
        ║     → send_message() → 返回                                     ║
        ║   else:                                                         ║
        ║     → 交互式模式 (REPL)                                         ║
        ╠═══════════════════════════════════════════════════════════════════╣
        ║ Step 4: REPL 循环 (交互式模式)                                  ║
        ║   while True:                                                   ║
        ║     → 读取用户输入 (Prompt.ask 或 input)                        ║
        ║     → 检查退出命令 (exit/quit/q)                                ║
        ║     → 检查帮助命令 (help)                                       ║
        ║     → send_message()                                            ║
        ╚═══════════════════════════════════════════════════════════════════╝

    【技术点】异步 I/O
        使用 asyncio 处理流式输出，避免阻塞：
        - asyncio.run(run_async()) 运行异步函数
        - async for 迭代流式响应
        - await 调用异步方法

    Args:
        message: 用户消息（可选）。提供则进入单条消息模式，完成后退出
        session: 会话 ID（可选）。提供则恢复现有会话，否则创建新会话
        agent: 代理名称。默认 "build"，可选:
            - "build": 完全访问权限的开发代理
            - "plan": 只读规划代理
            - "explore": 快速探索代理
            - "debug": 调试专用代理
            - "general": 多步骤任务代理

    Raises:
        Exception: 执行过程中的错误会被捕获并显示

    Examples:
        >>> # 交互式会话（默认）
        >>> genecode run
        创建会话: abc-123-def
        工作目录: /home/user/project
        代理: build
        [bold blue]You[/bold blue] 你好

        >>> # 单条消息模式
        >>> genecode run "帮我写一个函数"
        创建会话: abc-123-def
        [bold cyan]You:[/bold cyan] 帮我写一个函数
        [bold green]AI:[/bold green] 好的，我来帮你写...

        >>> # 恢复现有会话
        >>> genecode run -s abc-123-def
        恢复会话: abc-123-def
        [bold blue]You[/bold blue] 继续之前的工作

        >>> # 使用不同代理
        >>> genecode run -a plan "分析这个项目的架构"
        创建会话: def-456-ghi
        代理: plan

    See Also:
        - AgentFactory: 代理工厂，创建不同类型的代理
        - SessionManager: 会话管理器，管理会话生命周期
        - send_message: 发送消息并获取响应
    """
    async def run_async():
        """异步执行逻辑

        【技术点】内联异步函数
            将异步逻辑封装在内层，外层函数保持同步签名
            这样做的好处：
            1. 命令处理器保持同步签名（Typer 要求）
            2. 内部可以使用 await 调用异步方法
            3. 通过 asyncio.run() 桥接同步和异步

        【技术点】nonlocal 声明
            使用 nonlocal 关键字引用外层函数的变量：
            - session: 需要在内层函数中读取和修改
            - 避免 UnboundLocalError

        【执行流程】
            1. 获取/创建会话
            2. 单条消息或交互式模式
            3. 处理用户输入和异常
        """
        nonlocal session
        try:
            # ========================================================
            # Step 1: 获取会话管理器 (单例模式)
            # ========================================================
            session_manager = get_session_manager()

            # ========================================================
            # Step 2: 确定会话
            # ========================================================
            if session:
                # 恢复现有会话
                s = session_manager.get_session(session)
                if not s:
                    print_error(f"会话不存在: {session}")
                    return
                current_session = s
            else:
                # 创建新会话
                config = get_config()
                cwd = Path.cwd()
                current_session = session_manager.create_session(
                    project_path=str(cwd),
                    agent_name=agent
                )
                session = current_session.id
                print_info(f"创建会话: {session}")
                print_info(f"工作目录: {cwd}")
                print_info(f"代理: {agent}")
                print()

            # ========================================================
            # Step 3: 执行模式选择
            # ========================================================
            # 单条消息模式
            if message:
                await send_message(current_session, message)
                return

            # 交互式会话模式
            print_info("交互式会话已启动，输入 'exit' 退出")
            print_info("输入 'help' 查看帮助")
            print()

            # ========================================================
            # Step 4: REPL 循环
            # ========================================================
            # 【技术点】REPL (Read-Eval-Print Loop)
            #   交互式解释器的基本模式：
            #   - Read: 读取用户输入
            #   - Eval: 执行逻辑
            #   - Print: 输出结果
            #   - Loop: 重复循环

            while True:
                try:
                    # 读取用户输入
                    if console:
                        # 【技术点】Rich Prompt
                        #   Prompt.ask() 提供交互式输入提示
                        user_input = Prompt.ask(
                            "[bold blue]You[/bold blue]",
                            default="",
                            show_default=False
                        )
                    else:
                        user_input = input("You: ")

                    # 检查退出命令
                    if user_input.lower() in ("exit", "quit", "q"):
                        print_info("会话结束")
                        break

                    # 检查帮助命令
                    if user_input.lower() == "help":
                        show_help()
                        continue

                    # 发送消息
                    if user_input.strip():
                        await send_message(current_session, user_input)

                except KeyboardInterrupt:
                    # 【技术点】键盘中断处理
                    #   Ctrl+C 触发 KeyboardInterrupt，优雅退出
                    print()
                    print_info("会话结束（Ctrl+C）")
                    break
                except EOFError:
                    # 【技术点】EOF 处理
                    #   输入流结束（如 Ctrl+D），正常退出
                    print()
                    break

        except Exception as e:
            print_error(f"执行失败: {str(e)}")
            raise

    # 运行异步函数
    asyncio.run(run_async())


async def send_message(session, message: str) -> None:
    """发送消息并获取响应

    【设计模式】策略模式 (Strategy Pattern)
        根据不同的 Chunk 类型采用不同的处理策略：
        - text: 直接输出
        - tool_call: 显示工具调用
        - tool_result: 显示工具结果

    【执行流程】
        ╔═══════════════════════════════════════════════════════════════════╗
        ║ 输入: session, message                                           ║
        ╠═══════════════════════════════════════════════════════════════════╣
        ║ Step 1: 创建代理                                                ║
        ║   → agent = AgentFactory().create(session.agent_name)           ║
        ╠═══════════════════════════════════════════════════════════════════╣
        ║ Step 2: 运行代理 (流式)                                         ║
        ║   → async for chunk in agent.run(session.id, message)          ║
        ╠═══════════════════════════════════════════════════════════════════╣
        ║ Step 3: 处理响应块 (流式处理)                                    ║
        ║   if chunk.type == "text":                                      ║
        ║     → 直接输出到终端                                            ║
        ║   elif chunk.type == "tool_call":                               ║
        ║     → 显示工具调用 (黄色)                                        ║
        ║   elif chunk.type == "tool_result":                             ║
        ║     → 显示工具结果 (暗色)                                        ║
        ╚═══════════════════════════════════════════════════════════════════╝

    【技术点】流式处理 (Streaming)
        使用 async for 迭代器逐块处理 LLM 响应：
        - 非阻塞：不需要等待完整响应
        - 实时反馈：用户看到逐步生成的响应
        - 内存效率：不需要存储完整响应

    Args:
        session: 会话对象，包含会话 ID 和代理信息
        message: 用户消息内容

    Raises:
        Exception: 发送或接收过程中的错误

    Examples:
        >>> session = session_manager.create_session("/tmp", "build")
        >>> await send_message(session, "你好")
        [bold cyan]You:[/bold cyan] 你好
        [bold green]AI:[/bold green] 你好！我是 GeneCode AI 编程助手...

        >>> # 带工具调用的示例
        >>> await send_message(session, "读取 README.md")
        [bold cyan]You:[/bold cyan] 读取 README.md
        [bold green]AI:[/bold green]
        [yellow dim]▶ 使用工具: read[/yellow dim]
        [dim]README.md 的内容...[/dim]
        好的，我已读取 README.md...

    See Also:
        - Agent.run(): 代理运行方法，返回异步迭代器
        - Chunk: 响应块类型定义 (text/tool_call/tool_result)
        - print_info/print_error: 输出工具函数
    """
    try:
        # 打印用户消息
        if console:
            console.print(f"[bold cyan]You:[/bold cyan] {message}")
        else:
            print(f"You: {message}")

        # 创建代理（工厂模式）
        agent = AgentFactory().create(session.agent_name)

        # 运行代理
        print()
        if console:
            console.print("[bold green]AI:[/bold green]")
        else:
            print("AI:")

        # 流式处理响应
        full_response = ""
        async for chunk in agent.run(session.id, message):
            if chunk.type == "text":
                # 文本块：直接输出
                content = chunk.content
                full_response += content
                if console:
                    # 【技术点】流式输出
                    #   end="" 避免换行，实现逐字输出效果
                    console.print(content, end="")
                else:
                    print(content, end="")

            elif chunk.type == "tool_call":
                # 工具调用可视化
                if console:
                    console.print(f"\n[yellow dim]▶ 使用工具: {chunk.tool_name}[/yellow dim]")
                else:
                    print(f"\n[工具: {chunk.tool_name}]")

            elif chunk.type == "tool_result":
                # 工具结果
                if console:
                    console.print(f"[dim]{chunk.content}[/dim]")
                else:
                    print(f"[结果: {chunk.content}]")

        # 确保输出后有换行
        print()

    except Exception as e:
        print_error(f"错误: {str(e)}")


# ============================================================
# 命令: 会话管理 (session)
# ============================================================

def session_command(
    list_sessions: bool = typer.Option(False, "--list", "-l", help="列出所有会话"),
    delete: Optional[str] = typer.Option(None, "--delete", "-d", help="删除指定会话")
) -> None:
    """会话管理

    【功能】列出或删除会话

    【执行流程】
        ╔═══════════════════════════════════════════════════════════════════╗
        ║ if list_sessions:                                               ║
        ║   → list_sessions = session_manager.list_sessions()             ║
        ║   → 遍历显示每个会话信息                                        ║
        ║ elif delete:                                                    ║
        ║   → success = session_manager.delete_session(delete)            ║
        ║   → 显示成功或失败信息                                          ║
        ╚═══════════════════════════════════════════════════════════════════╝

    Args:
        list_sessions: 是否列出会话。使用 -l 或 --list 参数
        delete: 要删除的会话 ID。使用 -d 或 --delete 参数

    Examples:
        >>> # 列出所有会话
        >>> genecode session -l
        会话列表:
          • abc-123-def... build @ /home/user/project
            消息数: 5
            创建时间: 2025-02-01 12:00:00

        >>> # 删除指定会话
        >>> genecode session -d abc-123-def
        ✓ 已删除会话: abc-123-def

        >>> # 删除不存在的会话
        >>> genecode session -d fake-id
        ✗ 会话不存在: fake-id

    See Also:
        - SessionManager.list_sessions(): 获取所有会话
        - SessionManager.delete_session(): 删除指定会话
    """
    session_manager = get_session_manager()

    if list_sessions:
        sessions = session_manager.list_sessions()
        if not sessions:
            print_info("没有会话")
            return

        print()
        if console:
            console.print("[bold]会话列表:[/bold]")
        else:
            print("会话列表:")
        print()

        for s in sessions:
            if console:
                console.print(
                    f"  • [cyan]{s.id[:12]}...[/cyan] "
                    f"{s.agent_name} @ {s.project_path}"
                )
            else:
                print(f"  • {s.id[:12]}... {s.agent_name} @ {s.project_path}")
            print(f"    消息数: {len(s.messages)}")
            print(f"    创建时间: {s.created_at}")
            print()

    elif delete:
        success = session_manager.delete_session(delete)
        if success:
            print_success(f"已删除会话: {delete}")
        else:
            print_error(f"会话不存在: {delete}")


# ============================================================
# 命令: 配置 (config)
# ============================================================

def config_command(
    show: bool = typer.Option(False, "--show", "-s", help="显示当前配置")
) -> None:
    """配置管理

    【功能】显示当前配置

    Args:
        show: 是否显示配置。使用 -s 或 --show 参数

    Examples:
        >>> genecode config -s
        当前配置:
          模型: anthropic/claude-sonnet-4
          默认代理: build
          提供商: anthropic

        权限配置:
          bash: ask
          write: {'patterns': {'*.env': 'ask', '*': 'allow'}}

    See Also:
        - Config: 配置模型定义
        - get_config(): 获取配置对象
    """
    if show:
        config = get_config()

        print()
        if console:
            console.print("[bold]当前配置:[/bold]")
        else:
            print("当前配置:")
        print()

        print(f"  模型: {config.model}")
        print(f"  默认代理: {config.default_agent}")
        print(f"  提供商: {', '.join(config.provider.keys())}")
        print()

        # 权限配置
        if console:
            console.print("[bold]权限配置:[/bold]")
        else:
            print("权限配置:")
        print()
        for perm, value in config.permission.items():
            print(f"  {perm}: {value}")
        print()


# ============================================================
# 帮助信息 (Help)
# ============================================================

def show_help() -> None:
    """显示帮助信息

    【功能】显示交互式会话中可用的命令

    Examples:
        >>> show_help()
        ## 可用命令
        ### 交互式命令
        - `exit` / `quit` / `q` - 退出会话
        - `help` - 显示此帮助信息
    """
    print()
    print_markdown("""
## 可用命令

### 交互式命令
- `exit` / `quit` / `q` - 退出会话
- `help` - 显示此帮助信息

### CLI 命令
```bash
# 启动交互式会话
genecode run

# 发送单条消息
genecode run "你好"

# 恢复会话
genecode run -s <session-id>

# 指定代理
genecode run -a plan "分析项目"

# 列出会话
genecode session -l

# 删除会话
genecode session -d <session-id>

# 查看配置
genecode config -s
```
    """)


# ============================================================
# 主函数 (Main Entry)
# ============================================================

def main():
    """主入口函数

    【设计模式】外观模式 (Facade Pattern)
        提供统一的入口点，隐藏内部复杂性

    【执行流程】
        ╔═══════════════════════════════════════════════════════════════════╗
        ║ if not has_deps:                                                 ║
        ║   → 显示错误信息                                                 ║
        ║   → 显示安装提示                                                 ║
        ║   → sys.exit(1)                                                  ║
        ║ else:                                                           ║
        ║   → app() 运行 Typer 应用                                        ║
        ╚═══════════════════════════════════════════════════════════════════╝

    Raises:
        SystemExit: 依赖缺失时退出码为 1

    Examples:
        >>> main()  # 正常运行
        >>> main()  # 依赖缺失时
        错误: 缺少必要的依赖包
        请安装以下依赖:
          pip install typer rich
    """
    # 【调试日志配置】支持通过环境变量启用调试输出
    # 使用方式: GENECODE_DEBUG=1 genecode run
    # 或者: GENECODE_LOG_LEVEL=DEBUG genecode run
    import logging
    import os

    log_level = os.environ.get("GENECODE_LOG_LEVEL", "WARNING")
    if os.environ.get("GENECODE_DEBUG"):
        log_level = "DEBUG"

    logging.basicConfig(
        level=getattr(logging, log_level.upper(), logging.WARNING),
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        force=True,  # 强制重新配置
    )

    logger = logging.getLogger("genecode")
    logger.setLevel(getattr(logging, log_level.upper(), logging.WARNING))

    if not has_deps:
        print("错误: 缺少必要的依赖包")
        print()
        print("请安装以下依赖:")
        print("  pip install typer rich")
        print()
        print("或使用:")
        print("  pip install -e .")
        sys.exit(1)

    # 运行 Typer 应用
    app()


# ============================================================
# 注册命令 (Register Commands)
# ============================================================
# 【注意】模块加载时注册
#   必须在模块加载时注册命令，而不是在 __main__ 中
#   因为入口点调用时 __name__ 是模块名，不是 "__main__"
#
# 【技术点】装饰器模式
#   app.command() 是一个装饰器，将函数注册为命令
#   app.command("name")(func) 等价于 @app.command("name")

if app:
    # 注册命令，run 也注册为 prompt 以支持两种调用方式
    app.command("run")(run_command)
    app.command("prompt")(run_command)  # prompt 是 run 的别名
    app.command("session")(session_command)
    app.command("config")(config_command)


# ============================================================
# 模块入口 (Module Entry)
# ============================================================

if __name__ == "__main__":
    main()
