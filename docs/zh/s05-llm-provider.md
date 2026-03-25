# s05: LLM 提供商 (LLM Provider)

`s01 > s02 > s03 > s04 > [ s05 ] s06 | s07 > s08 > s09 > s10 > s11 > s12`

> *"抽象是应对多云的武器"* -- 换提供商只需改配置，不用改代码。

## 问题

不同 LLM 提供商的 API 不同：Anthropic 用 `messages.create()`，OpenAI 用 `chat.completions.create()`，智谱 AI 又有自己的格式。硬编码一个提供商，以后换起来太痛苦。

关键洞察: **用抽象层隔离提供商差异**。业务代码只依赖抽象接口，具体实现可插拔。

## 解决方案

```
+--------+     +-------------+     +------------------+
| Agent  | --> | LLMProvider | --> | AnthropicProvider|
|        |     | (抽象接口)  |     | OpenAIProvider   |
+--------+     +-------------+     | ZhipuProvider    |
                    ^              +------------------+
                    |
              工厂创建
```

所有提供商实现统一接口，通过工厂按需创建。

## 工作原理

### 1. 统一的消息格式

```python
# genecode/core/llm/__init__.py

class LLMessage(BaseModel):
    """LLM 消息模型"""
    role: str  # system/user/assistant
    content: str

    def to_dict(self) -> Dict[str, str]:
        return {"role": self.role, "content": self.content}

class Chunk(BaseModel):
    """流式响应块"""
    type: str  # text/tool_call
    content: str = ""
    tool_name: Optional[str] = None
    tool_args: Optional[Dict] = None
    is_last: bool = False
```

### 2. 提供商抽象接口

```python
class LLMProvider(ABC):
    """LLM 提供商抽象基类"""

    name: str = "base"
    model: str = "model"

    @abstractmethod
    async def generate(
        self,
        messages: List[LLMessage],
        tools: List[Any],
        stream: bool = True
    ) -> AsyncIterator[Chunk]:
        """生成响应（流式）"""
        pass
```

### 3. Anthropic 提供商实现

```python
class AnthropicProvider(LLMProvider):
    """Anthropic (Claude) 提供商"""

    name = "anthropic"

    def __init__(self, api_key: str, model: str = "claude-sonnet-4"):
        self.model = model
        from anthropic import AsyncAnthropic
        self.client = AsyncAnthropic(api_key=api_key)

    async def generate(
        self,
        messages: List[LLMessage],
        tools: List[Any],
        stream: bool = True
    ) -> AsyncIterator[Chunk]:
        # 转换消息格式
        api_messages = [m.to_dict() for m in messages]

        # 调用 API
        response = await self.client.messages.create(
            model=self.model,
            messages=api_messages,
            tools=self._build_tools(tools),
            stream=True,
        )

        # 流式返回
        async with response:
            async for event in response:
                if event.type == "content_block_delta":
                    yield Chunk(type="text", content=event.delta.text)
                elif event.type == "content_block_stop":
                    # 处理工具调用
                    ...
```

### 4. OpenAI 协议兼容提供商

```python
# genecode/core/llm/openai.py

class OpenAIProvider(LLMProvider):
    """OpenAI 提供商（也兼容其他 OpenAI 协议的服务）"""

    name = "openai"

    def __init__(self, api_key: str, model: str = "gpt-4",
                 base_url: str = None, timeout: int = 60):
        self.model = model
        from openai import AsyncOpenAI
        self.client = AsyncOpenAI(
            api_key=api_key,
            base_url=base_url,
            timeout=timeout
        )

class ZhipuProvider(OpenAIProvider):
    """智谱 AI 提供商（OpenAI 协议兼容）"""

    name = "zhipu"

    def __init__(self, api_key: str, model: str = "glm-4.7", **kwargs):
        kwargs.setdefault("base_url", "https://open.bigmodel.cn/api/paas/v4")
        super().__init__(api_key, model, **kwargs)
```

### 5. 提供商工厂

```python
class LLMProviderFactory:
    """LLM 提供商工厂"""

    _providers = {
        "anthropic": AnthropicProvider,
    }

    _dynamic_providers = {
        "openai": ("genecode.core.llm.openai", "OpenAIProvider"),
        "zhipu": ("genecode.core.llm.openai", "ZhipuProvider"),
    }

    @classmethod
    def create(cls, provider_type: str, config: Dict) -> LLMProvider:
        # 动态加载提供商
        if provider_type in cls._dynamic_providers:
            module_name, class_name = cls._dynamic_providers[provider_type]
            import importlib
            module = importlib.import_module(module_name)
            provider_class = getattr(module, class_name)
        else:
            provider_class = cls._providers.get(provider_type)

        if not provider_class:
            raise ValueError(f"未知的提供商: {provider_type}")

        return provider_class(**config)
```

### 6. 在代理中使用

```python
# genecode/core/agent/__init__.py

def _create_llm_provider(self) -> LLMProvider:
    config = get_config()

    # 解析模型名称: "zhipu/GLM-4.7" → ("zhipu", "GLM-4.7")
    provider_name, model_name = parse_model_name(config.model)
    provider_config = config.provider.get(provider_name)

    return LLMProviderFactory().create(provider_name, {
        "api_key": provider_config.api_key,
        "model": model_name,
        "base_url": provider_config.base_url,
        "timeout": provider_config.timeout,
    })
```

## 相对 s04 的变更

| 组件 | 之前 (s04) | 之后 (s05) |
|------|------------|------------|
| LLM 调用 | 硬编码 | LLMProvider 抽象 |
| 提供商 | 单一 | 可插拔 (Anthropic/OpenAI/Zhipu) |
| 创建方式 | 直接实例化 | 工厂模式 |
| 响应格式 | 原生 | 统一 Chunk 类型 |

## 试一试

```bash
cd genecode

# 测试 LLM 提供商
pytest tests/core/test_llm.py -v

# 切换提供商示例
python -c "
from genecode.core.llm import LLMProviderFactory

# Anthropic
provider = LLMProviderFactory().create('anthropic', {
    'api_key': 'sk-ant-xxx',
    'model': 'claude-sonnet-4'
})
print(f'提供商: {provider.name}, 模型: {provider.model}')

# 智谱 AI
provider = LLMProviderFactory().create('zhipu', {
    'api_key': 'xxx.xxx',
    'model': 'glm-4.7'
})
print(f'提供商: {provider.name}, 模型: {provider.model}')
"
```

## 常见陷阱

### 陷阱 1: 模型名称格式错误

```python
# 错误示例
model = "claude-sonnet-4"  # 缺少提供商前缀

# 正确示例
model = "anthropic/claude-sonnet-4"  # 明确指定提供商
model = "zhipu/GLM-4.7"              # 智谱 AI
```

**问题**: 没有提供商前缀会使用默认提供商
**解决**: 使用 `provider/model` 格式明确指定

### 陷阱 2: 忘记安装依赖包

```python
# 错误示例
provider = LLMProviderFactory().create('anthropic', {...})
# ImportError: No module named 'anthropic'
```

**问题**: 未安装对应提供商的 SDK
**解决**: `pip install anthropic` 或 `pip install openai`

### 陷阱 3: 流式响应未正确处理

```python
# 错误示例
response = provider.generate(messages, tools)
# 没有使用 async for 遍历

# 正确示例
async for chunk in provider.generate(messages, tools):
    if chunk.type == "text":
        print(chunk.content, end="")
```

**问题**: AsyncIterator 需要用 `async for` 遍历
**解决**: 使用 `async for` 处理流式响应
