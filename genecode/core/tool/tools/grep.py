"""
============================================================
GeneCode - 内容搜索工具
============================================================

【工具说明】
    在文件中搜索指定的文本模式

【功能】
    在文件内容中搜索指定文本
    支持正则表达式
    返回匹配的行

【权限】
    需要权限检查
    读取权限，一般允许

【相关文件】
    - 基类: ../__init__.py
    - 文件匹配: glob.py
"""

import asyncio
import re
from pathlib import Path
from typing import List
from pydantic import BaseModel, Field
from .. import Tool, ToolContext, ToolOutput, register_tool


# ============================================================
# 输入模型 (Input Model)
# ============================================================

class GrepInput(BaseModel):
    """Grep 工具的输入

    参数说明:
        pattern: 搜索模式（支持正则表达式）
        path: 搜索路径（可选，默认当前目录）
        file_pattern: 文件通配符（可选，如 *.py）
        case_sensitive: 是否区分大小写（默认 True）

    Examples:
        >>> input = GrepInput(pattern="TODO")
        >>> input = GrepInput(pattern="class \\w+:", file_pattern="*.py")
    """

    pattern: str = Field(
        ...,
        description="搜索模式，支持正则表达式"
    )
    path: str = Field(
        default=".",
        description="搜索路径，默认当前目录"
    )
    file_pattern: str = Field(
        default="*",
        description="文件通配符，如 *.py"
    )
    case_sensitive: bool = Field(
        default=True,
        description="是否区分大小写"
    )


# ============================================================
# 匹配结果模型 (Match Result)
# ============================================================

class GrepMatch(BaseModel):
    """单次匹配结果

    属性说明:
        file: 文件路径
        line: 行号
        content: 行内容
        match: 匹配的内容
    """

    file: str = Field(..., description="文件路径")
    line: int = Field(..., description="行号（从1开始）")
    content: str = Field(..., description="完整行内容")
    match: str = Field(..., description="匹配的内容")


# ============================================================
# Grep 内容搜索工具 (Grep Tool)
# ============================================================

@register_tool
class GrepTool(Tool):
    """内容搜索工具

    【工具名称】grep
    【工具描述】在文件中搜索指定的文本模式

    【使用场景】
        - 查找特定的代码模式
        - 搜索 TODO/FIXME 注释
        - 查找函数定义

    【技术点】正则表达式
        使用 Python 的 re 模块进行正则匹配

    Examples:
        >>> tool = GrepTool()
        >>> result = await tool.execute(
        ...     GrepInput(pattern="TODO", file_pattern="*.py"),
        ...     context
        ... )
        >>> for match in result.data:
        ...     print(f"{match.file}:{match.line}: {match.content}")
    """

    name = "grep"
    description = "在文件中搜索文本模式。支持正则表达式。"
    input_schema = GrepInput
    permission_required = True

    async def execute(
        self,
        input: GrepInput,
        context: ToolContext
    ) -> ToolOutput:
        """执行内容搜索

        【执行流程】
        ╔════════════════════════════════════════════════════════════╗
        ║ 输入: pattern="TODO", file_pattern="*.py"              ║
        ╠════════════════════════════════════════════════════════════╣
        ║ Step 1: 解析搜索路径                                  ║
        ║   → search_path = Path(context.cwd) / input.path      ║
        ╠════════════════════════════════════════════════════════════╣
        ║ Step 2: 查找文件                                      ║
        ║   → files = search_path.glob(input.file_pattern)      ║
        ╠════════════════════════════════════════════════════════════╣
        ║ Step 3: 编译正则表达式                                ║
        ║   → regex = re.compile(input.pattern, ...)            ║
        ╠════════════════════════════════════════════════════════════╣
        ║ Step 4: 搜索文件内容                                  ║
        ║   → for file in files:                                ║
        ║   →     for line_num, line in enumerate(file, 1):    ║
        ║   →         if regex.search(line):                    ║
        ║   →             matches.append(GrepMatch(...))         ║
        ╠════════════════════════════════════════════════════════════╣
        ║ Step 5: 返回结果                                      ║
        ║   → return success_result(matches)                     ║
        ╚════════════════════════════════════════════════════════════╝

        Args:
            input: 输入参数
            context: 执行上下文

        Returns:
            ToolOutput: 执行结果，包含匹配列表
        """
        try:
            matches = []

            # Step 1: 解析搜索路径
            search_path = Path(context.cwd) / input.path
            if not search_path.exists():
                return ToolOutput.error_result(
                    f"搜索路径不存在: {input.path}"
                )

            # Step 2: 查找文件
            files = list(search_path.glob(input.file_pattern))
            files = [f for f in files if f.is_file()]

            if not files:
                return ToolOutput.success_result(
                    [],
                    pattern=input.pattern,
                    message="没有找到匹配的文件"
                )

            # Step 3: 编译正则表达式
            flags = 0 if input.case_sensitive else re.IGNORECASE
            try:
                regex = re.compile(input.pattern, flags)
            except re.error as e:
                return ToolOutput.error_result(
                    f"无效的正则表达式: {e}"
                )

            # Step 4: 搜索文件内容
            for file_path in files:
                try:
                    with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                        for line_num, line in enumerate(f, 1):
                            line = line.rstrip("\n")
                            if regex.search(line):
                                # 找到匹配
                                match = regex.search(line)
                                matches.append(GrepMatch(
                                    file=str(file_path),
                                    line=line_num,
                                    content=line,
                                    match=match.group() if match else ""
                                ))
                except (PermissionError, UnicodeDecodeError):
                    # 跳过无法读取的文件
                    continue

            # Step 5: 返回结果
            return ToolOutput.success_result(
                [m.model_dump() for m in matches],
                pattern=input.pattern,
                count=len(matches)
            )

        except Exception as e:
            return ToolOutput.error_result(
                f"搜索失败: {str(e)}"
            )


# ============================================================
# 使用示例
# ============================================================

async def example_usage():
    """使用示例"""

    tool = GrepTool()
    context = ToolContext(
        cwd="/home/yuanql/code/jupyter/genecode",
        session_id="test-session",
        project_path="/home/yuanql/code/jupyter/genecode"
    )

    # 搜索 TODO 注释
    result = await tool.execute(
        GrepInput(
            pattern="TODO|FIXME",
            file_pattern="*.py"
        ),
        context
    )

    if result.success:
        matches = result.data
        print(f"找到 {len(matches)} 处匹配")
        for m in matches[:5]:
            print(f"  {m['file']}:{m['line']}: {m['content']}")
    else:
        print(f"错误: {result.error}")


if __name__ == "__main__":
    asyncio.run(example_usage())
