"""
============================================================
GeneCode - Bash 命令解析器
============================================================

【模块说明】
    使用 tree-sitter 解析 Bash 命令为语法树，
    用于精确提取命令结构和访问模式。

【技术点】编译原理 - 语法分析
    1. 词法分析 (Lexical Analysis)
       - 将输入字符串分解为 token
       - tree-sitter 自动完成

    2. 语法分析 (Syntax Analysis)
       - 根据 grammar 规则构建语法树
       - 树形结构表示命令的语法关系

    3. 语法树遍历 (Tree Traversal)
       - 遍历节点提取命令信息
       - 识别命令名称、参数、重定向等

【相关文件】
    - 依赖: tree-sitter, tree-sitter-bash
    - 使用方: extractor.py
    - 参考实现: opencode/packages/opencode/src/tool/bash.ts
"""

from typing import List, Optional, Any
from tree_sitter import Language, Parser, Node
import tree_sitter_bash


# ============================================================
# 辅助函数 (Helper Functions)
# ============================================================

def find_nodes_by_type(node: Node, node_type: str) -> List[Node]:
    """查找指定类型的所有后代节点

    【辅助函数】递归查找所有匹配类型的节点

    【算法说明】深度优先搜索
        ╔════════════════════════════════════════════════════════════╗
        ║ 输入: 节点, 类型="command"                                ║
        ╠════════════════════════════════════════════════════════════╣
        ║ Step 1: 检查当前节点类型                                 ║
        ║   → if node.type == node_type: add to results            ║
        ╠════════════════════════════════════════════════════════════╣
        ║ Step 2: 递归遍历子节点                                   ║
        ║   → for child in node.children:                          ║
        ║   → results.extend(find_nodes_by_type(child, node_type)) ║
        ╠════════════════════════════════════════════════════════════╣
        ║ Step 3: 返回结果                                         ║
        ╚════════════════════════════════════════════════════════════╝

    Args:
        node: 起始节点（tree-sitter Node 对象）
        node_type: 目标节点类型字符串
                   例如: "command", "string", "word"

    Returns:
        List[Node]: 匹配的节点列表

    Raises:
        无异常抛出（安全的递归遍历）

    Examples:
        >>> parser = BashCommandParser()
        >>> tree = parser.parse("git status")
        >>> nodes = find_nodes_by_type(tree.root_node, "command")
        >>> len(nodes)
        1

    See Also:
        - BashCommandParser.extract_commands: 使用此函数提取命令
        - AccessPatternExtractor.extract_from_command: 分析命令节点
    """
    results = []

    # 检查当前节点
    if node.type == node_type:
        results.append(node)

    # 递归遍历子节点
    for child in node.children:
        results.extend(find_nodes_by_type(child, node_type))

    return results


# ============================================================
# Bash 命令解析器 (Bash Command Parser)
# ============================================================

class BashCommandParser:
    """Bash 命令语法解析器

    【设计模式】外观模式 (Facade Pattern)
        封装 tree-sitter 的复杂性，提供简洁的接口

    【技术点】Tree-sitter
        Tree-sitter 是一个增量解析器库：
        - 支持多种编程语言
        - 生成语法树 (Concrete Syntax Tree)
        - 错误容忍性（部分语法错误也能解析）

    使用示例:
        >>> parser = BashCommandParser()
        >>> tree = parser.parse("git status")
        >>> commands = parser.extract_commands(tree)
        >>> print(commands)
        [['git', 'status']]
    """

    def __init__(self):
        """初始化解析器

        【初始化流程】
        ╔════════════════════════════════════════════════════════════╗
        ║ Step 1: 创建 Parser 对象                                  ║
        ║   → self.parser = Parser()                                ║
        ╠════════════════════════════════════════════════════════════╣
        ║ Step 2: 获取 Bash 语言对象                                ║
        ║   → Language(tree_sitter_bash)                           ║
        ╠════════════════════════════════════════════════════════════╣
        ║ Step 3: 设置语言                                         ║
        ║   → self.parser.language = bash_language                  ║
        ╚════════════════════════════════════════════════════════════╝

        【技术点】tree-sitter-languages
            这个包包含预编译的语言解析器，
            不需要手动编译 .so 文件。

        【API 版本兼容性】
            tree-sitter 0.21+ 使用 language 属性而不是 set_language 方法

        Examples:
            >>> parser = BashCommandParser()
            >>> tree = parser.parse("git status")
            >>> tree.type
            'program'

        Raises:
            无异常抛出（初始化失败会在后续 parse 时返回 None）

        See Also:
            - parse: 解析命令为语法树
            - extract_commands: 从语法树提取命令
        """
        self.parser = Parser()
        # 【依赖注入】使用 tree_sitter_bash 语言包
        bash_language = Language(tree_sitter_bash.language())
        # 【API 兼容】新版本使用属性赋值
        self.parser.language = bash_language

    def parse(self, command: str) -> Optional[Node]:
        """解析 bash 命令为语法树

        【核心方法】将命令字符串解析为语法树

        【解析流程】
        ╔════════════════════════════════════════════════════════════╗
        ║ 输入: "git status && ls -la"                             ║
        ╠════════════════════════════════════════════════════════════╣
        ║ Step 1: 编码为 UTF-8 字节                                ║
        ║   → bytes(command, "utf8")                               ║
        ╠════════════════════════════════════════════════════════════╣
        ║ Step 2: 调用 tree-sitter 解析                            ║
        ║   → self.parser.parse(bytes)                            ║
        ╠════════════════════════════════════════════════════════════╣
        ║ Step 3: 返回根节点                                       ║
        ║   → tree.root_node                                       ║
        ╚════════════════════════════════════════════════════════════╝

        Args:
            command: Bash 命令字符串

        Returns:
            Optional[Node]: 语法树根节点，解析失败返回 None

        Raises:
            无异常抛出（解析失败返回 None 而不是抛出异常）
                    这种设计允许调用者优雅地处理错误

        Examples:
            >>> parser = BashCommandParser()
            >>> tree = parser.parse("git status")
            >>> print(tree.type)
            'program'
            >>> parser.parse("")
            None

        See Also:
            - extract_commands: 从语法树提取命令列表
            - _extract_command_tokens: 从单个命令节点提取 token
            - AccessPatternExtractor.extract_from_command: 分析命令节点
        """
        if not command or not command.strip():
            return None

        # 【编码处理】tree-sitter 需要 bytes 输入
        try:
            tree = self.parser.parse(bytes(command, "utf8"))
            return tree.root_node
        except Exception as e:
            # 【错误处理】解析失败不应中断程序
            # 可能的原因：命令中有非法字符、编码问题等
            return None

    def extract_commands(self, root_node: Optional[Node]) -> List[List[str]]:
        """从语法树提取命令列表

        【核心方法】遍历语法树提取命令

        【遍历策略】深度优先搜索
        ╔════════════════════════════════════════════════════════════╗
        ║ 输入: "git status && ls -la"                             ║
        ╠════════════════════════════════════════════════════════════╣
        ║ Step 1: 查找所有 command 类型节点                        ║
        ║   → find_nodes_by_type(root_node, "command")             ║
        ╠════════════════════════════════════════════════════════════╣
        ║ Step 2: 对每个命令提取 token                             ║
        ║   → _extract_command_tokens(node)                         ║
        ╠════════════════════════════════════════════════════════════╣
        ║ Step 3: 返回命令列表                                     ║
        ║   → [['git', 'status'], ['ls', '-la']]                   ║
        ╚════════════════════════════════════════════════════════════╝

        Args:
            root_node: 语法树根节点（tree-sitter Node 对象）

        Returns:
            List[List[str]]: 命令列表，每个命令是 token 列表
                          例如: [['git', 'status'], ['ls', '-la']]

        Raises:
            无异常抛出（空节点返回空列表）

        Examples:
            >>> parser = BashCommandParser()
            >>> tree = parser.parse("git status && ls -la")
            >>> commands = parser.extract_commands(tree)
            >>> print(commands)
            [['git', 'status'], ['ls', '-la']]
            >>> parser.extract_commands(None)
            []

        See Also:
            - parse: 解析命令为语法树
            - _extract_command_tokens: 从节点提取 token
            - find_nodes_by_type: 查找特定类型的节点
        """
        if root_node is None:
            return []

        commands = []
        # 【语法树遍历】使用辅助函数查找所有 command 节点
        # 兼容新版 tree-sitter API（没有 descendants_of_type 方法）
        command_nodes = find_nodes_by_type(root_node, "command")

        for node in command_nodes:
            tokens = self._extract_command_tokens(node)
            if tokens:  # 只添加非空命令
                commands.append(tokens)

        return commands

    def _extract_command_tokens(self, node: Node) -> List[str]:
        """从命令节点提取 token

        【核心算法】子节点过滤

        语法树节点类型:
        - command_name: 命令名称（如 git, ls）
        - word: 参数（如 status, -la）
        - string: 字符串（如 "hello"）
        - raw_string: 原始字符串
        - concatenation: 字符串连接
        - 其他：如管道符、重定向符等（跳过）

        Args:
            node: 命令节点

        Returns:
            token 列表

        Examples:
            >>> parser = BashCommandParser()
            >>> tree = parser.parse("ls -la")
            >>> node = find_nodes_by_type(tree.root_node, "command")[0]
            >>> tokens = parser._extract_command_tokens(node)
            >>> print(tokens)
            ['ls', '-la']

        Raises:
            无异常抛出（解码失败时跳过该节点）

        See Also:
            - find_nodes_by_type: 查找命令节点
            - extract_commands: 使用此方法提取所有命令
        """
        tokens = []

        # 【子节点遍历】遍历命令的所有子节点
        for child in node.children:
            if not child.is_named:
                # 【语法处理】跳过非命名节点（如括号、分号等）
                continue

            # 【节点类型过滤】只提取特定类型的节点
            # 这些类型包含了命令的实质性内容
            if child.type in (
                "command_name",   # 命令名称
                "word",           # 参数单词
                "string",         # 字符串
                "raw_string",     # 原始字符串
                "concatenation"   # 字符串连接
            ):
                # 【文本提取】获取节点的文本内容
                text = child.text.decode("utf8") if child.text else ""
                if text:
                    tokens.append(text)

        return tokens


# ============================================================
# 使用示例
# ============================================================

def example_usage():
    """使用示例

    演示 BashCommandParser 类的核心功能：
    - 简单命令解析
    - 复合命令解析（&& 连接）
    - 管道命令解析（| 连接）
    - 空命令处理

    See Also:
        - BashCommandParser.parse: 核心解析方法
        - BashCommandParser.extract_commands: 从语法树提取命令
        - find_nodes_by_type: 查找特定类型的节点
    """

    # 示例 1: 简单命令
    parser = BashCommandParser()
    tree = parser.parse("git status")
    commands = parser.extract_commands(tree)
    print(f"简单命令: {commands}")
    # 输出: [['git', 'status']]

    # 示例 2: 复合命令
    tree = parser.parse("git status && ls -la")
    commands = parser.extract_commands(tree)
    print(f"复合命令: {commands}")
    # 输出: [['git', 'status'], ['ls', '-la']]

    # 示例 3: 带管道的命令
    tree = parser.parse("cat file.txt | grep pattern")
    commands = parser.extract_commands(tree)
    print(f"管道命令: {commands}")
    # 输出: [['cat', 'file.txt'], ['grep', 'pattern']]

    # 示例 4: 空命令
    tree = parser.parse("")
    commands = parser.extract_commands(tree)
    print(f"空命令: {commands}")
    # 输出: []


if __name__ == "__main__":
    example_usage()
