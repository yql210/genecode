"""
============================================================
GeneCode - OpenAI 协议兼容提供商
============================================================

本模块提供 OpenAI 协议兼容的 LLM 提供商实现。

【支持的提供商】
    - OpenAI (GPT-4, GPT-3.5)
    - 智谱AI (GLM-4.7, GLM-4.6, GLM-4.5-air, GLM-4-Flash)
    - 通义千问 (Qwen)
    - 其他兼容 OpenAI 协议的提供商

【技术要点】
    - 使用 openai.AsyncOpenAI 客户端
    - 支持自定义 base_url
    - 支持流式响应
    - 支持工具调用 (Function Calling)

【相关文件】
    - genecode/core/llm/__init__.py: LLM 提供商抽象和工厂
    - genecode/config/: 配置管理
"""

from typing import Any, AsyncIterator, Dict, List, Optional
from genecode.core.llm import LLMessage, Chunk, LLMProvider
import logging

logger = logging.getLogger(__name__)


# ============================================================
# OpenAI 协议兼容提供商 (OpenAI-Compatible Provider)
# ============================================================


class OpenAIProvider(LLMProvider):
    """OpenAI 协议兼容提供商

    【设计模式】策略模式 (Strategy Pattern)
        支持 OpenAI、智谱AI、通义千问等兼容协议

    【技术点】OpenAI SDK
        使用 openai.AsyncOpenAI 客户端
        支持自定义 base_url 接入不同提供商

    【支持的提供商】
        - OpenAI: base_url=None (默认)
        - 智谱AI: base_url="https://open.bigmodel.cn/api/coding/paas/v4"
        - 通义千问: base_url="https://dashscope.aliyuncs.com/compatible-mode/v1"

    Examples:
        >>> # OpenAI
        >>> provider = OpenAIProvider(
        ...     api_key="sk-xxx",
        ...     model="gpt-4"
        ... )
        >>>
        >>> # 智谱AI
        >>> provider = OpenAIProvider(
        ...     api_key="your-zhipu-key",
        ...     model="glm-4.7",
        ...     base_url="https://open.bigmodel.cn/api/coding/paas/v4"
        ... )
    """

    name = "openai"

    def __init__(
        self,
        api_key: str,
        model: str = "gpt-4",
        base_url: Optional[str] = None,
        timeout: int = 60,
    ):
        """初始化 OpenAI 协议提供商

        Args:
            api_key: API 密钥
            model: 模型名称
            base_url: 自定义 API 端点（用于智谱AI、通义千问等）
            timeout: 请求超时时间（秒）

        Raises:
            ImportError: 如果未安装 openai 包
        """
        self.model = model
        self.api_key = api_key
        self.base_url = base_url
        self.timeout = timeout

        # 【延迟导入】只在需要时导入
        try:
            from openai import AsyncOpenAI

            self.client = AsyncOpenAI(
                api_key=api_key,
                base_url=base_url,
                timeout=timeout,
            )
        except ImportError:
            raise ImportError("请安装 openai 包: pip install openai")

    async def generate(
        self,
        messages: List[LLMessage],
        tools: List[Any],
        stream: bool = True,
    ) -> AsyncIterator[Chunk]:
        """生成响应

        【执行流程】
        ╔════════════════════════════════════════════════════════════╗
        ║ 输入: messages=[...], tools=[...]                         ║
        ╠════════════════════════════════════════════════════════════╣
        ║ Step 1: 转换消息格式                                      ║
        ║   → api_messages = [m.to_dict() for m in messages]         ║
        ╠════════════════════════════════════════════════════════════╣
        ║ Step 2: 构建工具定义                                      ║
        ║   → tools_list = self._build_tools(tools)                  ║
        ╠════════════════════════════════════════════════════════════╣
        ║ Step 3: 调用 OpenAI 兼容 API                               ║
        ║   → response = await self.client.chat.completions.create() ║
        ╠════════════════════════════════════════════════════════════╣
        ║ Step 4: 流式返回响应                                      ║
        ║   → async for chunk in response:                          ║
        ║   →     if chunk.choices[0].delta.content:                ║
        ║   →         yield Chunk(content=...)                      ║
        ╠════════════════════════════════════════════════════════════╣
        ║ Step 5: 处理工具调用（如果有）                            ║
        ║   → if chunk.choices[0].delta.tool_calls:                 ║
        ║   →     yield Chunk(type="tool_call", ...)                ║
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
        logger.debug(f"OpenAI Provider: 准备调用 API, 模型={self.model}, 消息数={len(messages)}")

        # Step 2: 构建工具定义
        tools_list = self._build_tools(tools)
        logger.debug(f"OpenAI Provider: 工具列表 = {[t['function']['name'] for t in tools_list] if tools_list else []}")

        # 【技术点】工具调用参数名不同
        # OpenAI 使用 "tools"，智谱AI使用 "functions" (兼容性处理)
        tools_param = "tools" if tools_list else None

        # Step 3: 调用 OpenAI 兼容 API
        logger.debug(f"OpenAI Provider: 开始流式调用 API...")
        response = await self.client.chat.completions.create(
            model=self.model,
            messages=api_messages,
            **{tools_param: tools_list} if tools_param else {},
            stream=True,
        )

        # Step 4 & 5: 流式返回响应
        # 【技术点】OpenAI 的工具调用是流式构建的
        # 需要累积 tool_calls 片段
        accumulated_tool_calls: List[Dict[str, Any]] = []
        index_to_call_id: Dict[int, str] = {}

        async for chunk in response:
            delta = chunk.choices[0].delta

            # 处理文本内容
            if delta.content:
                yield Chunk(type="text", content=delta.content)

            # 处理工具调用
            if delta.tool_calls:
                logger.debug(f"OpenAI Provider: 收到工具调用片段: {delta.tool_calls}")
                for tool_call in delta.tool_calls:
                    call_id = tool_call.id
                    index = tool_call.index

                    if call_id:
                        # 新的工具调用
                        # 【修复】智谱AI 可能在同一个 chunk 中返回完整的工具调用
                        # 所以需要同时处理 arguments
                        new_call = {
                            "id": call_id,
                            "name": tool_call.function.name if tool_call.function.name else "",
                            "arguments": tool_call.function.arguments if tool_call.function.arguments else "",
                        }
                        accumulated_tool_calls.append(new_call)
                        index_to_call_id[index] = call_id
                    elif index is not None and index in index_to_call_id:
                        # 累积参数片段到对应的工具调用
                        call_id = index_to_call_id[index]
                        # 找到对应的工具调用并更新
                        for tc in accumulated_tool_calls:
                            if tc["id"] == call_id:
                                if tool_call.function.arguments:
                                    tc["arguments"] += tool_call.function.arguments
                                if tool_call.function.name and not tc["name"]:
                                    tc["name"] = tool_call.function.name
                                break

        # 发送完整的工具调用
        logger.debug(f"OpenAI Provider: 累积了 {len(accumulated_tool_calls)} 个工具调用")
        for data in accumulated_tool_calls:
            # 【技术点】解析 JSON 字符串为字典
            import json

            try:
                args = json.loads(data["arguments"]) if data["arguments"] else {}
                logger.debug(f"OpenAI Provider: 发送工具调用 chunk: {data['name']}, args={args}")
                yield Chunk(
                    type="tool_call",
                    tool_name=data["name"],
                    tool_args=args,
                    is_last=True,
                )
            except json.JSONDecodeError:
                # JSON 解析失败，传递原始字符串
                logger.warning(f"OpenAI Provider: JSON 解析失败: {data['arguments']}")
                yield Chunk(
                    type="tool_call",
                    tool_name=data["name"],
                    tool_args={"raw_arguments": data["arguments"]},
                    is_last=True,
                )

        # 发送结束标记
        logger.debug("OpenAI Provider: 流式响应完成")
        yield Chunk(type="text", content="", is_last=True)

    def _build_tools(self, tools: List[Any]) -> List[Dict]:
        """构建 OpenAI 工具定义

        【格式转换】将内部工具格式转换为 OpenAI API 格式

        OpenAI 工具格式:
        ```json
        {
            "type": "function",
            "function": {
                "name": "tool_name",
                "description": "Tool description",
                "parameters": {
                    "type": "object",
                    "properties": {...},
                    "required": [...]
                }
            }
        }
        ```

        Args:
            tools: 工具列表

        Returns:
            List[Dict]: OpenAI 格式的工具定义
        """
        if not tools:
            return []

        result = []
        for tool in tools:
            if hasattr(tool, "get_schema"):
                schema = tool.get_schema()
                result.append(
                    {
                        "type": "function",
                        "function": {
                            "name": schema["name"],
                            "description": schema["description"],
                            "parameters": schema["inputSchema"],
                        },
                    }
                )
        return result


# ============================================================
# 智谱AI 提供商别名 (ZhipuAI Provider Alias)
# ============================================================


class ZhipuProvider(OpenAIProvider):
    """智谱AI 提供商

    【提供商名称】zhipu
    【支持模型】GLM-4.7, GLM-4.6, GLM-4.5-air, GLM-4-Flash

    【技术点】智谱AI 兼容 OpenAI 协议
        使用自定义 base_url 接入智谱AI API

    【配置示例】
    ```yaml
    model: "zhipu/GLM-4.7"

    provider:
      zhipu:
        api_key: "${ZHIPUAI_API_KEY}"
        base_url: "https://open.bigmodel.cn/api/coding/paas/v4"
        timeout: 60
    ```

    Examples:
        >>> provider = ZhipuProvider(
        ...     api_key="your-zhipu-key",
        ...     model="glm-4.7"
        ... )
        >>>
        >>> async for chunk in provider.generate(messages, tools):
        ...     print(chunk.content, end="")
    """

    name = "zhipu"

    def __init__(
        self,
        api_key: str,
        model: str = "glm-4.7",
        base_url: Optional[str] = None,
        timeout: int = 60,
    ):
        """初始化智谱AI 提供商

        Args:
            api_key: 智谱AI API 密钥
            model: 模型名称 (glm-4.7, glm-4.6, glm-4.5-air, glm-4-flash)
            base_url: API 端点（默认使用智谱AI官方端点）
            timeout: 请求超时时间（秒）
        """
        # 【默认值】智谱AI 官方端点
        if base_url is None:
            base_url = "https://open.bigmodel.cn/api/coding/paas/v4"

        super().__init__(api_key=api_key, model=model, base_url=base_url, timeout=timeout)
