"""
============================================================
GeneCode - 代理系统模块
============================================================

本模块定义 AI 代理的核心逻辑。

【模块职责】
    1. 定义代理抽象和配置
    2. 实现核心代理（build 代理）
    3. 实现 LangGraph 工作流
    4. 处理工具调用和权限

【设计模式】
    - 策略模式: 不同代理有不同的行为策略
    - 状态机模式: LangGraph 工作流

【代理类型】
    Phase 1: build (默认，完全访问权限)
    Phase 2+: plan, explore, debug

【相关文件】
    - LLM: genecode/core/llm/
    - 工具: genecode/core/tool/
    - 会话: genecode/session/
    - 权限: genecode/permission/
"""

from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional, AsyncIterator
from pydantic import BaseModel, Field
from enum import Enum
import asyncio


# ============================================================
# 导入依赖 (Import Dependencies)
# ============================================================

from ..llm import LLMessage, Chunk, LLMProviderFactory
from genecode.session import Session, Message, get_session_manager
from genecode.permission import PermissionEngine, PermissionAction, PermissionRequest
from genecode.core.tool import Tool, ToolContext, ToolOutput, get_tool_registry
from genecode.config import get_config


# ============================================================
# 模型名称解析 (Model Name Parser)
# ============================================================


def parse_model_name(model: str) -> tuple[str, str]:
    """解析模型名称

    【功能】从模型名称中提取提供商和模型

    【格式说明】
        模型名称格式: "provider/model"
        例如: "zhipu/GLM-4.7" → ("zhipu", "GLM-4.7")
             "anthropic/claude-sonnet-4" → ("anthropic", "claude-sonnet-4")
             "glm-4.7" → ("anthropic", "glm-4.7") # 默认提供商

    Args:
        model: 模型名称字符串

    Returns:
        tuple[str, str]: (提供商名称, 模型名称)

    Examples:
        >>> parse_model_name("zhipu/GLM-4.7")
        ('zhipu', 'GLM-4.7')
        >>> parse_model_name("glm-4.7")
        ('anthropic', 'glm-4.7')
    """
    if "/" in model:
        provider, model_name = model.split("/", 1)
        return provider, model_name
    # 默认使用 anthropic 提供商（向后兼容）
    return "anthropic", model


# ============================================================
# 代理状态 (Agent State)
# ============================================================


class AgentState(BaseModel):
    """代理状态

    【设计模式】状态模式 (State Pattern)
        封装代理执行过程中的状态数据

    属性说明:
        session_id: 会话 ID
        agent_name: 代理名称
        messages: 消息历史
        current_task: 当前任务描述
        is_running: 是否正在运行
    """

    session_id: str = Field(..., description="会话 ID")
    agent_name: str = Field(..., description="代理名称")
    messages: List[LLMessage] = Field(default_factory=list, description="消息历史")
    current_task: Optional[str] = Field(default=None, description="当前任务")
    is_running: bool = Field(default=False, description="是否正在运行")


# ============================================================
# 代理配置 (Agent Config)
# ============================================================


class AgentConfig(BaseModel):
    """代理配置

    属性说明:
        name: 代理名称
        description: 代理描述
        model: 使用的模型（可选，覆盖默认）
        permission: 权限规则
        system_prompt: 系统提示词
    """

    name: str = Field(..., description="代理名称")
    description: str = Field(default="AI 编程代理", description="代理描述")
    model: Optional[str] = Field(default=None, description="模型名称")
    permission: Dict[str, Any] = Field(default_factory=dict, description="权限规则")
    system_prompt: str = Field(
        default="你是一个 AI 编程助手，可以帮助用户完成各种编程任务。", description="系统提示词"
    )


# ============================================================
# 代理基类 (Agent Base Class)
# ============================================================


class Agent(ABC):
    """代理抽象基类

    【设计模式】策略模式 (Strategy Pattern)
        每个代理是一种执行策略

    【核心功能】
        1. 接收用户消息
        2. 调用 LLM 生成响应
        3. 处理工具调用
        4. 返回结果给用户

    类属性说明:
        config: 代理配置
        permission_engine: 权限引擎

    使用示例:
        >>> agent = BuildAgent(config)
        >>> async for chunk in agent.run(session_id, user_message):
        ...     print(chunk.content, end="")
    """

    def __init__(self, config: AgentConfig):
        """初始化代理

        Args:
            config: 代理配置
        """
        self.config = config
        self.permission_engine = PermissionEngine()

        # 加载权限规则
        if config.permission:
            self.permission_engine.add_rules_from_config(config.permission)

    @abstractmethod
    async def run(self, session_id: str, user_message: str) -> AsyncIterator[Chunk]:
        """运行代理

        【核心方法】主执行循环

        【执行流程】
        ╔════════════════════════════════════════════════════════════╗
        ║ 输入: session_id, user_message                        ║
        ╠════════════════════════════════════════════════════════════╣
        ║ Step 1: 添加用户消息                                   ║
        ║   → session.add_message(Message(role="user", ...))    ║
        ╠════════════════════════════════════════════════════════════╣
        ║ Step 2: 准备 LLM 消息                                  ║
        ║   → messages = self._prepare_messages(session)          ║
        ╠════════════════════════════════════════════════════════════╣
        ║ Step 3: 调用 LLM                                       ║
        ║   → for chunk in llm.generate(messages, tools):        ║
        ║   →     yield chunk                                   ║
        ╠════════════════════════════════════════════════════════════╣
        ║ Step 4: 处理工具调用（如果有）                         ║
        ║   → if chunk.type == "tool_call":                    ║
        ║   →     await self._handle_tool_call(...)              ║
        ╠════════════════════════════════════════════════════════════╣
        ║ Step 5: 添加助手消息                                   ║
        ║   → session.add_message(Message(role="assistant", ...)) ║
        ╚════════════════════════════════════════════════════════════╝

        Args:
            session_id: 会话 ID
            user_message: 用户消息

        Yields:
            Chunk: 响应块

        Raises:
            Exception: 执行过程中的错误
        """
        pass

    def _prepare_messages(self, session: Session) -> List[LLMessage]:
        """准备 LLM 消息

        【消息格式】
            1. 系统消息（系统提示词）
            2. 历史消息（会话历史）
            3. 当前消息（用户输入）

        Args:
            session: 会话对象

        Returns:
            List[LLMessage]: LLM 格式的消息列表
        """
        messages = []

        # 添加系统消息
        messages.append(LLMessage(role="system", content=self.config.system_prompt))

        # 添加历史消息
        for msg in session.messages:
            messages.append(LLMessage(role=msg.role, content=msg.content))

        return messages

    async def _handle_tool_call(
        self, session: Session, tool_name: str, tool_args: Dict[str, Any]
    ) -> str:
        """处理工具调用

        【工具调用流程】
        ╔════════════════════════════════════════════════════════════╗
        ║ 输入: tool_name="read", tool_args={"file_path": "..."}   ║
        ╠════════════════════════════════════════════════════════════╣
        ║ Step 1: 获取工具                                      ║
        ║   → tool = registry.get(tool_name)                    ║
        ╠════════════════════════════════════════════════════════════╣
        ║ Step 2: 检查权限                                      ║
        ║   → action = permission.check(tool_name, ...)         ║
        ║   → if action == ASK: (等待用户批准)                  ║
        ╠════════════════════════════════════════════════════════════╣
        ║ Step 3: 验证输入                                        ║
        ║   → input = tool.validate_input(tool_args)             ║
        ╠════════════════════════════════════════════════════════════╣
        ║ Step 4: 执行工具                                        ║
        ║   → context = ToolContext(...)                         ║
        ║   → result = await tool.execute(input, context)         ║
        ╠════════════════════════════════════════════════════════════╣
        ║ Step 5: 返回结果                                        ║
        ║   → return result.data or result.error                  ║
        ╚════════════════════════════════════════════════════════════╝

        Args:
            session: 会话对象
            tool_name: 工具名称
            tool_args: 工具参数

        Returns:
            str: 工具执行结果
        """
        # Step 1: 获取工具
        registry = get_tool_registry()
        tool = registry.get(tool_name)

        if not tool:
            return f"错误: 工具不存在 {tool_name}"

        # Step 2: 检查权限
        # TODO: 在完整实现中，这里需要等待用户批准
        # 简化版本：直接检查是否允许
        action = self.permission_engine.check(tool_name, str(tool_args))

        if action == PermissionAction.DENY:
            return f"错误: 权限不足，不允许使用 {tool_name}"

        # Step 3: 验证输入
        try:
            input_obj = tool.validate_input(tool_args)
        except Exception as e:
            return f"错误: 参数验证失败 - {str(e)}"

        # Step 4: 执行工具
        context = ToolContext(
            cwd=session.project_path, session_id=session.id, project_path=session.project_path
        )

        result = await tool.execute(input_obj, context)

        # Step 5: 返回结果
        if result.success:
            if isinstance(result.data, str):
                return result.data
            else:
                return str(result.data)
        else:
            return result.error


# ============================================================
# Build 代理 (Build Agent)
# ============================================================


class BuildAgent(Agent):
    """Build 代理

    【代理名称】build
    【代理描述】完全访问权限的开发代理

    【用途】
        - 编写代码
        - 修改文件
        - 执行命令
        - 一般开发任务

    【权限】
        - read: 允许
        - write: 允许（特殊文件询问）
        - bash: 询问
    """

    def __init__(self):
        """初始化 Build 代理"""
        config = AgentConfig(
            name="build",
            description="完全访问权限的开发代理",
            system_prompt="""你是 GeneCode 的 AI 编程助手。

你可以帮助用户完成各种编程任务：
- 编写新代码
- 修改现有代码
- 执行命令
- 分析代码

在执行操作前，请考虑是否真的需要这样做。""",
        )
        super().__init__(config)

    async def run(self, session_id: str, user_message: str) -> AsyncIterator[Chunk]:
        """运行代理

        Args:
            session_id: 会话 ID
            user_message: 用户消息

        Yields:
            Chunk: 响应块
        """
        # 获取会话
        session_manager = get_session_manager()
        session = session_manager.get_session(session_id)

        if not session:
            raise ValueError(f"会话不存在: {session_id}")

        # 添加用户消息
        session.add_message(Message(role="user", content=user_message))

        # 准备 LLM 消息
        messages = self._prepare_messages(session)

        # 获取 LLM 提供商
        config = get_config()
        # 【技术点】解析模型名称获取提供商类型
        provider_name, model_name = parse_model_name(config.model)
        provider_config = config.provider.get(provider_name)
        if not provider_config:
            raise ValueError(f"未配置 {provider_name} 提供商")

        # 构建提供商配置
        provider_kwargs = {"api_key": provider_config.api_key, "model": model_name}
        # 添加可选参数（base_url, timeout）
        if hasattr(provider_config, "base_url") and provider_config.base_url:
            provider_kwargs["base_url"] = provider_config.base_url
        if hasattr(provider_config, "timeout"):
            provider_kwargs["timeout"] = provider_config.timeout

        provider = LLMProviderFactory().create(provider_name, provider_kwargs)

        # 获取工具列表
        registry = get_tool_registry()
        tools = registry.list_tools()
        tool_objects = [registry.get(t) for t in tools]
        tool_objects = [t for t in tool_objects if t is not None]

        # 调用 LLM
        full_response = ""
        tool_results = []

        async for chunk in provider.generate(messages, tool_objects):
            # 处理文本内容
            if chunk.type == "text":
                full_response += chunk.content
                yield chunk

            # 处理工具调用
            elif chunk.type == "tool_call":
                # 执行工具
                result = await self._handle_tool_call(
                    session, chunk.tool_name, chunk.tool_args or {}
                )
                tool_results.append(result)

        # 添加助手消息到会话
        session.add_message(Message(role="assistant", content=full_response))


# ============================================================
# Plan 代理 (Plan Agent)
# ============================================================


class PlanAgent(Agent):
    """Plan 代理

    【代理名称】plan
    【代理描述】只读规划代理

    【用途】
        - 分析需求
        - 创建实施计划
        - 代码审查
        - 架构设计

    【权限】
        - read: 允许
        - write: 拒绝
        - bash: 拒绝
    """

    def __init__(self):
        """初始化 Plan 代理"""
        config = AgentConfig(
            name="plan",
            description="只读规划代理",
            permission={
                "read": "allow",
                "write": "deny",
                "bash": "deny",
            },
            system_prompt="""你是 GeneCode 的规划代理。

你的职责是：
- 分析用户需求
- 创建详细的实施计划
- 审查代码并提供反馈
- 设计软件架构

你是一个只读代理，不能修改文件或执行命令。
请专注于分析和规划，给出清晰的建议和步骤。""",
        )
        super().__init__(config)

    async def run(self, session_id: str, user_message: str) -> AsyncIterator[Chunk]:
        """运行代理

        Args:
            session_id: 会话 ID
            user_message: 用户消息

        Yields:
            Chunk: 响应块
        """
        # 获取会话
        session_manager = get_session_manager()
        session = session_manager.get_session(session_id)

        if not session:
            raise ValueError(f"会话不存在: {session_id}")

        # 添加用户消息
        session.add_message(Message(role="user", content=user_message))

        # 准备 LLM 消息
        messages = self._prepare_messages(session)

        # 获取 LLM 提供商
        config = get_config()
        # 【技术点】解析模型名称获取提供商类型
        provider_name, model_name = parse_model_name(config.model)
        provider_config = config.provider.get(provider_name)
        if not provider_config:
            raise ValueError(f"未配置 {provider_name} 提供商")

        # 构建提供商配置
        provider_kwargs = {"api_key": provider_config.api_key, "model": model_name}
        # 添加可选参数（base_url, timeout）
        if hasattr(provider_config, "base_url") and provider_config.base_url:
            provider_kwargs["base_url"] = provider_config.base_url
        if hasattr(provider_config, "timeout"):
            provider_kwargs["timeout"] = provider_config.timeout

        provider = LLMProviderFactory().create(provider_name, provider_kwargs)

        # 获取只读工具列表
        registry = get_tool_registry()
        read_only_tools = ["read", "glob", "grep"]
        tool_objects = [registry.get(t) for t in read_only_tools if registry.get(t)]

        # 调用 LLM
        full_response = ""

        async for chunk in provider.generate(messages, tool_objects):
            if chunk.type == "text":
                full_response += chunk.content
                yield chunk
            elif chunk.type == "tool_call":
                result = await self._handle_tool_call(
                    session, chunk.tool_name, chunk.tool_args or {}
                )
                # 对于 plan 代理，工具结果会作为上下文

        # 添加助手消息到会话
        session.add_message(Message(role="assistant", content=full_response))


# ============================================================
# Explore 代理 (Explore Agent)
# ============================================================


class ExploreAgent(Agent):
    """Explore 代理

    【代理名称】explore
    【代理描述】只读快速分析代理

    【用途】
        - 快速代码库探索
        - 文件查找
        - 代码搜索
        - 结构分析

    【权限】
        - read: 允许
        - write: 拒绝
        - bash: 拒绝

    【特点】
        - 专注于快速分析
        - 使用 glob 和 grep 进行高效搜索
        - 简洁的响应风格
    """

    def __init__(self):
        """初始化 Explore 代理"""
        config = AgentConfig(
            name="explore",
            description="只读快速分析代理",
            permission={
                "read": "allow",
                "write": "deny",
                "bash": "deny",
            },
            system_prompt="""你是 GeneCode 的探索代理。

你的职责是：
- 快速探索代码库结构
- 查找特定文件或函数
- 搜索代码模式
- 分析项目组织

你是一个只读代理，专注于快速分析。
请给出简洁、直接的回答，优先使用 glob 和 grep 工具。""",
        )
        super().__init__(config)

    async def run(self, session_id: str, user_message: str) -> AsyncIterator[Chunk]:
        """运行代理

        Args:
            session_id: 会话 ID
            user_message: 用户消息

        Yields:
            Chunk: 响应块
        """
        # 获取会话
        session_manager = get_session_manager()
        session = session_manager.get_session(session_id)

        if not session:
            raise ValueError(f"会话不存在: {session_id}")

        # 添加用户消息
        session.add_message(Message(role="user", content=user_message))

        # 准备 LLM 消息
        messages = self._prepare_messages(session)

        # 获取 LLM 提供商
        config = get_config()
        # 【技术点】解析模型名称获取提供商类型
        provider_name, model_name = parse_model_name(config.model)
        provider_config = config.provider.get(provider_name)
        if not provider_config:
            raise ValueError(f"未配置 {provider_name} 提供商")

        # 构建提供商配置
        provider_kwargs = {"api_key": provider_config.api_key, "model": model_name}
        # 添加可选参数（base_url, timeout）
        if hasattr(provider_config, "base_url") and provider_config.base_url:
            provider_kwargs["base_url"] = provider_config.base_url
        if hasattr(provider_config, "timeout"):
            provider_kwargs["timeout"] = provider_config.timeout

        provider = LLMProviderFactory().create(provider_name, provider_kwargs)

        # 获取只读工具列表
        registry = get_tool_registry()
        read_only_tools = ["read", "glob", "grep"]
        tool_objects = [registry.get(t) for t in read_only_tools if registry.get(t)]

        # 调用 LLM
        full_response = ""

        async for chunk in provider.generate(messages, tool_objects):
            if chunk.type == "text":
                full_response += chunk.content
                yield chunk
            elif chunk.type == "tool_call":
                result = await self._handle_tool_call(
                    session, chunk.tool_name, chunk.tool_args or {}
                )

        # 添加助手消息到会话
        session.add_message(Message(role="assistant", content=full_response))


# ============================================================
# Debug 代理 (Debug Agent)
# ============================================================


class DebugAgent(Agent):
    """Debug 代理

    【代理名称】debug
    【代理描述】调试专用代理

    【用途】
        - 分析错误
        - 定位 bug
        - 提供修复建议
        - 执行调试命令

    【权限】
        - read: 允许
        - write: 询问
        - bash: 询问
    """

    def __init__(self):
        """初始化 Debug 代理"""
        config = AgentConfig(
            name="debug",
            description="调试专用代理",
            permission={
                "read": "allow",
                "write": "ask",
                "bash": "ask",
            },
            system_prompt="""你是 GeneCode 的调试代理。

你的职责是：
- 分析错误信息和堆栈跟踪
- 定位代码中的 bug
- 提供修复建议
- 执行调试命令帮助诊断问题

在修改任何文件或执行命令前，请先分析问题的根本原因。
使用 read 工具检查相关代码，使用 bash 运行测试。""",
        )
        super().__init__(config)

    async def run(self, session_id: str, user_message: str) -> AsyncIterator[Chunk]:
        """运行代理

        Args:
            session_id: 会话 ID
            user_message: 用户消息

        Yields:
            Chunk: 响应块
        """
        # 获取会话
        session_manager = get_session_manager()
        session = session_manager.get_session(session_id)

        if not session:
            raise ValueError(f"会话不存在: {session_id}")

        # 添加用户消息
        session.add_message(Message(role="user", content=user_message))

        # 准备 LLM 消息
        messages = self._prepare_messages(session)

        # 获取 LLM 提供商
        config = get_config()
        # 【技术点】解析模型名称获取提供商类型
        provider_name, model_name = parse_model_name(config.model)
        provider_config = config.provider.get(provider_name)
        if not provider_config:
            raise ValueError(f"未配置 {provider_name} 提供商")

        # 构建提供商配置
        provider_kwargs = {"api_key": provider_config.api_key, "model": model_name}
        # 添加可选参数（base_url, timeout）
        if hasattr(provider_config, "base_url") and provider_config.base_url:
            provider_kwargs["base_url"] = provider_config.base_url
        if hasattr(provider_config, "timeout"):
            provider_kwargs["timeout"] = provider_config.timeout

        provider = LLMProviderFactory().create(provider_name, provider_kwargs)

        # 获取工具列表
        registry = get_tool_registry()
        tools = registry.list_tools()
        tool_objects = [registry.get(t) for t in tools]
        tool_objects = [t for t in tool_objects if t is not None]

        # 调用 LLM
        full_response = ""
        tool_results = []

        async for chunk in provider.generate(messages, tool_objects):
            if chunk.type == "text":
                full_response += chunk.content
                yield chunk
            elif chunk.type == "tool_call":
                result = await self._handle_tool_call(
                    session, chunk.tool_name, chunk.tool_args or {}
                )
                tool_results.append(result)

        # 添加助手消息到会话
        session.add_message(Message(role="assistant", content=full_response))


# ============================================================
# General 代理 (General Agent)
# ============================================================


class GeneralAgent(Agent):
    """General 代理

    【代理名称】general
    【代理描述】多步骤任务执行代理

    【用途】
        - 执行复杂的多步骤任务
        - 协调其他工具和代理
        - 处理需要多次迭代的任务

    【权限】
        - read: 允许
        - write: 允许
        - bash: 询问

    【特点】
        - 专注于任务分解和执行
        - 可以调用其他工具和子代理
        - 适合复杂的工作流程
    """

    def __init__(self):
        """初始化 General 代理"""
        config = AgentConfig(
            name="general",
            description="多步骤任务执行代理",
            permission={
                "read": "allow",
                "write": "allow",
                "bash": "ask",
            },
            system_prompt="""你是 GeneCode 的通用代理。

你的职责是：
- 执行复杂的多步骤任务
- 协调使用各种工具
- 将复杂任务分解为可执行的步骤
- 跟踪任务进度并在必要时调整策略

你可以使用所有可用工具来完成用户的任务。
在执行前，请先分析任务需求，制定清晰的执行计划。""",
        )
        super().__init__(config)

    async def run(self, session_id: str, user_message: str) -> AsyncIterator[Chunk]:
        """运行代理

        Args:
            session_id: 会话 ID
            user_message: 用户消息

        Yields:
            Chunk: 响应块
        """
        # 获取会话
        session_manager = get_session_manager()
        session = session_manager.get_session(session_id)

        if not session:
            raise ValueError(f"会话不存在: {session_id}")

        # 添加用户消息
        session.add_message(Message(role="user", content=user_message))

        # 准备 LLM 消息
        messages = self._prepare_messages(session)

        # 获取 LLM 提供商
        config = get_config()
        # 【技术点】解析模型名称获取提供商类型
        provider_name, model_name = parse_model_name(config.model)
        provider_config = config.provider.get(provider_name)
        if not provider_config:
            raise ValueError(f"未配置 {provider_name} 提供商")

        # 构建提供商配置
        provider_kwargs = {"api_key": provider_config.api_key, "model": model_name}
        # 添加可选参数（base_url, timeout）
        if hasattr(provider_config, "base_url") and provider_config.base_url:
            provider_kwargs["base_url"] = provider_config.base_url
        if hasattr(provider_config, "timeout"):
            provider_kwargs["timeout"] = provider_config.timeout

        provider = LLMProviderFactory().create(provider_name, provider_kwargs)

        # 获取所有工具列表
        registry = get_tool_registry()
        tools = registry.list_tools()
        tool_objects = [registry.get(t) for t in tools]
        tool_objects = [t for t in tool_objects if t is not None]

        # 调用 LLM
        full_response = ""
        tool_results = []

        async for chunk in provider.generate(messages, tool_objects):
            if chunk.type == "text":
                full_response += chunk.content
                yield chunk
            elif chunk.type == "tool_call":
                result = await self._handle_tool_call(
                    session, chunk.tool_name, chunk.tool_args or {}
                )
                tool_results.append(result)

        # 添加助手消息到会话
        session.add_message(Message(role="assistant", content=full_response))


# ============================================================
# GraphAgent - LangGraph 代理 (Phase 2)
# ============================================================


class GraphAgent(Agent):
    """基于 LangGraph 的 Agent

    【设计模式】策略模式 (Strategy Pattern)
        使用 StateGraph 实现工作流编排

    【Phase 2 特性】
        - 可视化图结构
        - 更清晰的状态管理
        - 支持复杂的条件路由
        - 便于调试和监控

    【与 BuildAgent 的区别】
        - BuildAgent: 使用自定义循环实现工作流
        - GraphAgent: 使用 LangGraph StateGraph

    【降级处理】
        如果 LangGraph 未安装，自动降级到原始实现
    """

    def __init__(self):
        """初始化 GraphAgent"""
        config = AgentConfig(
            name="graph",
            description="基于 LangGraph 的工作流代理",
            system_prompt="""你是 GeneCode 的 AI 编程助手。

你使用 LangGraph 工作流来处理任务，具有可视化状态管理和条件路由功能。

你可以帮助用户完成各种编程任务：
- 编写新代码
- 修改现有代码
- 执行命令
- 分析代码

在执行操作前，请考虑是否真的需要这样做。""",
        )
        super().__init__(config)

    async def run(self, session_id: str, user_message: str) -> AsyncIterator[Chunk]:
        """运行 Agent (使用 LangGraph)

        【执行流程】
        ╔════════════════════════════════════════════════════════════╗
        ║ 输入: session_id, user_message                                ║
        ╠════════════════════════════════════════════════════════════╣
        ║ Step 1: 检查 LangGraph 可用性                                 ║
        ║   → 如果不可用，降级到 BuildAgent                          ║
        ╠════════════════════════════════════════════════════════════╣
        ║ Step 2: 运行 LangGraph                                        ║
        ║   → graph.ainvoke(initial_state, config)                   ║
        ╠════════════════════════════════════════════════════════════╣
        ║ Step 3: 流式返回响应                                          ║
        ║   → 将结果拆分为 Chunk 返回                                 ║
        ╚════════════════════════════════════════════════════════════╝

        Args:
            session_id: 会话 ID
            user_message: 用户消息

        Yields:
            Chunk: 响应块

        Raises:
            ValueError: 会话不存在
            RuntimeError: LangGraph 运行失败
        """
        from genecode.core.graph import check_langgraph_available, run_agent_graph
        from genecode.session import get_session_manager
        from genecode.core.llm.types import Chunk

        # 检查 LangGraph 是否可用
        if not check_langgraph_available():
            logger.warning("LangGraph 不可用，降级到 BuildAgent")

            # 降级：创建 BuildAgent 并运行
            from genecode.core.agent import BuildAgent

            build_agent = BuildAgent()

            async for chunk in build_agent.run(session_id, user_message):
                yield chunk
            return

        # 获取会话
        session_manager = get_session_manager()
        session = session_manager.get_session(session_id)
        if not session:
            raise ValueError(f"会话不存在: {session_id}")

        # 添加用户消息
        session.add_message(Message(role="user", content=user_message))

        # 运行 LangGraph
        result = await run_agent_graph(
            message=user_message, session_id=session_id, max_iterations=10
        )

        # 流式返回结果（模拟）
        yield Chunk(type="text", content=result.final_response)

        # 添加助手消息到会话
        session.add_message(Message(role="assistant", content=result.final_response))


# ============================================================
# 代理工厂 (Agent Factory)
# ============================================================


class AgentFactory:
    """代理工厂

    【设计模式】工厂模式 (Factory Pattern)
        根据配置创建不同的代理实例

    【使用方式】
        >>> factory = AgentFactory()
        >>> agent = factory.create("build")

    Examples:
        >>> factory = AgentFactory()
        >>> agent = factory.create("build")
        >>> await agent.run(session_id, "帮我写一个函数")
    """

    _agents = {
        "build": BuildAgent,
        "graph": GraphAgent,  # Phase 2: LangGraph 代理
        "plan": PlanAgent,
        "explore": ExploreAgent,
        "debug": DebugAgent,
        "general": GeneralAgent,
    }

    @classmethod
    def create(cls, agent_name: str) -> Agent:
        """创建代理实例

        Args:
            agent_name: 代理名称

        Returns:
            Agent: 代理实例

        Raises:
            ValueError: 未知的代理类型

        Examples:
            >>> agent = AgentFactory().create("build")
        """
        agent_class = cls._agents.get(agent_name)

        if not agent_class:
            raise ValueError(
                f"未知的代理类型: {agent_name}. " f"支持的类型: {list(cls._agents.keys())}"
            )

        return agent_class()

    @classmethod
    def register(cls, name: str, agent_class: type) -> None:
        """注册新的代理类型

        Args:
            name: 代理名称
            agent_class: 代理类

        Examples:
            >>> class MyAgent(Agent):
            ...     ...
            >>> AgentFactory.register("my", MyAgent)
        """
        cls._agents[name] = agent_class


# ============================================================
# 使用示例
# ============================================================


async def example_usage():
    """使用示例"""

    # 创建代理
    agent = AgentFactory().create("build")

    # 创建会话
    session_manager = get_session_manager()
    session = session_manager.create_session(project_path="/tmp/test", agent_name="build")

    # 运行代理
    print("AI: ", end="")
    async for chunk in agent.run(session.id, "你好"):
        if chunk.type == "text":
            print(chunk.content, end="")
    print()


if __name__ == "__main__":
    asyncio.run(example_usage())
