# s07: 代理类型 (Agent Types)

`s01 > s02 > s03 > s04 > s05 > s06 > [ s07 ] s08 | s09 > s10 > s11 > s12`

> *"不同任务需要不同能力的代理"* -- 只读任务用 plan，调试用 debug，写代码用 build。

## 问题

一种代理不能满足所有场景：规划任务不需要写权限，调试任务需要更多确认，探索任务需要快速响应。用一个"万能代理"会导致权限过大或能力不足。

关键洞察: **职责分离**。不同类型的代理有不同的权限和工具集，专注于特定任务。

## 解决方案

```
+----------------+     +-------------+
| AgentFactory   | --> | 5 种代理    |
|                |     +-------------+
| create(name)   |     | build  - 完全访问
|                |     | plan   - 只读规划
|                |     | explore- 快速分析
|                |     | debug  - 调试专用
|                |     | general- 多步骤任务
+----------------+     +-------------+
```

5 种代理，各有专长，权限不同。

## 工作原理

### 1. 代理基类

```python
# genecode/core/agent/__init__.py

class Agent(ABC):
    """代理抽象基类"""

    def __init__(self, config: AgentConfig):
        self.config = config
        self.permission_engine = PermissionEngine()

    @abstractmethod
    async def run(self, session_id: str, user_message: str) -> AsyncIterator[Chunk]:
        """运行代理"""
        pass

    def _get_tools(self) -> List[str]:
        """获取代理可用的工具列表（子类可覆盖）"""
        registry = get_tool_registry()
        return registry.list_tools()
```

### 2. Build 代理（默认）

```python
class BuildAgent(Agent):
    """Build 代理 - 完全访问权限

    【用途】编写代码、修改文件、执行命令
    【权限】read: allow, write: allow (特殊文件 ask), bash: ask
    """

    def __init__(self):
        config = AgentConfig(
            name="build",
            description="完全访问权限的开发代理",
            system_prompt="你是 GeneCode 的 AI 编程助手...",
        )
        super().__init__(config)

    # _get_tools() 返回所有工具
```

### 3. Plan 代理（只读）

```python
class PlanAgent(Agent):
    """Plan 代理 - 只读规划

    【用途】分析需求、创建计划、代码审查
    【权限】read: allow, write: deny, bash: deny
    """

    def __init__(self):
        config = AgentConfig(
            name="plan",
            description="只读规划代理",
            permission={
                "read": "allow",
                "write": "deny",
                "bash": "deny",
            },
            system_prompt="你是 GeneCode 的规划代理...",
        )
        super().__init__(config)

    def _get_tools(self) -> List[str]:
        """只返回只读工具"""
        return ["read", "glob", "grep"]
```

### 4. Explore 代理（快速分析）

```python
class ExploreAgent(Agent):
    """Explore 代理 - 快速代码库分析

    【用途】快速探索代码库、文件查找、代码搜索
    【权限】read: allow, write: deny, bash: deny
    """

    def _get_tools(self) -> List[str]:
        """专注于搜索工具"""
        return ["read", "glob", "grep"]
```

### 5. Debug 代理（调试）

```python
class DebugAgent(Agent):
    """Debug 代理 - 调试专用

    【用途】分析错误、定位 bug、提供修复建议
    【权限】read: allow, write: ask, bash: ask
    """

    def __init__(self):
        config = AgentConfig(
            name="debug",
            description="调试专用代理",
            permission={
                "read": "allow",
                "write": "ask",
                "bash": "ask",
            },
            system_prompt="你是 GeneCode 的调试代理...",
        )
        super().__init__(config)
```

### 6. General 代理（多步骤）

```python
class GeneralAgent(Agent):
    """General 代理 - 多步骤任务执行

    【用途】执行复杂的多步骤任务、协调工具
    【权限】read: allow, write: allow, bash: ask
    """

    def __init__(self):
        config = AgentConfig(
            name="general",
            description="多步骤任务执行代理",
            permission={
                "read": "allow",
                "write": "allow",
                "bash": "ask",
            },
        )
        super().__init__(config)
```

### 7. 代理权限对比

| 代理 | read | write | bash | 使用场景 |
|------|------|-------|------|---------|
| build | allow | allow | ask | 编写代码、修改文件 |
| plan | allow | deny | deny | 需求分析、代码审查 |
| explore | allow | deny | deny | 快速探索、文件搜索 |
| debug | allow | ask | ask | 错误分析、bug 修复 |
| general | allow | allow | ask | 复杂多步骤任务 |

## 相对 s06 的变更

| 组件 | 之前 (s06) | 之后 (s07) |
|------|------------|------------|
| 代理类型 | 1 种 | 5 种 |
| 权限配置 | 硬编码 | 按代理类型区分 |
| 工具列表 | 所有工具 | 按代理类型限制 |
| 系统提示 | 通用 | 针对性优化 |

## 试一试

```bash
cd genecode

# 测试不同代理
pytest tests/unit/test_agent.py -v

# CLI 使用不同代理
genecode run -a plan "分析这个项目的架构"
genecode run -a explore "找到所有测试文件"
genecode run -a debug "为什么测试失败了"
genecode run -a build "添加一个新功能"
```

## 常见陷阱

### 陷阱 1: 用错代理类型

```python
# 错误示例
agent = PlanAgent()  # plan 代理没有写权限
await agent.run(session_id, "帮我修改这个文件")
# 会被拒绝！
```

**问题**: Plan 代理是只读的
**解决**: 写文件任务用 BuildAgent

### 陷阱 2: 覆盖 _get_tools 忘记调用父类

```python
# 错误示例
class MyAgent(Agent):
    def _get_tools(self):
        return ["my_custom_tool"]  # 只有这一个工具

# 正确示例
class MyAgent(Agent):
    def _get_tools(self):
        tools = super()._get_tools()  # 保留父类工具
        tools.append("my_custom_tool")
        return tools
```

**问题**: 覆盖时丢失了基础工具
**解决**: 先调用 `super()._get_tools()` 再添加

### 陷阱 3: 权限配置不完整

```python
# 错误示例
permission = {"write": "allow"}  # 只配置了 write
# read 和 bash 没有配置，使用默认值

# 正确示例
permission = {
    "read": "allow",
    "write": "allow",
    "bash": "ask",
}
```

**问题**: 未配置的权限使用默认值（通常是 ask）
**解决**: 明确配置所有需要的权限
