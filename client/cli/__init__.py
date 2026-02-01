"""
============================================================
GeneCode - CLI 客户端
============================================================

【模块说明】
    GeneCode 的命令行界面客户端

【功能】
    - 启动交互式会话
    - 发送单条消息
    - 管理会话

【依赖】
    - Typer: CLI 框架
    - Rich: 终端美化
    - Questionary: 交互式输入

【使用方式】
    $ genecode                    # 启动交互式会话
    $ genecode prompt "你好"       # 发送单条消息
    $ genecode session list        # 列出会话

【相关文件】
    - 核心逻辑: genecode/core/
    - 配置: genecode/config/
"""

import asyncio
from typing import Optional
from pathlib import Path
import sys

# 尝试导入依赖，如果未安装则提示
try:
    import typer
    from rich.console import Console
    from rich.markdown import Markdown
    from rich.prompt import Prompt
    has_deps = True
except ImportError:
    has_deps = False
    typer = None

from genecode.core import AgentFactory, get_session_manager
from genecode.session import Message
from genecode.config import get_config


# ============================================================
# Rich Console (Rich 终端)
# ============================================================

if has_deps:
    console = Console()
else:
    console = None


def print_markdown(text: str) -> None:
    """打印 Markdown 格式的文本

    【功能】使用 Rich 渲染 Markdown

    Args:
        text: Markdown 文本
    """
    if console:
        console.print(Markdown(text))
    else:
        print(text)


def print_info(text: str) -> None:
    """打印信息

    Args:
        text: 信息文本
    """
    if console:
        console.print(f"[blue]{text}[/blue]")
    else:
        print(f"[INFO] {text}")


def print_success(text: str) -> None:
    """打印成功信息

    Args:
        text: 信息文本
    """
    if console:
        console.print(f"[green]✓ {text}[/green]")
    else:
        print(f"[OK] {text}")


def print_error(text: str) -> None:
    """打印错误信息

    Args:
        text: 信息文本
    """
    if console:
        console.print(f"[red]✗ {text}[/red]")
    else:
        print(f"[ERROR] {text}")


# ============================================================
# Typer 应用 (Typer App)
# ============================================================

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

    【功能】启动交互式会话或发送单条消息

    Args:
        message: 用户消息（可选）
        session: 会话 ID（可选）
        agent: 代理名称

    Examples:
        $ genecode                     # 交互式会话
        $ genecode "你好"              # 单条消息
        $ genecode -s abc-123          # 恢复会话
    """
    async def run_async():
        try:
            # 获取会话管理器
            session_manager = get_session_manager()

            # 确定会话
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

            # 单条消息模式
            if message:
                await send_message(current_session, message)
                return

            # 交互式会话模式
            print_info("交互式会话已启动，输入 'exit' 退出")
            print_info("输入 'help' 查看帮助")
            print()

            while True:
                try:
                    # 读取用户输入
                    if console:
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
                    print()
                    print_info("会话结束（Ctrl+C）")
                    break
                except EOFError:
                    print()
                    break

        except Exception as e:
            print_error(f"执行失败: {str(e)}")
            raise


async def send_message(session, message: str) -> None:
    """发送消息并获取响应

    Args:
        session: 会话对象
        message: 用户消息
    """
    try:
        # 打印用户消息
        if console:
            console.print(f"[bold cyan]You:[/bold cyan] {message}")
        else:
            print(f"You: {message}")

        # 创建代理
        agent = AgentFactory().create(session.agent_name)

        # 运行代理
        print()
        if console:
            console.print("[bold green]AI:[/bold green]")
        else:
            print("AI:")

        full_response = ""
        async for chunk in agent.run(session.id, message):
            if chunk.type == "text":
                content = chunk.content
                full_response += content
                if console:
                    console.print(content, end="")
                else:
                    print(content, end="")
        else:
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

    Args:
        list_sessions: 是否列出会话
        delete: 要删除的会话 ID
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

    Args:
        show: 是否显示配置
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
    """显示帮助信息"""
    print()
    print_markdown("""
## 可用命令

### 交互式命令
- `exit` / `quit` / `q` - 退出会话
- `help` - 显示此帮助信息

### CLI 命令
```bash
# 启动交互式会话
genecode

# 发送单条消息
genecode "你好"

# 恢复会话
genecode -s <session-id>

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
    """主入口函数"""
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


if __name__ == "__main__":
    # 注册命令
    if app:
        app.command()(run_command)
        app.command()(session_command)
        app.command()(config_command)

    main()
