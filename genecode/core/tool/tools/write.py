"""
============================================================
GeneCode - 写入文件工具
============================================================

【工具说明】
    将内容写入文件

【功能】
    创建或覆盖文件
    支持相对路径和绝对路径
    自动创建必要的父目录

【权限】
    需要权限检查
    特殊文件（如 *.env）需要询问

【相关文件】
    - 基类: ../__init__.py
    - 读取工具: read.py (ReadTool)
"""

import asyncio
from pathlib import Path
from typing import Any, Dict
from pydantic import BaseModel, Field
from .. import Tool, ToolContext, ToolOutput, register_tool


# ============================================================
# 输入模型 (Input Model)
# ============================================================

class WriteInput(BaseModel):
    """写入文件工具的输入

    参数说明:
        file_path: 文件路径
        content: 要写入的内容
        encoding: 文件编码（可选，默认 utf-8）

    验证规则:
        - file_path: 不能为空
        - content: 不能为空

    Examples:
        >>> input = WriteInput(
        ...     file_path="src/main.py",
        ...     content="print('Hello')"
        ... )
    """

    file_path: str = Field(
        ...,
        description="要写入的文件路径"
    )
    content: str = Field(
        ...,
        description="要写入的内容"
    )
    encoding: str = Field(
        default="utf-8",
        description="文件编码"
    )


# ============================================================
# 写入文件工具 (Write File Tool)
# ============================================================

@register_tool
class WriteTool(Tool):
    """写入文件工具

    【工具名称】write
    【工具描述】将内容写入文件，如果文件存在则覆盖

    【使用场景】
        - AI 创建新文件
        - AI 修改现有文件
        - AI 生成配置文件

    【技术点】自动创建目录
        如果父目录不存在，自动创建

    【安全考虑】
        - 覆盖现有文件前可以提示用户
        - 特殊文件（如 .env）需要额外确认

    Examples:
        >>> tool = WriteTool()
        >>> result = await tool.execute(
        ...     WriteInput(
        ...         file_path="output.txt",
        ...         content="Hello, World!"
        ...     ),
        ...     context
        ... )
    """

    name = "write"
    description = "将内容写入文件。如果文件存在则覆盖。支持相对路径和绝对路径。"
    input_schema = WriteInput
    permission_required = True

    async def execute(
        self,
        input: WriteInput,
        context: ToolContext
    ) -> ToolOutput:
        """执行文件写入

        【执行流程】
        ╔════════════════════════════════════════════════════════════╗
        ║ 输入: file_path="output.txt", content="Hello"            ║
        ╠════════════════════════════════════════════════════════════╣
        ║ Step 1: 解析文件路径                                   ║
        ║   → full_path = /project/output.txt                    ║
        ╠════════════════════════════════════════════════════════════╣
        ║ Step 2: 创建父目录（如需要）                          ║
        ║   → Path(full_path).parent.mkdir(parents=True)       ║
        ╠════════════════════════════════════════════════════════════╣
        ║ Step 3: 检查文件是否已存在                             ║
        ║   → exists = Path(full_path).exists()                 ║
        ╠════════════════════════════════════════════════════════════╣
        ║ Step 4: 写入文件                                       ║
        ║   → with open(full_path, "w") as f:                   ║
        ║   →     f.write(content)                              ║
        ╠════════════════════════════════════════════════════════════╣
        ║ Step 5: 返回结果                                       ║
        ║   → return success_result(..., overwritten=exists)     ║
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

            # Step 2: 创建父目录
            Path(file_path).parent.mkdir(parents=True, exist_ok=True)

            # Step 3: 检查文件是否已存在
            existed = Path(file_path).exists()

            # Step 4: 写入文件
            with open(file_path, "w", encoding=input.encoding) as f:
                f.write(input.content)

            # Step 5: 返回结果
            return ToolOutput.success_result(
                f"已写入 {len(input.content)} 字符",
                file_path=file_path,
                bytes_written=len(input.content.encode(input.encoding)),
                overwritten=existed
            )

        except PermissionError:
            return ToolOutput.error_result(
                f"权限不足，无法写入: {input.file_path}"
            )
        except Exception as e:
            return ToolOutput.error_result(
                f"写入文件失败: {str(e)}"
            )

    def _resolve_path(self, file_path: str, cwd: str) -> str:
        """解析文件路径

        【算法】路径解析
            与 ReadTool 相同的逻辑

        Args:
            file_path: 文件路径
            cwd: 当前工作目录

        Returns:
            str: 解析后的绝对路径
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

    tool = WriteTool()
    context = ToolContext(
        cwd="/tmp/genecode-test",
        session_id="test-session",
        project_path="/tmp/genecode-test"
    )

    # 写入文件
    result = await tool.execute(
        WriteInput(
            file_path="test.txt",
            content="Hello from GeneCode!"
        ),
        context
    )

    if result.success:
        print(f"成功: {result.data}")
    else:
        print(f"错误: {result.error}")


if __name__ == "__main__":
    import asyncio
    asyncio.run(example_usage())
