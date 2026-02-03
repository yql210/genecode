"""
============================================================
LSP 管理器 (LSP Manager)
============================================================

【设计模式】单例模式 (Singleton Pattern)
    确保全局只有一个 LSP 管理器实例

【设计模式】工厂模式 (Factory Pattern)
    根据文件扩展名创建对应的 LSP 客户端

【设计模式】对象池模式 (Object Pool Pattern)
    复用已创建的 LSP 客户端实例，避免重复启动进程

【技术点】单例实现
    使用类变量存储唯一实例，通过类方法获取。
    线程安全：Python 的 GIL 保证类变量访问的原子性。

【技术点】延迟初始化
    LSP 客户端在首次需要时才创建，避免启动时开销。

【架构说明】
    ╔═══════════════════════════════════════════════════════════════════╗
    ║                     LSP 管理器架构                                 ║
    ╠═══════════════════════════════════════════════════════════════════╣
    ║                                                                 ║
    ║   ┌─────────────────────────────────────────────────────────┐   ║
    ║   │                  LSPManager (单例)                      │   ║
    ║   │  ┌─────────────────────────────────────────────────┐   │   ║
    ║   │  │ _instance: LSPManager (类变量)                  │   │   ║
    ║   │  │ _clients: Dict[str, LSPClient]                  │   │   ║
    ║   │  │  - "python": PythonLSPClient                    │   │   ║
    ║   │  │  - "typescript": TypeScriptLSPClient (未来)      │   │   ║
    ║   │  └─────────────────────────────────────────────────┘   │   ║
    ║   └─────────────────────────────────────────────────────────┘   ║
    ║                          │                                     ║
    ║                          │ get_client(file.py)                  ║
    ║                          ▼                                     ║
    ║   ┌─────────────────────────────────────────────────────────┐   ║
    ║   │              客户端选择逻辑                               │   ║
    ║   │  1. 解析文件扩展名: .py                                   │   ║
    ║   │  2. 查找已存在的客户端                                   │   ║
    ║   │  3. 如果不存在，创建并启动新客户端                        │   ║
    ║   │  4. 返回客户端实例                                        ║
    ║   └─────────────────────────────────────────────────────────┘   ║
    ║                                                                 ║
    ╚═══════════════════════════════════════════════════════════════════╝

【职责】
    1. 管理所有 LSP 客户端实例
    2. 根据文件类型路由到正确的客户端
    3. 生命周期管理（启动/停止）
    4. 自动复用客户端实例

【使用示例】
    >>> manager = LSPManager.get_instance()
    >>>
    >>> # 获取文件的 LSP 客户端
    >>> client = await manager.get_client("main.py")
    >>>
    >>> # 使用客户端
    >>> diagnostics = await client.get_diagnostics("main.py")
    >>>
    >>> # 关闭所有客户端
    >>> await manager.close_all()

【相关文件】
    - LSPClient 基类: genecode/extensions/lsp/client.py
    - Python 实现: genecode/extensions/lsp/python.py
    - 模块导出: genecode/extensions/lsp/__init__.py
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Dict, List, Optional

from genecode.extensions.lsp.client import LSPClient, LSPError


class LSPManager:
    """LSP 管理器（单例）

    【单例模式】
        确保全局只有一个 LSP 管理器实例。

    【对象池模式】
        已创建的 LSP 客户端被缓存，后续请求直接复用。
        这避免了重复启动 LSP 服务器进程的开销。

    【执行流程】
        ╔═══════════════════════════════════════════════════════════════════╗
        ║ 首次调用 get_instance()                                         ║
        ║   → 创建 LSPManager 单例                                         ║
        ║   → 初始化 _clients = {}                                        ║
        ╠═══════════════════════════════════════════════════════════════════╣
        ║ 调用 get_client(file.py)                                        ║
        ║   → 解析扩展名 .py                                               ║
        ║   → 查找 _clients.get("python")                                ║
        ║   → 不存在: 创建 PythonLSPClient，启动，存入 _clients           ║
        ║   → 存在: 直接返回缓存的实例                                    ║
        ╠═══════════════════════════════════════════════════════════════════╣
        ║ 调用 close_all()                                               ║
        ║   → 遍历 _clients.values()                                     ║
        ║   → await client.stop()                                        ║
        ║   → 清空 _clients                                              ║
        ╚═══════════════════════════════════════════════════════════════════╝

    Class Attributes:
        _instance: 单例实例
        _client_classes: 注册的客户端类映射

    Instance Attributes:
        _clients: 已创建的客户端实例映射
        root_path: 项目根目录路径

    Examples:
        >>> manager = LSPManager.get_instance()
        >>> client = await manager.get_client("main.py")
        >>> await manager.close_all()
    """

    # 单例实例
    _instance: Optional["LSPManager"] = None

    # 客户端类注册表（扩展名 -> 客户端类）
    _client_classes: Dict[str, type[LSPClient]] = {}

    def __init__(self) -> None:
        """初始化 LSP 管理器

        【注意】
            请使用 get_instance() 获取单例，不要直接构造。
        """
        self._clients: Dict[str, LSPClient] = {}
        self.root_path: Optional[str] = None

    @classmethod
    def get_instance(cls) -> "LSPManager":
        """获取 LSP 管理器单例

        【技术点】单例模式实现
            使用类变量存储唯一实例，首次调用时创建。

        Returns:
            LSPManager: 单例实例

        Examples:
            >>> manager = LSPManager.get_instance()
            >>> manager is LSPManager.get_instance()
            True
        """
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    @classmethod
    def register_client_class(
        cls,
        extensions: List[str],
        client_class: type[LSPClient]
    ) -> None:
        """注册 LSP 客户端类

        【技术点】注册模式
            将客户端类与其支持的文件扩展名关联。
            支持动态注册新的语言客户端。

        Args:
            extensions: 文件扩展名列表（如 [".py", ".pyi"]）
            client_class: LSP 客户端类

        Examples:
            >>> LSPManager.register_client_class(
            ...     [".py", ".pyi"],
            ...     PythonLSPClient
            ... )
        """
        for ext in extensions:
            cls._client_classes[ext] = client_class

    async def get_client(
        self,
        file_path: str,
        root_path: Optional[str] = None
    ) -> Optional[LSPClient]:
        """获取文件的 LSP 客户端

        【执行流程】
            ╔═══════════════════════════════════════════════════════════════════╗
            ║ 输入: file_path="/path/to/main.py"                              ║
            ╠═══════════════════════════════════════════════════════════════════╣
            ║ Step 1: 解析文件扩展名                                          ║
            ║   → ext = ".py"                                                 ║
            ╠═══════════════════════════════════════════════════════════════════╣
            ║ Step 2: 查找已存在的客户端                                      ║
            ║   → if "python" in self._clients: return cached                 ║
            ╠═══════════════════════════════════════════════════════════════════╣
            ║ Step 3: 创建新客户端                                            ║
            ║   → client_class = self._client_classes.get(".py")              ║
            ║   → if not client_class: return None                           ║
            ╠═══════════════════════════════════════════════════════════════════╣
            ║ Step 4: 启动客户端                                              ║
            ║   → await client.start(root_path)                              ║
            ╠═══════════════════════════════════════════════════════════════════╣
            ║ Step 5: 缓存并返回                                              ║
            ║   → self._clients["python"] = client                           ║
            ║   → return client                                              ║
            ╚═══════════════════════════════════════════════════════════════════╝

        Args:
            file_path: 文件路径
            root_path: 项目根目录路径（可选）

        Returns:
            LSP 客户端实例，如果不支持该文件类型则返回 None

        Raises:
            LSPError: 客户端启动失败

        Examples:
            >>> client = await manager.get_client("main.py")
            >>> diagnostics = await client.get_diagnostics("main.py")
        """
        # 解析文件扩展名
        ext = Path(file_path).suffix.lower()

        # 查找客户端类
        client_class = self._client_classes.get(ext)
        if client_class is None:
            return None

        # 使用语言名作为缓存键
        lang_key = client_class.__name__.replace("LSPClient", "").lower()

        # 检查是否已存在
        if lang_key in self._clients:
            return self._clients[lang_key]

        # 确定项目根目录
        if root_path is None:
            root_path = self._get_project_root(file_path)
        if self.root_path is None:
            self.root_path = root_path

        # 创建并启动客户端
        try:
            client = client_class()
            await client.start(root_path)
            self._clients[lang_key] = client
            return client
        except Exception as e:
            raise LSPError(f"启动 LSP 客户端失败: {e}") from e

    def _get_project_root(self, file_path: str) -> str:
        """获取项目根目录

        【技术点】项目根目录检测
            向上查找包含特征文件/目录的目录作为项目根。

        【检测策略】
            1. 如果当前目录有 .git、.hg 等版本控制目录，使用它
            2. 如果有 pyproject.toml、package.json 等配置文件，使用它
            3. 否则使用文件所在目录

        Args:
            file_path: 文件路径

        Returns:
            项目根目录路径
        """
        path = Path(file_path).resolve()

        # 向上查找项目根目录
        for parent in [path, *path.parents]:
            # 检查版本控制目录
            if (parent / ".git").exists():
                return str(parent)
            if (parent / ".hg").exists():
                return str(parent)
            if (parent / ".svn").exists():
                return str(parent)

            # 检查配置文件
            if (parent / "pyproject.toml").exists():
                return str(parent)
            if (parent / "package.json").exists():
                return str(parent)
            if (parent / "Cargo.toml").exists():
                return str(parent)
            if (parent / "go.mod").exists():
                return str(parent)

        # 默认使用文件所在目录
        return str(path.parent)

    async def close_client(self, file_path: str) -> None:
        """关闭指定文件类型的 LSP 客户端

        Args:
            file_path: 文件路径（用于确定客户端类型）

        Examples:
            >>> await manager.close_client("main.py")
        """
        ext = Path(file_path).suffix.lower()
        client_class = self._client_classes.get(ext)

        if client_class is None:
            return

        lang_key = client_class.__name__.replace("LSPClient", "").lower()

        if lang_key in self._clients:
            client = self._clients[lang_key]
            await client.stop()
            del self._clients[lang_key]

    async def close_all(self) -> None:
        """关闭所有 LSP 客户端

        【执行流程】
            ╔═══════════════════════════════════════════════════════════════════╗
            ║ for client in list(self._clients.values()):                      ║
            ║     await client.stop()                                         ║
            ║ self._clients.clear()                                           ║
            ╚═══════════════════════════════════════════════════════════════════╝

        【注意】
            使用 list() 创建副本，避免迭代时修改字典。

        Examples:
            >>> await manager.close_all()
        """
        for client in list(self._clients.values()):
            try:
                await client.stop()
            except Exception:
                # 忽略关闭时的错误
                pass

        self._clients.clear()

    def list_supported_extensions(self) -> List[str]:
        """列出所有支持的文件扩展名

        Returns:
            支持的文件扩展名列表

        Examples:
            >>> manager.list_supported_extensions()
            ['.py', '.pyi']
        """
        return list(self._client_classes.keys())

    def is_supported(self, file_path: str) -> bool:
        """检查文件是否支持 LSP

        Args:
            file_path: 文件路径

        Returns:
            是否支持该文件类型

        Examples:
            >>> manager.is_supported("main.py")
            True
            >>> manager.is_supported("main.js")
            False
        """
        ext = Path(file_path).suffix.lower()
        return ext in self._client_classes


# ============================================================
# 全局函数 (Global Functions)
# ============================================================

def get_lsp_manager() -> LSPManager:
    """获取 LSP 管理器实例

    【设计模式】单例访问点
        提供简洁的全局访问方式。

    Returns:
        LSPManager: 单例实例

    Examples:
        >>> from genecode.extensions.lsp import get_lsp_manager
        >>> manager = get_lsp_manager()
    """
    return LSPManager.get_instance()
