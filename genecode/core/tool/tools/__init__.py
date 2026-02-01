"""
============================================================
GeneCode - 核心工具模块
============================================================

本目录包含所有核心工具的实现。

【工具列表】
    - read: 读取文件内容
    - write: 写入文件内容
    - bash: 执行 Shell 命令
    - glob: 文件路径匹配
    - grep: 内容搜索

【使用方式】
    工具通过装饰器自动注册到全局注册表：

    >>> from genecode.core.tool.tools import ReadTool, WriteTool
    >>> # 工具已自动注册
    >>> registry = get_tool_registry()
    >>> read_tool = registry.get("read")

【相关文件】
    - 基类: genecode/core/tool/__init__.py
    - 注册表: genecode/core/tool/registry.py
"""

from .read import ReadTool
from .write import WriteTool
from .bash import BashTool
from .glob import GlobTool
from .grep import GrepTool

# 导出所有工具
__all__ = [
    "ReadTool",
    "WriteTool",
    "BashTool",
    "GlobTool",
    "GrepTool",
]
