"""
============================================================
Python LSP 客户端 (Python LSP Client)
============================================================

【设计模式】策略模式 (Strategy Pattern)
    实现 Python 特定的 LSP 客户端策略

【设计模式】模板方法模式 (Template Method Pattern)
    继承 LSPClient 基类，提供 Python 特定的配置

【技术点】python-lsp-server
    使用 pylsp 作为 Python 语言服务器。

    pylsp 是 Python 的官方语言服务器实现，
    基于 Python Language Server Protocol。

    【安装】
        pip install python-lsp-server

    【启动命令】
        pylsp

    【特性】
        - 代码诊断 (pylint, pyflakes, mccabe, pycodestyle)
        - 代码补全 (Jedi)
        - 定义跳转 (Jedi)
        - 悬停提示 (Jedi)
        - 符号查找 (Jedi)
        - 代码格式化 (Black, YAPF, autopep8)
        - 代码重构 (rope)

【架构说明】
    ╔═══════════════════════════════════════════════════════════════════╗
    ║                    PythonLSPClient 架构                           ║
    ╠═══════════════════════════════════════════════════════════════════╣
    ║                                                                 ║
    ║   ┌─────────────────────────────────────────────────────────┐   ║
    ║   │              PythonLSPClient                            │   ║
    ║   │  ┌─────────────────────────────────────────────────┐   │   ║
    ║   │  │ command = "pylsp"                                │   │   ║
    ║   │  │ args = []                                        │   │   ║
    ║   │  │ extensions = [".py", ".pyi"]                     │   │   ║
    ║   │  └─────────────────────────────────────────────────┘   │   ║
    ║   └──────────────────────┬──────────────────────────────────┘   ║
    ║                          │ 继承                                ║
    ║                          ▼                                    ║
    ║   ┌─────────────────────────────────────────────────────────┐   ║
    ║   │                  LSPClient (基类)                        │   ║
    ║   │  - start() / stop()                                     │   ║
    ║   │  - _send_request() / _read_response()                   │   ║
    ║   │  - get_diagnostics() / get_symbols() / get_completions()│   ║
    ║   └─────────────────────────────────────────────────────────┘   ║
    ║                                                                 ║
    ╚═══════════════════════════════════════════════════════════════════╝

【功能】
    - 语法诊断 (pylint, pyflakes, mccabe, pycodestyle)
    - 符号提取（类、函数、变量）
    - 代码补全
    - 悬停提示
    - 定义跳转

【使用示例】
    >>> client = PythonLSPClient()
    >>> await client.start("/path/to/project")
    >>>
    >>> # 获取诊断信息
    >>> diagnostics = await client.get_diagnostics("main.py")
    >>>
    >>> # 获取符号
    >>> symbols = await client.get_symbols("main.py")
    >>>
    >>> # 获取补全
    >>> completions = await client.get_completions("main.py", 10, 5)
    >>>
    >>> await client.stop()

【配置】
    pylsp 可通过配置文件进行配置：

    项目配置: .pylsp_config.json
    {
        "plugins": {
            "pylint": {"enabled": true},
            "pycodestyle": {"enabled": true}
        }
    }

【相关文件】
    - LSPClient 基类: genecode/extensions/lsp/client.py
    - LSPManager: genecode/extensions/lsp/manager.py
    - 协议定义: genecode/extensions/lsp/protocol.py
"""

from __future__ import annotations

from typing import Any, Dict, List

from genecode.extensions.lsp.client import LSPClient


class PythonLSPClient(LSPClient):
    """Python LSP 客户端

    【策略模式】
        实现 Python 语言特定的 LSP 客户端策略。

    【技术点】pylsp
        Python Language Server Protocol 实现
        官方仓库: https://github.com/python-lsp/python-lsp-server

    【支持的扩展名】
        - .py: Python 源文件
        - .pyi: Python 类型存根文件

    【依赖】
        python-lsp-server >= 1.7.0
        安装: pip install python-lsp-server

    Attributes:
        command: LSP 服务器命令（"pylsp"）
        args: 命令参数（空列表）

    Examples:
        >>> client = PythonLSPClient()
        >>> await client.start("/path/to/project")
        >>> diagnostics = await client.get_diagnostics("main.py")
        >>> await client.stop()
    """

    def __init__(self) -> None:
        """初始化 Python LSP 客户端

        【配置说明】
            command: "pylsp"
            args: [] (pylsp 不需要额外参数)
        """
        super().__init__(command="pylsp", args=[])

    def get_file_extensions(self) -> List[str]:
        """获取支持的文件扩展名

        Returns:
            [".py", ".pyi"]

        Examples:
            >>> PythonLSPClient().get_file_extensions()
            ['.py', '.pyi']
        """
        return [".py", ".pyi"]

    async def get_diagnostics(self, file_path: str) -> List[Dict[str, Any]]:
        """获取 Python 文件诊断信息

        【技术点】pylsp 诊断系统
            pylsp 支持多种诊断工具：
            - pylint: 代码质量检查
            - pyflakes: 语法和未定义变量检查
            - mccabe: 复杂度检查
            - pycodestyle: PEP 8 风格检查
            - pydocstyle: 文档字符串风格检查

        【诊断格式】
            每个诊断包含：
            - range: {start: {line, character}, end: {line, character}}
            - severity: 1=Error, 2=Warning, 3=Information, 4=Hint
            - code: 诊断代码（如 "E501"）
            - source: 诊断来源（如 "pycodestyle"）
            - message: 诊断消息

        Args:
            file_path: Python 文件路径

        Returns:
            诊断信息列表

        Examples:
            >>> client = PythonLSPClient()
            >>> await client.start(".")
            >>> diagnostics = await client.get_diagnostics("main.py")
            >>> for d in diagnostics:
            ...     severity = ["Error", "Warning", "Info", "Hint"][d['severity'] - 1]
            ...     print(f"{severity}: {d['message']}")
        """
        # 先发送 didOpen 通知，让服务器知道这个文件
        uri = f"file://{file_path}"

        try:
            # 读取文件内容
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()

            # 发送 didOpen 通知
            from genecode.extensions.lsp.protocol import LSPNotification
            notification = LSPNotification(
                method="textDocument/didOpen",
                params={
                    "textDocument": {
                        "uri": uri,
                        "languageId": "python",
                        "version": 1,
                        "text": content
                    }
                }
            )
            await self._send_notification(notification)

        except (FileNotFoundError, UnicodeDecodeError):
            # 文件不存在或无法读取，跳过
            pass

        # 调用父类方法
        return await super().get_diagnostics(file_path)

    async def get_symbols(self, file_path: str) -> List[Dict[str, Any]]:
        """获取 Python 文档符号

        【技术点】Python 符号类型
            LSP SymbolKind 枚举：
            - 1: File
            - 2: Module
            - 3: Namespace
            - 4: Package
            - 5: Class
            - 6: Method
            - 7: Property
            - 8: Field
            - 9: Constructor
            - 10: Enum
            - 11: Interface
            - 12: Function
            - 13: Variable
            - 14: Constant
            - ...

        【Python 符号映射】
            - Class → Class (5)
            - Function → Function (12)
            - Method → Method (6)
            - Variable → Variable (13)
            - Constant → Constant (14)

        Args:
            file_path: Python 文件路径

        Returns:
            符号列表，每个符号包含：
            - name: 符号名称
            - kind: 符号类型
            - range: 定义范围
            - selectionRange: 选择范围
            - children: 子符号（类成员等）
            - detail: 详细信息（如类型注解）

        Examples:
            >>> symbols = await client.get_symbols("main.py")
            >>> for s in symbols:
            ...     kind_name = ["", "Class", "Method", "", "", "", "", "Function"][s['kind'] % 10]
            ...     print(f"{kind_name}: {s['name']}")
        """
        return await super().get_symbols(file_path)

    async def get_completions(
        self,
        file_path: str,
        line: int,
        character: int
    ) -> List[Dict[str, Any]]:
        """获取 Python 代码补全

        【技术点】Jedi 补全引擎
            pylsp 使用 Jedi 提供代码补全功能。

        【补全类型】
            - 3: Function
            - 6: Variable
            - 7: Class
            - 8: Interface
            - 9: Module
            - 12: Keyword
            - 13: Snippet

        【补全项格式】
            - label: 显示文本
            - kind: 补全类型
            - detail: 详细信息（如函数签名）
            - documentation: 文档字符串
            - sortText: 排序文本
            - insertText: 插入文本
            - textEdit: 编辑操作
            - filterText: 过滤文本

        Args:
            file_path: Python 文件路径
            line: 行号（从 0 开始）
            character: 字符位置（从 0 开始）

        Returns:
            补全项列表

        Examples:
            >>> completions = await client.get_completions("main.py", 10, 5)
            >>> for c in completions[:5]:  # 显示前 5 个
            ...     print(f"{c['label']}: {c.get('detail', '')}")
        """
        return await super().get_completions(file_path, line, character)

    async def get_hover(
        self,
        file_path: str,
        line: int,
        character: int
    ) -> Dict[str, Any]:
        """获取悬停提示信息

        【功能说明】
            当鼠标悬停在符号上时，显示类型和文档信息。

        Args:
            file_path: Python 文件路径
            line: 行号（从 0 开始）
            character: 字符位置（从 0 开始）

        Returns:
            悬停信息，包含：
            - contents: 内容（Markdown 或纯文本）
            - range: 符号范围

        Examples:
            >>> hover = await client.get_hover("main.py", 10, 5)
            >>> print(hover.get('contents', {}).get('value', ''))
        """
        uri = f"file://{file_path}"

        from genecode.extensions.lsp.protocol import LSPMethod

        response = await self._send_request(
            LSPMethod.TEXT_DOCUMENT_HOVER,
            {
                "textDocument": {"uri": uri},
                "position": {"line": line, "character": character}
            }
        )

        if response.is_error():
            return {}

        return response.result or {}

    async def get_definition(
        self,
        file_path: str,
        line: int,
        character: int
    ) -> List[Dict[str, Any]]:
        """跳转到定义

        【功能说明】
            查找符号的定义位置。

        Args:
            file_path: Python 文件路径
            line: 行号（从 0 开始）
            character: 字符位置（从 0 开始）

        Returns:
            定义位置列表，每个位置包含：
            - uri: 文件 URI
            - range: 位置范围

        Examples:
            >>> locations = await client.get_definition("main.py", 10, 5)
            >>> for loc in locations:
            ...     print(f"{loc['uri']}: {loc['range']}")
        """
        uri = f"file://{file_path}"

        from genecode.extensions.lsp.protocol import LSPMethod

        response = await self._send_request(
            LSPMethod.TEXT_DOCUMENT_DEFINITION,
            {
                "textDocument": {"uri": uri},
                "position": {"line": line, "character": character}
            }
        )

        if response.is_error():
            return []

        result = response.result
        if result is None:
            return []

        # 确保返回列表
        if isinstance(result, dict):
            return [result]
        return result

    async def get_references(
        self,
        file_path: str,
        line: int,
        character: int,
        include_declaration: bool = False
    ) -> List[Dict[str, Any]]:
        """查找所有引用

        【功能说明】
            查找符号的所有引用位置。

        Args:
            file_path: Python 文件路径
            line: 行号（从 0 开始）
            character: 字符位置（从 0 开始）
            include_declaration: 是否包含定义本身

        Returns:
            引用位置列表

        Examples:
            >>> refs = await client.get_references("main.py", 10, 5)
            >>> for ref in refs:
            ...     print(f"{ref['uri']}: line {ref['range']['start']['line']}")
        """
        uri = f"file://{file_path}"

        from genecode.extensions.lsp.protocol import LSPMethod

        response = await self._send_request(
            LSPMethod.TEXT_DOCUMENT_REFERENCES,
            {
                "textDocument": {"uri": uri},
                "position": {"line": line, "character": character},
                "context": {
                    "includeDeclaration": include_declaration
                }
            }
        )

        if response.is_error():
            return []

        result = response.result
        if result is None:
            return []

        if isinstance(result, dict):
            return [result]
        return result


# ============================================================
# 模块初始化 (Module Initialization)
# ============================================================

# 自动注册到 LSPManager
def _register_python_client() -> None:
    """自动注册 Python LSP 客户端

    【技术点】延迟导入
        在模块导入时执行注册，
        确保 Python 客户端自动可用。
    """
    from genecode.extensions.lsp.manager import LSPManager
    LSPManager.register_client_class(
        extensions=[".py", ".pyi"],
        client_class=PythonLSPClient
    )


# 执行注册
_register_python_client()
