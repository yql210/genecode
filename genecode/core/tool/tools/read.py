"""
============================================================
GeneCode - 读取文件工具
============================================================

【工具说明】
    读取文件内容并返回给 AI 代理

【功能】
    读取指定路径的文件内容
    支持相对路径和绝对路径
    返回文本内容

【权限】
    需要权限检查
    支持通配符匹配（如 *.env 需要询问）

【相关文件】
    - 基类: ../__init__.py (Tool, ToolContext)
    - 配置: genecode/config/
"""

import asyncio
from pathlib import Path
from typing import Any, Dict
from pydantic import BaseModel, Field
from .. import Tool, ToolContext, ToolOutput, register_tool


# ============================================================
# 输入模型 (Input Model)
# ============================================================

class ReadInput(BaseModel):
    """读取文件工具的输入

    参数说明:
        file_path: 文件路径
                  - 相对路径: 相对于 cwd
                  - 绝对路径: 从根目录开始
        encoding: 文件编码（可选，默认 utf-8）

    验证规则:
        - file_path: 不能为空

    Examples:
        >>> input = ReadInput(file_path="src/main.py")
        >>> input = ReadInput(file_path="/etc/hosts")
    """

    file_path: str = Field(
        ...,
        description="要读取的文件路径"
    )
    encoding: str = Field(
        default="utf-8",
        description="文件编码"
    )


# ============================================================
# 读取文件工具 (Read File Tool)
# ============================================================

@register_tool
class ReadTool(Tool):
    """读取文件工具

    【工具名称】read
    【工具描述】读取文件内容，支持文本文件

    【使用场景】
        - AI 需要查看代码文件
        - AI 需要读取配置文件
        - AI 需要查看文档

    【技术点】异步文件 I/O
        使用 aiofiles 进行异步文件读取
        避免阻塞事件循环

    【错误处理】
        - 文件不存在: 返回错误
        - 权限不足: 返回错误
        - 编码错误: 尝试其他编码

    Examples:
        >>> tool = ReadTool()
        >>> context = ToolContext(cwd="/project", session_id="...")
        >>> result = await tool.execute(
        ...     ReadInput(file_path="main.py"),
        ...     context
        ... )
        >>> if result.success:
        ...     print(result.data)
    """

    name = "read"
    description = "读取文件内容。支持相对路径和绝对路径。"
    input_schema = ReadInput
    permission_required = True

    async def execute(
        self,
        input: ReadInput,
        context: ToolContext
    ) -> ToolOutput:
        """执行文件读取

        【执行流程】
        ╔════════════════════════════════════════════════════════════╗
        ║ 输入: file_path="src/main.py"                          ║
        ╠════════════════════════════════════════════════════════════╣
        ║ Step 1: 解析文件路径                                   ║
        ║   → 如果是相对路径，加上 cwd 前缀                      ║
        ║   → full_path = /project/src/main.py                  ║
        ╠════════════════════════════════════════════════════════════╣
        ║ Step 2: 检查文件是否存在                               ║
        ║   → if not Path(full_path).exists():                 ║
        ║   → return error_result("文件不存在")                  ║
        ╠════════════════════════════════════════════════════════════╣
        ║ Step 3: 读取文件内容                                   ║
        ║   → content = await aiofiles.open(...).read()        ║
        ╠════════════════════════════════════════════════════════════╣
        ║ Step 4: 返回结果                                       ║
        ║   → return success_result(content)                    ║
        ╚════════════════════════════════════════════════════════════╝

        Args:
            input: 输入参数
            context: 执行上下文

        Returns:
            ToolOutput: 执行结果
        """
        try:
            # Step 1: 解析文件路径
            file_path = self._resolve_path(input.file_path, context.cwd)

            # Step 2: 检查文件是否存在
            if not Path(file_path).exists():
                return ToolOutput.error_result(
                    f"文件不存在: {input.file_path}"
                )

            # Step 3: 读取文件内容
            # 【技术点】异步文件读取
            # 在 Phase 1 使用同步读取简化实现
            # Phase 2 可以改用 aiofiles
            with open(file_path, "r", encoding=input.encoding) as f:
                content = f.read()

            # Step 4: 返回结果
            return ToolOutput.success_result(
                content,
                file_path=file_path,
                size=len(content)
            )

        except PermissionError:
            return ToolOutput.error_result(
                f"权限不足: {input.file_path}"
            )
        except UnicodeDecodeError:
            return ToolOutput.error_result(
                f"编码错误，无法使用 {input.encoding} 解码文件"
            )
        except Exception as e:
            return ToolOutput.error_result(
                f"读取文件失败: {str(e)}"
            )

    def _resolve_path(self, file_path: str, cwd: str) -> str:
        """解析文件路径

        【算法】路径解析
            1. 如果是绝对路径（以 / 开头），直接使用
            2. 如果是相对路径，拼接 cwd

        Args:
            file_path: 文件路径
            cwd: 当前工作目录

        Returns:
            str: 解析后的绝对路径

        Examples:
            >>> _resolve_path("main.py", "/project")
            "/project/main.py"
            >>> _resolve_path("/etc/hosts", "/project")
            "/etc/hosts"
        """
        path = Path(file_path)

        if path.is_absolute():
            return str(path)
        else:
            return str(Path(cwd) / path)


# ============================================================
# 使用示例
# ============================================================

async def example_usage():
    """使用示例"""

    tool = ReadTool()
    context = ToolContext(
        cwd="/home/user/project",
        session_id="test-session",
        project_path="/home/user/project"
    )

    # 读取文件
    result = await tool.execute(
        ReadInput(file_path="README.md"),
        context
    )

    if result.success:
        print(f"文件内容: {result.data}")
    else:
        print(f"错误: {result.error}")


if __name__ == "__main__":
    import asyncio
    asyncio.run(example_usage())
