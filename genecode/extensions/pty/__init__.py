"""
============================================================
PTY 支持模块 (PTY Support Module)
============================================================

【模块说明】
    伪终端 (Pseudo-Terminal) 支持模块
    用于执行交互式命令（vim, git rebase -i 等）

【架构说明】
    ╔═══════════════════════════════════════════════════════════════════╗
    ║                        PTY 架构                                   ║
    ╠═══════════════════════════════════════════════════════════════════╣
    ║                                                                 ║
    ║   ┌─────────┐                                                    ║
    ║   │  Agent  │                                                    ║
    ║   └────┬────┘                                                    ║
    ║        │ execute_interactive("vim file.py")                        ║
    ║        ▼                                                       ║
    ║   ┌─────────────────────────────────────┐                       ║
    ║   │        PTYManager                  │                       ║
    ║   │  ┌─────────────────────────────┐   │                       ║
    ║   │  │ sessions: Dict[str, PTYSession│                       ║
    ║   │  └─────────────────────────────┘   │                       ║
    ║   └──────────────┬────────────────────┘                       ║
    ║                  │ create_session(session_id, command)          ║
    ║                  ▼                                               ║
    ║   ┌─────────────────────────────────────┐                       ║
    ║   │        PTYSession                  │                       ║
    ║   │  ┌─────────────────────────────┐   │                       ║
    ║   │  │ process: ptyprocess         │   │                       ║
    ║   │  │ ├─ master (主设备)          │   │                       ║
    ║   │  │ └─ slave  (从设备/进程终端) │   │                       ║
    ║   │  └─────────────────────────────┘   │                       ║
    ║   └──────────────┬────────────────────┘                       ║
    ║                  │ ptyprocess                                   ║
    ║                  ▼                                               ║
    ║   ┌─────────────────────────────────────┐                       ║
    ║   │      子进程 (vim/git/等)            │                       ║
    ║   │      以 PTY 为终端                  │                       ║
    ║   └─────────────────────────────────────┘                       ║
    ║                                                                 ║
    ╚═══════════════════════════════════════════════════════════════════╝

【设计模式】
    - 外观模式: PTYManager 简化 PTY 会话管理
    - 模板方法模式: PTYSession 定义会话生命周期

【技术点】伪终端 (Pseudo-Terminal)
    PTY 是一对虚拟设备：
    - 主设备: 应用程序读写
    - 从设备: 子进程将其作为终端

    【为什么需要 PTY】
        某些命令（如 vim, git rebase -i）需要真正的终端环境。
        普通的管道无法提供这些功能。

【功能】
    - 启动带 PTY 的子进程
    - 流式读取输出
    - 写入输入
    - 管理多个 PTY 会话

【使用示例】
    >>> from genecode.extensions.pty import get_pty_manager
    >>>
    >>> manager = get_pty_manager()
    >>>
    >>> # 创建会话
    >>> session = await manager.create_session("vim-session", "vim main.py")
    >>>
    >>> # 读取输出
    >>> async for chunk in session.read_output():
    ...     print(chunk, end="")
    ...     if "VIM" in chunk:
    ...         break
    >>>
    >>> # 写入命令
    >>> session.write_input(":q\\n")
    >>>
    >>> # 关闭会话
    >>> await manager.close_session("vim-session")

【依赖】
    - ptyprocess >= 0.7.0
    - 安装: pip install ptyprocess

【相关文件】
    - PTYSession: genecode/extensions/pty/session.py
    - PTYManager: genecode/extensions/pty/manager.py
    - 单元测试: tests/extensions/test_pty.py
"""

from __future__ import annotations

__all__ = [
    # 管理器
    "PTYManager",
    "get_pty_manager",
    # 会话
    "PTYSession",
    "PTYCommand",
    # 状态
    "PTY_AVAILABLE",
]


# 延迟导入实现
def get_pty_manager():
    """获取 PTY 管理器实例（单例）

    Returns:
        PTYManager: PTY 管理器实例

    Examples:
        >>> from genecode.extensions.pty import get_pty_manager
        >>> manager = get_pty_manager()
    """
    from genecode.extensions.pty.manager import PTYManager

    return PTYManager.get_instance()


def __getattr__(name: str):
    """延迟导入实现"""
    if name in ("PTYManager", "get_pty_manager"):
        from genecode.extensions.pty.manager import PTYManager

        if name == "PTYManager":
            return PTYManager
        return lambda: PTYManager.get_instance()
    elif name == "PTYSession":
        from genecode.extensions.pty.session import PTYSession

        return PTYSession
    elif name == "PTYCommand":
        from genecode.extensions.pty.session import PTYCommand

        return PTYCommand
    elif name == "PTY_AVAILABLE":
        from genecode.extensions.pty.session import PTY_AVAILABLE

        return PTY_AVAILABLE
    else:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
