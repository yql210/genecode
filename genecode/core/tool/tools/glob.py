"""
============================================================
GeneCode - 文件匹配工具
============================================================

【工具说明】
    使用通配符模式匹配文件路径

【功能】
    支持通配符模式（如 *.py, src/**/*.ts）
    返回匹配的文件路径列表
    支持递归搜索

【权限】
    需要权限检查
    读取权限，一般允许

【相关文件】
    - 基类: ../__init__.py
    - 内容搜索: grep.py
"""

import asyncio
from pathlib import Path
from typing import List
from pydantic import BaseModel, Field
from .. import Tool, ToolContext, ToolOutput, register_tool


# ============================================================
# 输入模型 (Input Model)
# ============================================================

class GlobInput(BaseModel):
    """Glob 工具的输入

    参数说明:
        pattern: 通配符模式
                 - "*.py": 匹配当前目录的 Python 文件
                 - "**/*.ts": 递归匹配 TypeScript 文件
                 - "src/*": 匹配 src 目录下的文件

    Examples:
        >>> input = GlobInput(pattern="*.py")
        >>> input = GlobInput(pattern="src/**/*.ts")
    """

    pattern: str = Field(
        ...,
        description="通配符模式，如 *.py 或 **/*.ts"
    )


# ============================================================
# Glob 文件匹配工具 (Glob Tool)
# ============================================================

@register_tool
class GlobTool(Tool):
    """文件匹配工具

    【工具名称】glob
    【工具描述】使用通配符模式匹配文件路径

    【使用场景】
        - 查找所有 Python 文件
        - 查找特定扩展名的文件
        - 递归搜索目录

    【技术点】Path.glob
        使用 pathlib.Path.glob 进行模式匹配
        ** 递归匹配，* 单层匹配

    Examples:
        >>> tool = GlobTool()
        >>> result = await tool.execute(
        ...     GlobInput(pattern="*.py"),
        ...     context
        ... )
        >>> print(result.data)  # ["main.py", "utils.py", ...]
    """

    name = "glob"
    description = "使用通配符模式匹配文件路径。支持 ** 递归搜索。"
    input_schema = GlobInput
    permission_required = True

    async def execute(
        self,
        input: GlobInput,
        context: ToolContext
    ) -> ToolOutput:
        """执行文件匹配

        【执行流程】
        ╔════════════════════════════════════════════════════════════╗
        ║ 输入: pattern="**/*.py"                                ║
        ╠════════════════════════════════════════════════════════════╣
        ║ Step 1: 创建 Path 对象                                  ║
        ║   → base_path = Path(context.cwd)                      ║
        ╠════════════════════════════════════════════════════════════╣
        ║ Step 2: 执行 glob 匹配                                  ║
        ║   → files = base_path.glob(pattern)                    ║
        ╠════════════════════════════════════════════════════════════╣
        ║ Step 3: 转换为字符串列表                               ║
        ║   → paths = [str(f) for f in files if f.is_file()]    ║
        ╠════════════════════════════════════════════════════════════╣
        ║ Step 4: 排序并返回                                     ║
        ║   → return success_result(sorted(paths))               ║
        ╚════════════════════════════════════════════════════════════╝

        Args:
            input: 输入参数
            context: 执行上下文

        Returns:
            ToolOutput: 执行结果，包含匹配的文件列表
        """
        try:
            # Step 1: 创建 Path 对象
            base_path = Path(context.cwd)

            # Step 2: 执行 glob 匹配
            matched_files = list(base_path.glob(input.pattern))

            # Step 3: 过滤文件（排除目录）
            file_paths = [
                str(f) for f in matched_files if f.is_file()
            ]

            # Step 4: 排序并返回
            file_paths.sort()

            return ToolOutput.success_result(
                file_paths,
                pattern=input.pattern,
                count=len(file_paths)
            )

        except Exception as e:
            return ToolOutput.error_result(
                f"文件匹配失败: {str(e)}"
            )


# ============================================================
# 使用示例
# ============================================================

async def example_usage():
    """使用示例"""

    tool = GlobTool()
    context = ToolContext(
        cwd="/home/yuanql/code/jupyter/genecode",
        session_id="test-session",
        project_path="/home/yuanql/code/jupyter/genecode"
    )

    # 查找 Python 文件
    result = await tool.execute(
        GlobInput(pattern="**/*.py"),
        context
    )

    if result.success:
        files = result.data
        print(f"找到 {len(files)} 个 Python 文件")
        for f in files[:5]:  # 只打印前 5 个
            print(f"  - {f}")
    else:
        print(f"错误: {result.error}")


if __name__ == "__main__":
    asyncio.run(example_usage())
