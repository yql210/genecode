"""
============================================================
GeneCode - Bash 命令执行工具
============================================================

【工具说明】
    执行 Shell 命令并返回结果

【功能】
    使用 tree-sitter 解析命令，提取访问模式
    执行任意 Shell 命令
    支持超时控制
    返回标准输出和标准错误

【权限】
    集成命令解析器，精确检测：
    - 目录访问（是否超出项目边界）
    - 命令模式（用于权限匹配）
    - Always 模式（用户可"总是允许"）

【安全】
    命令超时防止无限等待
    工作目录控制防止越界
    权限检查防止危险操作

【相关文件】
    - 基类: ../__init__.py
    - 解析器: ../parser/
    - 权限引擎: genecode/permission/
"""

import asyncio
from typing import Any, Dict
from pydantic import BaseModel, Field
from .. import Tool, ToolContext, ToolOutput, register_tool
from ..parser import BashCommandParser, AccessPatternExtractor, AccessInfo


# ============================================================
# 输入模型 (Input Model)
# ============================================================

class BashInput(BaseModel):
    """Bash 工具的输入

    参数说明:
        command: 要执行的 Shell 命令
        timeout: 超时时间（秒），默认 120 秒
        workdir: 工作目录（可选，默认使用 context.cwd）

    验证规则:
        - command: 不能为空
        - timeout: 必须 >= 0

    Examples:
        >>> input = BashInput(command="ls -la")
        >>> input = BashInput(command="git status", timeout=30)
    """

    command: str = Field(
        ...,
        description="要执行的 Shell 命令"
    )
    timeout: int = Field(
        default=120,
        ge=0,
        description="超时时间（秒）"
    )
    workdir: str = Field(
        default="",
        description="工作目录（可选，默认使用当前目录）"
    )


# ============================================================
# Bash 执行工具 (Bash Tool)
# ============================================================

@register_tool
class BashTool(Tool):
    """Bash 命令执行工具

    【工具名称】bash
    【工具描述】执行 Shell 命令并返回结果

    【使用场景】
        - 运行测试命令
        - Git 操作
        - 文件操作（mkdir, cp, mv 等）
        - 包管理器操作

    【技术点】命令解析 + 权限检查 + 子进程执行
        1. 使用 tree-sitter 解析命令语法
        2. 提取访问模式和目录访问
        3. 请求权限批准
        4. 使用 asyncio.create_subprocess_shell 执行命令
        5. 支持异步超时控制

    【安全措施】
        - 解析命令检测危险操作
        - 超时防止命令无限运行
        - 工作目录限制在项目内
        - 权限系统拒绝未授权操作

    【输出格式】
        成功时返回 stdout
        失败时返回 stderr 或错误信息

    Examples:
        >>> tool = BashTool()
        >>> result = await tool.execute(
        ...     BashInput(command="ls -la"),
        ...     context
        ... )
        >>> print(result.data)
    """

    name = "bash"
    description = "执行 Shell 命令。支持常见的 Linux/Unix 命令。"
    input_schema = BashInput
    permission_required = True

    def __init__(self):
        """初始化 Bash 工具

        【初始化组件】
        1. BashCommandParser: 命令语法解析器
        2. AccessPatternExtractor: 访问模式提取器（延迟初始化）

        【设计模式】延迟初始化 (Lazy Initialization)
            AccessPatternExtractor 需要项目根路径，
            在执行时从 context 中获取。
        """
        super().__init__()
        # 【组件初始化】命令解析器
        self.parser = BashCommandParser()
        self.extractor: AccessPatternExtractor = None  # type: ignore

    def _ensure_extractor(self, project_root: str) -> AccessPatternExtractor:
        """确保访问模式提取器已初始化

        【延迟初始化】根据项目根路径创建提取器

        Args:
            project_root: 项目根目录

        Returns:
            AccessPatternExtractor 实例
        """
        if self.extractor is None or \
           self.extractor.project_root != project_root:
            self.extractor = AccessPatternExtractor(project_root)
        return self.extractor

    async def execute(
        self,
        input: BashInput,
        context: ToolContext
    ) -> ToolOutput:
        """执行 Bash 命令

        【执行流程】
        ╔════════════════════════════════════════════════════════════╗
        ║ 输入: command="git status", timeout=30                    ║
        ╠════════════════════════════════════════════════════════════╣
        ║ Step 1: 确定工作目录                                      ║
        ║   → cwd = input.workdir or context.cwd                    ║
        ╠════════════════════════════════════════════════════════════╣
        ║ Step 2: 解析命令                                          ║
        ║   → tree = self.parser.parse(command)                     ║
        ╠════════════════════════════════════════════════════════════╣
        ║ Step 3: 提取访问模式                                      ║
        ║   → access_info = extractor.extract_from_command(tree)    ║
        ╠════════════════════════════════════════════════════════════╣
        ║ Step 4: 目录权限检查                                      ║
        ║   → if access_info.directories:                           ║
        ║   → await context.ask(...)                                ║
        ╠════════════════════════════════════════════════════════════╣
        ║ Step 5: Bash 命令权限检查                                 ║
        ║   → if access_info.patterns:                              ║
        ║   → await context.ask(...)                                ║
        ╠════════════════════════════════════════════════════════════╣
        ║ Step 6: 创建子进程并执行                                  ║
        ║   → proc = await subprocess_shell(...)                   ║
        ╠════════════════════════════════════════════════════════════╣
        ║ Step 7: 等待完成（带超时）                                ║
        ║   → stdout, stderr = await proc.communicate()              ║
        ╠════════════════════════════════════════════════════════════╣
        ║ Step 8: 处理结果                                          ║
        ║   → if returncode == 0: success                           ║
        ║   → else: error                                           ║
        ╚════════════════════════════════════════════════════════════╝

        Args:
            input: 输入参数
            context: 执行上下文

        Returns:
            ToolOutput: 执行结果
        """
        try:
            # Step 1: 确定工作目录
            cwd = input.workdir or context.cwd

            # Step 2: 解析命令
            tree = self.parser.parse(input.command)

            # Step 3: 提取访问模式
            extractor = self._ensure_extractor(context.project_path)
            access_info = extractor.extract_from_command(tree, cwd)

            # Step 4: 目录权限检查（外部目录访问）
            if access_info.directories:
                await context.ask({
                    "permission": "external_directory",
                    "patterns": access_info.directories,
                    "always": [
                        str(d).rstrip("/") + "/*"
                        for d in access_info.directories
                    ],
                    "metadata": {
                        "command": input.command,
                        "cwd": cwd,
                    }
                })

            # Step 5: Bash 命令权限检查
            if access_info.patterns:
                await context.ask({
                    "permission": "bash",
                    "patterns": access_info.patterns,
                    "always": access_info.always,
                    "metadata": {
                        "command": input.command,
                        "cwd": cwd,
                    }
                })

            # Step 6: 创建子进程
            process = await asyncio.create_subprocess_shell(
                input.command,
                cwd=cwd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )

            # Step 7: 等待完成（带超时）
            try:
                stdout, stderr = await asyncio.wait_for(
                    process.communicate(),
                    timeout=input.timeout
                )
            except asyncio.TimeoutError:
                # 超时，杀死进程
                process.kill()
                await process.wait()
                return ToolOutput.error_result(
                    f"命令超时（超过 {input.timeout} 秒）"
                )

            # Step 8: 处理结果
            stdout_str = stdout.decode("utf-8", errors="replace")
            stderr_str = stderr.decode("utf-8", errors="replace")

            if process.returncode == 0:
                # 成功
                return ToolOutput.success_result(
                    stdout_str,
                    exit_code=0,
                    command=input.command,
                    has_stderr=bool(stderr_str)
                )
            else:
                # 失败，返回 stderr
                error_msg = stderr_str if stderr_str else f"命令返回错误代码: {process.returncode}"
                return ToolOutput.error_result(
                    error_msg,
                    exit_code=process.returncode,
                    stdout=stdout_str
                )

        except FileNotFoundError:
            return ToolOutput.error_result(
                f"工作目录不存在: {input.workdir or context.cwd}"
            )
        except PermissionError:
            return ToolOutput.error_result(
                f"权限不足，无法执行命令"
            )
        except Exception as e:
            return ToolOutput.error_result(
                f"执行命令失败: {str(e)}"
            )


# ============================================================
# 使用示例
# ============================================================

async def example_usage():
    """使用示例"""

    tool = BashTool()
    context = ToolContext(
        cwd="/tmp",
        session_id="test-session",
        project_path="/tmp"
    )

    # 设置权限回调（模拟）
    async def mock_ask(request: Dict[str, Any]) -> Any:
        print(f"权限请求: {request}")
        # 模拟允许
        return {"allowed": True}

    context.set_ask_callback(mock_ask)

    # 执行命令
    result = await tool.execute(
        BashInput(command="echo 'Hello, GeneCode!'"),
        context
    )

    if result.success:
        print(f"输出: {result.data}")
    else:
        print(f"错误: {result.error}")


if __name__ == "__main__":
    asyncio.run(example_usage())
