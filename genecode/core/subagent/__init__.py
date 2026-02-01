"""
============================================================
GeneCode - 子代理系统模块
============================================================

本模块提供子代理委托功能。

【模块职责】
    1. Task 工具：代理可以创建子代理来执行独立任务
    2. SubAgentFactory：创建和管理子代理
    3. 权限继承：子代理继承父代理的权限

【设计模式】
    - 工厂模式: SubAgentFactory 创建子代理
    - 策略模式: 不同子代理类型有不同的执行策略

【使用场景】
    - 代理需要执行独立的探索任务
    - 代理需要并行执行多个任务
    - 代理需要不同的权限级别

【相关文件】
    - 代理: genecode/core/agent/
    - 工具: genecode/core/tool/
"""

from typing import Any, Dict, Optional, AsyncIterator
from pydantic import BaseModel, Field
from enum import Enum
import asyncio
import logging

from genecode.core.agent import Agent, AgentFactory, AgentState, Chunk
from genecode.core.tool import Tool, ToolContext, ToolOutput, register_tool, get_tool_registry
from genecode.session import get_session_manager


# ============================================================
# 日志配置 (Logging)
# ============================================================

logger = logging.getLogger(__name__)


# ============================================================
# 子代理类型 (SubAgent Types)
# ============================================================

class SubAgentType(str, Enum):
    """子代理类型枚举

    【类型说明】
        - explore: 快速代码库探索
        - general: 多步骤任务执行
        - plan: 规划和分析
        - debug: 调试和错误分析
    """
    EXPLORE = "explore"
    GENERAL = "general"
    PLAN = "plan"
    DEBUG = "debug"


# ============================================================
# Task 工具输入/输出模型 (Task Tool Models)
# ============================================================

class TaskInput(BaseModel):
    """Task 工具输入

    【用途】代理调用此工具来创建子代理

    属性说明:
        subagent_type: 子代理类型
        prompt: 任务描述
        description: 简短描述（用于日志）
        max_turns: 最大轮数限制（可选）
    """
    subagent_type: SubAgentType = Field(
        ...,
        description="子代理类型 (explore/general/plan/debug)"
    )
    prompt: str = Field(
        ...,
        description="任务描述"
    )
    description: str = Field(
        ...,
        description="简短描述"
    )
    max_turns: Optional[int] = Field(
        default=None,
        description="最大轮数限制"
    )


class TaskOutput(BaseModel):
    """Task 工具输出

    【用途】返回子代理的执行结果

    属性说明:
        agent_id: 子代理 ID
        result: 执行结果
        status: 执行状态
    """
    agent_id: str = Field(
        ...,
        description="子代理 ID"
    )
    result: str = Field(
        ...,
        description="执行结果"
    )
    status: str = Field(
        ...,
        description="状态: success/error/timeout"
    )


# ============================================================
# 日志配置 (Logging)
# ============================================================

logger = logging.getLogger(__name__)


# ============================================================
# 子代理类型 (SubAgent Types)
# ============================================================

class SubAgentType(str, Enum):
    """子代理类型枚举

    【类型说明】
        - explore: 快速代码库探索
        - general: 多步骤任务执行
        - plan: 规划和分析
        - debug: 调试和错误分析
    """
    EXPLORE = "explore"
    GENERAL = "general"
    PLAN = "plan"
    DEBUG = "debug"


# ============================================================
# Task 工具输入/输出模型 (Task Tool Models)
# ============================================================

class TaskInput(BaseModel):
    """Task 工具输入

    【用途】代理调用此工具来创建子代理

    属性说明:
        subagent_type: 子代理类型
        prompt: 任务描述
        description: 简短描述（用于日志）
        max_turns: 最大轮数限制（可选）
    """
    subagent_type: SubAgentType = Field(
        ...,
        description="子代理类型 (explore/general/plan/debug)"
    )
    prompt: str = Field(
        ...,
        description="任务描述"
    )
    description: str = Field(
        ...,
        description="简短描述"
    )
    max_turns: Optional[int] = Field(
        default=None,
        description="最大轮数限制"
    )


class TaskOutput(BaseModel):
    """Task 工具输出

    【用途】返回子代理的执行结果

    属性说明:
        agent_id: 子代理 ID
        result: 执行结果
        status: 执行状态
    """
    agent_id: str = Field(
        ...,
        description="子代理 ID"
    )
    result: str = Field(
        ...,
        description="执行结果"
    )
    status: str = Field(
        ...,
        description="状态: success/error/timeout"
    )


# ============================================================
# 子代理工厂 (SubAgentFactory)
# ============================================================

class SubAgentFactory:
    """子代理工厂

    【设计模式】工厂模式 (Factory Pattern)
        根据父代理上下文创建子代理

    【权限继承】
        子代理继承父代理的权限，但可能受到限制

    使用示例:
        >>> factory = SubAgentFactory()
        >>> subagent = factory.create("explore", parent_state)
    """

    async def create(
        self,
        subagent_type: str,
        parent_session_id: str,
        prompt: str
    ) -> str:
        """创建子代理

        【执行流程】
        ╔════════════════════════════════════════════════════════════╗
        ║ 输入: subagent_type, parent_session_id, prompt           ║
        ╠════════════════════════════════════════════════════════════╣
        ║ Step 1: 获取父会话                                        ║
        ║   → session = session_manager.get_session(parent_id)     ║
        ╠════════════════════════════════════════════════════════════╣
        ║ Step 2: 创建子会话                                        ║
        ║   → sub_session = session_manager.create_session(...)    ║
        ╠════════════════════════════════════════════════════════════╣
        ║ Step 3: 创建子代理                                        ║
        ║   → subagent = AgentFactory().create(subagent_type)      ║
        ╠════════════════════════════════════════════════════════════╣
        ║ Step 4: 执行任务                                          ║
        ║   → await subagent.run(sub_session.id, prompt)           ║
        ╠════════════════════════════════════════════════════════════╣
        ║ Step 5: 返回结果                                          ║
        ║   → return sub_session.id                                ║
        ╚════════════════════════════════════════════════════════════╝

        Args:
            subagent_type: 子代理类型
            parent_session_id: 父会话 ID
            prompt: 任务描述

        Returns:
            str: 子会话 ID

        Raises:
            ValueError: 无效的子代理类型
        """
        # 验证子代理类型
        valid_types = ["explore", "general", "plan", "debug"]
        if subagent_type not in valid_types:
            raise ValueError(
                f"无效的子代理类型: {subagent_type}. "
                f"支持的类型: {', '.join(valid_types)}"
            )

        # 获取父会话
        session_manager = get_session_manager()
        parent_session = session_manager.get_session(parent_session_id)

        if not parent_session:
            raise ValueError(f"父会话不存在: {parent_session_id}")

        # 创建子会话
        sub_session = session_manager.create_session(
            project_path=parent_session.project_path,
            agent_name=subagent_type
        )

        logger.info(
            f"创建子代理: type={subagent_type}, "
            f"parent={parent_session_id}, "
            f"sub={sub_session.id}"
        )

        return sub_session.id

    async def execute(
        self,
        subagent_type: str,
        parent_session_id: str,
        prompt: str
    ) -> TaskOutput:
        """创建并执行子代理

        【便捷方法】组合 create 和 execute 操作

        Args:
            subagent_type: 子代理类型
            parent_session_id: 父会话 ID
            prompt: 任务描述

        Returns:
            TaskOutput: 执行结果
        """
        sub_session_id = None
        try:
            # 创建子会话
            sub_session_id = await self.create(
                subagent_type,
                parent_session_id,
                prompt
            )

            # 创建子代理
            agent = AgentFactory().create(subagent_type)

            # 执行任务
            full_result = ""
            async for chunk in agent.run(sub_session_id, prompt):
                if chunk.type == "text":
                    full_result += chunk.content

            return TaskOutput(
                agent_id=sub_session_id,
                result=full_result,
                status="success"
            )

        except Exception as e:
            logger.error(f"子代理执行失败: {e}")
            return TaskOutput(
                agent_id=sub_session_id or "",
                result=str(e),
                status="error"
            )


# ============================================================
# Task 工具 (Task Tool)
# ============================================================

from genecode.core.tool import register_tool


@register_tool
class TaskTool(Tool):
    """Task 工具

    【用途】允许代理创建子代理来执行独立任务

    【使用场景】
        - 代理需要快速探索代码库
        - 代理需要并行执行多个任务
        - 代理需要不同的权限级别

    Examples:
        >>> 在代理中使用:
        >>> result = await tool.execute(
        ...     TaskInput(
        ...         subagent_type="explore",
        ...         prompt="查找所有 API 端点",
        ...         description="探索 API 结构"
        ...     ),
        ...     context
        ... )
    """

    name = "task"
    description = "创建子代理来执行独立任务"
    input_schema = TaskInput
    permission_required = False

    async def execute(
        self,
        input: TaskInput,
        context: ToolContext
    ) -> ToolOutput:
        """执行 Task 工具

        Args:
            input: 工具输入
            context: 工具上下文

        Returns:
            ToolOutput: 执行结果
        """
        factory = SubAgentFactory()

        result = await factory.execute(
            input.subagent_type.value,
            context.session_id,
            input.prompt
        )

        # 格式化结果
        output_text = f"""子代理执行完成:

子代理 ID: {result.agent_id}
状态: {result.status}

结果:
{result.result}
"""

        return ToolOutput(
            success=result.status == "success",
            data=output_text,
            error=None if result.status == "success" else result.result
        )


# ============================================================
# 全局子代理工厂 (Global SubAgentFactory)
# ============================================================

_factory: Optional[SubAgentFactory] = None


def get_subagent_factory() -> SubAgentFactory:
    """获取全局子代理工厂

    Returns:
        SubAgentFactory: 子代理工厂实例
    """
    global _factory
    if _factory is None:
        _factory = SubAgentFactory()
    return _factory
