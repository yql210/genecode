"""
============================================================
ACP 工具适配器
============================================================

【模块说明】
    将 GeneCode 工具转换为 ACP 协议格式

【设计模式】
    - 适配器模式: Tool → ACP Tool 的转换
    - 工厂模式: 根据工具类型创建适配器

【技术点】
    - JSON Schema 生成: 输入模式转换
    - 类型映射: 工具分类

【相关文件】
    - 工具系统: genecode/core/tool/__init__.py
    - ACP 类型: genecode/acp/types.py
"""

from typing import Dict, Any, List
import logging

from genecode.core.tool import Tool
from genecode.acp.types import ToolKind, to_tool_kind


# ============================================================
# 日志配置 (Logging)
# ============================================================

logger = logging.getLogger(__name__)


# ============================================================
# ACP 工具适配器 (Tool Adapter)
# ============================================================

class ACPToolAdapter:
    """ACP 工具适配器

    【设计模式】适配器模式 (Adapter Pattern)
        将 GeneCode Tool 转换为 ACP 工具格式

    【用途】提供工具信息的 ACP 标准化表示

    Examples:
        >>> tool = get_tool_registry().get_tool("read")
        >>> acp_tool = ACPToolAdapter.to_acp_tool(tool)
        >>> print(acp_tool["kind"])  # "read"
    """

    @staticmethod
    def to_acp_tool(tool: Tool) -> Dict[str, Any]:
        """转换为 ACP 工具格式

        【执行流程】
        ╔════════════════════════════════════════════════════════════╗
        ║ 输入: Tool 对象                                            ║
        ╠════════════════════════════════════════════════════════════╣
        ║ Step 1: 提取基本信息                                      ║
        ║   → name, description                                     ║
        ╠════════════════════════════════════════════════════════════╣
        ║ Step 2: 确定工具类型                                      ║
        ║   → kind = to_tool_kind(tool.name)                       ║
        ╠════════════════════════════════════════════════════════════╣
        ║ Step 3: 生成输入模式                                      ║
        ║   → input_schema = tool.input_schema.model_json_schema()  ║
        ╠════════════════════════════════════════════════════════════╣
        ║ Step 4: 构建 ACP 工具对象                                ║
        ║   → return {name, description, kind, input_schema}       ║
        ╚════════════════════════════════════════════════════════════╝

        【技术点】JSON Schema 生成
            Pydantic 的 model_json_schema() 方法自动生成符合 JSON Schema 标准的输入模式
            客户端可以使用此模式进行参数验证和 UI 生成

        Args:
            tool: GeneCode 工具对象

        Returns:
            ACP 工具格式字典，包含 name, description, kind, input_schema, permission_required

        Examples:
            >>> from genecode.core.tool import get_tool_registry
            >>> tool = get_tool_registry().get_tool("read")
            >>> acp_tool = ACPToolAdapter.to_acp_tool(tool)
            >>> print(acp_tool["kind"])  # "read"
            >>> print(acp_tool["input_schema"]["type"])  # "object"

        See Also:
            - to_tool_kind: 工具类型映射函数
            - Tool: GeneCode 工具基类
        """
        return {
            "name": tool.name,
            "description": tool.description,
            "kind": to_tool_kind(tool.name).value,
            "input_schema": tool.input_schema.model_json_schema(),
            "permission_required": tool.permission_required
        }

    @staticmethod
    def to_acp_tool_call(
        tool_name: str,
        arguments: Dict[str, Any]
    ) -> Dict[str, Any]:
        """转换为 ACP 工具调用格式

        【技术点】工具调用封装
            将工具名称和参数封装为 ACP 标准格式，用于事件通知

        Args:
            tool_name: 工具名称
            arguments: 工具参数

        Returns:
            ACP 工具调用格式字典，包含 tool, kind, arguments

        Examples:
            >>> call = ACPToolAdapter.to_acp_tool_call(
            ...     "read",
            ...     {"file_path": "/path/to/file.txt"}
            ... )
            >>> print(call["tool"])  # "read"
            >>> print(call["kind"])  # "read"
        """
        return {
            "tool": tool_name,
            "kind": to_tool_kind(tool_name).value,
            "arguments": arguments
        }

    @staticmethod
    def to_acp_tool_result(
        tool_name: str,
        result: Any,
        success: bool = True,
        error: Any = None
    ) -> Dict[str, Any]:
        """转换为 ACP 工具结果格式

        【技术点】结果状态标记
            使用 success 标志指示工具执行是否成功，失败时包含错误信息

        Args:
            tool_name: 工具名称
            result: 执行结果
            success: 是否成功
            error: 错误信息

        Returns:
            ACP 工具结果格式字典，包含 tool, kind, result, success, error

        Examples:
            >>> result = ACPToolAdapter.to_acp_tool_result(
            ...     "read",
            ...     "File content here",
            ...     success=True
            ... )
            >>> print(result["success"])  # True
            >>> print(result["result"])  # "File content here"
        """
        return {
            "tool": tool_name,
            "kind": to_tool_kind(tool_name).value,
            "result": result,
            "success": success,
            "error": error
        }


# ============================================================
# ACP 工具列表生成器 (Tool List Generator)
# ============================================================

def get_acp_tools() -> List[Dict[str, Any]]:
    """获取所有工具的 ACP 格式列表

    【执行流程】
    ╔════════════════════════════════════════════════════════════╗
    ║ Step 1: 获取工具注册表 (单例)                            ║
    ║   → registry = get_tool_registry()                        ║
    ╠════════════════════════════════════════════════════════════╣
    ║ Step 2: 遍历所有已注册工具                               ║
    ║   → for tool_name in registry.list_tools()                ║
    ╠════════════════════════════════════════════════════════════╣
    ║ Step 3: 转换为 ACP 格式                                   ║
    ║   → tools.append(ACPToolAdapter.to_acp_tool(tool))        ║
    ╠════════════════════════════════════════════════════════════╣
    ║ Step 4: 返回 ACP 工具列表                                 ║
    ║   → return tools                                          ║
    ╚════════════════════════════════════════════════════════════╝

    【用途】为 ACP 协议提供可用工具列表

    【技术点】延迟导入
        在函数内部导入 get_tool_registry，避免循环导入

    Returns:
        ACP 工具格式列表，每个工具包含 name, description, kind, input_schema, permission_required

    Examples:
        >>> tools = get_acp_tools()
        >>> for tool in tools:
        ...     print(f"{tool['name']}: {tool['kind']}")
        read: read
        write: write
        bash: execute

    See Also:
        - ACPToolAdapter: 工具适配器类
        - get_tool_registry: 工具注册表获取函数
    """
    from genecode.core.tool import get_tool_registry

    registry = get_tool_registry()
    tools = []

    for tool_name in registry.list_tools():
        tool = registry.get(tool_name)
        if tool is not None:
            tools.append(ACPToolAdapter.to_acp_tool(tool))

    return tools
