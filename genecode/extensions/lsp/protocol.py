"""
============================================================
LSP 协议定义 (LSP Protocol Definitions)
============================================================

【模块说明】
    定义 Language Server Protocol 的常量、类型和工具函数

【架构说明】
    ╔═══════════════════════════════════════════════════════════════════╗
    ║                       LSP 协议层级                                 ║
    ╠═══════════════════════════════════════════════════════════════════╣
    ║                                                                 ║
    ║   ┌─────────────────────────────────────────────────────────┐   ║
    ║   │              LSP 方法 (定义于此)                        │   ║
    ║   │  - initialize, shutdown, exit                           │   ║
    ║   │  - textDocument/* (文档操作)                            │   ║
    ║   │  - workspace/* (工作区操作)                             │   ║
    ║   └─────────────────────────────────────────────────────────┘   ║
    ║                          │                                     ║
    ║                          ▼                                     ║
    ║   ┌─────────────────────────────────────────────────────────┐   ║
    ║   │              JSON-RPC 2.0 协议层                        │   ║
    ║   │  - Request (期望响应的调用)                             │   ║
    ║   │  - Notification (不期望响应的通知)                       │   ║
    ║   │  - Response (请求的响应)                                │   ║
    ║   └─────────────────────────────────────────────────────────┘   ║
    ║                          │                                     ║
    ║                          ▼                                     ║
    ║   ┌─────────────────────────────────────────────────────────┐   ║
    ║   │              消息传输格式                                │   ║
    ║   │  Content-Length: {length}\r\n\r\n{json_body}            │   ║
    ║   └─────────────────────────────────────────────────────────┘   ║
    ║                                                                 ║
    ╚═══════════════════════════════════════════════════════════════════╝

【设计模式】
    - 常量模式: 使用枚举和常量定义协议值
    - 不可变对象: 使用 dataclass 定义不可变的消息类型

【技术点】LSP (Language Server Protocol)
    LSP 是 IDE 和语言服务器之间的标准化协议。
    定义了代码补全、诊断、导航等功能的统一接口。

    官方规范: https://microsoft.github.io/language-server-protocol/

【技术点】JSON-RPC 2.0
    LSP 基于 JSON-RPC 2.0 协议。
    - Request: 必须有 id 字段，期望响应
    - Notification: 无 id 字段，不期望响应
    - Response: 与请求的 id 对应

    JSON-RPC 请求示例:
    {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "initialize",
        "params": {...}
    }

【功能】
    - LSP 方法常量 (initialize, shutdown, etc.)
    - LSP 错误码定义
    - 消息序列化/反序列化函数
    - Content-Length 头解析

【相关文件】
    - LSPClient: genecode/extensions/lsp/client.py
    - PythonLSPClient: genecode/extensions/lsp/python.py
    - LSP 测试: tests/extensions/test_lsp.py
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from enum import IntEnum
from typing import Any, Dict, List, Optional, Union


# ============================================================
# LSP 方法常量 (LSP Method Constants)
# ============================================================

class LSPMethod:
    """LSP 方法常量

    【技术点】LSP 生命周期
        LSP 连接的生命周期分为三个阶段：
        1. 初始化阶段: initialize → initialized
        2. 运行阶段: 各种 textDocument/* 和 workspace/* 请求
        3. 关闭阶段: shutdown → exit

    【方法分类】
        - 生命周期方法: initialize, initialized, shutdown, exit
        - 文档同步: didOpen, didChange, didClose
        - 语言功能: completion, hover, definition, references, etc.
        - 工作区功能: didChangeWorkspaceFolders, etc.
    """

    # ========== 生命周期方法 ==========
    INITIALIZE = "initialize"
    INITIALIZED = "initialized"
    SHUTDOWN = "shutdown"
    EXIT = "exit"

    # ========== 文档同步 ==========
    TEXT_DOCUMENT_DID_OPEN = "textDocument/didOpen"
    TEXT_DOCUMENT_DID_CHANGE = "textDocument/didChange"
    TEXT_DOCUMENT_DID_CLOSE = "textDocument/didClose"
    TEXT_DOCUMENT_DID_SAVE = "textDocument/didSave"

    # ========== 语言功能 ==========
    TEXT_DOCUMENT_COMPLETION = "textDocument/completion"
    TEXT_DOCUMENT_HOVER = "textDocument/hover"
    TEXT_DOCUMENT_DEFINITION = "textDocument/definition"
    TEXT_DOCUMENT_TYPE_DEFINITION = "textDocument/typeDefinition"
    TEXT_DOCUMENT_IMPLEMENTATION = "textDocument/implementation"
    TEXT_DOCUMENT_REFERENCES = "textDocument/references"
    TEXT_DOCUMENT_DOCUMENT_SYMBOL = "textDocument/documentSymbol"
    TEXT_DOCUMENT_CODE_ACTION = "textDocument/codeAction"
    TEXT_DOCUMENT_CODE_LENS = "textDocument/codeLens"
    TEXT_DOCUMENT_FORMATTING = "textDocument/formatting"
    TEXT_DOCUMENT_RANGE_FORMATTING = "textDocument/rangeFormatting"
    TEXT_DOCUMENT_ON_TYPE_FORMATTING = "textDocument/onTypeFormatting"
    TEXT_DOCUMENT_RENAME = "textDocument/rename"
    TEXT_DOCUMENT_PREPARE_RENAME = "textDocument/prepareRename"
    TEXT_DOCUMENT_SIGNATURE_HELP = "textDocument/signatureHelp"
    TEXT_DOCUMENT_DOCUMENT_HIGHLIGHT = "textDocument/documentHighlight"
    TEXT_DOCUMENT_DOCUMENT_LINK = "textDocument/documentLink"
    TEXT_DOCUMENT_DOCUMENT_COLOR = "textDocument/documentColor"
    TEXT_DOCUMENT_FOLDING_RANGE = "textDocument/foldingRange"
    TEXT_DOCUMENT_SELECTION_RANGE = "textDocument/selectionRange"
    TEXT_DOCUMENT_SEMANTIC_TOKENS_FULL = "textDocument/semanticTokens/full"
    TEXT_DOCUMENT_SEMANTIC_TOKENS_RANGE = "textDocument/semanticTokens/range"
    TEXT_DOCUMENT_MONIKER = "textDocument/moniker"

    # ========== 诊断 ==========
    TEXT_DOCUMENT_PUBLISH_DIAGNOSTICS = "textDocument/publishDiagnostics"

    # ========== 工作区功能 ==========
    WORKSPACE_DID_CHANGE_WORKSPACE_FOLDERS = "workspace/didChangeWorkspaceFolders"
    WORKSPACE_DID_CHANGE_CONFIGURATION = "workspace/didChangeConfiguration"
    WORKSPACE_CONFIGURATION = "workspace/configuration"
    WORKSPACE_SYMBOL = "workspace/symbol"
    WORKSPACE_EXECUTE_COMMAND = "workspace/executeCommand"


# ============================================================
# LSP 错误码 (LSP Error Codes)
# ============================================================

class LSPErrorCodes(IntEnum):
    """LSP 错误码

    【技术点】JSON-RPC 错误响应
        错误响应格式:
        {
            "jsonrpc": "2.0",
            "id": 1,
            "error": {
                "code": -32700,
                "message": "Parse error",
                "data": null
            }
        }

    【错误码分类】
        - JSON-RPC 标准错误码: -32700 ~ -32000
        - LSP 特定错误码: -32900 ~ -32899
        - 服务器自定义错误码: 其他
    """

    # ========== JSON-RPC 标准错误码 ==========
    PARSE_ERROR = -32700
    INVALID_REQUEST = -32600
    METHOD_NOT_FOUND = -32601
    INVALID_PARAMS = -32602
    INTERNAL_ERROR = -32603

    # ========== JSON-RPC 保留错误码 ==========
    SERVER_ERROR_START = -32099
    SERVER_ERROR_END = -32000

    # ========== LSP 特定错误码 ==========
    REQUEST_CANCELLED = -32800
    CONTENT_MODIFIED = -32801


# ============================================================
# LSP 消息类型 (LSP Message Types)
# ============================================================

@dataclass
class LSPRequest:
    """LSP 请求消息

    【技术点】JSON-RPC Request
        请求消息必须包含:
        - jsonrpc: "2.0"
        - id: 请求标识符（数字或字符串）
        - method: 方法名
        - params: 方法参数（可选）

    【执行流程】
        Client 发送 Request → Server 处理 → Server 返回 Response
    """

    id: Union[int, str]
    method: str
    params: Optional[Dict[str, Any]] = None
    jsonrpc: str = "2.0"

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        result = {
            "jsonrpc": self.jsonrpc,
            "id": self.id,
            "method": self.method
        }
        if self.params is not None:
            result["params"] = self.params
        return result

    def to_json(self) -> str:
        """序列化为 JSON 字符串"""
        return json.dumps(self.to_dict(), ensure_ascii=False)


@dataclass
class LSPNotification:
    """LSP 通知消息

    【技术点】JSON-RPC Notification
        通知消息不需要响应，因此没有 id 字段。
        用于单向通知，如 textDocument/didChange。

    【使用场景】
        - 文档内容变化通知
        - 配置变化通知
        - 服务器端推送的进度通知
    """

    method: str
    params: Optional[Dict[str, Any]] = None
    jsonrpc: str = "2.0"

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        result = {
            "jsonrpc": self.jsonrpc,
            "method": self.method
        }
        if self.params is not None:
            result["params"] = self.params
        return result

    def to_json(self) -> str:
        """序列化为 JSON 字符串"""
        return json.dumps(self.to_dict(), ensure_ascii=False)


@dataclass
class LSPResponse:
    """LSP 响应消息

    【技术点】JSON-RPC Response
        响应消息必须包含:
        - jsonrpc: "2.0"
        - id: 与请求对应的 id
        - result: 成功时的结果
        - error: 失败时的错误信息

    【注意】result 和 error 是互斥的
    """

    id: Union[int, str]
    result: Optional[Any] = None
    error: Optional[Dict[str, Any]] = None
    jsonrpc: str = "2.0"

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "LSPResponse":
        """从字典创建响应对象"""
        return cls(
            id=data["id"],
            result=data.get("result"),
            error=data.get("error")
        )

    def is_success(self) -> bool:
        """检查响应是否成功"""
        return self.error is None

    def is_error(self) -> bool:
        """检查响应是否为错误"""
        return self.error is not None


# ============================================================
# LSP 诊断类型 (LSP Diagnostic Types)
# ============================================================

class DiagnosticSeverity(IntEnum):
    """诊断严重程度

    【技术点】LSP 诊断系统
        LSP 服务器通过 textDocument/publishDiagnostics 通知
        客户端代码问题。
    """

    ERROR = 1
    WARNING = 2
    INFORMATION = 3
    HINT = 4


# ============================================================
# LSP 位置类型 (LSP Position Types)
# ============================================================

@dataclass
class Position:
    """文档位置

    【技术点】LSP 位置表示
        LSP 使用从 0 开始的行列号：
        - line: 行号（从 0 开始）
        - character: 字符位置（从 0 开始，基于 UTF-16 代码单元）

    【示例】
        Position(line=0, character=0) 表示文件开头
        Position(line=5, character=10) 表示第 6 行第 11 个字符
    """

    line: int
    character: int

    def to_dict(self) -> Dict[str, int]:
        return {"line": self.line, "character": self.character}


@dataclass
class Range:
    """文档范围

    由开始和结束位置定义的范围。
    """

    start: Position
    end: Position

    def to_dict(self) -> Dict[str, Any]:
        return {
            "start": self.start.to_dict(),
            "end": self.end.to_dict()
        }


@dataclass
class Location:
    """位置定义

    包含文档 URI 和范围。
    """

    uri: str
    range: Range

    def to_dict(self) -> Dict[str, Any]:
        return {
            "uri": self.uri,
            "range": self.range.to_dict()
        }


# ============================================================
# LSP 工具函数 (LSP Utility Functions)
# ============================================================

def encode_lsp_message(message: Union[LSPRequest, LSPNotification]) -> bytes:
    """编码 LSP 消息为传输格式

    【技术点】LSP 消息格式
        LSP 使用类似 HTTP 的消息格式：
        Content-Length: {json_length}\r\n
        \r\n
        {json_body}

    【执行流程】
        ╔═══════════════════════════════════════════════════════════════════╗
        ║ Step 1: 将消息对象序列化为 JSON                                 ║
        ║   → json_str = message.to_json()                                ║
        ╠═══════════════════════════════════════════════════════════════════╣
        ║ Step 2: 计算 JSON 字节数（UTF-8 编码）                           ║
        ║   → content_length = len(json_str.encode('utf-8'))              ║
        ╠═══════════════════════════════════════════════════════════════════╣
        ║ Step 3: 构造消息头                                              ║
        ║   → header = f"Content-Length: {content_length}\\r\\n\\r\\n"     ║
        ╠═══════════════════════════════════════════════════════════════════╣
        ║ Step 4: 拼接头和体                                              ║
        ║   → full_message = header + json_str                            ║
        ╚═══════════════════════════════════════════════════════════════════╝

    Args:
        message: LSP 请求或通知消息

    Returns:
        编码后的消息字节

    Examples:
        >>> request = LSPRequest(id=1, method="initialize", params={...})
        >>> encoded = encode_lsp_message(request)
        >>> # 输出: b'Content-Length: 123\\r\\n\\r\\n{"jsonrpc":"2.0",...}'
    """
    json_str = message.to_json()
    content_length = len(json_str.encode('utf-8'))
    header = f"Content-Length: {content_length}\r\n\r\n"
    return (header + json_str).encode('utf-8')


def decode_lsp_message(data: bytes) -> List[Dict[str, Any]]:
    """解码 LSP 消息

    【技术点】流式消息解析
        LSP 消息可能是流式传输的，一次读取可能包含多条消息。

    【执行流程】
        ╔═══════════════════════════════════════════════════════════════════╗
        ║ 输入: b'Content-Length: 10\\r\\n\\r\\n{"a":1}Content-Length: 5...' ║
        ╠═══════════════════════════════════════════════════════════════════╣
        ║ Step 1: 按消息分隔符分割                                         ║
        ║   → 查找 \\r\\n\\r\\n 分隔头和体                                  ║
        ╠═══════════════════════════════════════════════════════════════════╣
        ║ Step 2: 解析 Content-Length                                     ║
        ║   → 从消息头提取长度                                           ║
        ╠═══════════════════════════════════════════════════════════════════╣
        ║ Step 3: 按长度提取 JSON 体                                       ║
        ║   → 读取指定长度的字节                                         ║
        ╠═══════════════════════════════════════════════════════════════════╣
        ║ Step 4: 解析 JSON                                               ║
        ║   → json.loads(body)                                           ║
        ╚═══════════════════════════════════════════════════════════════════╝

    Args:
        data: 原始消息字节

    Returns:
        解析后的 JSON 对象列表

    Examples:
        >>> data = b'Content-Length: 10\\r\\n\\r\\n{"a":1}'
        >>> messages = decode_lsp_message(data)
        >>> messages[0] == {"a": 1}
        True
    """
    messages = []
    remaining = data.decode('utf-8', errors='ignore')

    while remaining:
        # 查找消息头和体的分隔符
        header_end = remaining.find('\r\n\r\n')
        if header_end == -1:
            break

        # 提取并解析消息头
        header = remaining[:header_end]
        content_length = None
        for line in header.split('\r\n'):
            if line.startswith('Content-Length:'):
                content_length = int(line.split(':')[1].strip())
                break

        if content_length is None:
            break

        # 提取消息体
        body_start = header_end + 4  # 跳过 \r\n\r\n
        body_end = body_start + content_length

        if body_end > len(remaining):
            # 消息体不完整，等待更多数据
            break

        body = remaining[body_start:body_end]
        try:
            message = json.loads(body)
            messages.append(message)
        except json.JSONDecodeError:
            pass

        # 移动到下一条消息
        remaining = remaining[body_end:]

    return messages


# ============================================================
# 导出 (Exports)
# ============================================================

__all__ = [
    # 方法常量
    "LSPMethod",
    # 错误码
    "LSPErrorCodes",
    # 消息类型
    "LSPRequest",
    "LSPNotification",
    "LSPResponse",
    # 诊断类型
    "DiagnosticSeverity",
    # 位置类型
    "Position",
    "Range",
    "Location",
    # 工具函数
    "encode_lsp_message",
    "decode_lsp_message",
]
