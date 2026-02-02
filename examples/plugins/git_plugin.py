"""
============================================================
Git 助手示例插件
============================================================

【模块说明】
    Git 操作辅助工具示例插件

【功能】
    - git_status: 显示 git 状态
    - git_diff: 显示 git diff
    - git_log: 显示 git 日志

【使用方式】
    # 在 ~/.config/genecode/plugins.yaml 中配置
    plugins:
      - name: "git-helper"
        path: "/path/to/examples/plugins/git_plugin.py"
        enabled: true

【相关文件】
    - genecode/plugin/base.py: Plugin 基类
    - genecode/plugin/tool.py: Tool 工具基类和装饰器
"""

from genecode.plugin import (
    Plugin,
    PluginContext,
    ToolContext,
    tool,
)
import subprocess
from typing import Optional


# ============================================================
# Git 插件类
# ============================================================

class GitPlugin(Plugin):
    """Git 助手插件

    【功能说明】
        提供 Git 操作的辅助工具

    【插件元数据】
        name: "git-helper"
        version: "1.0.0"
        description: "Git 操作辅助工具"

    【技术点】子进程调用
        使用 subprocess 执行 git 命令
    """

    # ============================================================
    # 插件元数据
    # ============================================================

    name = "git-helper"
    """插件名称"""

    version = "1.0.0"
    """插件版本"""

    description = "Git 操作辅助工具"
    """插件描述"""

    # ============================================================
    # 生命周期方法
    # ============================================================

    async def on_load(self, context: PluginContext) -> None:
        """插件加载时调用

        【功能】
            检查 git 是否可用

        Args:
            context: 插件上下文
        """
        self.work_dir = context['directory']
        print(f"[GitPlugin] 已加载到: {self.work_dir}")

        # 检查 git 是否可用
        try:
            result = subprocess.run(
                ["git", "--version"],
                capture_output=True,
                text=True,
                timeout=5
            )
            if result.returncode == 0:
                print(f"[GitPlugin] {result.stdout.strip()}")
            else:
                print("[GitPlugin] 警告: git 似乎不可用")
        except Exception as e:
            print(f"[GitPlugin] 检查 git 时出错: {e}")

    async def on_unload(self) -> None:
        """插件卸载时调用"""
        print(f"[GitPlugin] 已卸载")

    # ============================================================
    # 工具注册
    # ============================================================

    def register_tools(self):
        """注册工具

        【功能】
            返回插件提供的 Git 工具字典

        Returns:
            工具字典
        """
        # 使用装饰器创建 git_status 工具
        @tool({
            "name": "git_status",
            "description": "显示 git 仓库状态",
            "parameters": {
                "path": str,  # 可选，指定路径
            },
            "execute": self._git_status
        })
        class GitStatusTool:
            pass

        # 使用装饰器创建 git_diff 工具
        @tool({
            "name": "git_diff",
            "description": "显示 git diff",
            "parameters": {
                "file": str,  # 可选，指定文件
                "staged": bool,  # 可选，是否显示暂存区
            },
            "execute": self._git_diff
        })
        class GitDiffTool:
            pass

        # 使用装饰器创建 git_log 工具
        @tool({
            "name": "git_log",
            "description": "显示 git 提交日志",
            "parameters": {
                "max_count": int,  # 可选，显示多少条
            },
            "execute": self._git_log
        })
        class GitLogTool:
            pass

        return {
            "git_status": GitStatusTool(),
            "git_diff": GitDiffTool(),
            "git_log": GitLogTool(),
        }

    # ============================================================
    # 工具执行函数
    # ============================================================

    def _run_git(self, args: list, cwd: Optional[str] = None) -> tuple[bool, str]:
        """运行 git 命令

        【技术点】子进程管理
            - subprocess.run 执行命令
            - capture_output 捕获输出
            - timeout 防止挂起

        Args:
            args: git 命令参数列表
            cwd: 工作目录

        Returns:
            (成功状态, 输出内容) 元组
        """
        try:
            work_dir = cwd or self.work_dir
            cmd = ["git"] + args

            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                cwd=work_dir,
                timeout=10
            )

            if result.returncode == 0:
                return True, result.stdout
            else:
                return False, result.stderr or result.stdout

        except subprocess.TimeoutExpired:
            return False, "命令执行超时"
        except FileNotFoundError:
            return False, "git 未安装或不在 PATH 中"
        except Exception as e:
            return False, str(e)

    async def _git_status(self, args: dict, context: ToolContext) -> str:
        """显示 git 状态

        Args:
            args: 工具参数
            context: 工具上下文

        Returns:
            git status 输出
        """
        path = args.get("path", context.get("cwd", self.work_dir))

        success, output = self._run_git(["status", "--short"], cwd=path)

        if success:
            if not output.strip():
                return "工作目录干净，没有更改"
            return f"Git 状态:\n{output}"
        else:
            return f"获取 git 状态失败: {output}"

    async def _git_diff(self, args: dict, context: ToolContext) -> str:
        """显示 git diff

        Args:
            args: 工具参数
            context: 工具上下文

        Returns:
            git diff 输出
        """
        file = args.get("file")
        staged = args.get("staged", False)

        # 构建命令
        cmd_args = ["diff"]
        if staged:
            cmd_args.append("--staged")
        if file:
            cmd_args.append(file)

        success, output = self._run_git(cmd_args)

        if success:
            if not output.strip():
                return "没有差异"
            return f"Git diff:\n{output}"
        else:
            return f"获取 git diff 失败: {output}"

    async def _git_log(self, args: dict, context: ToolContext) -> str:
        """显示 git 提交日志

        Args:
            args: 工具参数
            context: 工具上下文

        Returns:
            git log 输出
        """
        max_count = args.get("max_count", 10)

        # 使用 pretty 格式输出
        cmd_args = [
            "log",
            f"-{max_count}",
            "--pretty=format:%h %s (%an, %ar)"
        ]

        success, output = self._run_git(cmd_args)

        if success:
            if not output.strip():
                return "没有提交记录"
            return f"最近的 {max_count} 条提交:\n{output}"
        else:
            return f"获取 git log 失败: {output}"

    # ============================================================
    # 钩子注册（可选）
    # ============================================================

    def register_hooks(self):
        """注册钩子

        【说明】
            此插件不需要钩子，返回 None
        """
        return None
