"""
============================================================
MCP 管理器 (MCP Manager)
============================================================

【设计模式】单例模式 (Singleton Pattern)
    确保全局只有一个 MCP 管理器实例

【设计模式】对象池模式 (Object Pool Pattern)
    复用已创建的 MCP 客户端实例

【技术点】双向支持
    MCPManager 同时支持：
    1. 作为客户端调用外部 MCP 服务器
    2. 作为服务器被外部客户端调用

【架构说明】
    ╔═══════════════════════════════════════════════════════════════════╗
    ║                     MCPManager 架构                              ║
    ╠═══════════════════════════════════════════════════════════════════╣
    ║                                                                 ║
    ║   ┌─────────────────────────────────────────────────────────┐   ║
    ║   │                  MCPManager (单例)                       │   ║
    ║   │  ┌─────────────────────────────────────────────────┐   │   ║
    ║   │  │ _instance: MCPManager (类变量)                    │   │   ║
    ║   │  │ _clients: Dict[str, MCPClient]  (外部服务器)       │   │   ║
    ║   │  │ _server: MCPServer  (本地服务器)                   │   │   ║
    ║   │  └─────────────────────────────────────────────────┘   │   ║
    ║   └─────────────────────────────────────────────────────────┘   ║
    ║                          │                                     ║
    ║          ┌───────────────┴───────────────┐                     ║
    ║          ▼                               ▼                     ║
    ║   ┌─────────────────┐           ┌─────────────────┐             ║
    ║   │  客户端模式      │           │  服务器模式      │             ║
    ║   │                 │           │                 │             ║
    ║   │ load_server()   │           │ start_server()  │             ║
    ║ │ get_tools()     │           │ register_tool() │             ║
    ║   │ call_tool()     │           │ run_stdio()     │             ║
    ║   └─────────────────┘           └─────────────────┘             ║
    ║                                                                 ║
    ╚═══════════════════════════════════════════════════════════════════╝

【职责】
    1. 管理所有 MCP 客户端实例
    2. 提供 MCP 服务器功能
    3. 生命周期管理

【使用示例】
    >>> from genecode.extensions.mcp import get_mcp_manager
    >>>
    >>> manager = get_mcp_manager()
    >>>
    >>> # 客户端模式：加载外部服务器
    >>> await manager.load_server({
    ...     "name": "filesystem",
    ...     "type": "stdio",
    ...     "command": "npx",
    ...     "args": ["@modelcontextprotocol/server-filesystem", "/allowed"]
    ... })
    >>>
    >>> # 调用外部工具
    >>> result = await manager.call_tool("filesystem", "read_file", {
    ...     "path": "/allowed/file.txt"
    ... })
    >>>
    >>> # 服务器模式：注册本地工具
    >>> from genecode.core.tool import get_tool_registry
    >>> registry = get_tool_registry()
    >>> for name, tool in registry.list_tools().items():
    ...     manager.register_server_tool(name, tool.execute)
    >>>
    >>> # 运行服务器
    >>> await manager.run_server_stdio()

【相关文件】
    - MCPClient: genecode/extensions/mcp/client.py
    - MCPServer: genecode/extensions/mcp/server.py
    - 传输层: genecode/extensions/mcp/transport.py
"""

from __future__ import annotations

from typing import Any, Callable, Dict, List, Optional

from genecode.extensions.mcp.client import MCPClient, create_client
from genecode.extensions.mcp.server import MCPServer


class MCPManager:
    """MCP 管理器（单例）

    【单例模式】
        确保全局只有一个 MCP 管理器实例。

    【对象池模式】
        已创建的 MCP 客户端被缓存，后续请求直接复用。

    【双向支持】
        同时支持客户端模式和服务器模式。

    Class Attributes:
        _instance: 单例实例

    Instance Attributes:
        _clients: 外部 MCP 服务器客户端映射
        _server: 本地 MCP 服务器实例

    Examples:
        >>> manager = MCPManager.get_instance()
        >>> await manager.load_server(config)
        >>> result = await manager.call_tool("filesystem", "read_file", {...})
    """

    # 单例实例
    _instance: Optional["MCPManager"] = None

    def __init__(self) -> None:
        """初始化 MCP 管理器

        【注意】
            请使用 get_instance() 获取单例，不要直接构造。
        """
        self._clients: Dict[str, MCPClient] = {}
        self._server: Optional[MCPServer] = None

    @classmethod
    def get_instance(cls) -> "MCPManager":
        """获取 MCP 管理器单例

        Returns:
            MCPManager: 单例实例

        Examples:
            >>> manager = MCPManager.get_instance()
            >>> manager is MCPManager.get_instance()
            True
        """
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    # ============================================================
    # 客户端模式 (Client Mode)
    # ============================================================

    async def load_server(self, config: Dict[str, Any]) -> MCPClient:
        """加载并连接到外部 MCP 服务器

        【配置格式】
            {
                "name": "服务器名称",
                "type": "stdio",
                "command": "npx",
                "args": ["@modelcontextprotocol/server-filesystem", "/path"],
                "env": {}  # 可选
            }

        【执行流程】
            ╔═══════════════════════════════════════════════════════════════════╗
            ║ Step 1: 创建客户端                                              ║
            ║   → client = create_client(name, config)                         ║
            ╠═══════════════════════════════════════════════════════════════════╣
            ║ Step 2: 启动连接                                                ║
            ║   → await client.start()                                        ║
            ╠═══════════════════════════════════════════════════════════════════╣
            ║ Step 3: 缓存客户端                                              ║
            ║   → self._clients[name] = client                                ║
            ╠═══════════════════════════════════════════════════════════════════╣
            ║ Step 4: 返回客户端                                              ║
            ║   → return client                                               ║
            ╚═══════════════════════════════════════════════════════════════════╝

        Args:
            config: 服务器配置字典

        Returns:
            MCPClient 实例

        Raises:
            ValueError: 配置无效
            MCPError: 连接失败

        Examples:
            >>> await manager.load_server({
            ...     "name": "filesystem",
            ...     "type": "stdio",
            ...     "command": "npx",
            ...     "args": ["@modelcontextprotocol/server-filesystem"]
            ... })
        """
        name = config.get("name")
        if not name:
            raise ValueError("配置必须包含 'name' 字段")

        if name in self._clients:
            return self._clients[name]

        client = create_client(name, config)
        await client.start()
        self._clients[name] = client
        return client

    async def get_tools(self, server_name: str) -> List[Dict[str, Any]]:
        """获取外部服务器的工具列表

        Args:
            server_name: 服务器名称

        Returns:
            工具列表

        Raises:
            ValueError: 服务器不存在

        Examples:
            >>> tools = await manager.get_tools("filesystem")
            >>> for tool in tools:
            ...     print(f"{tool['name']}: {tool['description']}")
        """
        client = self._clients.get(server_name)
        if not client:
            raise ValueError(f"服务器不存在: {server_name}")

        return await client.list_tools()

    async def call_tool(
        self,
        server_name: str,
        tool_name: str,
        arguments: Dict[str, Any]
    ) -> Any:
        """调用外部服务器的工具

        Args:
            server_name: 服务器名称
            tool_name: 工具名称
            arguments: 工具参数

        Returns:
            工具执行结果

        Raises:
            ValueError: 服务器不存在

        Examples:
            >>> result = await manager.call_tool(
            ...     "filesystem",
            ...     "read_file",
            ...     {"path": "/allowed/file.txt"}
            ... )
        """
        client = self._clients.get(server_name)
        if not client:
            raise ValueError(f"服务器不存在: {server_name}")

        return await client.call_tool(tool_name, arguments)

    async def unload_server(self, server_name: str) -> None:
        """卸载外部服务器

        Args:
            server_name: 服务器名称

        Examples:
            >>> await manager.unload_server("filesystem")
        """
        if server_name in self._clients:
            await self._clients[server_name].stop()
            del self._clients[server_name]

    async def close_all_clients(self) -> None:
        """关闭所有客户端连接

        Examples:
            >>> await manager.close_all_clients()
        """
        for client in list(self._clients.values()):
            await client.stop()
        self._clients.clear()

    # ============================================================
    # 服务器模式 (Server Mode)
    # ============================================================

    def get_server(self) -> MCPServer:
        """获取或创建 MCP 服务器

        Returns:
            MCPServer 实例

        Examples:
            >>> server = manager.get_server()
        """
        if self._server is None:
            self._server = MCPServer()
        return self._server

    def register_server_tool(
        self,
        name: str,
        func: Callable,
        description: str = "",
        input_schema: Optional[Dict[str, Any]] = None
    ) -> None:
        """注册服务器工具

        Args:
            name: 工具名称
            func: 工具函数
            description: 工具描述
            input_schema: 输入参数的 JSON Schema

        Examples:
            >>> def my_tool(args: dict) -> str:
            ...     return f"Result: {args}"
            >>>
            >>> manager.register_server_tool(
            ...     "my_tool",
            ...     my_tool,
            ...     description="My tool"
            ... )
        """
        server = self.get_server()
        server.register_tool(name, func, description, input_schema)

    async def run_server_stdio(self) -> None:
        """在 stdio 模式下运行服务器

        【技术点】stdio 服务器
            服务器通过 stdin/stdout 与客户端通信。
            适用于作为子进程被其他程序调用。

        Examples:
            >>> await manager.run_server_stdio()
        """
        server = self.get_server()
        await server.run_stdio()

    def stop_server(self) -> None:
        """停止服务器

        Examples:
            >>> manager.stop_server()
        """
        if self._server is not None:
            self._server.stop()
            self._server = None

    # ============================================================
    # 工具方法 (Utility Methods)
    # ============================================================

    def list_clients(self) -> List[str]:
        """列出所有已加载的外部服务器

        Returns:
            服务器名称列表

        Examples:
            >>> manager.list_clients()
            ['filesystem', 'git']
        """
        return list(self._clients.keys())

    def list_server_tools(self) -> List[str]:
        """列出本地服务器注册的工具

        Returns:
            工具名称列表

        Examples:
            >>> manager.list_server_tools()
            ['read', 'write', 'bash']
        """
        if self._server is None:
            return []
        return list(self._server.tools.keys())


# ============================================================
# 全局函数 (Global Functions)
# ============================================================

def get_mcp_manager() -> MCPManager:
    """获取 MCP 管理器实例

    Returns:
        MCPManager: 单例实例

    Examples:
        >>> from genecode.extensions.mcp import get_mcp_manager
        >>> manager = get_mcp_manager()
    """
    return MCPManager.get_instance()


__all__ = [
    "MCPManager",
    "get_mcp_manager",
]
