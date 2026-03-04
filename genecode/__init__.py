"""
============================================================
GeneCode - 企业级 AI 编程代理平台
============================================================

【项目简介】
    GeneCode 是一个企业级的 AI 编程代理平台。

    提供与提供商无关的 LLM 集成、多代理架构以及用于软件开发自动化的综合工具系统。

【主要特性】
    - ✅ 多 LLM 提供商支持
    - ✅ 可扩展的工具系统
    - ✅ 多代理架构
    - ✅ 完善的权限控制
    - ✅ 教培性质的代码

【技术栈】
    - Python 3.11+
    - LangChain / LangGraph
    - Pydantic
    - Typer (CLI)
    - Rich (终端美化)

【许可证】
    MIT License

【文档】
    - 设计文档: docs/plans/
    - API 文档: docs/api/
"""

__version__ = "0.1.0"

from genecode.config import get_config, Config
from genecode.session import get_session_manager, Session, Message
from genecode.permission import PermissionEngine, PermissionAction
from genecode.core import (
    Agent,
    AgentFactory,
    BuildAgent,
    AgentConfig,
    LLMessage,
    Chunk,
    Tool,
    ToolContext,
    ToolOutput,
    get_tool_registry,
)

__all__ = [
    # Config
    "Config",
    "get_config",
    # Session
    "Session",
    "Message",
    "get_session_manager",
    # Permission
    "PermissionEngine",
    "PermissionAction",
    # Agent
    "Agent",
    "AgentFactory",
    "BuildAgent",
    "AgentConfig",
    # LLM
    "LLMessage",
    "Chunk",
    # Tool
    "Tool",
    "ToolContext",
    "ToolOutput",
    "get_tool_registry",
]

# ============================================================
# 工具自动注册 (Tool Auto-Registration)
# ============================================================
# 【技术点】延迟导入 (Lazy Import)
# 在模块完全初始化后导入工具，避免循环依赖
# 这样确保当 genecode 包被导入时，所有核心工具都已注册
#
# 【设计决策】为什么在这里导入而不是在 __init__.py 中
# 原因 1: 避免循环导入 - tool 模块依赖基类，工具也依赖基类
# 原因 2: 统一入口 - 所有导入 genecode 的地方都会自动注册工具
# 原因 3: 可预测性 - 工具在顶层导入后立即可用
from genecode.core.tool.tools import ReadTool, WriteTool, BashTool, GlobTool, GrepTool
