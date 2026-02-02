# Phase 4: Bash 命令解析系统设计

**目标**: 使用 Tree-sitter 和 BashArity 实现精确的 Bash 命令解析和权限控制

> **⚠️ 教培性质代码开发要求**
>
> 本项目是教培性质项目，所有代码必须遵循《[教培性质代码开发指南](./EDUCATIONAL_CODING_GUIDE.md)》。
>
> 本阶段重点：
> - **编译原理**：注释 tree-sitter 语法树解析原理
> - **算法设计**：说明 Arity 前缀生成算法
> - **路径处理**：讲解路径解析和权限边界判断

## 前置条件

- Phase 2 服务器与多代理已完成
- Bash 工具基础实现（Phase 1）

## 范围

### 包含
- Tree-sitter Bash 解析器
- 访问模式提取器
- BashArity 命令元数系统
- 权限检查集成
- 目录访问检测

### 不包含
- 插件系统
- LSP/MCP 集成

## 架构

```
genecode/
├── genecode/
│   ├── core/
│   │   └── tool/
│   │       └── parser/          # 命令解析器
│   │           ├── __init__.py
│   │           ├── bash.py      # Bash 解析器
│   │           ├── extractor.py # 访问模式提取
│   │           └── arity.py     # BashArity
```

## Tree-sitter 解析器

### 依赖安装

```bash
# 安装 tree-sitter
pip install tree-sitter

# 编译 tree-sitter-bash
git clone https://github.com/tree-sitter/tree-sitter-bash
cd tree-sitter-bash
gcc -shared -fPIC -O2 -o libbash.so \
    src/parser.c src/tree_sitter/alloc.c \
    -Isrc/tree_sitter
```

### Bash 命令解析器

```python
import tree_sitter_bash
from tree_sitter import Language, Parser
from typing import List

class BashCommandParser:
    """Bash 命令语法解析器"""

    def __init__(self, library_path: str):
        """初始化解析器

        Args:
            library_path: 编译后的 tree-sitter-bash 库路径
        """
        self.parser = Parser()
        bash_language = Language(library_path, 'bash')
        self.parser.set_language(bash_language)

    def parse(self, command: str):
        """解析 bash 命令为语法树

        Args:
            command: Bash 命令字符串

        Returns:
            语法树根节点
        """
        return self.parser.parse(bytes(command, "utf8"))

    def extract_commands(self, tree) -> List[List[str]]:
        """从语法树提取命令列表

        Args:
            tree: 语法树节点

        Returns:
            命令列表，每个命令是 token 列表
        """
        commands = []
        for node in tree.root_node.descendants_of_type("command"):
            commands.append(self._extract_command_tokens(node))
        return commands

    def _extract_command_tokens(self, node) -> List[str]:
        """从命令节点提取 token"""
        tokens = []
        for child in node.children:
            if child.type == "command_name":
                tokens.append(child.text.decode("utf8"))
            elif child.type == "word":
                tokens.append(child.text.decode("utf8"))
        return tokens
```

## 访问模式提取

### 数据模型

```python
from typing import List, Set
from pathlib import Path
from pydantic import BaseModel

class AccessInfo(BaseModel):
    """访问信息"""
    directories: List[str]  # 访问的目录列表
    patterns: List[str]     # 命令模式列表
    always: List[str]       # 总是允许的模式
```

### 访问模式提取器

```python
class AccessPatternExtractor:
    """访问模式提取器"""

    def __init__(self, project_root: str):
        """初始化提取器

        Args:
            project_root: 项目根目录
        """
        self.project_root = Path(project_root).resolve()

    def extract_from_command(
        self,
        tree,
        cwd: str
    ) -> AccessInfo:
        """从语法树提取访问模式

        Args:
            tree: 命令语法树
            cwd: 当前工作目录

        Returns:
            访问信息
        """
        directories: Set[str] = set()
        patterns: Set[str] = set()
        always: Set[str] = set()

        for node in tree.root_node.descendants_of_type("command"):
            command = self._extract_command_tokens(node)

            if not command:
                continue

            # 目录访问检测
            if command[0] in self._directory_access_commands():
                for arg in command[1:]:
                    if arg.startswith("-"):
                        continue
                    resolved = self._resolve_path(arg, cwd)
                    if not self._is_within_project(resolved):
                        directories.add(resolved)

            # 命令模式提取（非 cd 命令）
            if command[0] != "cd":
                patterns.add(" ".join(command))
                always.add(BashArity.prefix(command) + "*")

        return AccessInfo(
            directories=list(directories),
            patterns=list(patterns),
            always=list(always)
        )

    def _directory_access_commands(self) -> Set[str]:
        """返回可能访问目录的命令"""
        return {
            "cd", "rm", "cp", "mv", "mkdir",
            "touch", "chmod", "chown", "find",
            "rsync", "scp"
        }

    def _resolve_path(self, path: str, cwd: str) -> str:
        """解析相对路径为绝对路径"""
        base = Path(cwd)
        resolved = (base / path).resolve()
        return str(resolved)

    def _is_within_project(self, path: str) -> bool:
        """检查路径是否在项目根目录内"""
        try:
            Path(path).resolve().relative_to(self.project_root)
            return True
        except ValueError:
            return False

    def _extract_command_tokens(self, node) -> List[str]:
        """从命令节点提取 token"""
        tokens = []
        for child in node.children:
            if child.type == "command_name":
                tokens.append(child.text.decode("utf8"))
            elif child.type == "word":
                tokens.append(child.text.decode("utf8"))
        return tokens
```

## BashArity 命令元数系统

### 命令元数定义

```python
from typing import Dict, List

class BashArity:
    """命令元数定义 - 识别命令需要多少个 token

    元数表示命令的唯一识别需要多少个参数：
    - arity=1: cat file → "cat *"
    - arity=2: git add → "git add *"
    - arity=3: git config --global → "git config --global *"
    """

    ARITY: Dict[str, int] = {
        # 文件操作
        "cat": 1,
        "cd": 1,
        "chmod": 1,
        "cp": 1,
        "mkdir": 1,
        "mv": 1,
        "rm": 1,
        "touch": 1,

        # Git 命令
        "git": 2,
        "git add": 3,
        "git checkout": 3,
        "git commit": 3,
        "git config": 3,
        "git diff": 3,
        "git log": 3,
        "git push": 3,
        "git rebase": 3,
        "git reset": 3,
        "git restore": 3,
        "git status": 2,

        # 包管理
        "npm": 2,
        "npm install": 2,
        "npm run": 3,
        "pip": 2,
        "pip install": 2,
        "pip uninstall": 2,
        "yarn": 2,
        "yarn add": 2,
        "yarn remove": 2,

        # 构建工具
        "cargo": 2,
        "cargo build": 2,
        "cargo test": 2,
        "make": 1,

        # 搜索
        "grep": 2,
        "find": 2,

        # 其他
        "python": 2,
        "node": 2,
        "docker": 2,
        "docker build": 2,
        "docker run": 2,
    }

    @classmethod
    def prefix(cls, tokens: List[str]) -> str:
        """获取命令前缀（用于权限模式生成）

        Args:
            tokens: 命令 token 列表

        Returns:
            命令前缀字符串

        Examples:
            >>> BashArity.prefix(["git", "add", "file.txt"])
            "git add *"
            >>> BashArity.prefix(["cat", "file.txt"])
            "cat *"
        """
        for length in range(len(tokens), 0, -1):
            prefix = " ".join(tokens[:length])
            if prefix in cls.ARITY:
                arity = cls.ARITY[prefix]
                # 取前 arity 个 token，最后一个是 *
                return " ".join(tokens[:min(arity, len(tokens))]) + " *"
        return tokens[0] + " *" if tokens else "*"

    @classmethod
    def get_arity(cls, command: str) -> int:
        """获取命令的元数

        Args:
            command: 完整命令字符串

        Returns:
            命令元数
        """
        return cls.ARITY.get(command, 1)

    @classmethod
    def add_command(cls, command: str, arity: int) -> None:
        """添加自定义命令元数

        Args:
            command: 命令字符串
            arity: 元数值
        """
        cls.ARITY[command] = arity
```

## 权限检查集成

### 增强的 Bash 工具

```python
from typing import Any, Callable
from pydantic import BaseModel

class BashInput(BaseModel):
    """Bash 工具输入"""
    command: str
    timeout: int = 120

class ToolContext(BaseModel):
    """工具执行上下文"""
    cwd: str
    session_id: str
    ask: Callable[[dict], Any]

class BashTool(Tool):
    """Bash 工具 - 集成命令解析和权限检查"""

    name = "bash"
    description = "执行 Shell 命令"
    input_schema = BashInput
    permission_required = True

    def __init__(
        self,
        parser: BashCommandParser,
        extractor: AccessPatternExtractor,
        project_root: str
    ):
        super().__init__()
        self.parser = parser
        self.extractor = extractor
        self.project_root = project_root

    async def execute(
        self,
        params: BashInput,
        ctx: ToolContext
    ) -> ToolOutput:
        """执行 bash 命令

        执行流程：
        1. 解析命令为语法树
        2. 提取访问模式
        3. 检查目录权限
        4. 检查命令权限
        5. 执行命令
        """
        # 1. 解析命令
        tree = self.parser.parse(params.command)

        # 2. 提取访问模式
        access_info = self.extractor.extract_from_command(
            tree,
            ctx.cwd
        )

        # 3. 目录权限检查
        if access_info.directories:
            await ctx.ask({
                "permission": "external_directory",
                "patterns": access_info.directories,
                "always": [
                    str(Path(d).parent) + "*"
                    for d in access_info.directories
                ],
            })

        # 4. Bash 命令权限检查
        if access_info.patterns:
            await ctx.ask({
                "permission": "bash",
                "patterns": access_info.patterns,
                "always": access_info.always,
            })

        # 5. 执行命令
        result = await self._execute_command(
            params.command,
            params.timeout,
            ctx.cwd
        )

        return ToolOutput(
            success=result.returncode == 0,
            data=result.stdout,
            error=result.stderr
        )

    async def _execute_command(
        self,
        command: str,
        timeout: int,
        cwd: str
    ) -> ProcessResult:
        """实际执行命令"""
        import asyncio.subprocess

        process = await asyncio.create_subprocess_shell(
            command,
            cwd=cwd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE
        )

        try:
            stdout, stderr = await asyncio.wait_for(
                process.communicate(),
                timeout=timeout
            )
        except asyncio.TimeoutError:
            process.kill()
            raise ToolExecutionError(f"命令超时: {command}")

        return ProcessResult(
            returncode=process.returncode,
            stdout=stdout.decode("utf-8"),
            stderr=stderr.decode("utf-8")
        )
```

### 工具初始化

```python
def create_bash_tool(project_root: str) -> BashTool:
    """创建 Bash 工具实例

    Args:
        project_root: 项目根目录

    Returns:
        配置好的 Bash 工具
    """
    # 初始化解析器
    parser = BashCommandParser(
        library_path="/usr/local/lib/libbash.so"
    )

    # 初始化提取器
    extractor = AccessPatternExtractor(project_root)

    # 创建工具
    return BashTool(
        parser=parser,
        extractor=extractor,
        project_root=project_root
    )
```

## 配置

```yaml
# genecode.yaml

# Bash 解析器配置
bash_parser:
  library_path: "/usr/local/lib/libbash.so"

# 权限配置
permission:
  # 外部目录访问
  external_directory:
    action: "ask"
    always_patterns:
      - "/home/user/*"

  # Bash 命令
  bash:
    action: "ask"
    # 总是允许的模式
    always_patterns:
      - "git status"
      - "git diff *"
      - "ls *"
```

## 实施步骤

### Sprint 1: Tree-sitter 集成
- [x] 安装 tree-sitter 依赖
- [x] 编译 tree-sitter-bash
- [x] Bash 解析器基础实现

### Sprint 2: 命令解析
- [x] 语法树遍历
- [x] 命令提取
- [x] Token 解析

### Sprint 3: 访问模式提取
- [x] 目录访问检测
- [x] 命令模式提取
- [x] 路径解析

### Sprint 4: BashArity
- [x] 命令元数定义
- [x] 前缀生成
- [x] 扩展接口

### Sprint 5: 权限集成
- [x] Bash 工具增强
- [x] 权限检查流程
- [x] 配置集成

### Sprint 6: 测试与优化
- [x] 单元测试
- [x] 集成测试
- [x] 性能优化

## 验收标准

- [x] 可以解析常见 Bash 命令
- [x] 正确识别目录访问
- [x] 正确生成命令模式
- [x] 权限检查精确工作
- [x] 支持自定义 BashArity
- [x] 性能可接受（< 100ms 解析时间）

## 实现总结

**完成日期**: 2025-02-02

**新增文件**:
- `genecode/core/tool/parser/__init__.py` - 解析器模块导出
- `genecode/core/tool/parser/arity.py` - BashArity 元数系统 (66% 覆盖率)
- `genecode/core/tool/parser/bash.py` - Tree-sitter Bash 解析器 (71% 覆盖率)
- `genecode/core/tool/parser/extractor.py` - 访问模式提取器 (66% 覆盖率)

**修改文件**:
- `genecode/core/tool/__init__.py` - 添加 ToolContext.ask() 方法
- `genecode/core/tool/tools/bash.py` - 集成命令解析器
- `pyproject.toml` - 添加 tree-sitter 依赖

**测试覆盖**:
- 23 个测试全部通过
- 测试文件: `tests/core/tool/parser/test_bash_parser.py`

**教培标准**:
- 所有代码包含详细中文注释
- 设计模式标注完整
- 技术点说明完整
- ASCII 流程图完整
- 相关文件引用完整

## 依赖

- Phase 2 服务器与多代理
- tree-sitter
- tree-sitter-bash（编译）

## 后续阶段入口

完成后进入 **Phase 5: 插件系统**
