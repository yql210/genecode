"""
============================================================
LSP 集成模块 (LSP Integration Module)
============================================================

【模块说明】
    Language Server Protocol (LSP) 集成模块
    为 AI 代理提供代码智能功能（诊断、补全、导航等）

【架构说明】
    ╔═══════════════════════════════════════════════════════════════════╗
    ║                       LSP 集成架构                                 ║
    ╠═══════════════════════════════════════════════════════════════════╣
    ║                                                                 ║
    ║   ┌─────────────┐                                                ║
    ║   │   Agent     │                                                ║
    ║   │  (调用者)   │                                                ║
    ║   └──────┬──────┘                                                ║
    ║          │                                                       ║
    ║          │ get_diagnostics(file.py)                              ║
    ║          ▼                                                       ║
    ║   ┌─────────────────────────────────────┐                       ║
    ║   │        LSPManager (单例)            │                       ║
    ║   │  ┌─────────────────────────────┐   │                       ║
    ║   │  │ clients: Dict[str, LSPClient]│                         ║
    ║   │  │  - "python": PythonLSPClient  │   │                       ║
    ║   │  └─────────────────────────────┘   │                       ║
    ║   └──────────────┬────────────────────┘                       ║
    ║                  │                                               ║
    ║                  │ 根据 .py 扩展名路由                            ║
    ║                  ▼                                               ║
    ║   ┌─────────────────────────────────────┐                       ║
    ║   │      PythonLSPClient                │                       ║
    ║   │  ┌─────────────────────────────┐   │                       ║
    ║   │  │ process: subprocess         │   │                       ║
    ║   │  │ ├─ stdin  (写入请求)        │   │                       ║
    ║   │  │ └─ stdout (读取响应)        │   │                       ║
    ║   │  └─────────────────────────────┘   │                       ║
    ║   └──────────────┬────────────────────┘                       ║
    ║                  │ JSON-RPC 2.0                                 ║
    ║                  ▼                                               ║
    ║   ┌─────────────────────────────────────┐                       ║
    ║   │      pylsp (子进程)                 │                       ║
    ║   │      python-lsp-server              │                       ║
    ║   └─────────────────────────────────────┘                       ║
    ║                                                                 ║
    ╚═══════════════════════════════════════════════════════════════════╝

【设计模式】
    - 单例模式 (Singleton): LSPManager 全局唯一实例
    - 工厂模式 (Factory): LSPManager 根据文件类型创建客户端
    - 模板方法模式 (Template Method): LSPClient 定义通信骨架
    - 策略模式 (Strategy): 不同语言 LSP 客户端实现

【技术点】LSP (Language Server Protocol)
    LSP 是 IDE 和语言服务器之间的标准化协议。

    【核心概念】
        - Text Document: 文档的抽象表示
        - Position: 位置（行号、字符号）
        - Range: 范围（开始位置、结束位置）
        - Diagnostic: 诊断信息（错误、警告）
        - Symbol: 符号（类、函数、变量）

    【通信流程】
        1. 客户端启动 LSP 服务器进程
        2. 客户端发送 initialize 请求
        3. 服务器返回 capabilities（能力）
        4. 客户端发送 initialized 通知
        5. 双方开始正常通信
        6. 关闭时发送 shutdown，然后 exit

【技术点】JSON-RPC 2.0
    LSP 基于 JSON-RPC 2.0 协议。

    【消息格式】
        Content-Length: {json_length}\r\n
        \r\n
        {json_body}

    【请求类型】
        - Request: 需要响应（如 completion）
        - Notification: 不需要响应（如 didChange）

【功能】
    - 代码诊断 (Diagnostics): 检测语法错误、类型错误
    - 代码补全 (Completion): 自动补全代码
    - 符号导航 (Document Symbols): 跳转到类、函数定义
    - 悬停提示 (Hover): 显示类型、文档
    - 定义跳转 (Definition): 跳转到符号定义
    - 引用查找 (References): 查找符号的所有引用

【使用示例】
    >>> from genecode.extensions.lsp import get_lsp_manager
    >>>
    >>> # 获取 LSP 管理器
    >>> manager = get_lsp_manager()
    >>>
    >>> # 获取文件的 LSP 客户端
    >>> client = await manager.get_client("main.py")
    >>>
    >>> # 获取诊断信息
    >>> diagnostics = await client.get_diagnostics("main.py")
    >>> for diag in diagnostics:
    ...     print(f"{diag['severity']}: {diag['message']}")
    ...
    >>>
    >>> # 获取文档符号
    >>> symbols = await client.get_symbols("main.py")
    >>> for symbol in symbols:
    ...     print(f"{symbol['kind']}: {symbol['name']}")

【依赖】
    - 外部库: python-lsp-server >= 1.7.0
    - 安装命令: pip install python-lsp-server

【相关文件】
    - 协议定义: genecode/extensions/lsp/protocol.py
    - 客户端基类: genecode/extensions/lsp/client.py
    - 管理器: genecode/extensions/lsp/manager.py
    - Python 实现: genecode/extensions/lsp/python.py
    - 单元测试: tests/extensions/test_lsp.py

【配置】
    LSP 服务器配置可在 ~/.config/genecode/config.yaml 中设置:

    lsp:
      python:
        command: "pylsp"
        args: []
        enabled: true
"""

from __future__ import annotations

__all__ = [
    # 管理器
    "LSPManager",
    "get_lsp_manager",
    # 客户端基类
    "LSPClient",
    # Python 客户端
    "PythonLSPClient",
]

# 延迟导入以避免循环依赖
# 这些函数和类在实际使用时才导入


def get_lsp_manager():
    """获取 LSP 管理器实例（单例）

    【设计模式】单例模式
        确保全局只有一个 LSP 管理器实例

    【执行流程】
        ╔═══════════════════════════════════════════════════════════════════╗
        ║ 首次调用                                                        ║
        ║   → 创建 LSPManager 实例                                         ║
        ║   → 缓存到全局变量                                               ║
        ╠═══════════════════════════════════════════════════════════════════╣
        ║ 后续调用                                                        ║
        ║   → 返回缓存的实例                                               ║
        ╚═══════════════════════════════════════════════════════════════════╝

    Returns:
        LSPManager: LSP 管理器实例

    Examples:
        >>> manager = get_lsp_manager()
        >>> client = await manager.get_client("main.py")
    """
    from genecode.extensions.lsp.manager import LSPManager

    return LSPManager.get_instance()


def __getattr__(name: str):
    """延迟导入实现

    【技术点】Python 延迟导入
        使用 __getattr__ 钩子实现模块级别的延迟导入，
        避免循环依赖和启动时的性能开销。
    """
    if name == "LSPManager":
        from genecode.extensions.lsp.manager import LSPManager

        return LSPManager
    elif name == "LSPClient":
        from genecode.extensions.lsp.client import LSPClient

        return LSPClient
    elif name == "PythonLSPClient":
        from genecode.extensions.lsp.python import PythonLSPClient

        return PythonLSPClient
    else:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
