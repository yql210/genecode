"""
============================================================
LSP 客户端基类 (LSP Client Base)
============================================================

【设计模式】模板方法模式 (Template Method Pattern)
    定义 LSP 通信的骨架流程，子类实现具体细节

【设计模式】策略模式 (Strategy Pattern)
    不同的 LSP 客户端（Python、TypeScript 等）实现相同的接口

【技术点】JSON-RPC 2.0
    LSP 基于 JSON-RPC 2.0 协议：
    - Request: 期望响应的调用 (如 initialize)
    - Notification: 不期望响应的通知 (如 textDocument/didChange)
    - Response: 请求的响应

【技术点】异步子进程通信
    使用 asyncio.subprocess.Process 管理子进程
    通过 stdin/stdout 进行 JSON-RPC 通信

【执行流程】
    ╔═══════════════════════════════════════════════════════════════════╗
    ║ Step 1: start()  启动 LSP 进程                                     ║
    ║   → spawn_lsp_process()                                           ║
    ║   → 创建 stdin/stdout 管道                                        ║
    ╠═══════════════════════════════════════════════════════════════════╣
    ║ Step 2: _initialize()  初始化握手                                  ║
    ║   → 发送 initialize 请求                                          ║
    ║   → 等待 initialized 响应                                         ║
    ║   → 发送 initialized 通知                                         ║
    ╠═══════════════════════════════════════════════════════════════════╣
    ║ Step 3: send_request()  发送请求                                   ║
    ║   → 构造 JSON-RPC 消息                                            ║
    ║   → 添加 Content-Length 头                                        ║
    ║   → 写入 stdin                                                   ║
    ╠═══════════════════════════════════════════════════════════════════╣
    ║ Step 4: _read_response()  读取响应                                 ║
    ║   → 从 stdout 读取 Content-Length                                 ║
    ║   → 读取指定长度的 JSON 体                                         ║
    ║   → 解析响应                                                      ║
    ╠═══════════════════════════════════════════════════════════════════╣
    ║ Step 5: stop()  关闭连接                                          ║
    ║   → 发送 shutdown 请求                                            ║
    ║   → 发送 exit 通知                                                ║
    ║   → 终止进程                                                      ║
    ╚═══════════════════════════════════════════════════════════════════╝

【相关文件】
    - LSPManager: genecode/extensions/lsp/manager.py
    - 协议定义: genecode/extensions/lsp/protocol.py
    - Python 实现: genecode/extensions/lsp/python.py
"""

from __future__ import annotations

import asyncio
from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional

from genecode.extensions.lsp.protocol import (
    DiagnosticSeverity,
    encode_lsp_message,
    LSPMethod,
    LSPNotification,
    LSPRequest,
    LSPResponse,
)


class LSPClient(ABC):
    """LSP 客户端基类

    【模板方法模式】
        定义 LSP 通信的标准流程，子类只需提供语言特定的配置。

    【生命周期】
        LSP 客户端的生命周期分为三个阶段：
        1. 启动阶段: start() → _initialize()
        2. 运行阶段: send_request() → _read_response()
        3. 关闭阶段: stop()

    【使用示例】
        >>> client = PythonLSPClient()
        >>> await client.start()
        >>> diagnostics = await client.get_diagnostics("main.py")
        >>> await client.stop()

    Args:
        command: LSP 服务器命令（如 "pylsp"）
        args: 命令参数列表

    Attributes:
        command: LSP 服务器命令
        args: 命令参数
        process: 子进程对象
        request_id: 当前请求 ID
        root_uri: 项目根目录 URI
        initialized: 是否已完成初始化握手

    Raises:
        RuntimeError: 进程未启动时调用方法
        LSPError: LSP 通信错误

    See Also:
        - LSPManager: genecode/extensions/lsp/manager.py
        - PythonLSPClient: genecode/extensions/lsp/python.py
    """

    def __init__(self, command: str, args: List[str] | None = None) -> None:
        """初始化 LSP 客户端

        Args:
            command: LSP 服务器命令（如 "pylsp"）
            args: 命令参数列表（可选）
        """
        self.command: str = command
        self.args: List[str] = args or []
        self.process: Optional[asyncio.subprocess.Process] = None
        self.request_id: int = 0
        self.root_uri: Optional[str] = None
        self.initialized: bool = False

    @abstractmethod
    def get_file_extensions(self) -> List[str]:
        """获取此客户端支持的文件扩展名

        【技术点】文件类型路由
            LSPManager 根据文件扩展名选择合适的 LSP 客户端。

        Returns:
            支持的文件扩展名列表（如 [".py", ".pyi"]）

        Examples:
            >>> PythonLSPClient().get_file_extensions()
            ['.py', '.pyi']
        """
        pass

    async def start(
        self,
        root_path: str,
        root_uri: Optional[str] = None
    ) -> None:
        """启动 LSP 服务器进程

        【执行流程】
            ╔═══════════════════════════════════════════════════════════════════╗
            ║ Step 1: 启动子进程                                              ║
            ║   → asyncio.create_subprocess_exec()                          ║
            ║   → stdin=PIPE, stdout=PIPE, stderr=PIPE                       ║
            ╠═══════════════════════════════════════════════════════════════════╣
            ║ Step 2: 设置根路径                                              ║
            ║   → self.root_uri = root_uri or f"file://{root_path}"          ║
            ╠═══════════════════════════════════════════════════════════════════╣
            ║ Step 3: 执行初始化握手                                          ║
            ║   → await self._initialize()                                  ║
            ╚═══════════════════════════════════════════════════════════════════╝

        Args:
            root_path: 项目根目录路径
            root_uri: 项目根目录 URI（可选，默认为 file:// 开头）

        Raises:
            RuntimeError: 进程已启动
            OSError: 无法启动进程
            LSPError: 初始化失败

        Examples:
            >>> await client.start("/path/to/project")
        """
        if self.process is not None:
            raise RuntimeError(f"{self.command} 进程已启动")

        # 启动子进程
        self.process = await asyncio.create_subprocess_exec(
            self.command,
            *self.args,
            stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE
        )

        if self.process.stdin is None or self.process.stdout is None:
            raise RuntimeError(f"无法启动 {self.command} 进程")

        # 设置根 URI
        self.root_uri = root_uri or f"file://{root_path}"

        # 执行初始化握手
        await self._initialize()

    async def _initialize(self) -> None:
        """执行 LSP 初始化握手

        【技术点】LSP 初始化流程
            LSP 规范定义了严格的初始化流程：
            1. 客户端发送 initialize 请求
            2. 服务器返回 capabilities
            3. 客户端发送 initialized 通知

        【执行流程】
            ╔═══════════════════════════════════════════════════════════════════╗
            ║ Client                               Server                    ║
            ╠═══════════════════════════════════════════════════════════════════╣
            ║ ───────────────────────────────────────────────────────────────▶ ║
            ║ initialize 请求                                                 ║
            ║ ◀──────────────────────────────────────────────────────────────  ║
            ║ initialize 响应 (capabilities)                                 ║
            ║ ───────────────────────────────────────────────────────────────▶ ║
            ║ initialized 通知                                               ║
            ╚═══════════════════════════════════════════════════════════════════╝

        Raises:
            LSPError: 初始化失败
        """
        # 发送 initialize 请求
        init_params = {
            "processId": None,
            "rootUri": self.root_uri,
            "capabilities": {
                "textDocument": {
                    "hover": {"contentFormat": ["markdown", "plaintext"]},
                    "completion": {
                        "completionItem": {
                            "snippetSupport": True,
                            "commitCharactersSupport": True
                        }
                    },
                    "definition": {"dynamicRegistration": True},
                    "references": {"dynamicRegistration": True},
                    "documentSymbol": {
                        "dynamicRegistration": True,
                        "hierarchicalDocumentSymbolSupport": True
                    },
                    "publishDiagnostics": {}
                }
            },
            "workspace": {
                "applyEdit": True
            }
        }

        response = await self._send_request(
            LSPMethod.INITIALIZE,
            init_params
        )

        if response.is_error():
            error = response.error
            raise LSPError(
                f"初始化失败: {error['message']}",
                code=error.get('code')
            )

        # 发送 initialized 通知
        notification = LSPNotification(method=LSPMethod.INITIALIZED)
        await self._send_notification(notification)

        self.initialized = True

    async def get_diagnostics(self, file_path: str) -> List[Dict[str, Any]]:
        """获取文件诊断信息

        【技术点】LSP 诊断系统
            诊断信息通过 textDocument/publishDiagnostics 通知异步推送。
            由于是通知，我们无法直接获取响应。
            实际实现需要订阅诊断通知并缓存结果。

        【简化实现】
            这里我们使用 didOpen 触发诊断，然后等待一段时间让服务器推送。

        Args:
            file_path: 文件路径

        Returns:
            诊断信息列表，每个诊断包含：
            - range: 位置范围
            - severity: 严重程度（1=Error, 2=Warning, etc.）
            - message: 诊断消息
            - source: 诊断来源（如 "pylsp"）

        Examples:
            >>> diagnostics = await client.get_diagnostics("main.py")
            >>> for d in diagnostics:
            ...     print(f"{d['severity']}: {d['message']}")
        """
        # TODO: 实现诊断通知订阅机制
        # 简化实现：返回空列表
        return []

    async def get_symbols(self, file_path: str) -> List[Dict[str, Any]]:
        """获取文档符号

        【技术点】LSP 符号系统
            documentSymbol 返回文档中的所有符号（类、函数、变量等）。
            符号可以是扁平列表，也可以是分层结构。

        Args:
            file_path: 文件路径

        Returns:
            符号列表，每个符号包含：
            - name: 符号名称
            - kind: 符号类型（Class=5, Function=12, Variable=13, etc.）
            - range: 定义范围
            - selectionRange: 选择范围
            - children: 子符号（可选）

        Examples:
            >>> symbols = await client.get_symbols("main.py")
            >>> for s in symbols:
            ...     print(f"{s['kind']}: {s['name']}")
        """
        uri = f"file://{file_path}"

        response = await self._send_request(
            LSPMethod.TEXT_DOCUMENT_DOCUMENT_SYMBOL,
            {
                "textDocument": {"uri": uri},
                "position": {"line": 0, "character": 0}
            }
        )

        if response.is_error():
            return []

        return response.result or []

    async def get_completions(
        self,
        file_path: str,
        line: int,
        character: int
    ) -> List[Dict[str, Any]]:
        """获取代码补全

        【技术点】LSP 补全系统
            completion 请求返回指定位置的补全项列表。

        Args:
            file_path: 文件路径
            line: 行号（从 0 开始）
            character: 字符位置（从 0 开始）

        Returns:
            补全项列表，每个补全项包含：
            - label: 补全文本
            - kind: 补全类型（Function=3, Variable=6, etc.）
            - detail: 详细信息（如类型）
            - documentation: 文档字符串
            - sortText: 排序文本
            - insertText: 插入文本
            - textEdit: 编辑操作

        Examples:
            >>> completions = await client.get_completions("main.py", 10, 5)
            >>> for c in completions:
            ...     print(f"{c['label']}: {c.get('detail', '')}")
        """
        uri = f"file://{file_path}"

        response = await self._send_request(
            LSPMethod.TEXT_DOCUMENT_COMPLETION,
            {
                "textDocument": {"uri": uri},
                "position": {"line": line, "character": character},
                "context": {"triggerKind": 1}
            }
        )

        if response.is_error():
            return []

        result = response.result
        if isinstance(result, dict):
            # 某些 LSP 返回 CompletionList
            items = result.get("items", [])
        else:
            items = result or []

        return items

    async def _send_request(
        self,
        method: str,
        params: Optional[Dict[str, Any]] = None,
        timeout: float = 30.0
    ) -> LSPResponse:
        """发送 LSP 请求并等待响应

        【执行流程】
            ╔═══════════════════════════════════════════════════════════════════╗
            ║ Step 1: 构造请求                                                ║
            ║   → request = LSPRequest(id=self._next_id(), method, params)    ║
            ╠═══════════════════════════════════════════════════════════════════╣
            ║ Step 2: 编码并发送                                              ║
            ║   → encoded = encode_lsp_message(request)                      ║
            ║   → self.process.stdin.write(encoded)                          ║
            ╠═══════════════════════════════════════════════════════════════════╣
            ║ Step 3: 读取响应                                                ║
            ║   → response = await self._read_response(request.id, timeout)  ║
            ╠═══════════════════════════════════════════════════════════════════╣
            ║ Step 4: 返回结果                                                ║
            ║   → return response                                            ║
            ╚═══════════════════════════════════════════════════════════════════╝

        Args:
            method: LSP 方法名
            params: 方法参数
            timeout: 超时时间（秒）

        Returns:
            LSP 响应对象

        Raises:
            RuntimeError: 进程未启动
            asyncio.TimeoutError: 响应超时
            LSPError: 通信错误
        """
        if self.process is None or self.process.stdin is None:
            raise RuntimeError("LSP 进程未启动")

        # 构造请求
        request = LSPRequest(id=self._next_id(), method=method, params=params)

        # 发送请求
        encoded = encode_lsp_message(request)
        self.process.stdin.write(encoded)
        await self.process.stdin.drain()

        # 读取响应
        return await self._read_response(request.id, timeout)

    async def _send_notification(
        self,
        notification: LSPNotification
    ) -> None:
        """发送 LSP 通知（不期望响应）

        Args:
            notification: LSP 通知对象

        Raises:
            RuntimeError: 进程未启动
        """
        if self.process is None or self.process.stdin is None:
            raise RuntimeError("LSP 进程未启动")

        encoded = encode_lsp_message(notification)
        self.process.stdin.write(encoded)
        await self.process.stdin.drain()

    async def _read_response(
        self,
        request_id: int,
        timeout: float = 30.0
    ) -> LSPResponse:
        """读取 LSP 响应

        【执行流程】
            ╔═══════════════════════════════════════════════════════════════════╗
            ║ 输入: request_id=1, timeout=30                                  ║
            ╠═══════════════════════════════════════════════════════════════════╣
            ║ Step 1: 读取消息头                                              ║
            ║   → 读取直到 \r\n\r\n                                          ║
            ║   → 解析 Content-Length                                        ║
            ╠═══════════════════════════════════════════════════════════════════╣
            ║ Step 2: 读取消息体                                              ║
            ║   → 读取 Content-Length 字节                                    ║
            ╠═══════════════════════════════════════════════════════════════════╣
            ║ Step 3: 解析 JSON                                               ║
            ║   → response = LSPResponse.from_dict(json_data)                 ║
            ╠═══════════════════════════════════════════════════════════════════╣
            ║ Step 4: 检查 ID 匹配                                            ║
            ║   → if response['id'] == request_id: return                     ║
            ╚═══════════════════════════════════════════════════════════════════╝

        【技术点】异步超时处理
            使用 asyncio.wait_for() 实现超时控制。

        Args:
            request_id: 请求 ID
            timeout: 超时时间（秒）

        Returns:
            LSP 响应对象

        Raises:
            asyncio.TimeoutError: 响应超时
            LSPError: 解析错误
        """
        if self.process is None or self.process.stdout is None:
            raise RuntimeError("LSP 进程未启动")

        async def read_message() -> LSPResponse:
            """读取单条消息"""
            # 读取消息头
            header_lines = []
            while True:
                line = await self.process.stdout.readline()
                if not line:
                    raise LSPError("LSP 进程意外关闭")

                line_str = line.decode('utf-8').strip()
                if not line_str:
                    break  # 空行表示头结束
                header_lines.append(line_str)

            # 解析 Content-Length
            content_length = None
            for header_line in header_lines:
                if header_line.lower().startswith('content-length:'):
                    content_length = int(header_line.split(':', 1)[1].strip())
                    break

            if content_length is None:
                raise LSPError("未找到 Content-Length 头")

            # 读取消息体
            body_bytes = await self.process.stdout.readexactly(content_length)
            body_str = body_bytes.decode('utf-8')

            # 解析 JSON
            import json
            data = json.loads(body_str)
            return LSPResponse.from_dict(data)

        # 等待匹配的响应（忽略其他通知）
        start_time = asyncio.get_event_loop().time()
        remaining_timeout = timeout

        while remaining_timeout > 0:
            try:
                response = await asyncio.wait_for(
                    read_message(),
                    remaining_timeout
                )

                # 检查是否是我们等待的响应
                if hasattr(response, 'id') and response.id == request_id:
                    return response

                # 更新剩余超时时间
                elapsed = asyncio.get_event_loop().time() - start_time
                remaining_timeout = timeout - elapsed

            except asyncio.TimeoutError:
                raise

        raise asyncio.TimeoutError(f"等待 LSP 响应超时 (request_id={request_id})")

    def _next_id(self) -> int:
        """获取下一个请求 ID

        【技术点】请求 ID 生成
            简单递增方式生成唯一请求 ID。
            线程安全：LSPClient 不同步调用，所以不需要加锁。

        Returns:
            下一个请求 ID
        """
        self.request_id += 1
        return self.request_id

    async def stop(self) -> None:
        """停止 LSP 服务器

        【执行流程】
            ╔═══════════════════════════════════════════════════════════════════╗
            ║ Step 1: 发送 shutdown 请求                                        ║
            ║   → await self._send_request("shutdown")                         ║
            ╠═══════════════════════════════════════════════════════════════════╣
            ║ Step 2: 发送 exit 通知                                            ║
            ║   → notification = LSPNotification("exit")                       ║
            ║   → await self._send_notification(notification)                  ║
            ╠═══════════════════════════════════════════════════════════════════╣
            ║ Step 3: 等待进程结束                                            ║
            ║   → await self.process.wait()                                   ║
            ╠═══════════════════════════════════════════════════════════════════╣
            ║ Step 4: 清理状态                                                ║
            ║   → self.process = None                                         ║
            ║   → self.initialized = False                                     ║
            ╚═══════════════════════════════════════════════════════════════════╝

        【注意】
            LSP 规范要求先发送 shutdown，再发送 exit。
            exit 是通知，不需要等待响应。
        """
        if self.process is None:
            return

        try:
            # 发送 shutdown 请求
            if self.initialized:
                await self._send_request(LSPMethod.SHUTDOWN, {})

            # 发送 exit 通知
            notification = LSPNotification(method=LSPMethod.EXIT)
            await self._send_notification(notification)

            # 等待进程结束
            await asyncio.wait_for(self.process.wait(), timeout=5.0)

        except (asyncio.TimeoutError, LSPError, BrokenPipeError):
            # 强制终止
            if self.process:
                self.process.terminate()
                try:
                    await asyncio.wait_for(self.process.wait(), timeout=2.0)
                except asyncio.TimeoutError:
                    self.process.kill()
                    await self.process.wait()

        finally:
            self.process = None
            self.initialized = False


class LSPError(Exception):
    """LSP 通信错误

    Args:
        message: 错误消息
        code: 错误码（可选）
    """

    def __init__(self, message: str, code: Optional[int] = None) -> None:
        super().__init__(message)
        self.code = code

    def __str__(self) -> str:
        if self.code is not None:
            return f"[LSP Error {self.code}] {super().__str__()}"
        return super().__str__()
