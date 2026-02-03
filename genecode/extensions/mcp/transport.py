"""
============================================================
MCP 传输层 (MCP Transport Layer)
============================================================

【设计模式】策略模式 (Strategy Pattern)
    不同的传输方式实现统一接口

【技术点】MCP 协议
    Model Context Protocol - AI 工具调用标准协议
    基于 JSON-RPC 2.0，支持 tools/resources/prompts

    官方规范: https://modelcontextprotocol.io/

【技术点】传输层抽象
    MCP 支持多种传输方式：
    - stdio: 标准输入输出（子进程通信）
    - SSE: HTTP Server-Sent Events
    - WebSocket: 双向实时通信

【架构说明】
    ╔═══════════════════════════════════════════════════════════════════╗
    ║                       MCP 传输层架构                               ║
    ╠═══════════════════════════════════════════════════════════════════╣
    ║                                                                 ║
    ║   ┌─────────────────────────────────────────────────────────┐   ║
    ║   │              MCPClient / MCPServer                     │   ║
    ║   │  ┌─────────────────────────────────────────────────┐   │   ║
    ║   │  │  transport: MCPTransport (抽象接口)              │   │   ║
    ║   │  └─────────────────────────────────────────────────┘   │   ║
    ║   └──────────────────────┬──────────────────────────────────┘   ║
    ║                          │ 使用                                 ║
    ║                          ▼                                     ║
    ║   ┌─────────────────────────────────────────────────────────┐   ║
    ║   │              MCPTransport (抽象基类)                      │   ║
    ║   │  - start(): 启动连接                                      │   ║
    ║   │  - send(): 发送消息                                       │   ║
    ║   │  - receive(): 接收消息                                     │   ║
    ║   │  - close(): 关闭连接                                      │   ║
    ║   └──────────────────────┬──────────────────────────────────┘   ║
    ║                          │ 继承                                 ║
    ║          ┌───────────────┼───────────────┐                     ║
    ║          ▼               ▼               ▼                     ║
    ║   ┌──────────┐    ┌──────────┐    ┌──────────┐               ║
    ║   │  Stdio   │    │    SSE   │    │WebSocket │               ║
    ║   │Transport │    │Transport │    │Transport │               ║
    ║   └──────────┘    └──────────┘    └──────────┘               ║
    ║       (实现)          (预留)          (预留)                   ║
    ║                                                                 ║
    ╚═══════════════════════════════════════════════════════════════════╝

【执行流程】
    ╔═══════════════════════════════════════════════════════════════════╗
    ║ StdioTransport 生命周期                                          ║
    ╠═══════════════════════════════════════════════════════════════════╣
    ║ Step 1: start()                                                  ║
    ║   → asyncio.create_subprocess_exec(command)                      ║
    ║   → 获取 stdin/stdout 管道                                       ║
    ╠═══════════════════════════════════════════════════════════════════╣
    ║ Step 2: send(message)                                           ║
    ║   → 写入 stdin                                                   ║
    ╠═══════════════════════════════════════════════════════════════════╣
    ║ Step 3: receive()                                                ║
    ║   → 从 stdout 读取消息                                           ║
    ╠═══════════════════════════════════════════════════════════════════╣
    ║ Step 4: close()                                                  ║
    ║   → 终止子进程                                                   ║
    ╚═══════════════════════════════════════════════════════════════════╝

【功能】
    - 传输层抽象接口
    - Stdio 传输实现
    - 消息序列化/反序列化

【相关文件】
    - MCPClient: genecode/extensions/mcp/client.py
    - MCPServer: genecode/extensions/mcp/server.py
    - MCPManager: genecode/extensions/mcp/manager.py
"""

from __future__ import annotations

import asyncio
import json
from abc import ABC, abstractmethod
from typing import Any, AsyncIterator, Dict, Optional


# ============================================================
# MCP 传输层抽象 (MCP Transport Abstract)
# ============================================================


class MCPTransport(ABC):
    """MCP 传输层抽象基类

    【策略模式】
        定义传输层的统一接口，不同传输方式实现此接口。

    【生命周期】
        start() → send()/receive() → close()

    Args:
        config: 传输层配置

    Attributes:
        config: 原始配置
        started: 是否已启动
    """

    def __init__(self, config: Dict[str, Any]) -> None:
        """初始化传输层

        Args:
            config: 传输层配置
        """
        self.config = config
        self.started = False

    @abstractmethod
    async def start(self) -> None:
        """启动传输层连接

        Raises:
            RuntimeError: 已启动时重复调用
            OSError: 连接失败
        """
        pass

    @abstractmethod
    async def send(self, message: Dict[str, Any]) -> None:
        """发送消息

        Args:
            message: JSON-RPC 消息字典

        Raises:
            RuntimeError: 未启动时调用
            OSError: 发送失败
        """
        pass

    @abstractmethod
    async def receive(self) -> AsyncIterator[Dict[str, Any]]:
        """接收消息流

        Yields:
            接收到的消息字典

        Raises:
            RuntimeError: 未启动时调用
            OSError: 接收失败
        """
        pass

    @abstractmethod
    async def close(self) -> None:
        """关闭传输层连接

        Raises:
            OSError: 关闭失败
        """
        pass


# ============================================================
# Stdio 传输层 (Stdio Transport)
# ============================================================


class StdioTransport(MCPTransport):
    """stdio 传输层

    【技术点】子进程通信
        使用 asyncio.subprocess.Process 管理子进程
        通过 stdin/stdout 进行 JSON-RPC 通信

    【消息格式】
        与 LSP 相同，使用 Content-Length 头：
        Content-Length: {json_length}\r\n
        \r\n
        {json_body}

    【配置】
        {
            "command": "npx",
            "args": ["@modelcontextprotocol/server-filesystem", "/path"],
            "env": {}  # 可选的环境变量
        }

    Examples:
        >>> transport = StdioTransport({
        ...     "command": "npx",
        ...     "args": ["@modelcontextprotocol/server-filesystem", "/allowed"]
        ... })
        >>> await transport.start()
        >>> await transport.send({"jsonrpc": "2.0", "id": 1, "method": "ping"})
        >>> async for msg in transport.receive():
        ...     print(msg)
        >>> await transport.close()
    """

    def __init__(self, config: Dict[str, Any]) -> None:
        """初始化 stdio 传输层

        Args:
            config: 配置字典，必须包含 command 和可选的 args
        """
        super().__init__(config)
        self.command: str = config["command"]
        self.args: list[str] = config.get("args", [])
        self.env: Optional[Dict[str, str]] = config.get("env")

        self.process: Optional[asyncio.subprocess.Process] = None
        self._receive_task: Optional[asyncio.Task] = None

    async def start(self) -> None:
        """启动子进程

        【执行流程】
            ╔═══════════════════════════════════════════════════════════════════╗
            ║ Step 1: 创建子进程                                              ║
            ║   → asyncio.create_subprocess_exec()                          ║
            ║   → stdin=PIPE, stdout=PIPE, stderr=PIPE                       ║
            ╠═══════════════════════════════════════════════════════════════════╣
            ║ Step 2: 验证管道                                                ║
            ║   → 检查 stdin 和 stdout 是否可用                               ║
            ╠═══════════════════════════════════════════════════════════════════╣
            ║ Step 3: 启动接收任务                                          ║
            ║   → self._receive_task = asyncio.create_task(...)              ║
            ╚═══════════════════════════════════════════════════════════════════╝

        Raises:
            RuntimeError: 已启动时重复调用
            OSError: 启动失败
        """
        if self.started:
            raise RuntimeError("Transport 已启动")

        # 创建子进程
        self.process = await asyncio.create_subprocess_exec(
            self.command,
            *self.args,
            stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            env=self.env,
        )

        if self.process.stdin is None or self.process.stdout is None:
            raise RuntimeError(f"无法启动 {self.command} 进程")

        self.started = True

    async def send(self, message: Dict[str, Any]) -> None:
        """发送消息到子进程

        【执行流程】
            ╔═══════════════════════════════════════════════════════════════════╗
            ║ Step 1: 序列化 JSON                                            ║
            ║   → json_str = json.dumps(message)                             ║
            ╠═══════════════════════════════════════════════════════════════════╣
            ║ Step 2: 构造消息头                                              ║
            ║   → header = f"Content-Length: {len(json_bytes)}\\r\\n\\r\\n"   ║
            ╠═══════════════════════════════════════════════════════════════════╣
            ║ Step 3: 写入 stdin                                             ║
            ║   → self.process.stdin.write(full_message)                     ║
            ║   → await self.process.stdin.drain()                          ║
            ╚═══════════════════════════════════════════════════════════════════╝

        Args:
            message: JSON-RPC 消息字典

        Raises:
            RuntimeError: 未启动时调用
            OSError: 发送失败
        """
        if not self.started or self.process is None or self.process.stdin is None:
            raise RuntimeError("Transport 未启动")

        # 序列化消息
        json_str = json.dumps(message, ensure_ascii=False)
        json_bytes = json_str.encode("utf-8")

        # 构造消息
        full_message = f"Content-Length: {len(json_bytes)}\r\n\r\n".encode("utf-8") + json_bytes

        # 发送
        self.process.stdin.write(full_message)
        await self.process.stdin.drain()

    async def receive(self) -> AsyncIterator[Dict[str, Any]]:
        """接收消息流

        【执行流程】
            ╔═══════════════════════════════════════════════════════════════════╗
            ║ while True:                                                    ║
            ║   → 读取消息头 (Content-Length)                                 ║
            ║   → 读取消息体 (指定字节数)                                     ║
            ║   → 解析 JSON                                                  ║
            ║   → yield message                                              ║
            ╚═══════════════════════════════════════════════════════════════════╝

        Yields:
            接收到的消息字典

        Raises:
            RuntimeError: 未启动时调用
            OSError: 接收失败

        Examples:
            >>> async for message in transport.receive():
            ...     if message.get("method") == "tools/call":
            ...         handle_tool_call(message)
        """
        if not self.started or self.process is None or self.process.stdout is None:
            raise RuntimeError("Transport 未启动")

        while True:
            try:
                # 读取消息头
                header_lines = []
                while True:
                    line = await self.process.stdout.readline()
                    if not line:
                        return  # EOF

                    line_str = line.decode("utf-8").strip()
                    if not line_str:
                        break  # 空行表示头结束
                    header_lines.append(line_str)

                # 解析 Content-Length
                content_length = None
                for header_line in header_lines:
                    if header_line.lower().startswith("content-length:"):
                        content_length = int(header_line.split(":", 1)[1].strip())
                        break

                if content_length is None:
                    continue  # 跳过无效消息

                # 读取消息体
                body_bytes = await self.process.stdout.readexactly(content_length)
                body_str = body_bytes.decode("utf-8")

                # 解析 JSON
                message = json.loads(body_str)
                yield message

            except (asyncio.IncompleteReadError, json.JSONDecodeError):
                # 连接关闭或消息无效
                return

    async def close(self) -> None:
        """关闭传输层

        【执行流程】
            ╔═══════════════════════════════════════════════════════════════════╗
            ║ Step 1: 终止子进程                                              ║
            ║   → self.process.terminate()                                   ║
            ╠═══════════════════════════════════════════════════════════════════╣
            ║ Step 2: 等待结束                                                ║
            ║   → await self.process.wait()                                  ║
            ╠═══════════════════════════════════════════════════════════════════╣
            ║ Step 3: 清理状态                                                ║
            ║   → self.process = None                                         ║
            ║   → self.started = False                                        ║
            ╚═══════════════════════════════════════════════════════════════════╝
        """
        if self.process is not None:
            try:
                self.process.terminate()
                await asyncio.wait_for(self.process.wait(), timeout=5.0)
            except (asyncio.TimeoutError, OSError):
                self.process.kill()
                await self.process.wait()

            self.process = None

        self.started = False


# ============================================================
# SSE 传输层 (SSE Transport) - 预留
# ============================================================


class SSETransport(MCPTransport):
    """SSE 传输层（预留）

    【技术点】Server-Sent Events
        SSE 是 HTTP 的单向推送协议。
        适用于需要 HTTP 兼容性的场景。

    【状态】
        当前为预留实现，完整实现需要 aiohttp 或 httpx。

    【配置】
        {
            "url": "https://example.com/mcp",
            "headers": {"Authorization": "Bearer ..."}
        }
    """

    def __init__(self, config: Dict[str, Any]) -> None:
        """初始化 SSE 传输层（预留）

        Args:
            config: 配置字典，包含 url 和可选的 headers
        """
        super().__init__(config)
        self.url: str = config["url"]
        self.headers: Dict[str, str] = config.get("headers", {})

    async def start(self) -> None:
        """启动 SSE 连接（预留）"""
        raise NotImplementedError("SSE 传输层尚未实现")

    async def send(self, message: Dict[str, Any]) -> None:
        """发送消息（预留）"""
        raise NotImplementedError("SSE 传输层尚未实现")

    async def receive(self) -> AsyncIterator[Dict[str, Any]]:
        """接收消息（预留）"""
        raise NotImplementedError("SSE 传输层尚未实现")
        yield  # pragma: no cover

    async def close(self) -> None:
        """关闭连接（预留）"""
        raise NotImplementedError("SSE 传输层尚未实现")


# ============================================================
# 传输层工厂 (Transport Factory)
# ============================================================


def create_transport(config: Dict[str, Any]) -> MCPTransport:
    """创建传输层实例

    【工厂模式】
        根据配置中的类型创建对应的传输层实例。

    【支持的类型】
        - "stdio": StdioTransport（默认）
        - "sse": SSETransport（预留）

    Args:
        config: 配置字典，必须包含 "type" 字段

    Returns:
        传输层实例

    Raises:
        ValueError: 不支持的传输类型

    Examples:
        >>> # stdio 传输
        >>> transport = create_transport({
        ...     "type": "stdio",
        ...     "command": "npx",
        ...     "args": ["@modelcontextprotocol/server-filesystem"]
        ... })
        >>>
        >>> # sse 传输
        >>> transport = create_transport({
        ...     "type": "sse",
        ...     "url": "https://example.com/mcp"
        ... })
    """
    transport_type = config.get("type", "stdio")

    if transport_type == "stdio":
        return StdioTransport(config)
    elif transport_type == "sse":
        return SSETransport(config)
    else:
        raise ValueError(f"不支持的传输类型: {transport_type}")


# ============================================================
# 导出 (Exports)
# ============================================================

__all__ = [
    "MCPTransport",
    "StdioTransport",
    "SSETransport",
    "create_transport",
]
