"""
============================================================
扩展模块 (Extensions Module)
============================================================

【模块说明】
    GeneCode 扩展功能模块
    包含 LSP、MCP、PTY 等高级扩展

【架构说明】
    ╔═══════════════════════════════════════════════════════════════════╗
    ║                        扩展模块架构                                 ║
    ╠═══════════════════════════════════════════════════════════════════╣
    ║                                                                 ║
    ║   ┌─────────────────────────────────────────────────────────┐   ║
    ║   │                  Extensions Module                      │   ║
    ║   │  ┌─────────────────────────────────────────────────┐   │   ║
    ║   │  │ lsp/          LSP 集成 (Sprint 1)                │   │   ║
    ║   │  │  - protocol.py  协议定义                          │   │   ║
    ║   │  │  - client.py    客户端基类                        │   │   ║
    ║   │  │  - manager.py   管理器                            │   │   ║
    ║   │  │  - python.py    Python 实现                       │   │   ║
    ║   │  └─────────────────────────────────────────────────┘   │   ║
    ║   │  ┌─────────────────────────────────────────────────┐   │   ║
    ║   │  │ mcp/          MCP 集成 (Sprint 2)                │   │   ║
    ║   │  │  - transport.py 传输层                            │   │   ║
    ║   │  │  - client.py    客户端                            │   │   ║
    ║   │  │  - server.py    服务器                            │   │   ║
    ║   │  │  - manager.py   管理器                            │   │   ║
    ║   │  └─────────────────────────────────────────────────┘   │   ║
    ║   │  ┌─────────────────────────────────────────────────┐   │   ║
    ║   │  │ pty/          PTY 支持 (Sprint 3)                │   │   ║
    ║   │  │  - session.py   会话封装                          │   │   ║
    ║   │  │  - manager.py   管理器                            │   │   ║
    ║   │  └─────────────────────────────────────────────────┘   │   ║
    ║   └─────────────────────────────────────────────────────────┘   ║
    ║                                                                 ║
    ╚═══════════════════════════════════════════════════════════════════╝

【设计模式】
    - 单例模式: 各 Manager 类
    - 工厂模式: 根据类型创建客户端
    - 策略模式: 不同传输层/客户端实现
    - 模板方法模式: 客户端基类定义流程

【技术点】
    - LSP: Language Server Protocol (代码智能)
    - MCP: Model Context Protocol (工具调用)
    - PTY: Pseudo-Terminal (交互式命令)

【功能】
    - LSP: 代码诊断、补全、导航
    - MCP: 调用外部工具/暴露工具给外部
    - PTY: 交互式命令执行 (vim, git rebase)

【使用示例】
    >>> from genecode.extensions.lsp import get_lsp_manager
    >>>
    >>> # 使用 LSP
    >>> manager = get_lsp_manager()
    >>> client = await manager.get_client("main.py")
    >>> diagnostics = await client.get_diagnostics("main.py")

【相关文件】
    - LSP 模块: genecode/extensions/lsp/
    - MCP 模块: genecode/extensions/mcp/
    - PTY 模块: genecode/extensions/pty/
"""

from __future__ import annotations

__all__ = [
    # LSP 集成
    "LSPManager",
    "get_lsp_manager",
    "LSPClient",
    "PythonLSPClient",
]


# 延迟导入实现
def __getattr__(name: str):
    """延迟导入实现

    【技术点】Python 延迟导入
        使用 __getattr__ 钩子实现模块级别的延迟导入，
        避免循环依赖和启动时的性能开销。
    """
    if name in ("LSPManager", "get_lsp_manager", "LSPClient", "PythonLSPClient"):
        from genecode.extensions.lsp import (
            LSPManager,
            get_lsp_manager,
            LSPClient,
            PythonLSPClient,
        )

        if name == "LSPManager":
            return LSPManager
        elif name == "get_lsp_manager":
            return get_lsp_manager
        elif name == "LSPClient":
            return LSPClient
        elif name == "PythonLSPClient":
            return PythonLSPClient

    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
