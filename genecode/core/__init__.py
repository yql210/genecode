"""
============================================================
GeneCode - 核心模块
============================================================

本目录包含 GeneCode 的所有核心组件。

【子模块】
    - agent/: 代理系统
    - llm/: LLM 集成
    - tool/: 工具系统
    - graph/: LangGraph 工作流（Phase 3）
"""

from .agent import Agent, AgentFactory, AgentConfig, BuildAgent, AgentState
from .llm import LLMessage, Chunk, LLMProvider, LLMProviderFactory
from .tool import Tool, ToolContext, ToolOutput, get_tool_registry
from .exceptions import GeneCodeException
from .debug import ExecutionTrace, format_trace_debug, LoopDetector

__all__ = [
    # Agent
    "Agent",
    "AgentFactory",
    "AgentConfig",
    "BuildAgent",
    "AgentState",
    # LLM
    "LLMessage",
    "Chunk",
    "LLMProvider",
    "LLMProviderFactory",
    # Tool
    "Tool",
    "ToolContext",
    "ToolOutput",
    "get_tool_registry",
    # Exceptions
    "GeneCodeException",
    # Debug
    "ExecutionTrace",
    "format_trace_debug",
    "LoopDetector",
]
