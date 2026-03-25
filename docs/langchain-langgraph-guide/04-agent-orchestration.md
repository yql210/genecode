# 04. 代理编排实现

`01 > 02 > 03 > [ 04 ] > 05 > 06 > 07 > 08 > 09`

> *"感知→决策→行动，是智能体的本质"* —— 认知循环构建 AI Agent

---

## 为什么需要 Agent？

**问题**：简单的 LLM 调用无法处理复杂任务：

```
┌─────────────────────────────────────────────────────────────────┐
│                简单 LLM 调用的局限                               │
├─────────────────────────────────────────────────────────────────┤
│  用户: "帮我读取 config.yaml 并修改端口"                         │
│                                                                 │
│  ❌ 单次调用无法完成：需要读取→分析→修改三步                    │
│  ❌ 无状态：不记得上一步做了什么                                │
│  ❌ 无决策：不知道下一步该做什么                                │
└─────────────────────────────────────────────────────────────────┘
```

**答案**：Agent 通过"感知→决策→行动"的循环，自主完成多步骤任务。

---

## 目录

- [4.1 Agent 架构设计](#41-agent-架构设计)
- [4.2 Agent 状态管理](#42-agent-状态管理)
- [4.3 执行循环实现](#43-执行循环实现)
- [4.4 多代理扩展](#44-多代理扩展)

---

## 4.1 Agent 架构设计

### Agent 的本质

```
┌─────────────────────────────────────────────────────────────────┐
│                   AI Agent 的本质：认知循环                      │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  ┌──────────────────────────────────────────────────────┐      │
│  │                  Agent 认知循环                       │      │
│  │                                                      │      │
│  │   ┌─────────┐      ┌─────────┐      ┌─────────┐    │      │
│  │   │ 感知    │─────►│ 决策    │─────►│ 行动    │    │      │
│  │   │Perceive │      │  Think  │      │  Act    │    │      │
│  │   └─────────┘      └─────────┘      └─────────┘    │      │
│  │        │                  │                  │       │      │
│  │        │                  │                  │       │      │
│  │        ▼                  ▼                  ▼       │      │
│  │   接收输入          LLM 推理决策        调用工具     │      │
│  │   理解上下文        选择下一步          执行操作     │      │
│  │                                                      │      │
│  └──────────────────────────────────────────────────────┘      │
│                           │                                    │
│                           ▼                                    │
│                    ┌─────────────┐                             │
│                    │   反馈      │                             │
│                    │  更新状态   │                             │
│                    └─────────────┘                             │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

### GeneCode Agent 架构

```python
# genecode/core/agent/__init__.py

class Agent(ABC):
    """代理抽象基类

    【设计模式】策略模式
        每个代理是一种执行策略
    """

    def __init__(self, config: AgentConfig):
        self.config = config
        self.permission_engine = PermissionEngine()

        # 加载权限规则
        if config.permission:
            self.permission_engine.add_rules_from_config(config.permission)

    @abstractmethod
    async def run(
        self,
        session_id: str,
        user_message: str
    ) -> AsyncIterator[Chunk]:
        """运行代理

        【核心方法】主执行循环

        流程:
        1. 添加用户消息到会话
        2. 准备 LLM 消息
        3. 调用 LLM 生成响应
        4. 处理工具调用（如果有）
        5. 返回结果给用户
        """
        pass

    def _prepare_messages(self, session: Session) -> List[LLMessage]:
        """准备 LLM 消息"""
        messages = []

        # 1. 添加系统消息
        messages.append(LLMessage(
            role="system",
            content=self.config.system_prompt
        ))

        # 2. 添加历史消息
        for msg in session.messages:
            messages.append(LLMessage(
                role=msg.role,
                content=msg.content
            ))

        return messages

    async def _handle_tool_call(
        self,
        session: Session,
        tool_name: str,
        tool_args: Dict[str, Any]
    ) -> str:
        """处理工具调用

        流程:
        1. 获取工具
        2. 检查权限
        3. 验证输入
        4. 执行工具
        5. 返回结果
        """
        # ... 实现
```

### Agent 配置

```python
class AgentConfig(BaseModel):
    """代理配置"""
    name: str                              # 代理名称
    description: str = "AI 编程代理"        # 描述
    model: Optional[str] = None            # 模型（覆盖默认）
    permission: Dict[str, Any] = {}        # 权限规则
    system_prompt: str = (                 # 系统提示词
        "你是一个 AI 编程助手，可以帮助用户完成各种编程任务。"
    )
```

---

## 4.2 Agent 状态管理

### 状态模型

```python
class AgentState(BaseModel):
    """代理状态

    【设计模式】状态模式
        封装代理执行过程中的状态数据
    """
    session_id: str              # 会话 ID
    agent_name: str              # 代理名称
    messages: List[LLMessage]    # 消息历史
    current_task: Optional[str]  # 当前任务
    is_running: bool             # 是否正在运行
```

### LangGraph 状态定义

```python
# genecode/core/graph/__init__.py

from typing import TypedDict, Annotated

class AgentState(TypedDict):
    """LangGraph 代理状态

    【技术点】TypedDict + Annotated
        定义类型化的字典结构
    """
    # 消息列表（带 add_messages reducer）
    messages: Annotated[List, "add_messages"]

    # 当前任务描述
    current_task: Optional[str]

    # 可用工具列表
    tools: List[Dict[str, Any]]

    # 下一个动作
    next_action: Optional[str]
```

### 状态流转图

```
┌─────────────────────────────────────────────────────────────────┐
│                    Agent 状态流转                                │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  ┌─────────┐                                                   │
│  │  空闲   │                                                   │
│  │  Idle   │                                                   │
│  └────┬────┘                                                   │
│       │ 收到用户消息                                            │
│       ▼                                                         │
│  ┌─────────┐                                                   │
│  │ 运行中  │ ◄─────────────────────────────────────────────┐   │
│  │Running  │                                               │   │
│  └────┬────┘                                               │   │
│       │                                                    │   │
│       ├────────────────────────────────────────────────────┘   │
│       │                                                        │
│       ▼                                                        │
│  ┌─────────────────────────────────────┐                       │
│  │         处理中                       │                       │
│  │  ┌─────────┐  ┌─────────┐          │                       │
│  │  │ LLM生成 │  │工具执行 │          │                       │
│  │  └────┬────┘  └────┬────┘          │                       │
│  │       │            │                │                       │
│  │       └────────────┘                │                       │
│  │            │                       │                       │
│  │            ▼                       │                       │
│  │       ┌─────────┐                  │                       │
│  │       │ 需要工具? │                  │                       │
│  │       └────┬────┘                  │                       │
│  │         是 │ 否                    │                       │
│  │           ▼  ▼                     │                       │
│  │      ┌─────┴────────┐              │                       │
│  │      │              │              │                       │
│  │   继续循环      返回用户            │                       │
│  │                             │       │                       │
│  └─────────────────────────────┼───────┘                       │
│                                │                               │
│                                ▼                               │
│                          ┌─────────┐                           │
│                          │  完成   │                           │
│                          └─────────┘                           │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

---

## 4.3 执行循环实现

### BuildAgent 完整实现

```python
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
        config = AgentConfig(
            name="build",
            description="完全访问权限的开发代理",
            system_prompt="""你是 GeneCode 的 AI 编程助手。

你可以帮助用户完成各种编程任务：
- 编写新代码
- 修改现有代码
- 执行命令
- 分析代码

在执行操作前，请考虑是否真的需要这样做。"""
        )
        super().__init__(config)

    async def run(
        self,
        session_id: str,
        user_message: str
    ) -> AsyncIterator[Chunk]:
        """运行代理 - 核心执行循环"""

        # ========== Step 1: 获取会话 ==========
        session_manager = get_session_manager()
        session = session_manager.get_session(session_id)
        if not session:
            raise ValueError(f"会话不存在: {session_id}")

        # ========== Step 2: 添加用户消息 ==========
        session.add_message(Message(
            role="user",
            content=user_message
        ))

        # ========== Step 3: 准备 LLM 消息 ==========
        messages = self._prepare_messages(session)

        # ========== Step 4: 获取 LLM 提供商 ==========
        config = get_config()
        provider_config = config.provider.get("anthropic")
        if not provider_config:
            raise ValueError("未配置 Anthropic 提供商")

        provider = LLMProviderFactory().create(
            "anthropic",
            {
                "api_key": provider_config.api_key,
                "model": config.model
            }
        )

        # ========== Step 5: 获取工具列表 ==========
        registry = get_tool_registry()
        tools = registry.list_tools()
        tool_objects = [registry.get(t) for t in tools]
        tool_objects = [t for t in tool_objects if t is not None]

        # ========== Step 6: 执行 LLM 调用循环 ==========
        full_response = ""
        max_iterations = 10  # 防止无限循环
        iteration = 0

        while iteration < max_iterations:
            iteration += 1

            # 调用 LLM
            async for chunk in provider.generate(messages, tool_objects):
                # 处理文本内容
                if chunk.type == "text":
                    full_response += chunk.content
                    yield chunk

                # 处理工具调用
                elif chunk.type == "tool_call":
                    # 执行工具
                    result = await self._handle_tool_call(
                        session,
                        chunk.tool_name,
                        chunk.tool_args or {}
                    )

                    # 将工具结果作为消息添加
                    # （简化实现：实际应该继续循环让 LLM 处理结果）
                    messages.append(LLMessage(
                        role="assistant",
                        content=f"[使用工具 {chunk.tool_name}]"
                    ))
                    messages.append(LLMessage(
                        role="user",
                        content=f"工具结果: {result}"
                    ))

            # 如果没有工具调用，退出循环
            if iteration == 1:
                break

        # ========== Step 7: 添加助手消息到会话 ==========
        session.add_message(Message(
            role="assistant",
            content=full_response
        ))
```

### 执行流程详解

```
┌─────────────────────────────────────────────────────────────────┐
│              BuildAgent 执行流程详细图                            │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  用户消息: "帮我读取 config.yaml 文件"                           │
│    │                                                            │
│    ▼                                                            │
│  ┌─────────────────────────────────────────────────────┐       │
│  │ Step 1: 获取会话                                     │       │
│  │ session = session_manager.get_session(session_id)    │       │
│  └─────────────────┬───────────────────────────────────┘       │
│                    │                                            │
│                    ▼                                            │
│  ┌─────────────────────────────────────────────────────┐       │
│  │ Step 2: 添加用户消息                                 │       │
│  │ session.add_message(Message(role="user", ...))      │       │
│  └─────────────────┬───────────────────────────────────┘       │
│                    │                                            │
│                    ▼                                            │
│  ┌─────────────────────────────────────────────────────┐       │
│  │ Step 3: 准备 LLM 消息                                │       │
│  │ messages = [                                         │       │
│  │   {"role": "system", "content": "你是..."},          │       │
│  │   {"role": "user", "content": "帮我读取..."},         │       │
│  │ ]                                                     │       │
│  └─────────────────┬───────────────────────────────────┘       │
│                    │                                            │
│                    ▼                                            │
│  ┌─────────────────────────────────────────────────────┐       │
│  │ Step 4: 创建 LLM 提供商                              │       │
│  │ provider = factory.create("anthropic", config)      │       │
│  └─────────────────┬───────────────────────────────────┘       │
│                    │                                            │
│                    ▼                                            │
│  ┌─────────────────────────────────────────────────────┐       │
│  │ Step 5: 获取工具列表                                 │       │
│  │ tools = [read, write, bash, glob, grep]             │       │
│  └─────────────────┬───────────────────────────────────┘       │
│                    │                                            │
│                    ▼                                            │
│  ┌─────────────────────────────────────────────────────┐       │
│  │ Step 6: 调用 LLM                                     │       │
│  │ for chunk in provider.generate(messages, tools):    │       │
│  │   if chunk.type == "text":                          │       │
│  │     yield chunk  # "我来帮你读取 config.yaml..."      │       │
│  │   elif chunk.type == "tool_call":                   │       │
│  │     # tool_name="read", args={"file_path": "..."}   │       │
│  │     result = await _handle_tool_call(...)           │       │
│  └─────────────────────────────────────────────────────┘       │
│                    │                                            │
│                    ▼                                            │
│  ┌─────────────────────────────────────────────────────┐       │
│  │ Step 7: 保存响应到会话                               │       │
│  │ session.add_message(Message(role="assistant", ...)) │       │
│  └─────────────────────────────────────────────────────┘       │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

---

## 4.4 多代理扩展

### 多代理架构设计

```
┌─────────────────────────────────────────────────────────────────┐
│                    多代理系统架构                                │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  ┌─────────────────────────────────────────────────────┐       │
│  │              AgentFactory (工厂)                    │       │
│  │  ┌─────────────────────────────────────────────┐   │       │
│  │  │ _agents: Dict[str, Type[Agent]]             │   │       │
│  │  │ ┌────────┐ ┌────────┐ ┌────────┐          │   │       │
│  │  │ │"build" │ │"plan"  │ │"explore"│ ...      │   │       │
│  │  │ │BuildAgent│PlanAgent│ExploreAgent│        │   │       │
│  │  │ └────────┘ └────────┘ └────────┘          │   │       │
│  │  └─────────────────────────────────────────────┘   │       │
│  │                                                     │       │
│  │  create(name) -> Agent                             │       │
│  │  register(name, agent_class)                       │       │
│  └─────────────────────────────────────────────────────┘       │
│                           │                                     │
│                           ▼                                     │
│  ┌─────────────────────────────────────────────────────┐       │
│  │                   Agent 类型                         │       │
│  ├─────────────────────────────────────────────────────┤       │
│  │                                                     │       │
│  │  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐│       │
│  │  │   Build     │  │    Plan     │  │   Explore   ││       │
│  │  │   Agent     │  │    Agent    │  │    Agent    ││       │
│  │  │  (Phase 1)  │  │  (Phase 2)  │  │  (Phase 2)  ││       │
│  │  ├─────────────┤  ├─────────────┤  ├─────────────┤│       │
│  │  │ 执行操作    │  │ 规划任务    │  │ 探索代码库  ││       │
│  │  │ 读写文件    │  │ 分解步骤    │  │ 代码分析    ││       │
│  │  │ 运行命令    │  │ 依赖分析    │  │ 搜索功能    ││       │
│  │  │ 编写代码    │  │ 优先级排序  │  │ 文档查找    ││       │
│  │  └─────────────┘  └─────────────┘  └─────────────┘│       │
│  │                                                     │       │
│  │  ┌─────────────┐  ┌─────────────┐                  │       │
│  │  │   Debug     │  │   Review    │                  │       │
│  │  │   Agent     │  │    Agent    │                  │       │
│  │  │  (Phase 2)  │  │  (Phase 2)  │                  │       │
│  │  ├─────────────┤  ├─────────────┤                  │       │
│  │  │ 诊断问题    │  │ 代码审查    │                  │       │
│  │  │ 分析错误    │  │ 质量检查    │                  │       │
│  │  │ 提出修复    │  │ 最佳实践    │                  │       │
│  │  └─────────────┘  └─────────────┘                  │       │
│  └─────────────────────────────────────────────────────┘       │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

### 代理工厂实现

```python
class AgentFactory:
    """代理工厂

    【设计模式】工厂模式
        根据名称创建不同的代理实例
    """

    _agents = {
        "build": BuildAgent,
        # "plan": PlanAgent,        # Phase 2
        # "explore": ExploreAgent,  # Phase 2
        # "debug": DebugAgent,      # Phase 2
    }

    @classmethod
    def create(cls, agent_name: str) -> Agent:
        """创建代理实例"""
        agent_class = cls._agents.get(agent_name)
        if not agent_class:
            raise ValueError(
                f"未知的代理类型: {agent_name}. "
                f"支持的类型: {list(cls._agents.keys())}"
            )
        return agent_class()

    @classmethod
    def register(cls, name: str, agent_class: type) -> None:
        """注册新的代理类型"""
        cls._agents[name] = agent_class
```

### PlanAgent 预设计（Phase 2）

```python
class PlanAgent(Agent):
    """Plan 代理 - 任务规划

    【代理名称】plan
    【代理描述】将复杂任务分解为可执行步骤

    【工作流程】
    1. 分析用户需求
    2. 识别依赖关系
    3. 分解任务步骤
    4. 排序优先级
    5. 返回执行计划

    【输出格式】
    - 任务列表
    - 依赖关系图
    - 执行顺序
    - 预计时间
    """

    def __init__(self):
        config = AgentConfig(
            name="plan",
            description="任务规划代理",
            system_prompt="""你是任务规划专家。

当收到用户需求时：
1. 理解目标的本质
2. 识别所需的步骤
3. 分析步骤间的依赖
4. 排列执行顺序
5. 输出详细计划

使用结构化格式返回计划。"""
        )
        super().__init__(config)

    async def run(
        self,
        session_id: str,
        user_message: str
    ) -> AsyncIterator[Chunk]:
        """运行规划代理"""
        # 实现规划逻辑
        pass
```

### ExploreAgent 预设计（Phase 2）

```python
class ExploreAgent(Agent):
    """Explore 代理 - 代码探索

    【代理名称】explore
    【代理描述】探索和分析代码库

    【能力】
    - 理解项目结构
    - 查找功能实现
    - 分析代码依赖
    - 生成代码地图

    【使用场景】
    - "这个项目是做什么的？"
    - "找到所有 API 端点"
    - "分析模块依赖关系"
    """
```

### 代理协作模式

```
┌─────────────────────────────────────────────────────────────────┐
│                   代理协作模式（Phase 2+）                        │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  用户: "帮我添加一个用户认证功能"                                 │
│    │                                                            │
│    ▼                                                            │
│  ┌─────────────────────────────────────────────────────┐       │
│  │ PlanAgent: 规划任务                                  │       │
│  │ 1. 分析现有代码结构                                   │       │
│  │ 2. 设计认证方案                                       │       │
│  │ 3. 分解实施步骤                                       │       │
│  └─────────────────┬───────────────────────────────────┘       │
│                    │                                            │
│                    ▼                                            │
│  ┌─────────────────────────────────────────────────────┐       │
│  │ ExploreAgent: 探索代码库                             │       │
│  │ - 查找现有用户模型                                    │       │
│  │ - 搜索认证相关代码                                    │       │
│  │ - 分析数据库结构                                      │       │
│  └─────────────────┬───────────────────────────────────┘       │
│                    │                                            │
│                    ▼                                            │
│  ┌─────────────────────────────────────────────────────┐       │
│  │ BuildAgent: 执行实现                                 │       │
│  │ - 创建认证模型                                       │       │
│  │ - 实现登录接口                                       │       │
│  │ - 添加权限中间件                                     │       │
│  │ - 编写单元测试                                       │       │
│  └─────────────────────────────────────────────────────┘       │
│                    │                                            │
│                    ▼                                            │
│  ┌─────────────────────────────────────────────────────┐       │
│  │ ReviewAgent: 代码审查                                │       │
│  │ - 检查安全性                                          │       │
│  │ - 验证最佳实践                                        │       │
│  │ - 提出改进建议                                        │       │
│  └─────────────────────────────────────────────────────┘       │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

---

## 小结与思考

### 关键要点

1. **Agent 本质**：感知 → 决策 → 行动的认知循环
2. **状态管理**：使用 BaseModel/TypedDict 管理代理状态
3. **执行循环**：LLM 生成 → 工具调用 → 结果返回的循环
4. **多代理扩展**：通过工厂模式支持多种代理类型
5. **代理协作**：不同代理各司其职，协同完成复杂任务

### 设计模式总结

| 模式 | 应用场景 | 实现位置 |
|------|---------|---------|
| **策略模式** | 不同代理有不同行为策略 | Agent 基类 |
| **工厂模式** | 根据名称创建代理 | AgentFactory |
| **状态模式** | 封装代理执行状态 | AgentState |
| **模板方法** | 定义执行流程骨架 | Agent.run() |

### 面试准备要点

- Agent 和 Chain 的区别？
- 如何设计多代理系统？
- 如何防止 Agent 无限循环？
- 状态管理在 Agent 中的作用？
- 如何实现代理间的协作？

---

## 试一试

### 运行命令
```sh
cd genecode

# 运行 Agent 测试
pytest tests/unit/test_agent.py -v

# 测试 BuildAgent
python -c "
import asyncio
from genecode.core.agent import BuildAgent
from genecode.session import get_session_manager

async def test():
    # 创建会话
    manager = get_session_manager()
    session = manager.create_session('/tmp/test')

    # 创建 Agent
    agent = BuildAgent()

    # 运行简单对话
    async for chunk in agent.run(session.id, '你好'):
        if chunk.type == 'text':
            print(chunk.content, end='')

asyncio.run(test())
"

# 测试 AgentFactory
python -c "
from genecode.core.agent import AgentFactory

factory = AgentFactory()
print('可用代理:', list(factory._agents.keys()))

agent = factory.create('build')
print('创建的代理:', agent.config.name)
"
```

### 示例 Prompt
1. `让 Agent 列出当前目录的文件结构`
2. `让 Agent 创建一个简单的 Python 脚本并运行它`
3. `让 Agent 解释自己的执行流程（使用了哪些工具）`

### 预期输出
```
可用代理: ['build']
创建的代理: build
你好！我是 GeneCode 的 AI 编程助手...
```

### 验证方法
- [ ] AgentFactory 能正确创建代理
- [ ] BuildAgent 能处理用户消息
- [ ] 流式输出正常工作
- [ ] 工具调用正确触发

---

**[下一章：05. 会话与权限管理](./05-session-permission.md)**
