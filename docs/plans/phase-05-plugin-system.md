# Phase 5: 插件系统设计

**目标**: 实现可扩展的插件系统，支持工具插件和基础钩子

> **⚠️ 教培性质代码开发要求**
>
> 本项目是教培性质项目，所有代码必须遵循《[教培性质代码开发指南](./EDUCATIONAL_CODING_GUIDE.md)》。
>
> 本阶段重点：
> - **插件架构**：注释插件生命周期、动态加载机制
> - **钩子系统**：说明观察者模式在钩子中的应用
> - **装饰器模式**：讲解 @tool 装饰器的实现原理

## 前置条件

- Phase 2 服务器与多代理已完成
- Phase 3 ACP 协议已完成

## 范围

### 包含
- 插件生命周期管理
- 插件钩子系统（基础钩子）
- 工具插件注册
- 插件管理器
- 插件配置

### 不包含
- 认证插件（企业级功能）
- 插件市场/分发
- Web UI 集成

## 架构

```
genecode/
├── genecode/
│   ├── plugin/                  # 插件系统
│   │   ├── __init__.py
│   │   ├── base.py              # 插件基类
│   │   ├── manager.py           # 插件管理器
│   │   ├── hooks.py             # 钩子接口
│   │   ├── tool.py              # 工具装饰器
│   │   └── context.py           # 插件上下文
├── examples/
│   └── plugins/                 # 示例插件
│       ├── hello_plugin.py
│       └── git_plugin.py
```

## 插件基础

### 插件上下文

```python
from typing import TypedDict, Optional

class ProjectInfo(TypedDict):
    """项目信息"""
    name: str
    path: str
    description: Optional[str]

class GeneCodeClient:
    """GeneCode SDK 客户端"""
    # SDK 客户端实现

class PluginContext(TypedDict):
    """插件上下文 - 提供给插件的运行环境"""
    client: GeneCodeClient    # GeneCode SDK 客户端
    project: ProjectInfo      # 项目信息
    directory: str            # 工作目录
    worktree: str             # Git worktree 路径
    server_url: str           # 服务器 URL
```

### 插件基类

```python
from abc import ABC, abstractmethod
from typing import Dict, Optional

class Plugin(ABC):
    """插件基类

    所有插件必须继承此类并实现抽象方法。
    """

    name: str
    version: str
    description: str = ""

    @abstractmethod
    async def on_load(self, context: PluginContext) -> None:
        """插件加载时调用

        在这里初始化插件资源，建立连接等。

        Args:
            context: 插件上下文信息
        """
        pass

    @abstractmethod
    async def on_unload(self) -> None:
        """插件卸载时调用

        在这里清理资源，关闭连接等。
        """
        pass

    def register_tools(self) -> Dict[str, Tool]:
        """注册工具

        返回插件提供的工具字典。

        Returns:
            工具名称到工具实例的映射

        Example:
            def register_tools(self):
                return {
                    "mytool": MyTool()
                }
        """
        return {}

    def register_hooks(self) -> Optional[PluginHooks]:
        """注册钩子

        返回插件的钩子处理器。

        Returns:
            钩子处理器实例，如果不需要钩子则返回 None
        """
        return None
```

### 工具基类

```python
from pydantic import BaseModel
from typing import Any, Dict

class ToolInput(BaseModel):
    """工具输入基类"""
    pass

class ToolOutput(BaseModel):
    """工具输出基类"""
    success: bool
    data: Any
    error: str | None = None

class ToolContext(BaseModel):
    """工具执行上下文"""
    cwd: str
    session_id: str
    project_path: str

class Tool(ABC):
    """工具基类"""
    name: str
    description: str
    input_schema: type[ToolInput]

    @abstractmethod
    async def execute(
        self,
        input: ToolInput,
        context: ToolContext
    ) -> ToolOutput:
        pass
```

## 钩子系统

### 基础钩子接口

```python
from abc import ABC, abstractmethod
from typing import Optional, List

class Event(BaseModel):
    """基础事件"""
    type: str
    timestamp: datetime
    data: dict

class Message(BaseModel):
    """消息模型"""
    id: str
    role: str
    content: str

class PermissionRequest(BaseModel):
    """权限请求"""
    permission: str
    patterns: List[str]
    always: List[str]

class PermissionResponse(BaseModel):
    """权限响应"""
    allowed: bool
    reason: Optional[str]

class PluginHooks(ABC):
    """插件钩子接口

    插件可以继承此类来实现钩子功能。
    只需要实现需要的钩子方法，不需要的实现可以 pass。
    """

    async def on_load(self, context: PluginContext) -> None:
        """插件加载时钩子"""
        pass

    async def on_unload(self) -> None:
        """插件卸载时钩子"""
        pass

    # 事件钩子
    async def on_event(self, event: Event) -> None:
        """任何事件发生时

        Args:
            event: 事件对象
        """
        pass

    # 工具钩子
    async def on_tool_execute_before(
        self,
        tool: str,
        args: dict,
        context: ToolContext
    ) -> None:
        """工具执行前钩子

        Args:
            tool: 工具名称
            args: 工具参数
            context: 工具上下文
        """
        pass

    async def on_tool_execute_after(
        self,
        tool: str,
        result: ToolOutput,
        context: ToolContext
    ) -> None:
        """工具执行后钩子

        Args:
            tool: 工具名称
            result: 工具执行结果
            context: 工具上下文
        """
        pass

    # 消息钩子
    async def on_message(self, message: Message) -> None:
        """消息创建/更新时钩子

        Args:
            message: 消息对象
        """
        pass

    # 权限钩子
    async def on_permission_ask(
        self,
        request: PermissionRequest
    ) -> Optional[PermissionResponse]:
        """权限请求时钩子

        可以返回响应来干预权限决定。

        Args:
            request: 权限请求

        Returns:
            权限响应（None 表示不干预）
        """
        pass
```

### 钩子触发时机

| 钩子 | 触发时机 | 用途 |
|------|---------|------|
| `on_load` | 插件加载时 | 初始化插件 |
| `on_unload` | 插件卸载时 | 清理资源 |
| `on_event` | 任何事件发生 | 事件监听、日志 |
| `on_tool_execute_before` | 工具执行前 | 前置处理、参数验证 |
| `on_tool_execute_after` | 工具执行后 | 后置处理、指标收集 |
| `on_message` | 消息创建/更新 | 消息处理、过滤 |
| `on_permission_ask` | 权限请求时 | 权限干预、审计 |

## 插件管理器

### 管理器实现

```python
from typing import List, Dict
import importlib.util
from pathlib import Path

class PluginManager:
    """插件管理器

    负责插件的加载、卸载和生命周期管理。
    """

    def __init__(self, event_bus: EventBus):
        """初始化插件管理器

        Args:
            event_bus: 事件总线
        """
        self.event_bus = event_bus
        self.plugins: List[Plugin] = []
        self.hooks: List[PluginHooks] = []
        self.tools: Dict[str, Tool] = {}
        self._context: Optional[PluginContext] = None

    async def load_plugins(self, config: dict) -> None:
        """加载配置中的插件

        Args:
            config: 插件配置列表
        """
        for plugin_spec in config.get("plugins", []):
            if not plugin_spec.get("enabled", True):
                continue

            plugin = await self._load_plugin(plugin_spec)
            if plugin:
                await self._initialize_plugin(plugin)

    async def _load_plugin(self, plugin_spec: dict) -> Optional[Plugin]:
        """加载单个插件

        Args:
            plugin_spec: 插件规范 {path: str, enabled: bool}

        Returns:
            插件实例或 None
        """
        plugin_path = Path(plugin_spec["path"]).expanduser()

        if not plugin_path.exists():
            print(f"Plugin not found: {plugin_path}")
            return None

        # 动态加载插件模块
        spec = importlib.util.spec_from_file_location(
            plugin_path.stem,
            plugin_path
        )
        if spec is None or spec.loader is None:
            return None

        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)

        # 查找插件类
        for attr_name in dir(module):
            attr = getattr(module, attr_name)
            if (isinstance(attr, type) and
                issubclass(attr, Plugin) and
                attr != Plugin):
                return attr()

        return None

    async def _initialize_plugin(self, plugin: Plugin) -> None:
        """初始化插件

        Args:
            plugin: 插件实例
        """
        self.plugins.append(plugin)

        # 调用 on_load
        await plugin.on_load(self._create_context())

        # 注册工具
        for name, tool in plugin.register_tools().items():
            self.tools[name] = tool

        # 注册钩子
        hooks = plugin.register_hooks()
        if hooks:
            self.hooks.append(hooks)

    def set_context(self, context: PluginContext) -> None:
        """设置插件上下文

        Args:
            context: 插件上下文
        """
        self._context = context

    def _create_context(self) -> PluginContext:
        """创建插件上下文"""
        if self._context:
            return self._context

        # 默认上下文
        return PluginContext(
            client=GeneCodeClient(),
            project=ProjectInfo(
                name="",
                path="",
                description=None
            ),
            directory="",
            worktree="",
            server_url=""
        )

    async def trigger_hook(
        self,
        hook_name: str,
        *args,
        **kwargs
    ) -> None:
        """触发所有插件的钩子

        Args:
            hook_name: 钩子名称
            *args: 位置参数
            **kwargs: 关键字参数
        """
        for hooks in self.hooks:
            hook = getattr(hooks, hook_name, None)
            if hook:
                try:
                    await hook(*args, **kwargs)
                except Exception as e:
                    print(f"Hook {hook_name} error: {e}")

    def get_tools(self) -> Dict[str, Tool]:
        """获取所有注册的工具

        Returns:
            工具名称到工具实例的映射
        """
        return self.tools.copy()

    async def unload_all(self) -> None:
        """卸载所有插件"""
        for plugin in self.plugins:
            await plugin.on_unload()

        self.plugins.clear()
        self.tools.clear()
        self.hooks.clear()
```

## 工具装饰器

```python
from typing import Callable, Dict, Any

def tool(config: Dict[str, Any]):
    """工具装饰器工厂

    简化工具创建的装饰器。

    Args:
        config: 工具配置
            - name: 工具名称
            - description: 工具描述
            - parameters: 参数类型定义
            - execute: 执行函数

    Returns:
        工具类

    Example:
        @tool({
            "name": "greet",
            "description": "Greet someone",
            "parameters": {"name": str},
            "execute": lambda args, ctx: f"Hello, {args['name']}!"
        })
        class GreetTool(Tool):
            pass
    """
    class DecoratedTool(Tool):
        def __init__(self):
            self._execute_fn = config["execute"]

        @property
        def name(self) -> str:
            return config["name"]

        @property
        def description(self) -> str:
            return config["description"]

        @property
        def input_schema(self) -> type[ToolInput]:
            return create_input_schema(config.get("parameters", {}))

        async def execute(
            self,
            input: ToolInput,
            context: ToolContext
        ) -> ToolOutput:
            result = await self._execute_fn(
                input.dict(),
                context
            )
            return ToolOutput(success=True, data=result)

    return DecoratedTool
```

## 插件配置

```yaml
# ~/.config/genecode/plugins.yaml

plugins:
  - name: "hello"
    path: "~/.genecode/plugins/hello_plugin.py"
    enabled: true

  - name: "git-helper"
    path: "~/.genecode/plugins/git_plugin.py"
    enabled: true
```

## 示例插件

### Hello World 插件

```python
# ~/.genecode/plugins/hello_plugin.py
from genecode.plugin import Plugin, PluginContext, tool
from genecode.plugin.hooks import PluginHooks

class HelloPlugin(Plugin):
    """简单的 Hello World 插件"""

    name = "hello"
    version = "1.0.0"
    description = "Hello World 示例插件"

    async def on_load(self, context: PluginContext):
        print(f"Loading {self.name} plugin in {context['directory']}")

    async def on_unload(self):
        print(f"Unloading {self.name} plugin")

    def register_tools(self):
        return {
            "hello": tool({
                "name": "hello",
                "description": "Say hello",
                "parameters": {"name": str},
                "execute": self._hello
            })
        }

    async def _hello(self, args: dict, context: dict) -> str:
        return f"Hello, {args['name']}!"

    def register_hooks(self):
        return HelloHooks()

class HelloHooks(PluginHooks):
    """Hello 插件的钩子"""

    async def on_tool_execute_before(
        self,
        tool: str,
        args: dict,
        context: dict
    ):
        if tool == "hello":
            print(f"About to say hello to {args.get('name')}")
```

### Git 助手插件

```python
# ~/.genecode/plugins/git_plugin.py
from genecode.plugin import Plugin, tool

class GitPlugin(Plugin):
    """Git 助手插件"""

    name = "git-helper"
    version = "1.0.0"
    description = "Git 操作辅助工具"

    def register_tools(self):
        return {
            "git_status": tool({
                "name": "git_status",
                "description": "Show git status",
                "parameters": {},
                "execute": self._git_status
            }),
            "git_diff": tool({
                "name": "git_diff",
                "description": "Show git diff",
                "parameters": {"file": str},
                "execute": self._git_diff
            })
        }

    async def _git_status(self, args: dict, context: dict) -> str:
        # 实现 git status
        return "Git status..."

    async def _git_diff(self, args: dict, context: dict) -> str:
        # 实现 git diff
        return f"Git diff for {args['file']}..."
```

## 实施步骤

### Sprint 1: 插件基础 ✅
- [x] 插件基类定义
- [x] 插件上下文
- [x] 工具基类

### Sprint 2: 钩子系统 ✅
- [x] 钩子接口定义
- [x] 基础钩子实现
- [x] 钩子触发机制

### Sprint 3: 插件管理器 ✅
- [x] 插件加载逻辑
- [x] 动态导入
- [x] 生命周期管理

### Sprint 4: 工具注册 ✅
- [x] 工具注册流程
- [x] 工具装饰器
- [x] 工具发现

### Sprint 5: 配置集成 ✅
- [x] 插件配置加载
- [x] 启用/禁用控制
- [x] 配置验证

### Sprint 6: 示例与测试 ✅
- [x] Hello World 插件
- [x] Git 助手插件
- [x] 单元测试 (39个测试全部通过)

## 验收标准

- [x] 可以加载和卸载插件
- [x] 插件可以注册工具
- [x] 钩子正常触发
- [x] 插件配置正确解析
- [x] 示例插件正常工作
- [x] 插件错误不影响系统

## 完成时间

**完成日期**: 2025-02-02

## 测试结果

```
39 passed, 1 warning in 0.66s

插件系统模块覆盖率:
- plugin/__init__.py: 100%
- plugin/base.py: 90%
- plugin/context.py: 100%
- plugin/hooks.py: 87%
- plugin/manager.py: 68%
- plugin/tool.py: 93%
```

## 依赖

- Phase 2 服务器与多代理
- Phase 3 ACP 协议
- importlib（标准库）

## 后续阶段入口

完成后进入 **Phase 6: 高级功能集成**
