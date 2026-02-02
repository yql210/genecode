"""
============================================================
示例插件 (Example Plugins)
============================================================

【模块说明】
    GeneCode 插件系统示例插件

【插件列表】
    - HelloPlugin: 简单的 Hello World 示例
    - GitPlugin: Git 操作辅助工具示例

【使用方式】
    # 在配置文件中添加
    plugins:
      - name: "hello"
        path: "/path/to/examples/plugins/hello_plugin.py"
        enabled: true
"""

from .hello_plugin import HelloPlugin
from .git_plugin import GitPlugin

__all__ = ["HelloPlugin", "GitPlugin"]
