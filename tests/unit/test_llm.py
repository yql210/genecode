"""
============================================================
GeneCode - LLM 集成模块测试
============================================================

【测试范围】
    1. 消息模型
    2. 响应块模型
    3. 工具调用模型
    4. LLM 提供商抽象
    5. Anthropic 提供商（使用 Mock）
    6. 提供商工厂

【测试框架】
    - pytest
    - pytest-asyncio
"""

import pytest
from typing import Any, AsyncIterator, Dict, List, Optional
from unittest.mock import AsyncMock, MagicMock, patch
from abc import ABC, abstractmethod

from genecode.core.llm import (
    LLMessage,
    Chunk,
    ToolCall,
    LLMProvider,
    AnthropicProvider,
    LLMProviderFactory,
)

# 导入 OpenAI 协议兼容提供商（如果可用）
try:
    from genecode.core.llm.openai import OpenAIProvider, ZhipuProvider
    _openai_available = True
except ImportError:
    _openai_available = False


# ============================================================
# 测试消息模型 (Test LLMessage)
# ============================================================

class TestLLMessage:
    """LLMessage 测试"""

    def test_create_message(self):
        """测试创建消息

        【测试目标】验证消息模型创建
        """
        message = LLMessage(
            role="user",
            content="Hello, AI!"
        )

        assert message.role == "user"
        assert message.content == "Hello, AI!"

    def test_message_roles(self):
        """测试不同角色

        【测试场景】
            - 创建不同角色的消息
            - 验证角色正确
        """
        system_msg = LLMessage(role="system", content="You are helpful")
        user_msg = LLMessage(role="user", content="Help me")
        assistant_msg = LLMessage(role="assistant", content="I'll help")

        assert system_msg.role == "system"
        assert user_msg.role == "user"
        assert assistant_msg.role == "assistant"

    def test_to_dict(self):
        """测试转换为字典

        【测试目标】验证格式转换正确
        """
        message = LLMessage(
            role="user",
            content="Test message"
        )

        result = message.to_dict()

        assert result == {
            "role": "user",
            "content": "Test message"
        }


# ============================================================
# 测试响应块模型 (Test Chunk)
# ============================================================

class TestChunk:
    """Chunk 测试"""

    def test_create_text_chunk(self):
        """测试创建文本块

        【测试目标】验证文本类型块创建
        """
        chunk = Chunk(
            type="text",
            content="Hello, "
        )

        assert chunk.type == "text"
        assert chunk.content == "Hello, "
        assert chunk.tool_name is None
        assert chunk.tool_args is None

    def test_create_tool_call_chunk(self):
        """测试创建工具调用块

        【测试目标】验证工具调用类型块创建
        """
        chunk = Chunk(
            type="tool_call",
            tool_name="read",
            tool_args={"file_path": "/path/to/file"}
        )

        assert chunk.type == "tool_call"
        assert chunk.tool_name == "read"
        assert chunk.tool_args == {"file_path": "/path/to/file"}

    def test_chunk_with_is_last(self):
        """测试带 is_last 标志的块

        【测试场景】
            - 标记最后一块
            - 用于流式响应结束
        """
        chunk = Chunk(
            type="text",
            content="Final message",
            is_last=True
        )

        assert chunk.is_last is True


# ============================================================
# 测试工具调用模型 (Test ToolCall)
# ============================================================

class TestToolCall:
    """ToolCall 测试"""

    def test_create_tool_call(self):
        """测试创建工具调用

        【测试目标】验证工具调用模型创建
        """
        call = ToolCall(
            tool_name="bash",
            args={"command": "ls"},
            call_id="call-123"
        )

        assert call.tool_name == "bash"
        assert call.args == {"command": "ls"}
        assert call.call_id == "call-123"


# ============================================================
# 测试 LLM 提供商抽象 (Test LLM Provider)
# ============================================================

class MockLLMProvider(LLMProvider):
    """测试用的 LLM 提供商"""

    name = "mock"
    model = "mock-model"

    async def generate(
        self,
        messages: List[LLMessage],
        tools: List[Any],
        stream: bool = True
    ) -> AsyncIterator[Chunk]:
        """生成测试响应"""
        yield Chunk(type="text", content="Hello!")


class TestLLMProvider:
    """LLMProvider 抽象类测试"""

    @pytest.mark.asyncio
    async def test_generate(self):
        """测试生成响应

        【测试目标】验证抽象方法实现
        """
        provider = MockLLMProvider()
        messages = [LLMessage(role="user", content="Hi")]

        chunks = []
        async for chunk in provider.generate(messages, []):
            chunks.append(chunk)

        assert len(chunks) == 1
        assert chunks[0].content == "Hello!"


# ============================================================
# 测试 Anthropic 提供商 (Test Anthropic Provider)
# ============================================================

class TestAnthropicProvider:
    """AnthropicProvider 测试"""

    def test_init(self):
        """测试初始化

        【测试目标】验证提供商正确初始化
        """
        with patch('anthropic.AsyncAnthropic'):
            provider = AnthropicProvider(
                api_key="sk-ant-test",
                model="claude-sonnet-4"
            )

            assert provider.model == "claude-sonnet-4"
            assert provider.api_key == "sk-ant-test"

    def test_init_default_model(self):
        """测试使用默认模型

        【测试场景】
            - 不指定模型
            - 应该使用默认值
        """
        with patch('anthropic.AsyncAnthropic'):
            provider = AnthropicProvider(api_key="sk-ant-test")

            assert provider.model == "claude-sonnet-4"

    def test_init_missing_anthropic_package(self):
        """测试缺少 anthropic 包

        【测试目标】验证抛出 ImportError
        """
        with patch('anthropic.AsyncAnthropic', side_effect=ImportError):
            with pytest.raises(ImportError, match="请安装 anthropic"):
                AnthropicProvider(api_key="sk-ant-test")

    @pytest.mark.asyncio
    async def test_generate_with_mock(self):
        """测试生成响应（使用 Mock）

        【测试目标】验证 API 调用逻辑正确
        """
        # 创建 Mock 客户端
        mock_client = MagicMock()

        # 模拟流式响应 - 使用更简单的方法
        class MockEvent:
            def __init__(self, event_type, text=None):
                self.type = event_type
                if text:
                    self.delta = MagicMock()
                    self.delta.text = text

        class MockContentBlock:
            tool_use_blocks = []

        # 创建模拟的事件列表
        mock_events_list = [
            MockEvent("content_block_delta", "Hello"),
            MockEvent("content_block_stop"),
        ]

        # 创建模拟响应对象
        class MockResponse:
            def __init__(self, events):
                self.events = events
                self.content_blocks = [MockContentBlock()]

            async def __aenter__(self):
                return self

            async def __aexit__(self, *args):
                pass

            def __aiter__(self):
                return self

            async def __anext__(self):
                if self.events:
                    return self.events.pop(0)
                raise StopAsyncIteration

        mock_response = MockResponse(mock_events_list)

        # Make create return a coroutine that resolves to mock_response
        async def mock_create(*args, **kwargs):
            return mock_response
        mock_client.messages.create = mock_create

        with patch('anthropic.AsyncAnthropic', return_value=mock_client):
            provider = AnthropicProvider(api_key="sk-ant-test")
            messages = [LLMessage(role="user", content="Hi")]

            chunks = []
            async for chunk in provider.generate(messages, []):
                chunks.append(chunk)

            assert len(chunks) >= 1
            assert chunks[0].type == "text"

    def test_build_tools_empty(self):
        """测试构建空工具列表

        【测试目标】验证返回空列表
        """
        with patch('anthropic.AsyncAnthropic'):
            provider = AnthropicProvider(api_key="sk-ant-test")

            result = provider._build_tools([])

            assert result == []

    def test_build_tools_with_schema(self):
        """测试构建工具定义

        【测试目标】验证工具格式转换
        """
        # 创建 Mock 工具
        mock_tool = MagicMock()
        mock_tool.get_schema.return_value = {
            "name": "read",
            "description": "Read file",
            "inputSchema": {"type": "object"}
        }

        with patch('anthropic.AsyncAnthropic'):
            provider = AnthropicProvider(api_key="sk-ant-test")

            result = provider._build_tools([mock_tool])

            assert len(result) == 1
            assert result[0]["name"] == "read"
            assert result[0]["description"] == "Read file"


# ============================================================
# 测试 OpenAI 提供商 (Test OpenAI Provider)
# ============================================================


@pytest.mark.skipif(not _openai_available, reason="openai 包未安装")
class TestOpenAIProvider:
    """OpenAIProvider 测试"""

    def test_init(self):
        """测试初始化

        【测试目标】验证提供商正确初始化
        """
        with patch('openai.AsyncOpenAI'):
            provider = OpenAIProvider(
                api_key="sk-test",
                model="gpt-4"
            )

            assert provider.model == "gpt-4"
            assert provider.api_key == "sk-test"
            assert provider.base_url is None

    def test_init_with_base_url(self):
        """测试使用自定义 base_url

        【测试场景】
            - 指定 base_url 参数
            - 验证正确保存
        """
        with patch('openai.AsyncOpenAI'):
            provider = OpenAIProvider(
                api_key="sk-test",
                model="gpt-4",
                base_url="https://api.custom.com/v1"
            )

            assert provider.base_url == "https://api.custom.com/v1"

    def test_init_default_model(self):
        """测试使用默认模型

        【测试场景】
            - 不指定模型
            - 应该使用 gpt-4
        """
        with patch('openai.AsyncOpenAI'):
            provider = OpenAIProvider(api_key="sk-test")

            assert provider.model == "gpt-4"

    def test_init_missing_openai_package(self):
        """测试缺少 openai 包

        【测试目标】验证抛出 ImportError
        """
        with patch('openai.AsyncOpenAI', side_effect=ImportError):
            with pytest.raises(ImportError, match="请安装 openai"):
                OpenAIProvider(api_key="sk-test")

    @pytest.mark.asyncio
    async def test_generate_with_mock(self):
        """测试生成响应（使用 Mock）

        【测试目标】验证 API 调用逻辑正确
        """
        # 创建 Mock 客户端
        mock_client = MagicMock()

        # 模拟流式响应
        class MockChoice:
            def __init__(self):
                self.delta = MagicMock()
                self.index = 0

        class MockChunk:
            def __init__(self, content=None, tool_calls=None):
                self.choices = [MockChoice()]
                if content:
                    self.choices[0].delta.content = content
                if tool_calls:
                    self.choices[0].delta.tool_calls = tool_calls

        # 创建模拟的异步迭代器
        class MockStream:
            def __init__(self, chunks):
                self.chunks = chunks

            def __aiter__(self):
                return self

            async def __anext__(self):
                if self.chunks:
                    return self.chunks.pop(0)
                raise StopAsyncIteration

        mock_chunks = [
            MockChunk(content="Hello"),
            MockChunk(content=" World"),
            MockChunk(content="!"),
        ]

        async def mock_create(*args, **kwargs):
            return MockStream(mock_chunks)

        mock_client.chat.completions.create = mock_create

        with patch('openai.AsyncOpenAI', return_value=mock_client):
            provider = OpenAIProvider(api_key="sk-test")
            messages = [LLMessage(role="user", content="Hi")]

            chunks = []
            async for chunk in provider.generate(messages, []):
                chunks.append(chunk)

            # 验证收到了文本块和最后的结束块
            assert len(chunks) >= 3
            assert chunks[0].type == "text"
            assert chunks[0].content == "Hello"

    def test_build_tools_empty(self):
        """测试构建空工具列表

        【测试目标】验证返回空列表
        """
        with patch('openai.AsyncOpenAI'):
            provider = OpenAIProvider(api_key="sk-test")

            result = provider._build_tools([])

            assert result == []

    def test_build_tools_with_schema(self):
        """测试构建工具定义

        【测试目标】验证工具格式转换正确
        """
        # 创建 Mock 工具
        mock_tool = MagicMock()
        mock_tool.get_schema.return_value = {
            "name": "read",
            "description": "Read file",
            "inputSchema": {"type": "object", "properties": {}}
        }

        with patch('openai.AsyncOpenAI'):
            provider = OpenAIProvider(api_key="sk-test")

            result = provider._build_tools([mock_tool])

            assert len(result) == 1
            assert result[0]["type"] == "function"
            assert result[0]["function"]["name"] == "read"
            assert result[0]["function"]["description"] == "Read file"


@pytest.mark.skipif(not _openai_available, reason="openai 包未安装")
class TestZhipuProvider:
    """ZhipuProvider 测试"""

    def test_init(self):
        """测试初始化

        【测试目标】验证提供商正确初始化
        """
        with patch('openai.AsyncOpenAI'):
            provider = ZhipuProvider(
                api_key="zhipu-key",
                model="glm-4.7"
            )

            assert provider.model == "glm-4.7"
            assert provider.api_key == "zhipu-key"
            # 验证使用默认的智谱AI端点
            assert provider.base_url == "https://open.bigmodel.cn/api/coding/paas/v4"

    def test_init_with_custom_base_url(self):
        """测试使用自定义 base_url

        【测试场景】
            - 指定自定义 base_url
            - 应该覆盖默认值
        """
        custom_url = "https://custom.api.com/v1"
        with patch('openai.AsyncOpenAI'):
            provider = ZhipuProvider(
                api_key="zhipu-key",
                model="glm-4.7",
                base_url=custom_url
            )

            assert provider.base_url == custom_url

    def test_init_default_model(self):
        """测试使用默认模型

        【测试场景】
            - 不指定模型
            - 应该使用 glm-4.7
        """
        with patch('openai.AsyncOpenAI'):
            provider = ZhipuProvider(api_key="zhipu-key")

            assert provider.model == "glm-4.7"


# ============================================================
# 测试提供商工厂 (Test Provider Factory)
# ============================================================

class TestLLMProviderFactory:
    """LLMProviderFactory 测试"""

    def test_create_anthropic_provider(self):
        """测试创建 Anthropic 提供商

        【测试目标】验证工厂创建正确类型
        """
        with patch('anthropic.AsyncAnthropic'):
            factory = LLMProviderFactory()
            provider = factory.create(
                "anthropic",
                {
                    "api_key": "sk-ant-test",
                    "model": "claude-opus-4"
                }
            )

            assert isinstance(provider, AnthropicProvider)
            assert provider.model == "claude-opus-4"

    def test_create_anthropic_default_model(self):
        """测试使用默认模型

        【测试场景】
            - 不指定模型
            - 应该使用 claude-sonnet-4
        """
        with patch('anthropic.AsyncAnthropic'):
            factory = LLMProviderFactory()
            provider = factory.create(
                "anthropic",
                {"api_key": "sk-ant-test"}
            )

            assert provider.model == "claude-sonnet-4"

    def test_create_unknown_provider(self):
        """测试创建未知提供商

        【测试目标】验证抛出 ValueError
        """
        factory = LLMProviderFactory()

        with pytest.raises(ValueError, match="未知的提供商类型"):
            factory.create(
                "unknown",
                {"api_key": "test"}
            )

    def test_register_custom_provider(self):
        """测试注册自定义提供商

        【测试目标】验证可以添加新提供商类型
        """
        # 创建自定义提供商
        class CustomProvider(LLMProvider):
            name = "custom"
            model = "custom-model"

            def __init__(self, api_key: str, model: str = "custom-model"):
                self.model = model
                self.api_key = api_key

            async def generate(self, messages, tools, stream=True):
                yield Chunk(type="text", content="Custom")

        # 注册
        LLMProviderFactory.register("custom", CustomProvider)

        # 创建
        factory = LLMProviderFactory()
        with patch('anthropic.AsyncAnthropic'):
            provider = factory.create(
                "custom",
                {"api_key": "test"}
            )

            assert isinstance(provider, CustomProvider)

    @pytest.mark.skipif(not _openai_available, reason="openai 包未安装")
    def test_create_openai_provider(self):
        """测试创建 OpenAI 提供商

        【测试目标】验证工厂创建正确类型
        """
        with patch('openai.AsyncOpenAI'):
            factory = LLMProviderFactory()
            provider = factory.create(
                "openai",
                {
                    "api_key": "sk-test",
                    "model": "gpt-4"
                }
            )

            assert isinstance(provider, OpenAIProvider)
            assert provider.model == "gpt-4"

    @pytest.mark.skipif(not _openai_available, reason="openai 包未安装")
    def test_create_openai_with_base_url(self):
        """测试创建带 base_url 的 OpenAI 提供商

        【测试场景】
            - 指定 base_url 参数
            - 验证正确传递给提供商
        """
        with patch('openai.AsyncOpenAI'):
            factory = LLMProviderFactory()
            provider = factory.create(
                "openai",
                {
                    "api_key": "sk-test",
                    "model": "gpt-4",
                    "base_url": "https://custom.api.com/v1",
                    "timeout": 120
                }
            )

            assert isinstance(provider, OpenAIProvider)
            assert provider.base_url == "https://custom.api.com/v1"
            assert provider.timeout == 120

    @pytest.mark.skipif(not _openai_available, reason="openai 包未安装")
    def test_create_zhipu_provider(self):
        """测试创建智谱AI提供商

        【测试目标】验证工厂创建正确类型
        """
        with patch('openai.AsyncOpenAI'):
            factory = LLMProviderFactory()
            provider = factory.create(
                "zhipu",
                {
                    "api_key": "zhipu-key",
                    "model": "glm-4.7"
                }
            )

            assert isinstance(provider, ZhipuProvider)
            assert provider.model == "glm-4.7"
            # 验证使用默认的智谱AI端点
            assert provider.base_url == "https://open.bigmodel.cn/api/coding/paas/v4"


# ============================================================
# 运行测试 (Run Tests)
# ============================================================

if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
