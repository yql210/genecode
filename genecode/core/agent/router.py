"""
============================================================
GeneCode - 代理路由模块
============================================================

【设计模式】策略模式
    根据任务类型自动选择合适的代理

【相关文件】
    - 代理: genecode/core/agent/__init__.py
"""

import re
from typing import Optional


# ============================================================
# 代理路由器 (Agent Router)
# ============================================================


class AgentRouter:
    """代理路由器

    【设计模式】策略模式 (Strategy Pattern)
        根据任务描述自动选择最合适的代理

    【路由规则】
        1. 用户指定 > 自动路由
        2. 只读任务 → plan/explore
        3. 写入任务 → build
        4. 调试任务 → debug

    使用示例:
        >>> router = AgentRouter()
        >>> agent_type = router.route("帮我分析这个代码")
        >>> print(agent_type)  # "explore"
    """

    # 只读任务关键词
    READONLY_KEYWORDS = [
        "分析",
        "查看",
        "读取",
        "探索",
        "搜索",
        "查找",
        "explain",
        "analyze",
        "explore",
        "search",
        "find",
        "show",
        "了解",
        "理解",
        "说明",
        "介绍",
    ]

    # 调试任务关键词
    DEBUG_KEYWORDS = [
        "调试",
        "debug",
        "错误",
        "error",
        "bug",
        "修复",
        "问题",
        "问题定位",
        "失败",
        "不工作",
    ]

    def __init__(self):
        """初始化代理路由器"""
        # 编译关键词正则
        self._readonly_pattern = re.compile("|".join(self.READONLY_KEYWORDS), re.IGNORECASE)
        self._debug_pattern = re.compile("|".join(self.DEBUG_KEYWORDS), re.IGNORECASE)

    def route(self, task: str, user_preference: Optional[str] = None) -> str:
        """路由任务到合适的代理

        【路由逻辑】
        ╔════════════════════════════════════════════════════════════╗
        ║ 输入: task, user_preference                               ║
        ╠════════════════════════════════════════════════════════════╣
        ║ Step 1: 用户指定代理？                                    ║
        ║   → if user_preference: return user_preference            ║
        ╠════════════════════════════════════════════════════════════╣
        ║ Step 2: 是调试任务？                                      ║
        ║   → if self._is_debug_task(task): return "debug"         ║
        ╠════════════════════════════════════════════════════════════╣
        ║ Step 3: 是只读任务？                                      ║
        ║   → if self._is_read_only(task): return "explore"        ║
        ╠════════════════════════════════════════════════════════════╣
        ║ Step 4: 默认返回 build                                    ║
        ║   → return "build"                                        ║
        ╚════════════════════════════════════════════════════════════╝

        Args:
            task: 任务描述
            user_preference: 用户指定的代理（可选）

        Returns:
            str: 代理类型 (build/plan/explore/debug)

        Examples:
            >>> router = AgentRouter()
            >>> router.route("分析代码结构")
            "explore"
            >>> router.route("修复 bug")
            "debug"
            >>> router.route("写一个函数", user_preference="build")
            "build"
        """
        # 用户指定
        if user_preference:
            valid_agents = ["build", "plan", "explore", "debug"]
            if user_preference in valid_agents:
                return user_preference

        # 调试任务
        if self._is_debug_task(task):
            return "debug"

        # 只读任务
        if self._is_read_only(task):
            return "explore"

        # 默认
        return "build"

    def _is_debug_task(self, task: str) -> bool:
        """判断是否为调试任务

        Args:
            task: 任务描述

        Returns:
            bool: 是否为调试任务
        """
        return bool(self._debug_pattern.search(task))

    def _is_read_only(self, task: str) -> bool:
        """判断是否为只读任务

        Args:
            task: 任务描述

        Returns:
            bool: 是否为只读任务
        """
        return bool(self._readonly_pattern.search(task))


# ============================================================
# 全局代理路由器 (Global Agent Router)
# ============================================================

_router: Optional[AgentRouter] = None


def get_agent_router() -> AgentRouter:
    """获取全局代理路由器

    Returns:
        AgentRouter: 代理路由器实例
    """
    global _router
    if _router is None:
        _router = AgentRouter()
    return _router
