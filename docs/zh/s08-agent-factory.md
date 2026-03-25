# s08: 代理工厂 (Agent Factory)

`s01 > s02 > s03 > s04 > s05 > s06 > s07 > [ s08 ] | s09 > s10 > s11 > s12`

> *"创建代理的逻辑应该集中管理"* -- 用工厂模式，一处创建，处处使用。

## 问题

手动创建代理容易出错：需要记住每个代理的初始化参数，容易漏配。如果代理创建逻辑散落在各处，修改起来很麻烦。

关键洞察: **集中管理创建逻辑**。用工厂模式封装代理创建，确保一致性和可扩展性。

## 解决方案

```
+----------------+     +----------------+
| 调用方         | --> | AgentFactory   |
|                |     |                |
| factory.create |     | create(name)   |
| ("build")      |     | register(name) |
+----------------+     +----------------+
                              |
                              v
                       +-------------+
                       | BuildAgent  |
                       | PlanAgent   |
                       | ...         |
                       +-------------+
```

工厂模式：按名称创建代理，支持注册自定义代理。

## 工作原理

### 1. 代理工厂

```python
# genecode/core/agent/__init__.py

class AgentFactory:
    """代理工厂

    【设计模式】工厂模式 (Factory Pattern)
        根据配置创建不同的代理实例

    使用方式:
        >>> factory = AgentFactory()
        >>> agent = factory.create("build")
    """

    _agents = {
        "build": BuildAgent,
        "plan": PlanAgent,
        "explore": ExploreAgent,
        "debug": DebugAgent,
        "general": GeneralAgent,
        "graph": GraphAgent,  # LangGraph 代理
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
        """
        agent_class = cls._agents.get(agent_name)

        if not agent_class:
            raise ValueError(
                f"未知的代理类型: {agent_name}. "
                f"支持的类型: {list(cls._agents.keys())}"
            )

        return agent_class()

    @classmethod
    def register(cls, name: str, agent_class: type) -> None:
        """注册新的代理类型

        Args:
            name: 代理名称
            agent_class: 代理类
        """
        cls._agents[name] = agent_class
```

### 2. 使用工厂创建代理

```python
# 在 CLI 中使用
from genecode.core.agent import AgentFactory

# 创建代理
agent = AgentFactory.create("build")

# 运行代理
async for chunk in agent.run(session_id, user_message):
    print(chunk.content, end="")
```

### 3. 注册自定义代理

```python
# 创建自定义代理
class MyCustomAgent(Agent):
    """自定义代理"""

    def __init__(self):
        config = AgentConfig(
            name="my_custom",
            description="自定义代理",
            system_prompt="...",
        )
        super().__init__(config)

    async def run(self, session_id, user_message):
        # 自定义实现
        pass

# 注册到工厂
AgentFactory.register("my_custom", MyCustomAgent)

# 使用自定义代理
agent = AgentFactory.create("my_custom")
```

### 4. 从配置创建代理

```python
# 根据配置选择代理
def create_agent_from_config() -> Agent:
    config = get_config()
    agent_name = config.default_agent
    return AgentFactory.create(agent_name)
```

### 5. CLI 中的代理选择

```python
# client/cli/main.py

def run_agent(agent_name: str, message: str):
    """运行指定代理"""
    try:
        agent = AgentFactory.create(agent_name)
    except ValueError as e:
        print(f"错误: {e}")
        return

    # 创建会话
    session = session_manager.create_session(
        project_path=os.getcwd(),
        agent_name=agent_name
    )

    # 运行代理
    async for chunk in agent.run(session.id, message):
        print(chunk.content, end="")
```

## 相对 s07 的变更

| 组件 | 之前 (s07) | 之后 (s08) |
|------|------------|------------|
| 创建方式 | 直接实例化 | 工厂创建 |
| 扩展方式 | 修改代码 | 注册新代理 |
| 错误处理 | 运行时错误 | 创建时检查 |
| 一致性 | 手动保证 | 工厂保证 |

## 试一试

```bash
cd genecode

# 测试代理工厂
pytest tests/unit/test_agent.py::TestAgentFactory -v

# 手动测试
python -c "
from genecode.core.agent import AgentFactory

# 创建不同类型的代理
for name in ['build', 'plan', 'explore', 'debug', 'general']:
    agent = AgentFactory.create(name)
    print(f'{name}: {agent.config.description}')

# 测试错误处理
try:
    AgentFactory.create('unknown')
except ValueError as e:
    print(f'错误: {e}')
"
```

## 常见陷阱

### 陷阱 1: 直接实例化代理

```python
# 不推荐
agent = BuildAgent()  # 直接实例化

# 推荐
agent = AgentFactory.create("build")  # 通过工厂创建
```

**问题**: 直接实例化绕过了工厂的一致性保证
**解决**: 始终通过工厂创建代理

### 陷阱 2: 忘记注册自定义代理

```python
# 错误示例
class MyAgent(Agent):
    pass

# 直接使用
agent = AgentFactory.create("my")  # ValueError!
```

**问题**: 自定义代理未注册
**解决**: 调用 `AgentFactory.register("my", MyAgent)`

### 陷阱 3: 覆盖 _agents 字典

```python
# 错误示例
AgentFactory._agents = {"my": MyAgent}  # 覆盖了所有内置代理！

# 正确示例
AgentFactory.register("my", MyAgent)  # 添加而不覆盖
```

**问题**: 覆盖会丢失内置代理
**解决**: 使用 `register()` 方法添加
