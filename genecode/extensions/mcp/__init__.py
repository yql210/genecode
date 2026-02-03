"""
============================================================
MCP 集成模块 (MCP Integration Module)
============================================================

【模块说明】
    Model Context Protocol (MCP) 集成模块
    支持作为客户端调用外部工具，或作为服务器暴露工具给外部

【架构说明】
    ╔═══════════════════════════════════════════════════════════════════╗
    ║                        MCP 集成架构                                 ║
    ╠═══════════════════════════════════════════════════════════════════╣
    ║                                                                 ║
    ║   ══════════════════ 客户端模式 ══════════════════                   ║
    ║                                                                 ║
    ║   ┌─────────┐    call_tool()     ┌─────────────────────────────────┐ ║
    ║   │  Agent  │ ──────────────────▶│         MCPManager              │ ║
    ║   └─────────┘                    │  ┌───────────────────────────┐ │ ║
    ║                                  │  │ external_servers: Dict    │ │ ║
    ║                                  │  └───────────────────────────┘ │ ║
    ║                                  └──────────────┬──────────────────┘ ║
    ║                                                 │                    ║
    ║                                                 ▼                    ║
    ║                                  ┌─────────────────────────────────┐ ║
    ║                                  │          MCPClient              │ ║
    ║                                  │  ┌───────────────────────────┐ │ ║
    ║                                  │  │ transport: StdioTransport │ │ ║
    ║                                  │  └───────────────────────────┘ │ ║
    ║                                  └──────────────┬──────────────────┘ ║
    ║                                                 │ JSON-RPC           ║
    ║                                                 ▼                    ║
    ║                                  ┌─────────────────────────────────┐ ║
    ║                                  │   外部 MCP Server               │ ║
    ║                                  │   (@modelcontextprotocol/...)   │ ║
    ║                                  └─────────────────────────────────┘ ║
    ║                                                                 ║
    ║   ══════════════════ 服务器模式 ══════════════════                   ║
    ║                                                                 ║
    ║   ┌───────────────────────┐     handle_call()     ┌─────────┐        ║
    ║   │  外部 MCP Client      │ ─────────────────────▶│MCPServer │        ║
    ║   │  (其他 AI 助手)       │                      └────┬────┘        ║
    ║   └───────────────────────┘                           │              ║
    ║                                                        ▼              ║
    ║                                  ┌─────────────────────────────────┐ ║
    ║                                  │    GeneCode Tool Registry      │ ║
    ║                                  │    (read/write/bash/...)        │ ║
    ║                                  └─────────────────────────────────┘ ║
    ║                                                                 ║
    ╚═══════════════════════════════════════════════════════════════════╝

【设计模式】
    - 单例模式 (Singleton): MCPManager 全局唯一实例
    - 策略模式 (Strategy): 不同的传输层实现
    - 适配器模式 (Adapter): 工具格式适配

【技术点】MCP (Model Context Protocol)
    MCP 是 AI 助手与工具服务器之间的标准化协议。

    【核心概念】
        - Tools: 可调用的工具函数
        - Resources: 数据资源（文件、内存等）
        - Prompts: 预定义的提示词模板

    【通信协议】
        基于 JSON-RPC 2.0：
        - tools/list: 列出可用工具
        - tools/call: 调用工具
        - resources/list: 列出资源
        - prompts/list: 列出提示词

【功能】
    - 客户端模式: 调用外部 MCP 服务器的工具
    - 服务器模式: 暴露 GeneCode 工具给外部调用
    - 传输层: 支持 stdio、SSE（预留）

【使用示例】
    >>> from genecode.extensions.mcp import get_mcp_manager
    >>>
    >>> manager = get_mcp_manager()
    >>>
    >>> # 加载服务器配置
    >>> await manager.load_server({
    ...     "name": "filesystem",
    ...     "type": "stdio",
    ...     "command": "npx",
    ...     "args": ["@modelcontextprotocol/server-filesystem", "/allowed"]
    ... })
    >>>
    >>> # 调用工具
    >>> result = await manager.call_tool("filesystem", "read_file", {
    ...     "path": "/allowed/file.txt"
    ... })

【依赖】
    - 外部工具: MCP 服务器（如 @modelcontextprotocol/server-filesystem）
    - 安装示例: npx -y @modelcontextprotocol/server-filesystem /allowed/path

【相关文件】
    - 传输层: genecode/extensions/mcp/transport.py
    - 客户端: genecode/extensions/mcp/client.py
    - 服务器: genecode/extensions/mcp/server.py
    - 管理器: genecode/extensions/mcp/manager.py
    - 单元测试: tests/extensions/test_mcp.py
"""

from __future__ import annotations

__all__ = [
    # 管理器
    "MCPManager",
    "get_mcp_manager",
    # 客户端
    "MCPClient",
    # 服务器
    "MCPServer",
    # 传输层
    "create_transport",
]


# 延迟导入实现
def get_mcp_manager():
    """获取 MCP 管理器实例（单例）

    Returns:
        MCPManager: MCP 管理器实例

    Examples:
        >>> from genecode.extensions.mcp import get_mcp_manager
        >>> manager = get_mcp_manager()
    """
    from genecode.extensions.mcp.manager import MCPManager

    return MCPManager.get_instance()


def __getattr__(name: str):
    """延迟导入实现"""
    if name == "MCPManager":
        from genecode.extensions.mcp.manager import MCPManager

        return MCPManager
    elif name == "MCPClient":
        from genecode.extensions.mcp.client import MCPClient

        return MCPClient
    elif name == "MCPServer":
        from genecode.extensions.mcp.server import MCPServer

        return MCPServer
    elif name == "create_transport":
        from genecode.extensions.mcp.transport import create_transport

        return create_transport
    else:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
