"""
============================================================
Hello World 示例插件
============================================================

【模块说明】
    简单的 Hello World 示例插件，演示插件基本结构

【功能】
    - 提供 hello 工具：向指定的人打招呼
    - 演示钩子系统：在工具执行前后打印日志

【使用方式】
    # 在 ~/.config/genecode/plugins.yaml 中配置
    plugins:
      - name: "hello"
        path: "/path/to/examples/plugins/hello_plugin.py"
        enabled: true

【相关文件】
    - genecode/plugin/base.py: Plugin 基类
    - genecode/plugin/hooks.py: PluginHooks 钩子接口
    - genecode/plugin/tool.py: Tool 工具基类和装饰器
"""

from genecode.plugin import (
    Plugin,
    PluginContext,
    PluginHooks,
    ToolContext,
    tool,
)


# ============================================================
# Hello 插件钩子
# ============================================================

class HelloHooks(PluginHooks):
    """Hello 插件的钩子处理器

    【设计模式】观察者模式
        观察 Hello 工具的执行事件

    【功能】
        - 在 hello 工具执行前打印提示
        - 在 hello 工具执行后打印结果
    """

    async def on_tool_execute_before(
        self,
        tool: str,
        args: dict,
        context: ToolContext
    ) -> None:
        """工具执行前钩子

        【功能】
            当 hello 工具即将执行时打印提示信息

        Args:
            tool: 工具名称
            args: 工具参数
            context: 工具上下文
        """
        if tool == "hello":
            name = args.get("name", "匿名")
            print(f"[HelloPlugin] 即即将向 {name} 打招呼...")

    async def on_tool_execute_after(
        self,
        tool: str,
        result: any,
        context: ToolContext
    ) -> None:
        """工具执行后钩子

        【功能】
            当 hello 工具执行完成后打印结果

        Args:
            tool: 工具名称
            result: 工具执行结果
            context: 工具上下文
        """
        if tool == "hello" and hasattr(result, 'success') and result.success:
            print(f"[HelloPlugin] 打招呼成功: {result.data}")


# ============================================================
# Hello 插件类
# ============================================================

class HelloPlugin(Plugin):
    """Hello World 示例插件

    【功能说明】
        这是一个简单的示例插件，演示：
        1. 插件基本结构
        2. 工具注册
        3. 钩子注册
        4. 生命周期管理

    【插件元数据】
        name: "hello"
        version: "1.0.0"
        description: "Hello World 示例插件"
    """

    # ============================================================
    # 插件元数据
    # ============================================================

    name = "hello"
    """插件名称"""

    version = "1.0.0"
    """插件版本"""

    description = "Hello World 示例插件"
    """插件描述"""

    # ============================================================
    # 生命周期方法
    # ============================================================

    async def on_load(self, context: PluginContext) -> None:
        """插件加载时调用

        【功能】
            打印加载信息，保存工作目录

        Args:
            context: 插件上下文
        """
        self.work_dir = context['directory']
        print(f"[HelloPlugin] 已加载到: {self.work_dir}")

    async def on_unload(self) -> None:
        """插件卸载时调用

        【功能】
            打印卸载信息
        """
        print(f"[HelloPlugin] 已卸载")

    # ============================================================
    # 工具注册
    # ============================================================

    def register_tools(self):
        """注册工具

        【功能】
            返回插件提供的工具字典

        【工具说明】
            hello 工具：向指定的人打招呼

        Returns:
            工具字典
        """
        # 使用装饰器创建工具类
        @tool({
            "name": "hello",
            "description": "向指定的人打招呼",
            "parameters": {
                "name": str,      # 要打招呼的人名
                "times": int,     # 打招呼次数
            },
            "execute": self._hello
        })
        class HelloToolClass:
            pass

        return {
            "hello": HelloToolClass()
        }

    async def _hello(self, args: dict, context: ToolContext) -> str:
        """Hello 工具的执行函数

        【功能】
            生成打招呼的消息

        Args:
            args: 工具参数，包含:
                - name: 要打招呼的人名
                - times: 打招呼次数
            context: 工具上下文

        Returns:
            打招呼的消息字符串

        Examples:
            >>> _hello({"name": "Alice", "times": 3}, ctx)
            'Hello, Alice! Hello, Alice! Hello, Alice! '
        """
        name = args.get("name", "世界")
        times = args.get("times", 1)

        message = f"Hello, {name}! " * times
        return message.strip()

    # ============================================================
    # 钩子注册
    # ============================================================

    def register_hooks(self):
        """注册钩子

        【功能】
            返回插件的钩子处理器

        Returns:
            HelloHooks 实例
        """
        return HelloHooks()
