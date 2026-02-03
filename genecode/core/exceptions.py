"""
============================================================
GeneCode - 异常定义
============================================================

【异常层级】
    GeneCodeException
    ├── AgentError
    │   ├── AgentNotFoundError
    │   └── AgentExecutionError
    ├── ToolError
    │   ├── ToolNotFoundError
    │   ├── ToolExecutionError
    │   └── ToolValidationError
    ├── PermissionError
    │   ├── PermissionDeniedError
    │   ├── PermissionTimeoutError
    │   └── PermissionAskError
    ├── SessionError
    │   ├── SessionNotFoundError
    │   └── SessionExpiredError
    ├── LLMError
    │   ├── LLMTimeoutError
    │   ├── LLMRateLimitError
    │   └── LLMInvalidResponseError
    └── ConfigError
        ├── ConfigNotFoundError
        └── ConfigValidationError

【使用示例】
    >>> from genecode.core.exceptions import ToolNotFoundError
    >>> raise ToolNotFoundError("read")
"""

from typing import Any, Dict, Optional


# ============================================================
# 基础异常类
# ============================================================

class GeneCodeException(Exception):
    """GeneCode 基础异常

    【技术点】异常链 (Exception Chaining)
        使用 raise ... from ... 保留原始异常信息

    Attributes:
        message: 错误消息
        details: 详细信息字典
        original_error: 原始异常对象
    """

    def __init__(
        self,
        message: str,
        details: Optional[Dict[str, Any]] = None,
        original_error: Optional[Exception] = None
    ):
        self.message = message
        self.details = details or {}
        self.original_error = original_error
        super().__init__(self.message)

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典（用于 API 响应）

        Returns:
            包含错误类型、消息和详细信息的字典
        """
        return {
            "error_type": self.__class__.__name__,
            "message": self.message,
            "details": self.details
        }

    def __str__(self) -> str:
        """友好的字符串表示"""
        return self.message


# ============================================================
# Agent 相关异常
# ============================================================

class AgentError(GeneCodeException):
    """Agent 异常基类"""
    pass


class AgentNotFoundError(AgentError):
    """Agent 未找到异常

    使用示例:
        >>> raise AgentNotFoundError(
        ...     agent_name="unknown",
        ...     available_agents=["build", "plan", "explore"]
        ... )
    """

    def __init__(
        self,
        agent_name: str,
        available_agents: Optional[list] = None
    ):
        super().__init__(
            message=f"Agent 未找到: {agent_name}",
            details={
                "agent_name": agent_name,
                "available_agents": available_agents or []
            }
        )


class AgentExecutionError(AgentError):
    """Agent 执行异常

    使用示例:
        >>> try:
        ...     await agent.run(...)
        ... except Exception as e:
        ...     raise AgentExecutionError(
        ...         agent_name="build",
        ...         session_id="abc-123",
        ...         original_error=e
        ...     ) from e
    """

    def __init__(
        self,
        agent_name: str,
        session_id: str,
        reason: str = "执行失败",
        original_error: Optional[Exception] = None
    ):
        super().__init__(
            message=f"Agent 执行失败: {agent_name}",
            details={
                "agent_name": agent_name,
                "session_id": session_id,
                "reason": reason
            },
            original_error=original_error
        )


# ============================================================
# Tool 相关异常
# ============================================================

class ToolError(GeneCodeException):
    """Tool 异常基类"""
    pass


class ToolNotFoundError(ToolError):
    """Tool 未找到异常

    使用示例:
        >>> raise ToolNotFoundError("read", ["bash", "grep", "glob"])
    """

    def __init__(
        self,
        tool_name: str,
        available_tools: Optional[list] = None
    ):
        super().__init__(
            message=f"Tool 未找到: {tool_name}",
            details={
                "tool_name": tool_name,
                "available_tools": available_tools or []
            }
        )


class ToolExecutionError(ToolError):
    """Tool 执行异常

    使用示例:
        >>> raise ToolExecutionError(
        ...     tool_name="read",
        ...     file_path="/path/to/file.txt",
        ...     reason="文件不存在"
        ... )
    """

    def __init__(
        self,
        tool_name: str,
        reason: str,
        details: Optional[Dict[str, Any]] = None
    ):
        merged_details = {
            "tool_name": tool_name,
            "reason": reason
        }
        if details:
            merged_details.update(details)

        super().__init__(
            message=f"Tool 执行失败: {tool_name} - {reason}",
            details=merged_details
        )


class ToolValidationError(ToolError):
    """Tool 输入验证异常

    使用示例:
        >>> raise ToolValidationError(
        ...     tool_name="read",
        ...     field="file_path",
        ...     error="不能为空"
        ... )
    """

    def __init__(
        self,
        tool_name: str,
        validation_errors: Dict[str, str]
    ):
        super().__init__(
            message=f"Tool 输入验证失败: {tool_name}",
            details={
                "tool_name": tool_name,
                "errors": validation_errors
            }
        )


# ============================================================
# Permission 相关异常
# ============================================================

class PermissionError(GeneCodeException):
    """权限异常基类"""
    pass


class PermissionDeniedError(PermissionError):
    """权限拒绝异常

    使用示例:
        >>> raise PermissionDeniedError(
        ...     tool="bash",
        ...     operation="rm -rf /",
        ...     reason="危险命令，需要用户确认"
        ... )
    """

    def __init__(
        self,
        tool: str,
        operation: str,
        reason: str = "权限不足"
    ):
        super().__init__(
            message=f"权限拒绝: {tool}",
            details={
                "tool": tool,
                "operation": operation,
                "reason": reason
            }
        )


class PermissionAskError(PermissionError):
    """权限询问异常（需要用户批准）

    使用示例:
        >>> raise PermissionAskError(
        ...     tool="bash",
        ...     operation="npm install",
        ...     prompt="即将执行命令，是否继续？"
        ... )
    """

    def __init__(
        self,
        tool: str,
        operation: str,
        prompt: str
    ):
        super().__init__(
            message=f"需要批准: {tool}",
            details={
                "tool": tool,
                "operation": operation,
                "prompt": prompt
            }
        )


# ============================================================
# Session 相关异常
# ============================================================

class SessionError(GeneCodeException):
    """Session 异常基类"""
    pass


class SessionNotFoundError(SessionError):
    """Session 未找到异常

    使用示例:
        >>> raise SessionNotFoundError("abc-123")
    """

    def __init__(self, session_id: str):
        super().__init__(
            message=f"Session 未找到: {session_id}",
            details={"session_id": session_id}
        )


# ============================================================
# LLM 相关异常
# ============================================================

class LLMError(GeneCodeException):
    """LLM 异常基类"""
    pass


class LLMTimeoutError(LLMError):
    """LLM 超时异常

    使用示例:
        >>> raise LLMTimeoutError(
        ...     provider="anthropic",
        ...     timeout_seconds=60
        ... )
    """

    def __init__(
        self,
        provider: str,
        timeout_seconds: float
    ):
        super().__init__(
            message=f"LLM 请求超时: {provider}",
            details={
                "provider": provider,
                "timeout": timeout_seconds
            }
        )


class LLMRateLimitError(LLMError):
    """LLM 速率限制异常

    使用示例:
        >>> try:
        ...     await client.messages.create(...)
        ... except anthropic.RateLimitError as e:
        ...     raise LLMRateLimitError(
        ...         provider="anthropic",
        ...         retry_after=60,
        ...         original_error=e
        ...     ) from e
    """

    def __init__(
        self,
        provider: str,
        retry_after: Optional[int] = None,
        original_error: Optional[Exception] = None
    ):
        message = f"LLM 速率限制: {provider}"
        if retry_after:
            message += f"，{retry_after}秒后重试"

        details = {"provider": provider}
        if retry_after is not None:
            details["retry_after"] = retry_after

        super().__init__(
            message=message,
            details=details,
            original_error=original_error
        )


class LLMInvalidResponseError(LLMError):
    """LLM 响应格式错误

    使用示例:
        >>> raise LLMInvalidResponseError(
        ...     provider="anthropic",
        ...     reason="响应缺少必需字段"
        ... )
    """

    def __init__(
        self,
        provider: str,
        reason: str
    ):
        super().__init__(
            message=f"LLM 响应格式错误: {provider}",
            details={
                "provider": provider,
                "reason": reason
            }
        )


# ============================================================
# Config 相关异常
# ============================================================

class ConfigError(GeneCodeException):
    """配置异常基类"""
    pass


class ConfigNotFoundError(ConfigError):
    """配置文件未找到异常"""

    def __init__(self, config_path: str):
        super().__init__(
            message=f"配置文件未找到: {config_path}",
            details={"config_path": config_path}
        )


class ConfigValidationError(ConfigError):
    """配置验证失败异常"""

    def __init__(self, config_path: str, errors: Dict[str, str]):
        super().__init__(
            message=f"配置验证失败: {config_path}",
            details={
                "config_path": config_path,
                "errors": errors
            }
        )


# ============================================================
# 导出所有异常类
# ============================================================

__all__ = [
    # 基础
    "GeneCodeException",

    # Agent
    "AgentError",
    "AgentNotFoundError",
    "AgentExecutionError",

    # Tool
    "ToolError",
    "ToolNotFoundError",
    "ToolExecutionError",
    "ToolValidationError",

    # Permission
    "PermissionError",
    "PermissionDeniedError",
    "PermissionAskError",

    # Session
    "SessionError",
    "SessionNotFoundError",

    # LLM
    "LLMError",
    "LLMTimeoutError",
    "LLMRateLimitError",
    "LLMInvalidResponseError",

    # Config
    "ConfigError",
    "ConfigNotFoundError",
    "ConfigValidationError",
]
