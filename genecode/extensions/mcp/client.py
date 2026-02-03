"""
============================================================
MCP 客户端 (MCP Client)
============================================================

【设计模式】适配器模式 (Adapter Pattern)
    将 MCP 服务器的工具适配为 GeneCode 工具格式

【设计模式】外观模式 (Facade Pattern)
    简化 MCP 服务器的交互接口

【技术点】MCP 客户端协议
    作为客户端连接到外部 MCP 服务器。

    【初始化流程】
        1. 连接服务器（启动子进程）
        2. 发送 initialize 请求
        3. 接收 initialized 响应

    【工具调用流程】
        1. tools/list: 获取可用工具列表
        2. tools/call: 调用指定工具

【架构说明】
    ╔═══════════════════════════════════════════════════════════════════╗
    ║                       MCPClient 架构                              ║
    ╠═══════════════════════════════════════════════════════════════════╣
    ║                                                                 ║
    ║   ┌─────────────────────────────────────────────────────────┐   ║
    ║   │                      MCPClient                          │   ║
    ║   │  ┌─────────────────────────────────────────────────┐   │   ║
    ║   │  │  name: 服务器名称                                  │   │   ║
    ║   │  │  transport: MCPTransport (stdio/sse)             │   │   ║
    ║   │  │  tools: Dict[str, ToolInfo] (缓存的工具列表)      │   │   ║
    ║   │  │  initialized: bool (是否完成握手)                  │   │   ║
    ║   │  └─────────────────────────────────────────────────┘   │   ║
    ║   └─────────────────────────────────────────────────────────┘   ║
    ║                          │                                     ║
    ║                          ▼                                     ║
    ║   ┌─────────────────────────────────────────────────────────┐   ║
    ║   │                  主要方法                                │   ║
    ║   │  ┌─────────────────────────────────────────────────┐   │   ║
    ║   │  │  start()      启动连接并初始化                     │   │   ║
    ║   │  │  list_tools() 列出可用工具                         │   │   ║
    ║   │  │  call_tool()  调用工具                             │   │   ║
    ║   │  │  stop()       关闭连接                             │   │   ║
    ║   │  └─────────────────────────────────────────────────┘   │   ║
    ║   └─────────────────────────────────────────────────────────┘   ║
    ║                                                                 ║
    ╚═══════════════════════════════════════════════════════════════════╝

【执行流程】
    ╔═══════════════════════════════════════════════════════════════════╗
    ║ 初始化阶段                                                       ║
    ╠═══════════════════════════════════════════════════════════════════╣
    ║ MCPClient                    外部 MCP Server                    ║
    ║ ───────────────────────────────────────────────────────────────▶ ║
    ║ initialize 请求                                                 ║
    ║ ◀──────────────────────────────────────────────────────────────  ║
    ║ initialize 响应 (capabilities)                                 ║
    ║                                                                 ║
    ╠═══════════════════════════════════════════════════════════════════╣
    ║ 工具调用阶段                                                     ║
    ╠═══════════════════════════════════════════════════════════════════╣
    ║ ───────────────────────────────────────────────────────────────▶ ║
    ║ tools/list 请求                                                 ║
    ║ ◀──────────────────────────────────────────────────────────────  ║
    ║ tools 列表                                                      ║
    ║ ───────────────────────────────────────────────────────────────▶ ║
    ║ tools/call 请求                                                 ║
    ║ ◀──────────────────────────────────────────────────────────────  ║
    ║ 工具执行结果                                                    ║
    ╚═══════════════════════════════════════════════════════════════════╝

【功能】
    - 连接到外部 MCP 服务器
    - 列出可用工具
    - 调用工具并获取结果
    - 生命周期管理

【使用示例】
    >>> from genecode.extensions.mcp import MCPClient
    >>> from genecode.extensions.mcp.transport import create_transport
    >>>
    >>> # 创建客户端
    >>> client = MCPClient("filesystem", create_transport({
    ...     "type": "stdio",
    ...     "command": "npx",
    ...     "args": ["@modelcontextprotocol/server-filesystem", "/allowed"]
    ... }))
    >>>
    >>> # 启动连接
    >>> await client.start()
    >>>
    >>> # 列出工具
    >>> tools = await client.list_tools()
    >>> for tool in tools:
    ...     print(f"{tool['name']}: {tool['description']}")
    >>>
    >>> # 调用工具
    >>> result = await client.call_tool("read_file", {"path": "/allowed/file.txt"})
    >>> print(result)
    >>>
    >>> # 关闭连接
    >>> await client.stop()

【相关文件】
    - 传输层: genecode/extensions/mcp/transport.py
    - MCPManager: genecode/extensions/mcp/manager.py
    - MCPServer: genecode/extensions/mcp/server.py
"""

from __future__ import annotations

import asyncio
import json
from typing import Any, AsyncIterator, Dict, List, Optional

from genecode.extensions.mcp.transport import MCPTransport, create_transport


class MCPClient:
    """MCP 客户端

    【外观模式】
        简化 MCP 服务器的交互，隐藏复杂的通信细节。

    【适配器模式】
        将 MCP 工具格式适配为 GeneCode 的工具格式。

    Args:
        name: 客户端/服务器名称
        transport: 传输层实例

    Attributes:
        name: 客户端名称
        transport: 传输层实例
        tools: 缓存的工具列表
        initialized: 是否完成初始化握手
        request_id: 当前请求 ID

    Examples:
        >>> client = MCPClient("filesystem", transport)
        >>> await client.start()
        >>> result = await client.call_tool("read_file", {"path": "file.txt"})
        >>> await client.stop()
    """

    def __init__(self, name: str, transport: MCPTransport) -> None:
        """初始化 MCP 客户端

        Args:
            name: 客户端/服务器名称
            transport: 传输层实例
        """
        self.name: str = name
        self.transport: MCPTransport = transport
        self.tools: Dict[str, Dict[str, Any]] = {}
        self.initialized: bool = False
        self.request_id: int = 0

    async def start(self) -> None:
        """启动 MCP 客户端

        【执行流程】
            ╔═══════════════════════════════════════════════════════════════════╗
            ║ Step 1: 启动传输层                                              ║
            ║   → await self.transport.start()                               ║
            ╠═══════════════════════════════════════════════════════════════════╣
            ║ Step 2: 发送 initialize 请求                                     ║
            ║   → request = {"jsonrpc": "2.0", "id": 1, "method": "initialize", ║
            ║                 "params": {...}}                               ║
            ╠═══════════════════════════════════════════════════════════════════╣
            ║ Step 3: 等待响应                                                ║
            ║   → response = await self._wait_for_response()                  ║
            ╠═══════════════════════════════════════════════════════════════════╣
            ║ Step 4: 标记已初始化                                            ║
            ║   → self.initialized = True                                    ║
            ╚═══════════════════════════════════════════════════════════════════╝

        Raises:
            RuntimeError: 已启动时重复调用
            MCPError: 初始化失败

        Examples:
            >>> await client.start()
        """
        if self.initialized:
            raise RuntimeError("MCP 客户端已启动")

        # 启动传输层
        await self.transport.start()

        # 发送 initialize 请求
        init_request = {
            "jsonrpc": "2.0",
            "id": self._next_id(),
            "method": "initialize",
            "params": {
                "protocolVersion": "2024-11-05",
                "capabilities": {
                    "tools": {}
                },
                "clientInfo": {
                    "name": "genecode",
                    "version": "0.1.0"
                }
            }
        }

        await self.transport.send(init_request)

        # 等待 initialized 响应
        response = await self._wait_for_response()

        if response.get("error"):
            error = response["error"]
            raise MCPError(
                f"MCP 初始化失败: {error.get('message', 'Unknown error')}",
                code=error.get("code")
            )

        self.initialized = True

    async def list_tools(self) -> List[Dict[str, Any]]:
        """列出可用工具

        【技术点】MCP tools/list 方法
            返回服务器提供的所有工具列表。

        【工具格式】
            每个工具包含：
            - name: 工具名称
            - description: 工具描述
            - inputSchema: JSON Schema 格式的输入参数

        Returns:
            工具列表

        Examples:
            >>> tools = await client.list_tools()
            >>> for tool in tools:
            ...     print(f"{tool['name']}: {tool['description']}")
        """
        if not self.initialized:
            raise RuntimeError("MCP 客户端未初始化")

        request = {
            "jsonrpc": "2.0",
            "id": self._next_id(),
            "method": "tools/list",
            "params": {}
        }

        await self.transport.send(request)
        response = await self._wait_for_response()

        if response.get("error"):
            return []

        tools = response.get("result", [])
        self.tools = {tool["name"]: tool for tool in tools}
        return tools

    async def call_tool(
        self,
        name: str,
        arguments: Dict[str, Any]
    ) -> Any:
        """调用工具

        【执行流程】
            ╔═══════════════════════════════════════════════════════════════════╗
            ║ Step 1: 构造请求                                                ║
            ║   → request = {                                                 ║
            ║         "method": "tools/call",                                 ║
            ║         "params": {                                             ║
            ║             "name": name,                                       ║
            ║             "arguments": arguments                              ║
            ║         }                                                       ║
            ║     }                                                           ║
            ╠═══════════════════════════════════════════════════════════════════╣
            ║ Step 2: 发送请求                                                ║
            ║   → await self.transport.send(request)                          ║
            ╠═══════════════════════════════════════════════════════════════════╣
            ║ Step 3: 等待响应                                                ║
            ║   → response = await self._wait_for_response()                  ║
            ╠═══════════════════════════════════════════════════════════════════╣
            ║ Step 4: 返回结果                                                ║
            ║   → return response.get("result")                               ║
            ╚═══════════════════════════════════════════════════════════════════╝

        Args:
            name: 工具名称
            arguments: 工具参数

        Returns:
            工具执行结果

        Raises:
            RuntimeError: 未初始化时调用
            MCPError: 工具调用失败

        Examples:
            >>> result = await client.call_tool("read_file", {"path": "file.txt"})
        """
        if not self.initialized:
            raise RuntimeError("MCP 客户端未初始化")

        request = {
            "jsonrpc": "2.0",
            "id": self._next_id(),
            "method": "tools/call",
            "params": {
                "name": name,
                "arguments": arguments
            }
        }

        await self.transport.send(request)
        response = await self._wait_for_response()

        if response.get("error"):
            error = response["error"]
            raise MCPError(
                f"工具调用失败: {error.get('message', 'Unknown error')}",
                code=error.get("code")
            )

        return response.get("result")

    async def _wait_for_response(self, timeout: float = 30.0) -> Dict[str, Any]:
        """等待响应消息

        【技术点】消息匹配
            通过 JSON-RPC 的 id 字段匹配请求和响应。
            忽略服务器推送的通知消息。

        Args:
            timeout: 超时时间（秒）

        Returns:
            响应消息字典

        Raises:
            asyncio.TimeoutError: 等待超时
        """
        target_id = self.request_id
        start_time = asyncio.get_event_loop().time()
        remaining_timeout = timeout

        async for message in self.transport.receive():
            # 检查是否是目标响应
            if message.get("id") == target_id:
                return message

            # 更新剩余超时时间
            elapsed = asyncio.get_event_loop().time() - start_time
            remaining_timeout = timeout - elapsed

            if remaining_timeout <= 0:
                break

        raise asyncio.TimeoutError(f"等待 MCP 响应超时 (request_id={target_id})")

    def _next_id(self) -> int:
        """获取下一个请求 ID

        Returns:
            递增的请求 ID
        """
        self.request_id += 1
        return self.request_id

    async def stop(self) -> None:
        """停止 MCP 客户端

        【执行流程】
            ╔═══════════════════════════════════════════════════════════════════╗
            ║ Step 1: 关闭传输层                                              ║
            ║   → await self.transport.close()                                ║
            ╠═══════════════════════════════════════════════════════════════════╣
            ║ Step 2: 清理状态                                                ║
            ║   → self.initialized = False                                    ║
            ║   → self.tools.clear()                                          ║
            ╚═══════════════════════════════════════════════════════════════════╝

        Examples:
            >>> await client.stop()
        """
        await self.transport.close()
        self.initialized = False
        self.tools.clear()


class MCPError(Exception):
    """MCP 错误

    Args:
        message: 错误消息
        code: 错误码（可选）
    """

    def __init__(self, message: str, code: Optional[int] = None) -> None:
        super().__init__(message)
        self.code = code

    def __str__(self) -> str:
        if self.code is not None:
            return f"[MCP Error {self.code}] {super().__str__()}"
        return super().__str__()


# ============================================================
# 工厂函数 (Factory Functions)
# ============================================================

def create_client(
    name: str,
    config: Dict[str, Any]
) -> MCPClient:
    """创建 MCP 客户端

    【工厂模式】
        根据配置创建传输层和客户端实例。

    Args:
        name: 客户端名称
        config: 配置字典，包含 type 和对应传输层的配置

    Returns:
        MCPClient 实例

    Examples:
        >>> client = create_client("filesystem", {
        ...     "type": "stdio",
        ...     "command": "npx",
        ...     "args": ["@modelcontextprotocol/server-filesystem", "/allowed"]
        ... })
    """
    transport = create_transport(config)
    return MCPClient(name, transport)


__all__ = [
    "MCPClient",
    "MCPError",
    "create_client",
]
