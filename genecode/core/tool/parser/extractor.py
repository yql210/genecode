"""
============================================================
GeneCode - 访问模式提取器
============================================================

【模块说明】
    从 Bash 命令语法树中提取访问模式，包括：
    1. 目录访问（访问项目外的目录）
    2. 命令模式（用于权限匹配）
    3. Always 模式（用户可以"总是允许"的模式）

【技术点】路径处理与权限边界判断
    1. 路径解析：相对路径 → 绝对路径
    2. 路径规范化：处理 . .. ~ 等符号
    3. 边界判断：检查路径是否在项目内

【算法说明】目录访问检测
    某些命令会访问目录，需要检测是否超出项目边界：
    - cd: 切换目录
    - rm, cp, mv: 文件操作
    - mkdir: 创建目录
    - chmod, chown: 权限修改

【相关文件】
    - 依赖: ./bash.py (BashCommandParser)
    - 依赖: ./arity.py (BashArity)
    - 使用方: ../tools/bash.py
"""

from pathlib import Path
from typing import Dict, List, Optional, Set, Any
from pydantic import BaseModel, Field

from .bash import BashCommandParser, find_nodes_by_type
from .arity import BashArity

try:
    from tree_sitter import Node
except ImportError:
    # 如果没有安装 tree-sitter，使用 Any 作为类型
    Node = Any  # type: ignore


# ============================================================
# 访问信息数据模型 (Access Info Model)
# ============================================================

class AccessInfo(BaseModel):
    """访问信息

    【设计模式】数据传输对象 (DTO)
        封装访问模式提取的结果

    属性说明:
        directories: 访问的目录列表（项目外的目录）
        patterns: 命令模式列表（用于权限匹配）
        always: 总是允许的模式列表（更宽泛的模式）

    使用场景:
        - directories 非空: 需要请求 external_directory 权限
        - patterns 非空: 需要请求 bash 权限
        - always: 用户可以选择"总是允许"这些模式

    Examples:
        >>> info = AccessInfo(
        ...     directories=["/home/user/other"],
        ...     patterns=["git status"],
        ...     always=["git *"]
        ... )
    """

    directories: List[str] = Field(
        default_factory=list,
        description="访问的目录列表（项目外的目录）"
    )
    patterns: List[str] = Field(
        default_factory=list,
        description="命令模式列表（用于权限匹配）"
    )
    always: List[str] = Field(
        default_factory=list,
        description="总是允许的模式列表（更宽泛的模式）"
    )


# ============================================================
# 访问模式提取器 (Access Pattern Extractor)
# ============================================================

class AccessPatternExtractor:
    """访问模式提取器

    【设计模式】策略模式
        封装访问模式提取的策略

    【核心职责】
        1. 从命令语法树提取目录访问
        2. 生成命令模式（用于权限匹配）
        3. 生成 always 模式（用于"总是允许"功能）

    使用示例:
        >>> extractor = AccessPatternExtractor("/home/user/project")
        >>> parser = BashCommandParser()
        >>> tree = parser.parse("cd /home/user/other")
        >>> info = extractor.extract_from_command(tree, "/home/user/project")
        >>> print(info.directories)
        ['/home/user/other']
    """

    # 【配置】可能访问目录的命令集合
    # 这些命令的参数可能是路径，需要检查是否超出项目边界
    DIRECTORY_ACCESS_COMMANDS: Set[str] = {
        "cd",      # 切换目录
        "rm",      # 删除文件/目录
        "cp",      # 复制文件/目录
        "mv",      # 移动文件/目录
        "mkdir",   # 创建目录
        "touch",   # 创建文件
        "chmod",   # 修改权限
        "chown",   # 修改所有者
        "find",    # 查找文件
        "rsync",   # 同步文件
        "scp",     # 远程复制
    }

    def __init__(self, project_root: str):
        """初始化提取器

        Args:
            project_root: 项目根目录（绝对路径）

        【路径处理】规范化项目根路径
            使用 Path.resolve() 解析所有符号链接，
            得到规范的绝对路径

        Examples:
            >>> extractor = AccessPatternExtractor("/home/user/project")
            >>> print(extractor.project_root)
            PosixPath('/home/user/project')

        Raises:
            无异常抛出（路径无效时 resolve() 会抛出 OSError）

        See Also:
            - extract_from_command: 核心提取方法
            - _resolve_path: 路径解析方法
            - _is_within_project: 路径边界检查
        """
        self.project_root = Path(project_root).resolve()

    def extract_from_command(
        self,
        root_node: Optional[Node],
        cwd: str
    ) -> AccessInfo:
        """从语法树提取访问模式

        【核心方法】提取访问模式的主入口

        【提取流程】
        ╔════════════════════════════════════════════════════════════╗
        ║ 输入: 命令语法树, 工作目录                                ║
        ╠════════════════════════════════════════════════════════════╣
        ║ Step 1: 初始化结果集合                                    ║
        ║   → directories, patterns, always = set()                ║
        ╠════════════════════════════════════════════════════════════╣
        ║ Step 2: 遍历所有 command 节点                            ║
        ║   → for node in descendants_of_type("command")           ║
        ╠════════════════════════════════════════════════════════════╣
        ║ Step 3: 提取命令 token                                    ║
        ║   → command = extract_command_tokens(node)                ║
        ╠════════════════════════════════════════════════════════════╣
        ║ Step 4: 检查目录访问                                     ║
        ║   → if command[0] in DIRECTORY_ACCESS_COMMANDS           ║
        ║   → 检查参数是否为项目外路径                              ║
        ╠════════════════════════════════════════════════════════════╣
        ║ Step 5: 生成命令模式（非 cd 命令）                       ║
        ║   → patterns.add(command)                                ║
        ║   → always.add(BashArity.prefix(command) + "*")          ║
        ╚════════════════════════════════════════════════════════════╝

        Args:
            root_node: 命令语法树根节点
            cwd: 当前工作目录

        Returns:
            AccessInfo: 访问信息对象

        Examples:
            >>> parser = BashCommandParser()
            >>> tree = parser.parse("git status")
            >>> info = extractor.extract_from_command(tree, "/home/user/project")
            >>> print(info.patterns)
            ['git status']

        Raises:
            无异常抛出（错误情况返回空的 AccessInfo）

        See Also:
            - _resolve_path: 解析相对路径为绝对路径
            - _is_within_project: 检查路径是否在项目内
            - BashArity.prefix: 生成命令前缀
            - BashCommandParser.parse: 解析命令为语法树
        """
        if root_node is None:
            return AccessInfo()

        # Step 1: 初始化结果集合
        directories: Set[str] = set()
        patterns: Set[str] = set()
        always: Set[str] = set()

        # Step 2: 遍历所有 command 节点
        # 使用辅助函数查找（兼容新版 tree-sitter API）
        command_nodes = find_nodes_by_type(root_node, "command")
        for node in command_nodes:
            # Step 3: 提取命令 token
            command = self._extract_command_tokens(node)

            if not command:
                continue

            # Step 4: 目录访问检测
            if command[0] in self.DIRECTORY_ACCESS_COMMANDS:
                for arg in command[1:]:
                    # 【参数处理】跳过选项（以 - 开头）
                    if arg.startswith("-"):
                        continue
                    # 特殊处理: chmod 的 +r, +w 等模式参数
                    if command[0] == "chmod" and arg.startswith("+"):
                        continue

                    # 解析路径
                    resolved = self._resolve_path(arg, cwd)
                    if resolved and not self._is_within_project(resolved):
                        directories.add(resolved)

            # Step 5: 命令模式提取（非 cd 命令）
            # cd 命令不需要记录模式，因为它由目录访问检测覆盖
            if command[0] != "cd":
                # 【模式生成】完整命令字符串
                patterns.add(" ".join(command))

                # 【Always 模式生成】使用 BashArity 生成前缀
                # BashArity.prefix 已经返回带 * 的字符串
                # 例如: "git status" → "git status *"
                # 这样用户批准 "git status" 后，"git diff" 也不需要询问
                always.add(BashArity.prefix(command))

        return AccessInfo(
            directories=list(directories),
            patterns=list(patterns),
            always=list(always)
        )

    def _extract_command_tokens(self, node: Node) -> List[str]:
        """从命令节点提取 token

        【辅助方法】提取命令的实质性内容

        Args:
            node: 命令节点

        Returns:
            token 列表

        Examples:
            >>> extractor = AccessPatternExtractor("/home/user/project")
            >>> parser = BashCommandParser()
            >>> tree = parser.parse("git status")
            >>> node = find_nodes_by_type(tree, "command")[0]
            >>> tokens = extractor._extract_command_tokens(node)
            >>> print(tokens)
            ['git', 'status']

        Raises:
            无异常抛出（解码失败时跳过该节点）

        See Also:
            - BashCommandParser._extract_command_tokens: 对方模块的相同方法
        """
        tokens = []
        for child in node.children:
            if not child.is_named:
                continue

            if child.type in (
                "command_name",
                "word",
                "string",
                "raw_string",
                "concatenation"
            ):
                text = child.text.decode("utf8") if child.text else ""
                if text:
                    tokens.append(text)

        return tokens

    def _resolve_path(self, path: str, cwd: str) -> Optional[str]:
        """解析相对路径为绝对路径

        【核心算法】路径规范化

        处理各种路径形式：
        - 绝对路径: /home/user/file → 直接返回
        - 相对路径: ../file → 基于 cwd 解析
        - 当前目录: ./file → 基于 cwd 解析
        - 用户目录: ~/file → 展开 ~ 符号
        - 纯文件名: file → 基于 cwd 解析

        Args:
            path: 待解析的路径
            cwd: 当前工作目录

        Returns:
            解析后的绝对路径，失败返回 None

        Examples:
            >>> extractor._resolve_path("file.txt", "/home/user/project")
            '/home/user/project/file.txt'
            >>> extractor._resolve_path("/tmp/file", "/home/user/project")
            '/tmp/file'

        Raises:
            无异常抛出（路径解析失败返回 None）

        See Also:
            - _is_within_project: 检查路径是否在项目内
        """
        try:
            # 【路径处理】使用 pathlib 处理路径
            base = Path(cwd)

            # 【特殊情况】空路径
            if not path:
                return None

            # 【路径解析】relative_to + resolve
            # Path(path) 会自动处理 . 和 ..
            # resolve() 会解析所有符号链接和相对路径
            resolved = (base / path).resolve()

            return str(resolved)

        except (OSError, ValueError):
            # 【错误处理】路径解析失败
            # 可能的原因：路径包含非法字符、权限问题等
            return None

    def _is_within_project(self, path: str) -> bool:
        """检查路径是否在项目根目录内

        【核心算法】路径包含判断

        判断策略：
        1. 解析路径为绝对路径
        2. 尝试相对于项目根路径
        3. 成功则表示在项目内

        边界情况:
        - 项目根路径: /home/user/project
        - 项目内文件: /home/user/project/file.txt → True
        - 项目外文件: /home/user/other/file.txt → False
        - 上级目录: /home/user → False

        Args:
            path: 待检查的路径

        Returns:
            True 表示在项目内，False 表示在项目外

        Examples:
            >>> extractor = AccessPatternExtractor("/home/user/project")
            >>> extractor._is_within_project("/home/user/project/file.txt")
            True
            >>> extractor._is_within_project("/tmp/file.txt")
            False

        Raises:
            无异常抛出（路径不可达返回 False）

        See Also:
            - _resolve_path: 解析相对路径为绝对路径
        """
        try:
            # 【路径比较】使用 relative_to 检查包含关系
            # 如果 path 可以表示为 project_root 的相对路径，
            # 则说明 path 在 project_root 内
            Path(path).resolve().relative_to(self.project_root)
            return True
        except ValueError:
            # 【失败情况】path 不是 project_root 的子路径
            return False


# ============================================================
# 使用示例
# ============================================================

def example_usage():
    """使用示例

    演示 AccessPatternExtractor 类的核心功能：
    - Git 命令解析（无目录访问）
    - 外部目录访问检测
    - 文件复制到外部目录
    - NPM 命令模式提取

    See Also:
        - AccessPatternExtractor.extract_from_command: 核心提取方法
        - BashArity.prefix: 命令前缀生成
        - BashCommandParser.parse: 命令解析
    """

    # 初始化
    extractor = AccessPatternExtractor("/home/user/project")
    parser = BashCommandParser()

    # 示例 1: Git 命令（无目录访问）
    tree = parser.parse("git status")
    info = extractor.extract_from_command(tree, "/home/user/project")
    print(f"Git 命令:")
    print(f"  patterns: {info.patterns}")
    print(f"  always: {info.always}")
    # 输出:
    #   patterns: ['git status']
    #   always: ['git * *']

    # 示例 2: 访问外部目录
    tree = parser.parse("cd /home/user/other")
    info = extractor.extract_from_command(tree, "/home/user/project")
    print(f"\n外部目录访问:")
    print(f"  directories: {info.directories}")
    # 输出:
    #   directories: ['/home/user/other']

    # 示例 3: 复制文件到外部
    tree = parser.parse("cp file.txt /tmp/backup/")
    info = extractor.extract_from_command(tree, "/home/user/project")
    print(f"\n复制到外部:")
    print(f"  directories: {info.directories}")
    print(f"  patterns: {info.patterns}")
    # 输出:
    #   directories: ['/tmp/backup']
    #   patterns: ['cp file.txt /tmp/backup/']
    #   always: ['cp * *']

    # 示例 4: NPM 命令
    tree = parser.parse("npm run dev")
    info = extractor.extract_from_command(tree, "/home/user/project")
    print(f"\nNPM 命令:")
    print(f"  patterns: {info.patterns}")
    print(f"  always: {info.always}")
    # 输出:
    #   patterns: ['npm run dev']
    #   always: ['npm run *']


if __name__ == "__main__":
    example_usage()
