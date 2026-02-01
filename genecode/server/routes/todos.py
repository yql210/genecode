"""
============================================================
GeneCode - 任务管理 API 路由
============================================================

【设计模式】
    - MVC 模式: 本模块作为控制器层

【API 端点】
    GET    /api/sessions/{id}/todos       - 列出任务
    POST   /api/sessions/{id}/todos       - 创建任务
    GET    /api/sessions/{id}/todos/{tid} - 获取任务
    PUT    /api/sessions/{id}/todos/{tid} - 更新任务
    DELETE /api/sessions/{id}/todos/{tid} - 删除任务

【相关文件】
    - 任务模型: genecode/core/todo/
    - 会话: genecode/session/
"""

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import datetime

from genecode.core.todo import Task, get_todo_manager
from genecode.session import get_session_manager


# ============================================================
# 路由器 (Router)
# ============================================================

router = APIRouter()


# ============================================================
# 请求/响应模型 (Request/Response Models)
# ============================================================

class CreateTaskRequest(BaseModel):
    """创建任务请求"""
    subject: str = Field(..., description="任务标题")
    description: str = Field(..., description="详细描述")
    active_form: str = Field(..., description="进行中状态文本")
    blocks: List[str] = Field(default_factory=list, description="阻塞的任务 ID")
    blocked_by: List[str] = Field(default_factory=list, description="被阻塞的任务 ID")


class UpdateTaskRequest(BaseModel):
    """更新任务请求"""
    status: Optional[str] = Field(default=None, description="新状态")
    owner: Optional[str] = Field(default=None, description="新所有者")


class TaskResponse(BaseModel):
    """任务响应"""
    id: str
    subject: str
    description: str
    active_form: str
    status: str
    owner: Optional[str]
    blocks: List[str]
    blocked_by: List[str]
    created_at: datetime
    updated_at: datetime

    @classmethod
    def from_task(cls, task: Task) -> "TaskResponse":
        """从 Task 对象创建响应"""
        return cls(
            id=task.id,
            subject=task.subject,
            description=task.description,
            active_form=task.active_form,
            status=task.status,
            owner=task.owner,
            blocks=task.blocks,
            blocked_by=task.blocked_by,
            created_at=task.created_at,
            updated_at=task.updated_at
        )


# ============================================================
# API 端点 (API Endpoints)
# ============================================================

@router.get("/{session_id}/todos", response_model=List[TaskResponse])
async def list_tasks(session_id: str, status: Optional[str] = None) -> List[TaskResponse]:
    """列出任务

    【API 端点】GET /api/sessions/{session_id}/todos

    Args:
        session_id: 会话 ID
        status: 状态过滤（可选）

    Returns:
        List[TaskResponse]: 任务列表
    """
    manager = get_todo_manager()
    tasks = manager.list_tasks(session_id, status)

    return [TaskResponse.from_task(t) for t in tasks]


@router.post("/{session_id}/todos", response_model=TaskResponse, status_code=status.HTTP_201_CREATED)
async def create_task(session_id: str, request: CreateTaskRequest) -> TaskResponse:
    """创建任务

    【API 端点】POST /api/sessions/{session_id}/todos

    Args:
        session_id: 会话 ID
        request: 创建请求

    Returns:
        TaskResponse: 新创建的任务

    Raises:
        HTTPException: 会话不存在时返回 404
    """
    # 验证会话存在
    session_manager = get_session_manager()
    if not session_manager.session_exists(session_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"会话不存在: {session_id}"
        )

    manager = get_todo_manager()
    task = await manager.create(
        session_id,
        request.subject,
        request.description,
        request.active_form,
        request.blocks,
        request.blocked_by
    )

    return TaskResponse.from_task(task)


@router.get("/{session_id}/todos/{task_id}", response_model=TaskResponse)
async def get_task(session_id: str, task_id: str) -> TaskResponse:
    """获取任务

    【API 端点】GET /api/sessions/{session_id}/todos/{task_id}

    Args:
        session_id: 会话 ID
        task_id: 任务 ID

    Returns:
        TaskResponse: 任务详情

    Raises:
        HTTPException: 任务不存在时返回 404
    """
    manager = get_todo_manager()
    task = manager.get_task(session_id, task_id)

    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"任务不存在: {task_id}"
        )

    return TaskResponse.from_task(task)


@router.put("/{session_id}/todos/{task_id}", response_model=TaskResponse)
async def update_task(session_id: str, task_id: str, request: UpdateTaskRequest) -> TaskResponse:
    """更新任务

    【API 端点】PUT /api/sessions/{session_id}/todos/{task_id}

    Args:
        session_id: 会话 ID
        task_id: 任务 ID
        request: 更新请求

    Returns:
        TaskResponse: 更新后的任务

    Raises:
        HTTPException: 任务不存在时返回 404
    """
    manager = get_todo_manager()

    try:
        task = await manager.update(
            session_id,
            task_id,
            status=request.status,
            owner=request.owner
        )

        if not task:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"任务不存在: {task_id}"
            )

        return TaskResponse.from_task(task)

    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.delete("/{session_id}/todos/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_task(session_id: str, task_id: str) -> None:
    """删除任务

    【API 端点】DELETE /api/sessions/{session_id}/todos/{task_id}

    Args:
        session_id: 会话 ID
        task_id: 任务 ID

    Raises:
        HTTPException: 任务不存在时返回 404
    """
    manager = get_todo_manager()
    result = manager.delete(session_id, task_id)

    if not result:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"任务不存在: {task_id}"
        )
