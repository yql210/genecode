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
    - 模板方法模式: 基类定义工作流，子类定制行为

【代理类型】
    Phase 1: build (默认，完全访问权限)
    Phase 2+: plan, explore, debug, general

【设计决策】为什么有 5 个代理而不是更少
    原因 1: 专一职责原则 - 每个代理专注于特定任务类型
    原因 2: 权限分离 - 不同代理有不同的权限需求
    原因 3: 提示词优化 - 针对特定任务的系统提示词更有效
    原因 4: 用户体验 - 用户可以选择适合当前任务的代理
    原因 5: 可扩展性 - 易于添加新的专用代理

    对比方案: 单一代理 + 动态权限
    缺点: 提示词复杂、权限判断困难、难以优化特定任务

【设计决策】为什么用策略模式而不是单一代理
    原因 1: 行为差异大 - plan 只读 vs build 读写
    原因 2: 工具限制 - explore 只用搜索工具
    原因 3: 权限固定 - 代理类型决定权限策略
    原因 4: 易于测试 - 每个代理可独立测试
    原因 5: 代码清晰 - 不同行为在不同类中

【设计决策】重构后提取公共方法到基类
    原因 1: 消除重复 - 5 个代理有相同的 LLM 初始化代码（75+ 行）
    原因 2: 易于维护 - LLM 配置变更只需修改基类
    原因 3: 强制一致性 - 所有代理使用相同的 LLM 调用模式
    原因 4: 简化子类 - 新增代理只需覆盖 _get_tools()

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
import logging

# 模块级日志器
logger = logging.getLogger(__name__)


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

    def _create_llm_provider(self) -> Any:
        """创建 LLM 提供商实例

        【设计决策】为什么提取为独立方法
            - 避免代码重复：5 个代理类都有相同的初始化代码
            - 集中配置：LLM 配置变更只需修改一处
            - 易于测试：可以独立测试 LLM 创建逻辑

        【技术点】配置解析
            从模型名称中提取提供商类型和模型名称
            例如: "zhipu/GLM-4.7" → provider="zhipu", model="GLM-4.7"

        Returns:
            LLMProvider: LLM 提供商实例

        Raises:
            ValueError: 提供商配置不存在时

        See Also:
            - parse_model_name: genecode/core/agent/__init__.py:52
            - LLMProviderFactory: genecode/core/llm/factory.py
        """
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

        return LLMProviderFactory().create(provider_name, provider_kwargs)

    def _get_tools(self) -> List[str]:
        """获取代理可用的工具列表

        【设计模式】模板方法模式 (Template Method Pattern)
            基类定义工具获取的接口，子类根据自身权限返回不同工具

        【默认实现】返回所有工具
            子类可以覆盖此方法以限制可用工具

        Returns:
            List[str]: 工具名称列表

        Examples:
            >>> BuildAgent()._get_tools()  # 返回所有工具
            ['read', 'write', 'bash', 'glob', 'grep']
            >>> PlanAgent()._get_tools()   # 只返回只读工具
            ['read', 'glob', 'grep']
        """
        registry = get_tool_registry()
        return registry.list_tools()

    async def _run_llm(
        self, session: Session, messages: List[LLMessage]
    ) -> AsyncIterator[Chunk]:
        """运行 LLM 并处理工具调用

        【设计决策】为什么提取为独立方法
            - 统一处理流程：所有代理使用相同的 LLM 调用逻辑
            - 减少重复：避免在每个代理的 run() 中重复相同代码
            - 易于扩展：添加新功能（如流式处理）只需修改一处

        【执行流程】
        ╔════════════════════════════════════════════════════════════╗
        ║ Step 1: 创建 LLM 提供商                                     ║
        ║   → provider = self._create_llm_provider()                 ║
        ╠════════════════════════════════════════════════════════════╣
        ║ Step 2: 获取工具列表                                        ║
        ║   → tools = self._get_tools()                              ║
        ╠════════════════════════════════════════════════════════════╣
        ║ Step 3: 调用 LLM 生成响应                                    ║
        ║   → async for chunk in provider.generate(...)              ║
        ╠════════════════════════════════════════════════════════════╣
        ║ Step 4: 处理文本和工具调用                                  ║
        ║   → text chunks: 直接 yield                                ║
        ║   → tool calls: 执行工具并继续                              ║
        ╚════════════════════════════════════════════════════════════╝

        【技术点】异步生成器
            使用 'async for' 和 'yield' 实现流式输出
            Python 3.11+ 不允许异步生成器有返回值

        Args:
            session: 会话对象
            messages: LLM 消息列表

        Yields:
            Chunk: 响应块（用于流式输出）
        """
        # Step 1: 创建 LLM 提供商
        provider = self._create_llm_provider()
        logger.debug(f"创建 LLM 提供商: {provider.name}, 模型: {provider.model}")

        # Step 2: 获取工具列表
        registry = get_tool_registry()
        tool_names = self._get_tools()
        tool_objects = [registry.get(t) for t in tool_names if registry.get(t)]
        logger.debug(f"可用工具: {[t.name for t in tool_objects]}")

        # Step 3 & 4: 调用 LLM 并处理响应（支持多轮工具调用）
        # 【技术点】多轮对话循环
        # LLM 可能需要调用多个工具，每次工具调用后需要将结果送回给 LLM
        max_iterations = 20  # 防止无限循环
        iteration = 0

        while iteration < max_iterations:
            iteration += 1
            logger.debug(f"开始第 {iteration} 轮 LLM 调用")

            # 收集这一轮的所有 chunks
            current_response = ""
            tool_calls_this_round = []

            async for chunk in provider.generate(messages, tool_objects):
                # 处理文本内容
                if chunk.type == "text":
                    # 跳过空的心跳包（is_last=True 的空文本）
                    if chunk.content or not chunk.is_last:
                        current_response += chunk.content
                        yield chunk

                # 处理工具调用 - 收集而不是立即执行
                elif chunk.type == "tool_call":
                    logger.debug(f"收到工具调用: {chunk.tool_name}, 参数: {chunk.tool_args}")
                    tool_calls_this_round.append((chunk.tool_name, chunk.tool_args or {}))

            # 如果没有工具调用，退出循环
            if not tool_calls_this_round:
                logger.debug(f"没有工具调用，退出循环 (第 {iteration} 轮)")
                # 【关键修复】将助手响应添加到消息历史
                # 这样会话可以正确记录对话
                if current_response:
                    messages.append(LLMessage(role="assistant", content=current_response))
                break

            logger.debug(f"第 {iteration} 轮收到 {len(tool_calls_this_round)} 个工具调用")

            # 【关键修复】先将助手的响应添加到消息
            # 这样 LLM 知道它之前说了什么
            if current_response:
                messages.append(LLMessage(role="assistant", content=current_response))

            # 执行所有工具调用
            for tool_name, tool_args in tool_calls_this_round:
                logger.debug(f"执行工具: {tool_name}")
                tool_result = await self._handle_tool_call(
                    session, tool_name, tool_args
                )
                logger.debug(f"工具 {tool_name} 返回: {tool_result[:200] if tool_result else 'None'}...")

                # 【关键修复】使用工具专用的消息格式
                # 不同 LLM 提供商对工具结果格式要求不同
                # 这里使用通用格式：将工具调用和结果作为用户消息
                import json
                tool_call_msg = f"Tool {tool_name} returned:\n{tool_result}"
                messages.append(LLMessage(role="user", content=tool_call_msg))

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

        # 设置权限请求回调
        # 【简化实现】由于权限引擎已经检查过了，这里自动批准
        async def auto_approve(request: Dict[str, Any]) -> Any:
            """自动批准权限请求（权限引擎已检查）"""
            from genecode.permission import PermissionResponse
            import uuid
            return PermissionResponse(
                request_id=request.get("request_id", str(uuid.uuid4())),
                allowed=True,
                always=False
            )

        context.set_ask_callback(auto_approve)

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

        # 【设计决策】使用基类的 _run_llm 方法
        #   - 消除重复代码：LLM 初始化逻辑统一在基类
        #   - 简化子类：子类只需处理会话级别的逻辑
        #   - 易于维护：LLM 调用变更只需修改基类

        # 调用 LLM 并处理响应
        full_response = ""
        async for chunk in self._run_llm(session, messages):
            if chunk.type == "text":
                full_response += chunk.content
                yield chunk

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

    def _get_tools(self) -> List[str]:
        """获取 Plan 代理可用的工具

        【设计决策】为什么限制工具列表
            - Plan 代理是只读的，不应该有写入或执行权限
            - 通过限制工具而不是权限检查来提高效率
            - LLM 看不到这些工具，就不会尝试使用

        Returns:
            List[str]: 只读工具列表
        """
        return ["read", "glob", "grep"]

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

        # 调用 LLM 并处理响应
        full_response = ""
        async for chunk in self._run_llm(session, messages):
            if chunk.type == "text":
                full_response += chunk.content
                yield chunk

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

    def _get_tools(self) -> List[str]:
        """获取 Explore 代理可用的工具

        【设计决策】为什么限制工具列表
            - Explore 代理专注于快速分析，不需要写入权限
            - glob 和 grep 是最高效的代码搜索工具
            - 限制工具范围可以减少 LLM 的决策负担

        Returns:
            List[str]: 只读工具列表
        """
        return ["read", "glob", "grep"]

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

        # 调用 LLM 并处理响应
        full_response = ""
        async for chunk in self._run_llm(session, messages):
            if chunk.type == "text":
                full_response += chunk.content
                yield chunk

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

        # 调用 LLM 并处理响应
        full_response = ""
        async for chunk in self._run_llm(session, messages):
            if chunk.type == "text":
                full_response += chunk.content
                yield chunk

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

        # 调用 LLM 并处理响应
        full_response = ""
        async for chunk in self._run_llm(session, messages):
            if chunk.type == "text":
                full_response += chunk.content
                yield chunk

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
            message=user_message, session_id=session_id, max_iterations=20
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
