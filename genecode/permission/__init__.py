"""
============================================================
GeneCode - 权限系统模块
============================================================

本模块负责工具调用的权限检查和控制。

【模块职责】
    1. 定义权限操作类型（允许/拒绝/询问）
    2. 实现权限规则匹配引擎
    3. 提供权限检查接口
    4. 支持权限决策缓存

【设计模式】
    - 策略模式: 不同权限类型有不同的检查策略
    - 责任链模式: 规则按优先级依次匹配

【设计决策】为什么用模式匹配而不是 ACL（访问控制列表）
    原因 1: 灵活性 - 模式匹配支持通配符，ACL 需要精确匹配
    原因 2: 简洁性 - "*.py": "deny" 比 ACL 列出所有 .py 文件更简单
    原因 3: 动态性 - 可以匹配命令前缀如 "git *"，ACL 不支持
    原因 4: 用户友好 - 配置文件易读易写

    对比方案: ACL（访问控制列表）
    缺点: 需要预先枚举所有资源，不支持通配符

【设计决策】为什么有三个操作（ALLOW/DENY/ASK）而不是两个
    原因 1: 用户体验 - ASK 让用户保持控制，不会默默阻止操作
    原因 2: 安全性 - 危险操作默认 ASK，而不是完全禁止
    原因 3: 灵活性 - 不同场景需要不同的确认策略

    操作选择原则:
    - ALLOW: 安全操作（read 项目文件）
    - DENY: 危险操作（删除系统目录）
    - ASK: 需要确认（执行 bash 命令）

【设计决策】为什么规则有优先级而不是全部应用
    原因 1: 确定性 - 第一个匹配的规则决定结果，易于理解
    原因 2: 性能 - 找到匹配后立即返回，不需要检查所有规则
    原因 3: 可控性 - 用户可以精确控制规则的优先级

    优先级顺序: 特殊规则 > 通用规则
    例如: "*.env": "ask" 优先于 "*": "allow"

【相关文件】
    - 使用方: genecode/core/tool/ (工具调用前检查权限)
    - 配置: genecode/config/ (加载权限规则)
"""

from enum import Enum
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field
from datetime import datetime


# ============================================================
# 权限操作枚举 (Permission Action Enum)
# ============================================================


class PermissionAction(Enum):
    """权限操作类型

    【枚举值说明】
        ALLOW: 无需询问，直接允许操作
        DENY: 拒绝操作，不允许执行
        ASK: 询问用户，等待批准后执行

    使用场景:
        - ALLOW: 安全操作，如读取项目内文件
        - DENY: 危险操作，如删除系统文件
        - ASK: 需要确认的操作，如执行 bash 命令

    Examples:
        >>> action = PermissionAction.ALLOW
        >>> if action == PermissionAction.ALLOW:
        ...     print("操作被允许")
    """

    ALLOW = "allow"
    DENY = "deny"
    ASK = "ask"

    def is_allowed(self) -> bool:
        """检查是否允许操作"""
        return self == PermissionAction.ALLOW

    def requires_confirmation(self) -> bool:
        """检查是否需要用户确认"""
        return self == PermissionAction.ASK


# ============================================================
# 权限规则模型 (Permission Rule Model)
# ============================================================


class PermissionRule(BaseModel):
    """权限规则

    【设计模式】规格模式
        将权限检查规则封装为对象

    属性说明:
        permission: 权限名称，如 "bash", "read", "write"
        pattern: 匹配模式，支持通配符
                  例如: "*.py", "git *"
        action: 权限操作
    """

    permission: str = Field(..., description="权限名称")
    pattern: str = Field(default="*", description="匹配模式，支持通配符")
    action: PermissionAction = Field(..., description="权限操作")

    def matches(self, permission: str, pattern: str) -> bool:
        """检查规则是否匹配

        【匹配算法】
            1. 权限名称匹配
               - 精确匹配: "bash" == "bash"
               - 通配符匹配: "*" 匹配所有

            2. 模式匹配
               - 精确匹配: "git status" == "git status"
               - 前缀匹配: "git *" 匹配 "git status"
               - 通配符匹配: "*.py" 匹配 "main.py"

        Args:
            permission: 权限名称
            pattern: 待匹配的模式

        Returns:
            bool: 是否匹配

        Examples:
            >>> rule = PermissionRule(
            ...     permission="bash",
            ...     pattern="git *",
            ...     action=PermissionAction.ASK
            ... )
            >>> rule.matches("bash", "git status")
            True
        """
        # 权限名称匹配
        if self.permission != "*" and self.permission != permission:
            return False

        # 模式匹配
        if self.pattern == "*":
            return True

        # 简单通配符匹配
        import fnmatch

        return fnmatch.fnmatch(pattern, self.pattern)


# ============================================================
# 权限请求模型 (Permission Request Model)
# ============================================================


class PermissionRequest(BaseModel):
    """权限请求

    当需要用户确认时，发送此请求对象。

    属性说明:
        id: 请求唯一标识符
        session_id: 会话 ID
        tool: 工具名称
        args: 工具参数
        patterns: 匹配到的模式列表
        always: 用户可以"总是允许"的模式列表
    """

    id: str = Field(..., description="请求 ID")
    session_id: str = Field(..., description="会话 ID")
    tool: str = Field(..., description="工具名称")
    args: Dict[str, Any] = Field(default_factory=dict, description="工具参数")
    patterns: List[str] = Field(default_factory=list, description="匹配到的模式")
    always: List[str] = Field(default_factory=list, description="可以总是允许的模式")
    created_at: datetime = Field(default_factory=datetime.now, description="创建时间")


# ============================================================
# 权限响应模型 (Permission Response Model)
# ============================================================


class PermissionResponse(BaseModel):
    """权限响应

    用户对权限请求的响应。

    属性说明:
        request_id: 对应的请求 ID
        allowed: 是否允许操作
        always: 是否总是允许（保存到规则）
        reason: 拒绝原因（可选）
    """

    request_id: str = Field(..., description="请求 ID")
    allowed: bool = Field(..., description="是否允许")
    always: bool = Field(default=False, description="是否总是允许")
    reason: Optional[str] = Field(default=None, description="拒绝原因")


# ============================================================
# 权限引擎 (Permission Engine)
# ============================================================


class PermissionEngine:
    """权限引擎

    【设计模式】责任链模式
        规则按优先级依次匹配，找到第一个匹配的规则

    【算法说明】规则匹配
        1. 获取所有适用规则
        2. 按优先级排序（具体 > 通用）
        3. 返回第一个匹配的规则

    使用示例:
        >>> engine = PermissionEngine()
        >>> engine.add_rules_from_config(config.permission)
        >>> action = engine.check("bash", "git status")
        >>> if action == PermissionAction.ASK:
        ...     # 请求用户批准
    """

    def __init__(self):
        """初始化权限引擎"""
        self.rules: List[PermissionRule] = []
        self._approved_patterns: Dict[str, PermissionRule] = {}

    def add_rule(self, rule: PermissionRule) -> None:
        """添加权限规则

        Args:
            rule: 权限规则

        规则优先级:
            - 后添加的规则优先级更高
            - 具体模式优先于通配符模式
        """
        self.rules.append(rule)

    def add_rules_from_config(self, config: Dict[str, Any]) -> None:
        """从配置添加权限规则

        【配置格式】
            permission:
                bash: "ask"                    # 简单格式
                write:                          # 带模式的格式
                    patterns:
                        "*.env": "ask"
                        "*": "allow"

        Args:
            config: 权限配置字典

        Examples:
            >>> config = {
            ...     "bash": "ask",
            ...     "write": {"patterns": {"*.env": "ask", "*": "allow"}}
            ... }
            >>> engine.add_rules_from_config(config)
        """
        for permission, value in config.items():
            if isinstance(value, str):
                # 简单格式: "bash": "ask"
                self.add_rule(
                    PermissionRule(
                        permission=permission, pattern="*", action=PermissionAction(value)
                    )
                )
            elif isinstance(value, dict):
                # 带模式的格式
                patterns = value.get("patterns", {})
                for pattern, action in patterns.items():
                    self.add_rule(
                        PermissionRule(
                            permission=permission, pattern=pattern, action=PermissionAction(action)
                        )
                    )

    def check(self, permission: str, pattern: str) -> PermissionAction:
        """检查权限

        【匹配流程】
        ╔════════════════════════════════════════════════════════════╗
        ║ 输入: permission="bash", pattern="git status"           ║
        ╠════════════════════════════════════════════════════════════╣
        ║ Step 1: 检查已批准的模式                               ║
        ║   → if pattern in self._approved_patterns              ║
        ║   → return self._approved_patterns[pattern].action    ║
        ╠════════════════════════════════════════════════════════════╣
        ║ Step 2: 查找匹配的规则                                 ║
        ║   → for rule in reversed(self.rules):                 ║
        ║   → if rule.matches(permission, pattern):            ║
        ║   → return rule.action                                ║
        ╠════════════════════════════════════════════════════════════╣
        ║ Step 3: 默认行为                                      ║
        ║   → return PermissionAction.ASK                       ║
        ╚════════════════════════════════════════════════════════════╝

        Args:
            permission: 权限名称
            pattern: 匹配模式

        Returns:
            PermissionAction: 权限操作

        Examples:
            >>> engine = PermissionEngine()
            >>> engine.add_rule(PermissionRule(
            ...     permission="bash",
            ...     pattern="git status",
            ...     action=PermissionAction.ALLOW
            ... ))
            >>> engine.check("bash", "git status")
            <PermissionAction.ALLOW: 'allow'>
        """
        # Step 1: 检查已批准的模式
        key = f"{permission}:{pattern}"
        if key in self._approved_patterns:
            return self._approved_patterns[key].action

        # Step 2: 查找匹配的规则（倒序遍历，后添加的优先）
        for rule in reversed(self.rules):
            if rule.matches(permission, pattern):
                return rule.action

        # Step 3: 默认询问
        return PermissionAction.ASK

    def approve_pattern(self, permission: str, pattern: str) -> None:
        """批准一个模式（总是允许）

        【功能】将模式添加到已批准列表，下次不再询问

        Args:
            permission: 权限名称
            pattern: 匹配模式

        Examples:
            >>> engine.approve_pattern("bash", "git status")
            >>> engine.check("bash", "git status")
            <PermissionAction.ALLOW: 'allow'>
        """
        key = f"{permission}:{pattern}"
        self._approved_patterns[key] = PermissionRule(
            permission=permission, pattern=pattern, action=PermissionAction.ALLOW
        )

    def create_request(
        self, session_id: str, tool: str, args: Dict[str, Any], patterns: List[str]
    ) -> PermissionRequest:
        """创建权限请求

        Args:
            session_id: 会话 ID
            tool: 工具名称
            args: 工具参数
            patterns: 匹配到的模式

        Returns:
            PermissionRequest: 权限请求对象
        """
        return PermissionRequest(
            id=self._generate_request_id(),
            session_id=session_id,
            tool=tool,
            args=args,
            patterns=patterns,
            always=self._generate_always_patterns(tool, patterns),
        )

    def _generate_request_id(self) -> str:
        """生成请求 ID

        【技术点】UUID 生成
            使用 uuid4 生成随机唯一标识符
        """
        import uuid

        return str(uuid.uuid4())

    def _generate_always_patterns(self, tool: str, patterns: List[str]) -> List[str]:
        """生成可以总是允许的模式

        【策略】生成更宽泛的模式
            例如: "git status" → "git *"
            这样用户批准 "git status" 后，"git diff" 也不需要询问

        Args:
            tool: 工具名称
            patterns: 当前模式列表

        Returns:
            List[str]: 更宽泛的模式列表
        """
        always = []
        for pattern in patterns:
            # 简单策略: 按空格分割，保留前缀
            parts = pattern.split()
            if len(parts) > 1:
                always.append(" ".join(parts[:-1]) + " *")
            else:
                always.append(pattern + "*")
        return always


# ============================================================
# 使用示例
# ============================================================


def example_usage():
    """权限系统使用示例"""

    # 创建权限引擎
    engine = PermissionEngine()

    # 添加规则
    engine.add_rule(
        PermissionRule(permission="bash", pattern="git status", action=PermissionAction.ALLOW)
    )
    engine.add_rule(PermissionRule(permission="bash", pattern="git *", action=PermissionAction.ASK))

    # 检查权限
    action = engine.check("bash", "git status")
    print(f"git status 权限: {action}")

    action = engine.check("bash", "git push")
    print(f"git push 权限: {action}")

    # 批准模式
    engine.approve_pattern("bash", "git *")
    action = engine.check("bash", "git push")
    print(f"批准后的 git push 权限: {action}")


if __name__ == "__main__":
    example_usage()
