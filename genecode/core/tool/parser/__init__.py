"""
============================================================
GeneCode - 命令解析器模块
============================================================

【模块职责】
    1. Bash 命令语法解析 (tree-sitter)
    2. 访问模式提取（目录、命令模式）
    3. 命令元数计算 (BashArity)

【技术点】编译原理
    - 词法分析：tree-sitter 自动完成
    - 语法分析：构建语法树
    - 语义分析：提取访问模式

【相关文件】
    - BashArity: ./arity.py
    - Bash 解析器: ./bash.py
    - 访问模式提取: ./extractor.py
    - 使用方: ../tools/bash.py
"""

from .arity import BashArity
from .bash import BashCommandParser
from .extractor import AccessPatternExtractor, AccessInfo

__all__ = [
    "BashArity",
    "BashCommandParser",
    "AccessPatternExtractor",
    "AccessInfo",
]
