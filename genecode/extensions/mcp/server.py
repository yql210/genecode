"""
============================================================
MCP 服务器 (MCP Server)
============================================================

【设计模式】适配器模式 (Adapter Pattern)
    将 GeneCode 工具适配为 MCP 工具格式

【设计模式】外观模式 (Facade Pattern)
    简化 MCP 服务器的实现

【技术点】MCP 服务器协议
    作为服务器让外部客户端调用 GeneCode 的工具。

    【初始化流程】
        1. 接收客户端的 initialize 请求
        2. 返回服务器能力和支持的协议版本
        3. 等待工具调用请求

    【工具调用流程】
        1. 接收 tools/call 请求
        2. 执行对应的 GeneCode 工具
        3. 返回执行结果

【架构说明】
    ╔═══════════════════════════════════════════════════════════════════╗
    ║                       MCPServer 架构                              ║
    ╠═══════════════════════════════════════════════════════════════════╣
    ║                                                                 ║
    ║   ┌─────────────────────────────────────────────────────────┐   ║
    ║   │                      MCPServer                          │   ║
    ║   │  ┌─────────────────────────────────────────────────┐   │   ║
    ║   │  │  name: 服务器名称                                  │   │   ║
    ║   │  │  tools: Dict[str, Callable] (注册的工具)          │   │   ║
    ║   │  │  transport: MCPTransport (stdio/sse)             │   │   ║
    ║   │  └─────────────────────────────────────────────────┘   │   ║
    ║   └──────────────────────┬──────────────────────────────────┘   ║
    ║                          │                                     ║
    ║                          ▼                                     ║
    ║   ┌─────────────────────────────────────────────────────────┐   ║
    ║   │                  主要方法                                │   ║
    ║   │  ┌─────────────────────────────────────────────────┐   │   ║
    ║   │  │  register_tool()  注册工具                         │   │   ║
    ║   │  │  start()         启动服务器                        │   │   ║
    ║   │  │  handle_message() 处理消息（主循环）                │   │   ║
    ║   │  │  stop()          停止服务器                        │   │   ║
    ║   │  └─────────────────────────────────────────────────┘   │   ║
    ║   └─────────────────────────────────────────────────────────┘   ║
    ║                                                                 ║
    ╚═══════════════════════════════════════════════════════════════════╝

【执行流程】
    ╔═══════════════════════════════════════════════════════════════════╗
    ║ 外部 Client                    MCPServer                        ║
    ╠═══════════════════════════════════════════════════════════════════╣
    ║ ───────────────────────────────────────────────────────────────▶ ║
    ║ initialize 请求                                                 ║
    ║ ◀──────────────────────────────────────────────────────────────  ║
    ║ initialize 响应 (capabilities)                                 ║
    ║                                                                 ║
    ║ ───────────────────────────────────────────────────────────────▶ ║
    ║ tools/list 请求                                                 ║
    ║ ◀──────────────────────────────────────────────────────────────  ║
    ║ tools 列表                                                      ║
    ║                                                                 ║
    ║ ───────────────────────────────────────────────────────────────▶ ║
    ║ tools/call 请求                                                 ║
    ║   → 执行 GeneCode 工具                                         ║
    ║ ◀──────────────────────────────────────────────────────────────  ║
    ║ 工具执行结果                                                    ║
    ╚═══════════════════════════════════════════════════════════════════╝

【功能】
    - 注册 GeneCode 工具为 MCP 工具
    - 处理 MCP 请求（initialize, tools/list, tools/call）
    - 通过 stdio 或 SSE 与客户端通信

【使用示例】
    >>> from genecode.extensions.mcp import MCPServer
    >>> from genecode.core.tool import get_tool_registry
    >>>
    >>> # 创建服务器
    >>> server = MCPServer("genecode")
    >>>
    >>> # 注册工具
    >>> registry = get_tool_registry()
    >>> for name, tool in registry.list_tools().items():
    ...     server.register_tool(name, tool.execute)
    >>>
    >>> # 启动服务器（stdio 模式）
    >>> await server.run_stdio()
"""

from __future__ import annotations

import asyncio
import json
import sys
from typing import Any, Callable, Dict, List, Optional

from genecode.extensions.mcp.transport import MCPTransport


class MCPServer:
    """MCP 服务器

    【外观模式】
        简化 MCP 服务器的实现，隐藏通信细节。

    【适配器模式】
        将 GeneCode 工具适配为 MCP 格式。

    Args:
        name: 服务器名称
        version: 服务器版本

    Attributes:
        name: 服务器名称
        version: 服务器版本
        tools: 注册的工具字典
        transport: 传输层（可选）

    Examples:
        >>> server = MCPServer("genecode")
        >>> server.register_tool("read", read_function)
        >>> await server.run_stdio()
    """

    def __init__(
        self,
        name: str = "genecode",
        version: str = "0.1.0"
    ) -> None:
        """初始化 MCP 服务器

        Args:
            name: 服务器名称
            version: 服务器版本
        """
        self.name: str = name
        self.version: str = version
        self.tools: Dict[str, Callable] = {}
        self.transport: Optional[MCPTransport] = None
        self._running: bool = False

    def register_tool(
        self,
        name: str,
        func: Callable,
        description: str = "",
        input_schema: Optional[Dict[str, Any]] = None
    ) -> None:
        """注册工具

        【工具格式】
            MCP 工具需要提供：
            - name: 工具名称
            - description: 工具描述
            - inputSchema: JSON Schema 格式的输入参数

        Args:
            name: 工具名称
            func: 工具函数
            description: 工具描述
            input_schema: 输入参数的 JSON Schema

        Examples:
            >>> def my_tool(args: dict) -> str:
            ...     return f"Result: {args}"
            >>>
            >>> server.register_tool(
            ...     "my_tool",
            ...     my_tool,
            ...     description="My custom tool",
            ...     input_schema={
            ...         "type": "object",
            ...         "properties": {
            ...             "arg1": {"type": "string"}
            ...         }
            ...     }
            ... )
        """
        self.tools[name] = {
            "func": func,
            "description": description,
            "input_schema": input_schema or {
                "type": "object",
                "properties": {}
            }
        }

    async def handle_message(
        self,
        message: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        """处理 MCP 请求消息

        【执行流程】
            ╔═══════════════════════════════════════════════════════════════════╗
            ║ 输入: message (JSON-RPC 请求)                                  ║
            ╠═══════════════════════════════════════════════════════════════════╣
            ║ Step 1: 解析请求                                                ║
            ║   → method = message.get("method")                              ║
            ║   → params = message.get("params", {})                          ║
            ╠═══════════════════════════════════════════════════════════════════╣
            ║ Step 2: 路由到对应处理器                                        ║
            ║   → if method == "initialize": handle_init()                    ║
            ║   → elif method == "tools/list": handle_list()                  ║
            ║   → elif method == "tools/call": handle_call()                  ║
            ╠═══════════════════════════════════════════════════════════════════╣
            ║ Step 3: 返回响应                                                ║
            ║   → return {"jsonrpc": "2.0", "id": message["id"], "result": ...}║
            ╚═══════════════════════════════════════════════════════════════════╝

        Args:
            message: JSON-RPC 请求消息

        Returns:
            JSON-RPC 响应消息，如果是通知则返回 None

        Examples:
            >>> response = await server.handle_message({
            ...     "jsonrpc": "2.0",
            ...     "id": 1,
            ...     "method": "tools/list",
            ...     "params": {}
            ... })
        """
        method = message.get("method")
        params = message.get("params", {})
        message_id = message.get("id")

        # 处理通知（无 id）
        if message_id is None:
            await self._handle_notification(method, params)
            return None

        # 处理请求
        try:
            if method == "initialize":
                result = await self._handle_initialize(params)
            elif method == "tools/list":
                result = await self._handle_tools_list(params)
            elif method == "tools/call":
                result = await self._handle_tools_call(params)
            elif method == "resources/list":
                result = await self._handle_resources_list(params)
            elif method == "prompts/list":
                result = await self._handle_prompts_list(params)
            else:
                result = None
                error = {
                    "code": -32601,
                    "message": f"Method not found: {method}"
                }

            if error := locals().get("error"):
                return {
                    "jsonrpc": "2.0",
                    "id": message_id,
                    "error": error
                }

            return {
                "jsonrpc": "2.0",
                "id": message_id,
                "result": result
            }

        except Exception as e:
            return {
                "jsonrpc": "2.0",
                "id": message_id,
                "error": {
                    "code": -32603,
                    "message": str(e)
                }
            }

    async def _handle_initialize(
        self,
        params: Dict[str, Any]
    ) -> Dict[str, Any]:
        """处理 initialize 请求

        Args:
            params: 初始化参数

        Returns:
            服务器能力信息
        """
        return {
            "protocolVersion": "2024-11-05",
            "capabilities": {
                "tools": {},
                "resources": {},
                "prompts": {}
            },
            "serverInfo": {
                "name": self.name,
                "version": self.version
            }
        }

    async def _handle_tools_list(
        self,
        params: Dict[str, Any]
    ) -> Dict[str, Any]:
        """处理 tools/list 请求

        Args:
            params: 参数（当前为空）

        Returns:
            工具列表
        """
        tools = []
        for name, tool_info in self.tools.items():
            tools.append({
                "name": name,
                "description": tool_info["description"],
                "inputSchema": tool_info["input_schema"]
            })

        return {"tools": tools}

    async def _handle_tools_call(
        self,
        params: Dict[str, Any]
    ) -> Any:
        """处理 tools/call 请求

        Args:
            params: 包含 name 和 arguments 的参数

        Returns:
            工具执行结果
        """
        name = params.get("name")
        arguments = params.get("arguments", {})

        if name not in self.tools:
            raise ValueError(f"Tool not found: {name}")

        tool_func = self.tools[name]["func"]

        # 判断是否是异步函数
        if asyncio.iscoroutinefunction(tool_func):
            result = await tool_func(arguments)
        else:
            result = tool_func(arguments)

        return {
            "content": [
                {
                    "type": "text",
                    "text": json.dumps(result, ensure_ascii=False)
                }
            ]
        }

    async def _handle_resources_list(
        self,
        params: Dict[str, Any]
    ) -> Dict[str, Any]:
        """处理 resources/list 请求

        Args:
            params: 参数

        Returns:
            资源列表（当前为空）
        """
        return {"resources": []}

    async def _handle_prompts_list(
        self,
        params: Dict[str, Any]
    ) -> Dict[str, Any]:
        """处理 prompts/list 请求

        Args:
            params: 参数

        Returns:
            提示词列表（当前为空）
        """
        return {"prompts": []}

    async def _handle_notification(
        self,
        method: str,
        params: Dict[str, Any]
    ) -> None:
        """处理通知消息

        Args:
            method: 方法名
            params: 参数
        """
        # 通知不需要响应
        if method == "notifications/initialized":
            pass
        elif method == "notifications/cancelled":
            pass
        # 可以添加更多通知处理

    async def run_stdio(self) -> None:
        """在 stdio 模式下运行服务器

        【执行流程】
            ╔═══════════════════════════════════════════════════════════════════╗
            ║ while self._running:                                         ║
            ║   → 从 stdin 读取消息                                          ║
            ║   → response = await handle_message(message)                    ║
            ║   → 写入 stdout                                               ║
            ╚═══════════════════════════════════════════════════════════════════╝

        【技术点】stdio 通信格式
            与 LSP 相同，使用 Content-Length 头：
            Content-Length: {json_length}\r\n
            \r\n
            {json_body}

        Examples:
            >>> await server.run_stdio()
        """
        self._running = True

        async def read_messages() -> AsyncIterator[Dict[str, Any]]:
            """从 stdin 读取消息"""
            reader = sys.stdin.buffer
            buffer = b""

            while self._running:
                # 读取消息头
                header_end = buffer.find(b"\r\n\r\n")
                while header_end == -1:
                    chunk = await asyncio.to_thread(reader.read, 4096)
                    if not chunk:
                        return
                    buffer += chunk
                    header_end = buffer.find(b"\r\n\r\n")

                # 解析 Content-Length
                header = buffer[:header_end].decode('utf-8', errors='ignore')
                content_length = None
                for line in header.split('\r\n'):
                    if line.lower().startswith('content-length:'):
                        content_length = int(line.split(':', 1)[1].strip())
                        break

                if content_length is None:
                    buffer = buffer[header_end + 4:]
                    continue

                # 读取消息体
                body_start = header_end + 4
                body_end = body_start + content_length

                while len(buffer) < body_end:
                    chunk = await asyncio.to_thread(reader.read, 4096)
                    if not chunk:
                        return
                    buffer += chunk

                body = buffer[body_start:body_end]
                buffer = buffer[body_end:]

                try:
                    message = json.loads(body.decode('utf-8'))
                    yield message
                except json.JSONDecodeError:
                    pass

        async def write_message(message: Dict[str, Any]) -> None:
            """写入消息到 stdout"""
            json_str = json.dumps(message, ensure_ascii=False)
            json_bytes = json_str.encode('utf-8')
            full_message = f"Content-Length: {len(json_bytes)}\r\n\r\n".encode('utf-8') + json_bytes

            await asyncio.to_thread(sys.stdout.buffer.write, full_message)
            await asyncio.to_thread(sys.stdout.buffer.flush)

        # 主循环
        try:
            async for message in read_messages():
                response = await self.handle_message(message)
                if response is not None:
                    await write_message(response)
        except (KeyboardInterrupt, asyncio.CancelledError):
            pass
        finally:
            self._running = False

    def stop(self) -> None:
        """停止服务器

        Examples:
            >>> server.stop()
        """
        self._running = False


__all__ = [
    "MCPServer",
]
