"""
============================================================
GeneCode - LLM 集成模块
============================================================

本模块提供与大语言模型的集成接口。

【模块职责】
    1. 定义 LLM 提供商抽象接口
    2. 实现 Anthropic 提供商（Phase 1）
    3. 支持流式响应
    4. 支持工具调用

【设计模式】
    - 策略模式: 不同提供商有不同的实现
    - 工厂模式: 根据配置创建提供商实例
    - 适配器模式: 统一不同提供商的 API 差异

【提供商支持】
    Phase 1: Anthropic (Claude)
    Phase 2+: OpenAI, 智谱AI, Google, 本地模型

【设计决策】为什么用抽象基类而不是直接使用 SDK
    原因 1: 提供商无关 - 业务代码不依赖特定提供商
    原因 2: 易切换 - 更换提供商只需修改配置
    原因 3: 易测试 - 可以创建 Mock 提供商
    原因 4: 统一接口 - 不同提供商有相同的调用方式

    对比方案: 直接使用 Anthropic SDK
    缺点: 硬编码依赖、难以切换、难以测试

【设计决策】为什么用流式响应而不是阻塞式
    原因 1: 用户体验 - 逐字输出感觉更流畅
    原因 2: 时间透明 - 用户知道 AI 正在工作
    原因 3: 早期中断 - 用户可以提前停止不需要的响应
    原因 4: 降低延迟 - 首字符显示更快

    【技术点】AsyncIterator
        使用 'async for' 和 'yield' 实现流式输出
        适用于 I/O 密集型操作，提高并发性能

    对比方案: 等待完整响应再显示
    缺点: 用户体验差、首字符延迟高

【设计决策】为什么用 OpenAI 协议兼容多个提供商
    原因 1: 标准化 - OpenAI API 是事实标准
    原因 2: 代码复用 - 多个提供商共享相同实现
    原因 3: 易扩展 - 新提供商只需实现 base_url

    支持的提供商:
    - OpenAI: 原生支持
    - 智谱AI: OpenAI 兼容模式
    - 其他: 指定 base_url 即可

【设计决策】为什么 Chunk 类型包含 text 和 tool_call
    原因 1: 统一接口 - 流式和非流式使用相同接口
    原因 2: 类型安全 - 明确区分文本和工具调用
    原因 3: 易扩展 - 可以添加新的块类型

    对比方案: 分别处理文本和工具
    缺点: 接口复杂、难以统一处理

【相关文件】
    - 使用方: genecode/core/agent/ (代理使用 LLM)
    - 配置: genecode/config/
"""

from abc import ABC, abstractmethod
from typing import Any, AsyncIterator, Dict, List, Optional
from pydantic import BaseModel, Field
from datetime import datetime
import os

# 导入 OpenAI 协议兼容提供商（支持 OpenAI、智谱AI 等）
# 【技术点】延迟导入注册
# 提供商在首次使用时动态注册，而不是在模块导入时
_openai_providers: Dict[str, Any] = {
    "openai": ("genecode.core.llm.openai", "OpenAIProvider"),
    "zhipu": ("genecode.core.llm.openai", "ZhipuProvider"),
}


# ============================================================
# 消息模型 (Message Models)
# ============================================================


class LLMessage(BaseModel):
    """LLM 消息模型

    【设计模式】值对象
        消息是不可变的

    属性说明:
        role: 消息角色 (system/user/assistant)
        content: 消息内容
    """

    role: str = Field(..., description="消息角色: system/user/assistant")
    content: str = Field(..., description="消息内容")

    def to_dict(self) -> Dict[str, str]:
        """转换为字典格式

        【格式说明】
            大多数 LLM API 使用以下格式:
            {"role": "user", "content": "..."}
        """
        return {"role": self.role, "content": self.content}


# ============================================================
# 响应块模型 (Response Chunk)
# ============================================================


class Chunk(BaseModel):
    """流式响应块

    【技术点】流式响应
        LLM 返回的响应被分成多个块
        每个块包含部分内容或工具调用

    属性说明:
        type: 块类型 (text/tool_call)
        content: 文本内容（text 类型）
        tool_name: 工具名称（tool_call 类型）
        tool_args: 工具参数（tool_call 类型）
    """

    type: str = Field(..., description="块类型: text/tool_call")
    content: str = Field(default="", description="文本内容")
    tool_name: Optional[str] = Field(default=None, description="工具名称")
    tool_args: Optional[Dict[str, Any]] = Field(default=None, description="工具参数")
    is_last: bool = Field(default=False, description="是否是最后一块")


# ============================================================
# 工具调用模型 (Tool Call)
# ============================================================


class ToolCall(BaseModel):
    """工具调用

    当 LLM 决定使用工具时的调用信息。

    属性说明:
        tool_name: 工具名称
        args: 工具参数
        call_id: 调用 ID（用于关联结果）
    """

    tool_name: str = Field(..., description="工具名称")
    args: Dict[str, Any] = Field(..., description="工具参数")
    call_id: str = Field(..., description="调用 ID")


# ============================================================
# LLM 提供商抽象 (LLM Provider Abstract)
# ============================================================


class LLMProvider(ABC):
    """LLM 提供商抽象基类

    【设计模式】策略模式 (Strategy Pattern)
        每个提供商是一种实现策略

    【技术点】抽象基类
        子类必须实现 generate 方法

    类属性说明:
        name: 提供商名称
        model: 模型名称

    使用示例:
        >>> provider = AnthropicProvider(api_key="...")
        >>> async for chunk in provider.generate(messages, tools):
        ...     if chunk.type == "text":
        ...         print(chunk.content, end="")
    """

    name: str = "base"
    model: str = "model"

    @abstractmethod
    async def generate(
        self, messages: List[LLMessage], tools: List[Any], stream: bool = True
    ) -> AsyncIterator[Chunk]:
        """生成响应

        【核心方法】发送消息到 LLM 并流式返回响应

        【技术点】异步生成器
            使用 AsyncIterator[Chunk] 返回流式响应

        Args:
            messages: 消息历史
            tools: 可用工具列表
            stream: 是否流式返回

        Yields:
            Chunk: 响应块

        实现示例:
            >>> async def generate(self, messages, tools, stream=True):
            ...     response = await self.client.messages.create(...)
            ...     async for chunk in response:
            ...         yield Chunk(content=chunk)
        """
        pass


# ============================================================
# Anthropic 提供商 (Anthropic Provider)
# ============================================================


class AnthropicProvider(LLMProvider):
    """Anthropic (Claude) 提供商

    【提供商名称】anthropic
    【支持模型】Claude Sonnet 4, Claude Opus 4 等

    【技术点】Anthropic API
        使用 Anthropic SDK 调用 Claude API

    【流式响应】
        支持 async for 逐块获取响应

    【工具调用】
        Claude 3.7+ 原生支持工具调用
        使用 tool_use 和 tool_result 消息类型

    Examples:
        >>> provider = AnthropicProvider(
        ...     api_key="sk-ant-xxx",
        ...     model="claude-sonnet-4"
        ... )
        >>>
        >>> async for chunk in provider.generate(messages, tools):
        ...     print(chunk.content, end="")
    """

    name = "anthropic"

    def __init__(self, api_key: str, model: str = "claude-sonnet-4"):
        """初始化 Anthropic 提供商

        Args:
            api_key: Anthropic API 密钥
            model: 模型名称

        Raises:
            ImportError: 如果未安装 anthropic 包
        """
        self.model = model
        self.api_key = api_key

        # 【延迟导入】只在需要时导入
        # 这样可以避免在未安装包时报错
        try:
            from anthropic import AsyncAnthropic

            self.client = AsyncAnthropic(api_key=api_key)
        except ImportError:
            raise ImportError("请安装 anthropic 包: pip install anthropic")

    async def generate(
        self, messages: List[LLMessage], tools: List[Any], stream: bool = True
    ) -> AsyncIterator[Chunk]:
        """生成响应

        【执行流程】
        ╔════════════════════════════════════════════════════════════╗
        ║ 输入: messages=[...], tools=[...]                     ║
        ╠════════════════════════════════════════════════════════════╣
        ║ Step 1: 转换消息格式                                  ║
        ║   → api_messages = [m.to_dict() for m in messages]     ║
        ╠════════════════════════════════════════════════════════════╣
        ║ Step 2: 构建工具定义                                  ║
        ║   → tools_dict = self._build_tools(tools)              ║
        ╠════════════════════════════════════════════════════════════╣
        ║ Step 3: 调用 Anthropic API                              ║
        ║   → response = await self.client.messages.create(...)   ║
        ╠════════════════════════════════════════════════════════════╣
        ║ Step 4: 流式返回响应                                   ║
        ║   → async for event in response:                       ║
        ║   →     if event.type == "content_block_delta":         ║
        ║   →         yield Chunk(content=event.delta.text)       ║
        ╠════════════════════════════════════════════════════════════╣
        ║ Step 5: 处理工具调用（如果有）                         ║
        ║   → if event.type == "content_block_stop":             ║
        ║   →     for block in response.content_blocks:          ║
        ║   →         for tool_use in block.tool_use_blocks:     ║
        ║   →             yield Chunk(type="tool_call", ...)     ║
        ╚════════════════════════════════════════════════════════════╝

        Args:
            messages: 消息历史
            tools: 可用工具列表
            stream: 是否流式返回

        Yields:
            Chunk: 响应块
        """
        # Step 1: 转换消息格式
        api_messages = [m.to_dict() for m in messages]

        # Step 2: 构建工具定义
        tools_dict = self._build_tools(tools)

        # Step 3: 调用 Anthropic API
        response = await self.client.messages.create(
            model=self.model,
            messages=api_messages,
            tools=tools_dict if tools_dict else None,
            stream=True,
        )

        # Step 4 & 5: 流式返回响应
        current_tool_use = None

        async with response:
            async for event in response:
                # 处理内容块
                if event.type == "content_block_delta":
                    yield Chunk(type="text", content=event.delta.text)

                # 处理工具调用
                elif event.type == "content_block_stop":
                    # 检查是否有工具调用
                    for block in response.content_blocks:
                        for tool_use in block.tool_use_blocks:
                            yield Chunk(
                                type="tool_call",
                                tool_name=tool_use.name,
                                tool_args=tool_use.input,
                                is_last=True,
                            )
                    break

    def _build_tools(self, tools: List[Any]) -> List[Dict]:
        """构建 Anthropic 工具定义

        【格式转换】将内部工具格式转换为 Anthropic API 格式

        Args:
            tools: 工具列表

        Returns:
            List[Dict]: Anthropic 格式的工具定义
        """
        if not tools:
            return []

        result = []
        for tool in tools:
            if hasattr(tool, "get_schema"):
                schema = tool.get_schema()
                result.append(
                    {
                        "name": schema["name"],
                        "description": schema["description"],
                        "input_schema": schema["inputSchema"],
                    }
                )
        return result


# ============================================================
# 提供商工厂 (Provider Factory)
# ============================================================


class LLMProviderFactory:
    """LLM 提供商工厂

    【设计模式】工厂模式 (Factory Pattern)
        根据配置创建不同的提供商实例

    【使用方式】
        >>> factory = LLMProviderFactory()
        >>> provider = factory.create("anthropic", {"api_key": "..."})

    Examples:
        >>> factory = LLMProviderFactory()
        >>> provider = factory.create(
        ...     "anthropic",
        ...     {"api_key": "sk-ant-xxx", "model": "claude-sonnet-4"}
        ... )
    """

    _providers = {
        "anthropic": AnthropicProvider,
    }

    # 【技术点】动态加载 OpenAI 协议提供商
    # 当请求这些提供商时，尝试动态导入
    _dynamic_providers = {
        "openai": ("genecode.core.llm.openai", "OpenAIProvider"),
        "zhipu": ("genecode.core.llm.openai", "ZhipuProvider"),
    }

    @classmethod
    def create(self, provider_type: str, config: Dict[str, Any]) -> LLMProvider:
        """创建提供商实例

        Args:
            provider_type: 提供商类型 ("anthropic", "openai", "zhipu" 等)
            config: 配置字典，包含 api_key、model、base_url、timeout 等

        Returns:
            LLMProvider: 提供商实例

        Raises:
            ValueError: 未知的提供商类型

        Examples:
            >>> # Anthropic
            >>> provider = LLMProviderFactory().create(
            ...     "anthropic",
            ...     {"api_key": "...", "model": "claude-sonnet-4"}
            ... )
            >>>
            >>> # 智谱AI
            >>> provider = LLMProviderFactory().create(
            ...     "zhipu",
            ...     {
            ...         "api_key": "...",
            ...         "model": "glm-4.7",
            ...         "base_url": "https://open.bigmodel.cn/api/coding/paas/v4"
            ...     }
            ... )
        """
        # 【技术点】动态加载提供商
        # 首先检查是否已注册
        provider_class = self._providers.get(provider_type)

        # 如果未注册，检查是否为动态提供商
        if not provider_class and provider_type in self._dynamic_providers:
            module_name, class_name = self._dynamic_providers[provider_type]
            try:
                # 动态导入模块
                import importlib

                module = importlib.import_module(module_name)
                provider_class = getattr(module, class_name)
                # 注册到静态字典中，避免重复导入
                self._providers[provider_type] = provider_class
            except (ImportError, AttributeError) as e:
                raise ValueError(
                    f"无法加载提供商 '{provider_type}': {e}. "
                    f"请确保已安装 openai 包: pip install openai"
                )

        if not provider_class:
            supported = list(self._providers.keys()) + list(self._dynamic_providers.keys())
            raise ValueError(
                f"未知的提供商类型: {provider_type}. "
                f"支持的类型: {supported}"
            )

        # 【技术点】不同提供商可能需要不同参数
        # OpenAI/Zhipu 支持额外的 base_url 和 timeout 参数
        init_params = {"api_key": config["api_key"]}

        # 添加 model 参数（各提供商默认模型不同）
        if provider_type == "anthropic":
            init_params["model"] = config.get("model", "claude-sonnet-4")
        elif provider_type == "openai":
            init_params["model"] = config.get("model", "gpt-4")
            init_params["base_url"] = config.get("base_url")
            init_params["timeout"] = config.get("timeout", 60)
        elif provider_type == "zhipu":
            init_params["model"] = config.get("model", "glm-4.7")
            init_params["base_url"] = config.get("base_url")
            init_params["timeout"] = config.get("timeout", 60)
        else:
            init_params["model"] = config.get("model")

        return provider_class(**init_params)

    @classmethod
    def register(cls, name: str, provider_class: type) -> None:
        """注册新的提供商类型

        Args:
            name: 提供商名称
            provider_class: 提供商类

        Examples:
            >>> class MyProvider(LLMProvider):
            ...     ...
            >>> LLMProviderFactory.register("my", MyProvider)
        """
        cls._providers[name] = provider_class


# ============================================================
# 使用示例
# ============================================================


async def example_usage():
    """使用示例"""

    # 创建提供商
    provider = LLMProviderFactory().create(
        "anthropic", {"api_key": os.environ.get("ANTHROPIC_API_KEY", "")}
    )

    # 准备消息
    messages = [LLMessage(role="user", content="Hello, Claude!")]

    # 生成响应
    print("响应: ", end="")
    async for chunk in provider.generate(messages, tools=[]):
        if chunk.type == "text":
            print(chunk.content, end="")
    print()


if __name__ == "__main__":
    import asyncio

    asyncio.run(example_usage())
