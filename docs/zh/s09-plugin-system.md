# s09: 插件系统 (Plugin System)

`s01 > s02 > s03 > s04 > s05 > s06 > s07 > s08 > [ s09 ] s10 > s11 > s12`

> *"扩展功能不需要修改核心代码"* -- 用钩子和插件，功能即插即用。

## 问题

每次添加新功能都要改核心代码：添加新工具要改 agent，添加新事件要改 event。代码越来越臃肿，维护越来越难。

关键洞察: **开闭原则**。对扩展开放，对修改关闭。用插件架构实现功能扩展。

## 解决方案

```
+----------------+     +----------------+
| PluginManager  | --> | Plugins        |
|                |     |                |
| load_plugins() |     | HelloPlugin    |
| trigger_hook() |     | GitPlugin      |
| get_tools()    |     | ...            |
+----------------+     +----------------+
        |
        v
+----------------+
| Hooks          |
|                |
| on_load        |
| on_event       |
| on_tool_exec   |
+----------------+
```

插件系统：生命周期钩子 + 工具注册 + 事件监听。

## 工作原理

### 1. 插件基类

```python
# genecode/plugin/base.py

class Plugin(ABC):
    """插件基类

    【设计模式】模板方法模式
        定义插件生命周期钩子
    """

    @property
    @abstractmethod
    def name(self) -> str:
        """插件名称"""
        pass

    @property
    def version(self) -> str:
        """插件版本"""
        return "1.0.0"

    async def on_load(self, context: PluginContext) -> None:
        """插件加载时调用"""
        pass

    async def on_unload(self) -> None:
        """插件卸载时调用"""
        pass

    def get_tools(self) -> List[Tool]:
        """返回插件提供的工具"""
        return []
```

### 2. 钩子系统

```python
# genecode/plugin/hooks.py

class PluginHooks:
    """插件钩子接口"""

    async def on_event(self, event: Event) -> None:
        """事件钩子"""
        pass

    async def on_message(self, message: Message) -> None:
        """消息钩子"""
        pass

    async def on_tool_execute_before(self, tool_name: str, args: Dict) -> None:
        """工具执行前钩子"""
        pass

    async def on_tool_execute_after(self, tool_name: str, result: Any) -> None:
        """工具执行后钩子"""
        pass

    async def on_permission_request(self, request: PermissionRequest) -> PermissionResponse:
        """权限请求钩子"""
        pass
```

### 3. 插件管理器

```python
# genecode/plugin/manager.py

class PluginManager:
    """插件管理器

    【设计模式】单例模式 + 观察者模式
    """

    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._plugins = {}
            cls._instance._tools = {}
        return cls._instance

    async def load_plugins(self, config: Dict) -> None:
        """加载配置中的插件"""
        for plugin_config in config.get("plugins", []):
            await self._load_plugin(plugin_config)

    async def _load_plugin(self, config: Dict) -> None:
        """动态加载插件"""
        module_path = config["module"]
        class_name = config.get("class", "Plugin")

        # 动态导入
        import importlib
        module = importlib.import_module(module_path)
        plugin_class = getattr(module, class_name)

        # 实例化并初始化
        plugin = plugin_class()
        context = PluginContext(...)
        await plugin.on_load(context)

        # 注册
        self._plugins[plugin.name] = plugin
        for tool in plugin.get_tools():
            self._tools[tool.name] = tool

    async def trigger_hook(self, hook_name: str, *args, **kwargs) -> None:
        """触发所有插件的钩子"""
        for plugin in self._plugins.values():
            hook = getattr(plugin, hook_name, None)
            if hook and callable(hook):
                try:
                    await hook(*args, **kwargs)
                except Exception as e:
                    logger.error(f"插件 {plugin.name} 钩子 {hook_name} 失败: {e}")

    def get_tools(self) -> List[Tool]:
        """获取所有插件工具"""
        return list(self._tools.values())

def get_plugin_manager() -> PluginManager:
    """获取插件管理器单例"""
    return PluginManager()
```

### 4. 创建简单插件

```python
# examples/plugins/hello_plugin.py

from genecode.plugin import Plugin, Tool, tool

class HelloPlugin(Plugin):
    """Hello 示例插件"""

    name = "hello"
    version = "1.0.0"

    async def on_load(self, context):
        print(f"Hello 插件已加载！项目: {context.project.name}")

    def get_tools(self):
        return [HelloTool()]

class HelloTool(Tool):
    """问候工具"""

    name = "hello"
    description = "发送问候"

    async def execute(self, input, context):
        return ToolOutput(data=f"你好, {input.name}!")

# 或使用装饰器
@tool(name="greet", description="问候")
async def greet(name: str) -> str:
    return f"你好, {name}!"
```

### 5. 插件配置

```yaml
# ~/.config/genecode/plugins.yaml
plugins:
  - module: "examples.plugins.hello_plugin"
    class: "HelloPlugin"
    enabled: true
```

## 相对 s08 的变更

| 组件 | 之前 (s08) | 之后 (s09) |
|------|------------|------------|
| 扩展方式 | 修改代码 | 插件扩展 |
| 工具注册 | 硬编码 | 插件提供 |
| 事件处理 | 无 | 钩子系统 |
| 生命周期 | 无 | on_load/on_unload |

## 试一试

```bash
cd genecode

# 测试插件系统
pytest tests/plugin/ -v

# 手动测试
python -c "
import asyncio
from genecode.plugin import get_plugin_manager

async def test():
    manager = get_plugin_manager()
    config = {'plugins': [{'module': 'examples.plugins.hello_plugin', 'class': 'HelloPlugin'}]}
    await manager.load_plugins(config)
    print(f'已加载插件: {list(manager._plugins.keys())}')
    print(f'可用工具: {[t.name for t in manager.get_tools()]}')

asyncio.run(test())
"
```

## 常见陷阱

### 陷阱 1: 插件错误影响系统

```python
# PluginManager 中的错误隔离
async def trigger_hook(self, hook_name: str, *args, **kwargs):
    for plugin in self._plugins.values():
        try:
            await getattr(plugin, hook_name)(*args, **kwargs)
        except Exception as e:
            logger.error(f"插件错误: {e}")  # 捕获但不崩溃
            # 继续执行其他插件
```

**问题**: 插件异常可能导致系统崩溃
**解决**: 每个插件钩子调用都包在 try-except 中

### 陷阱 2: 循环依赖

```python
# 错误示例
# plugin.py 导入 manager.py
# manager.py 导入 plugin.py
```

**问题**: 循环导入导致错误
**解决**: 使用延迟导入或依赖注入

### 陷阱 3: 忘记异步

```python
# 错误示例
async def on_load(self, context):
    time.sleep(1)  # 阻塞！

# 正确示例
async def on_load(self, context):
    await asyncio.sleep(1)  # 非阻塞
```

**问题**: 阻塞调用影响整个系统
**解决**: 插件钩子必须使用异步操作
