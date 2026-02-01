"""
============================================================
GeneCode - 任务列表系统模块
============================================================

本模块提供任务列表管理功能。

【模块职责】
    1. 任务模型：定义任务数据结构
    2. TodoManager：管理任务的创建、更新、查询
    3. Todo 工具：提供代理操作任务的接口

【设计模式】
    - 仓储模式: TodoManager 作为任务的仓储
    - 依赖图模式: 任务依赖关系形成有向无环图 (DAG)
    - 工厂模式: TodoManager 创建任务

【数据结构】
    - 任务列表：每个会话有独立的任务列表
    - 依赖关系：blocks 和 blocked_by 形成依赖图
    - 状态机：pending → in_progress → completed

【相关文件】
    - 会话: genecode/session/
    - 工具: genecode/core/tool/
"""

from datetime import datetime
from typing import Any, Dict, List, Optional, Literal
from pydantic import BaseModel, Field
from uuid import uuid4
import logging

from genecode.core.tool import Tool, ToolContext, ToolOutput, register_tool, get_tool_registry
from genecode.session import get_session_manager, Message


# ============================================================
# 日志配置 (Logging)
# ============================================================

logger = logging.getLogger(__name__)


# ============================================================
# 任务模型 (Task Model)
# ============================================================

class Task(BaseModel):
    """任务模型

    【设计模式】值对象 + 聚合根
        任务是值对象，包含不可变的 ID
        同时也是聚合根，管理自己的状态

    属性说明:
        id: 任务唯一标识符
        subject: 任务标题（简短描述）
        description: 详细描述
        active_form: 进行中状态文本（"正在..."）
        status: 任务状态
        owner: 任务所有者（代理 ID）
        blocks: 此任务阻塞的其他任务 ID 列表
        blocked_by: 阻塞此任务的其他任务 ID 列表
        created_at: 创建时间
        updated_at: 更新时间

    【状态转换】
        pending → in_progress → completed
                   ↓
                 deleted

    【依赖规则】
        - 任务只能在 blocked_by 为空时执行
        - 完成任务会解除对其他任务的阻塞
    """

    id: str = Field(
        default_factory=lambda: str(uuid4()),
        description="任务 ID"
    )
    subject: str = Field(
        ...,
        description="任务标题"
    )
    description: str = Field(
        ...,
        description="详细描述"
    )
    active_form: str = Field(
        ...,
        description="进行中状态文本"
    )
    status: Literal["pending", "in_progress", "completed", "deleted"] = Field(
        default="pending",
        description="任务状态"
    )
    owner: Optional[str] = Field(
        default=None,
        description="任务所有者"
    )
    blocks: List[str] = Field(
        default_factory=list,
        description="阻塞的任务 ID 列表"
    )
    blocked_by: List[str] = Field(
        default_factory=list,
        description="被阻塞的任务 ID 列表"
    )
    created_at: datetime = Field(
        default_factory=datetime.now,
        description="创建时间"
    )
    updated_at: datetime = Field(
        default_factory=datetime.now,
        description="更新时间"
    )

    def can_execute(self) -> bool:
        """检查任务是否可以执行

        【执行条件】
            - 状态为 pending
            - 没有被阻塞（blocked_by 为空）

        Returns:
            bool: 是否可以执行
        """
        return self.status == "pending" and len(self.blocked_by) == 0

    def add_blocked_by(self, task_id: str) -> None:
        """添加阻塞依赖

        Args:
            task_id: 阻塞此任务的 ID
        """
        if task_id not in self.blocked_by:
            self.blocked_by.append(task_id)
            self.updated_at = datetime.now()

    def remove_blocked_by(self, task_id: str) -> None:
        """移除阻塞依赖

        Args:
            task_id: 要移除的阻塞任务 ID
        """
        if task_id in self.blocked_by:
            self.blocked_by.remove(task_id)
            self.updated_at = datetime.now()


# ============================================================
# 任务管理器 (TodoManager)
# ============================================================

class TodoManager:
    """任务管理器

    【设计模式】仓储模式 (Repository Pattern)
        封装任务的存储和检索逻辑

    【数据结构】
        - _tasks: session_id → List[Task] 映射
        - 每个会话有独立的任务列表

    使用示例:
        >>> manager = TodoManager()
        >>> task = await manager.create(
        ...     session_id,
        ...     "修复认证漏洞",
        ...     "详细描述...",
        ...     "正在修复认证漏洞"
        ... )
    """

    def __init__(self):
        """初始化任务管理器"""
        self._tasks: Dict[str, List[Task]] = {}

    def _get_session_tasks(self, session_id: str) -> List[Task]:
        """获取会话的任务列表

        Args:
            session_id: 会话 ID

        Returns:
            List[Task]: 任务列表
        """
        if session_id not in self._tasks:
            self._tasks[session_id] = []
        return self._tasks[session_id]

    async def create(
        self,
        session_id: str,
        subject: str,
        description: str,
        active_form: str,
        blocks: Optional[List[str]] = None,
        blocked_by: Optional[List[str]] = None
    ) -> Task:
        """创建任务

        【工厂方法】创建新任务并添加到会话

        【依赖处理】
            如果指定了 blocked_by，会自动建立依赖关系

        Args:
            session_id: 会话 ID
            subject: 任务标题
            description: 详细描述
            active_form: 进行中状态文本
            blocks: 此任务阻塞的任务 ID 列表
            blocked_by: 阻塞此任务的任务 ID 列表

        Returns:
            Task: 新创建的任务
        """
        task = Task(
            subject=subject,
            description=description,
            active_form=active_form,
            blocks=blocks or [],
            blocked_by=blocked_by or []
        )

        # 添加到会话任务列表
        tasks = self._get_session_tasks(session_id)
        tasks.append(task)

        # 建立依赖关系
        if blocked_by:
            for blocker_id in blocked_by:
                blocker = self.get_task(session_id, blocker_id)
                if blocker and task.id not in blocker.blocks:
                    blocker.blocks.append(task.id)

        logger.info(
            f"创建任务: {task.id} - {subject} "
            f"(会话: {session_id})"
        )

        return task

    def get_task(self, session_id: str, task_id: str) -> Optional[Task]:
        """获取任务

        Args:
            session_id: 会话 ID
            task_id: 任务 ID

        Returns:
            Task: 任务对象，不存在返回 None
        """
        tasks = self._get_session_tasks(session_id)
        for task in tasks:
            if task.id == task_id and task.status != "deleted":
                return task
        return None

    def list_tasks(
        self,
        session_id: str,
        status: Optional[Literal["pending", "in_progress", "completed"]] = None
    ) -> List[Task]:
        """列出任务

        【查询功能】支持按状态过滤

        Args:
            session_id: 会话 ID
            status: 状态过滤（可选）

        Returns:
            List[Task]: 任务列表，按创建时间排序
        """
        tasks = self._get_session_tasks(session_id)

        # 过滤状态
        if status:
            tasks = [t for t in tasks if t.status == status]
        else:
            tasks = [t for t in tasks if t.status != "deleted"]

        # 按创建时间排序
        return sorted(tasks, key=lambda t: t.created_at)

    async def update(
        self,
        session_id: str,
        task_id: str,
        status: Optional[Literal["in_progress", "completed", "deleted"]] = None,
        owner: Optional[str] = None
    ) -> Optional[Task]:
        """更新任务

        【状态转换处理】
            - pending → in_progress: 设置 owner
            - in_progress → completed: 解除阻塞
            - any → deleted: 标记删除

        Args:
            session_id: 会话 ID
            task_id: 任务 ID
            status: 新状态
            owner: 新所有者

        Returns:
            Task: 更新后的任务，不存在返回 None

        Raises:
            ValueError: 无效的状态转换
        """
        task = self.get_task(session_id, task_id)
        if not task:
            return None

        # 更新状态
        if status:
            # 验证状态转换
            if task.status == "completed" and status != "deleted":
                raise ValueError("已完成任务不能修改状态")

            if status == "in_progress" and task.status != "pending":
                raise ValueError("只有待处理任务可以开始执行")

            # 更新状态
            old_status = task.status
            task.status = status
            task.updated_at = datetime.now()

            # 如果任务完成，解除阻塞
            if status == "completed":
                for blocked_id in task.blocks:
                    blocked = self.get_task(session_id, blocked_id)
                    if blocked:
                        blocked.remove_blocked_by(task_id)

                logger.info(f"任务完成: {task_id} - {task.subject}")

        # 更新所有者
        if owner:
            task.owner = owner
            task.updated_at = datetime.now()

        return task

    def get_next(self, session_id: str) -> Optional[Task]:
        """获取下一个可执行任务

        【执行条件】
            - 状态为 pending
            - blocked_by 为空
            - 按 created_at 顺序返回

        Args:
            session_id: 会话 ID

        Returns:
            Task: 下一个可执行任务，无可用任务返回 None
        """
        tasks = self.list_tasks(session_id, status="pending")
        executable = [t for t in tasks if t.can_execute()]

        if executable:
            return sorted(executable, key=lambda t: t.created_at)[0]
        return None

    def delete(self, session_id: str, task_id: str) -> bool:
        """删除任务

        Args:
            session_id: 会话 ID
            task_id: 任务 ID

        Returns:
            bool: 是否删除成功
        """
        task = self.get_task(session_id, task_id)
        if not task:
            return False

        task.status = "deleted"
        task.updated_at = datetime.now()

        logger.info(f"删除任务: {task_id} - {task.subject}")
        return True


# ============================================================
# 全局任务管理器 (Global TodoManager)
# ============================================================

_manager: Optional[TodoManager] = None


def get_todo_manager() -> TodoManager:
    """获取全局任务管理器

    Returns:
        TodoManager: 任务管理器实例
    """
    global _manager
    if _manager is None:
        _manager = TodoManager()
    return _manager


# ============================================================
# Todo 工具 (Todo Tools)
# ============================================================

class TaskCreateInput(BaseModel):
    """创建任务输入"""
    subject: str = Field(..., description="任务标题")
    description: str = Field(..., description="详细描述")
    active_form: str = Field(..., description="进行中状态文本")
    blocks: List[str] = Field(default_factory=list, description="阻塞的任务 ID")
    blocked_by: List[str] = Field(default_factory=list, description="被阻塞的任务 ID")


class TaskUpdateInput(BaseModel):
    """更新任务输入"""
    task_id: str = Field(..., description="任务 ID")
    status: Optional[Literal["in_progress", "completed", "deleted"]] = Field(
        default=None, description="新状态"
    )
    owner: Optional[str] = Field(default=None, description="新所有者")


class TaskGetInput(BaseModel):
    """获取任务输入"""
    task_id: str = Field(..., description="任务 ID")


class TaskListInput(BaseModel):
    """列出任务输入"""
    status: Optional[Literal["pending", "in_progress", "completed"]] = Field(
        default=None, description="过滤状态"
    )


@register_tool
class TaskCreateTool(Tool):
    """创建任务工具

    【用途】代理可以创建新任务

    Examples:
        >>> result = await tool.execute(
        ...     TaskCreateInput(
        ...         subject="修复认证漏洞",
        ...         description="详细描述...",
        ...         active_form="正在修复认证漏洞"
        ...     ),
        ...     context
        ... )
    """

    name = "taskcreate"
    description = "创建新任务"
    input_schema = TaskCreateInput
    permission_required = False

    async def execute(
        self,
        input: TaskCreateInput,
        context: ToolContext
    ) -> ToolOutput:
        """执行创建任务"""
        manager = get_todo_manager()

        task = await manager.create(
            context.session_id,
            input.subject,
            input.description,
            input.active_form,
            input.blocks,
            input.blocked_by
        )

        return ToolOutput(
            success=True,
            data=f"任务已创建: {task.id} - {task.subject}",
            error=None
        )


@register_tool
class TaskGetTool(Tool):
    """获取任务工具"""

    name = "taskget"
    description = "获取任务详情"
    input_schema = TaskGetInput
    permission_required = False

    async def execute(
        self,
        input: TaskGetInput,
        context: ToolContext
    ) -> ToolOutput:
        """执行获取任务"""
        manager = get_todo_manager()

        task = manager.get_task(context.session_id, input.task_id)

        if not task:
            return ToolOutput(
                success=False,
                data=None,
                error=f"任务不存在: {input.task_id}"
            )

        # 格式化任务信息
        info = f"""任务信息:
ID: {task.id}
标题: {task.subject}
状态: {task.status}
所有者: {task.owner or '无'}
阻塞: {', '.join(task.blocks) if task.blocks else '无'}
被阻塞: {', '.join(task.blocked_by) if task.blocked_by else '无'}
创建时间: {task.created_at}

描述:
{task.description}
"""

        return ToolOutput(
            success=True,
            data=info,
            error=None
        )


@register_tool
class TaskListTool(Tool):
    """列出任务工具"""

    name = "tasklist"
    description = "列出所有任务"
    input_schema = TaskListInput
    permission_required = False

    async def execute(
        self,
        input: TaskListInput,
        context: ToolContext
    ) -> ToolOutput:
        """执行列出任务"""
        manager = get_todo_manager()

        tasks = manager.list_tasks(context.session_id, input.status)

        if not tasks:
            return ToolOutput(
                success=True,
                data="没有找到任务",
                error=None
            )

        # 格式化任务列表
        lines = [f"任务列表 (共 {len(tasks)} 个):", ""]
        for task in tasks:
            status_icon = {
                "pending": "⏳",
                "in_progress": "🔄",
                "completed": "✅"
            }.get(task.status, "❓")

            owner_info = f" ({task.owner})" if task.owner else ""
            blocked_info = ""
            if task.blocked_by:
                blocked_info = f" [被阻塞: {len(task.blocked_by)}]"

            lines.append(f"{status_icon} {task.id[:8]}... - {task.subject}{owner_info}{blocked_info}")

        return ToolOutput(
            success=True,
            data="\n".join(lines),
            error=None
        )


@register_tool
class TaskUpdateTool(Tool):
    """更新任务工具"""

    name = "taskupdate"
    description = "更新任务状态"
    input_schema = TaskUpdateInput
    permission_required = False

    async def execute(
        self,
        input: TaskUpdateInput,
        context: ToolContext
    ) -> ToolOutput:
        """执行更新任务"""
        manager = get_todo_manager()

        try:
            task = await manager.update(
                context.session_id,
                input.task_id,
                input.status,
                input.owner
            )

            if not task:
                return ToolOutput(
                    success=False,
                    data=None,
                    error=f"任务不存在: {input.task_id}"
                )

            return ToolOutput(
                success=True,
                data=f"任务已更新: {task.id} - 状态: {task.status}",
                error=None
            )

        except ValueError as e:
            return ToolOutput(
                success=False,
                data=None,
                error=str(e)
            )


# ============================================================
# Todo 工具别名 (Todo Tool Aliases)
# ============================================================

@register_tool
class TodoWriteTool(Tool):
    """TodoWrite 工具

    【用途】todowrite 是 taskcreate 的别名
        创建新任务

    Examples:
        >>> result = await tool.execute(
        ...     TaskCreateInput(...),
        ...     context
        ... )
    """

    name = "todowrite"
    description = "创建新任务 (taskcreate 的别名)"
    input_schema = TaskCreateInput
    permission_required = False

    async def execute(
        self,
        input: TaskCreateInput,
        context: ToolContext
    ) -> ToolOutput:
        """执行创建任务"""
        manager = get_todo_manager()

        task = await manager.create(
            context.session_id,
            input.subject,
            input.description,
            input.active_form,
            input.blocks,
            input.blocked_by
        )

        return ToolOutput(
            success=True,
            data=f"任务已创建: {task.id} - {task.subject}",
            error=None
        )


@register_tool
class TodoReadTool(Tool):
    """TodoRead 工具

    【用途】todoread 是 taskget 的别名
        获取任务详情

    Examples:
        >>> result = await tool.execute(
        ...     TaskGetInput(task_id="..."),
        ...     context
        ... )
    """

    name = "todoread"
    description = "获取任务详情 (taskget 的别名)"
    input_schema = TaskGetInput
    permission_required = False

    async def execute(
        self,
        input: TaskGetInput,
        context: ToolContext
    ) -> ToolOutput:
        """执行获取任务"""
        manager = get_todo_manager()

        task = manager.get_task(context.session_id, input.task_id)

        if not task:
            return ToolOutput(
                success=False,
                data=None,
                error=f"任务不存在: {input.task_id}"
            )

        # 格式化任务信息
        info = f"""任务信息:
ID: {task.id}
标题: {task.subject}
状态: {task.status}
所有者: {task.owner or '无'}
阻塞: {', '.join(task.blocks) if task.blocks else '无'}
被阻塞: {', '.join(task.blocked_by) if task.blocked_by else '无'}
创建时间: {task.created_at}

描述:
{task.description}
"""

        return ToolOutput(
            success=True,
            data=info,
            error=None
        )
