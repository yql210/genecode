"""
============================================================
GeneCode - 调试工具
============================================================

【功能】
    - Agent 执行跟踪
    - 死循环检测
    - 状态可视化

【使用示例】
    >>> from genecode.core.debug import ExecutionTrace, format_trace_debug
    >>>
    >>> trace = ExecutionTrace("session-123", "build")
    >>> trace.add_step("llm_call", {"iteration": 1})
    >>> print(format_trace_debug(trace))
"""

import time
from typing import Dict, Any, List, Optional
from dataclasses import dataclass, field
from datetime import datetime, timedelta
import logging


logger = logging.getLogger(__name__)


# ============================================================
# 执行跟踪
# ============================================================

@dataclass
class ExecutionTrace:
    """执行跟踪记录

    【职责】
        - 记录 Agent 执行的每一步
        - 统计 LLM 和工具调用次数
        - 检测疑似死循环

    Attributes:
        session_id: 会话 ID
        agent_name: Agent 名称
        start_time: 开始时间
        steps: 执行步骤列表
        llm_calls: LLM 调用次数
        tool_calls: 工具调用次数
        is_looping: 是否疑似死循环
    """

    session_id: str
    agent_name: str
    start_time: datetime = field(default_factory=datetime.now)
    steps: List[Dict[str, Any]] = field(default_factory=list)
    llm_calls: int = 0
    tool_calls: int = 0
    is_looping: bool = False

    def add_step(
        self,
        step_type: str,
        details: Dict[str, Any]
    ) -> None:
        """添加执行步骤

        Args:
            step_type: 步骤类型 (llm_call, tool_call, etc.)
            details: 步骤详情
        """
        self.steps.append({
            "timestamp": datetime.now().isoformat(),
            "type": step_type,
            "details": details
        })

        if step_type == "llm_call":
            self.llm_calls += 1
        elif step_type == "tool_call":
            self.tool_calls += 1

    def check_looping(self, max_iterations: int = 10) -> bool:
        """检查是否疑似死循环

        检测条件：
        1. LLM 调用次数超过 max_iterations
        2. 工具调用模式重复
        3. 状态无变化

        Args:
            max_iterations: 最大迭代次数阈值

        Returns:
            是否疑似死循环
        """
        # 检查 LLM 调用次数
        if self.llm_calls > max_iterations:
            self.is_looping = True
            logger.warning(
                f"检测到疑似死循环: LLM 调用次数 ({self.llm_calls}) "
                f"超过阈值 ({max_iterations})"
            )
            return True

        # 检查工具调用模式重复
        if len(self.steps) >= 6:
            last_tools = [
                s["details"].get("tool_name")
                for s in self.steps[-6:]
                if s["type"] == "tool_call"
            ]

            # 如果最近 6 次工具调用都是同一个工具
            if len(set(last_tools)) == 1 and len(last_tools) >= 3:
                self.is_looping = True
                logger.warning(
                    f"检测到疑似死循环: 重复调用工具 {last_tools[0]} "
                    f"{len(last_tools)} 次"
                )
                return True

        return False

    def get_summary(self) -> Dict[str, Any]:
        """获取执行摘要

        Returns:
            包含执行统计信息的字典
        """
        duration = datetime.now() - self.start_time

        return {
            "session_id": self.session_id,
            "agent_name": self.agent_name,
            "duration_seconds": duration.total_seconds(),
            "total_steps": len(self.steps),
            "llm_calls": self.llm_calls,
            "tool_calls": self.tool_calls,
            "is_looping": self.is_looping,
            "last_steps": self.steps[-5:] if len(self.steps) > 5 else self.steps
        }


def format_trace_debug(trace: ExecutionTrace) -> str:
    """格式化跟踪信息为调试输出

    输出格式：
    ╔════════════════════════════════════════════════════════════╗
    ║ Agent 执行跟踪                                              ║
    ╠════════════════════════════════════════════════════════════╣
    ║ 会话: abc-123                                               ║
    ║ Agent: build                                                ║
    ║ 耗时: 45.2 秒                                               ║
    ║ LLM 调用: 12 次                                             ║
    ║ 工具调用: 8 次                                              ║
    ╠════════════════════════════════════════════════════════════╣
    ║ 最近步骤:                                                   ║
    ║  14:23:01 [llm_call] 生成响应                               ║
    ║  14:23:05 [tool_call] read file.py                         ║
    ║ ...                                                        ║
    ╚════════════════════════════════════════════════════════════╝

    Args:
        trace: 执行跟踪对象

    Returns:
        格式化的调试输出字符串
    """
    summary = trace.get_summary()

    lines = [
        "╔════════════════════════════════════════════════════════════╗",
        "║ Agent 执行跟踪                                              ║",
        "╠════════════════════════════════════════════════════════════╣",
        f"║ 会话: {summary['session_id']:<52} ║",
        f"║ Agent: {summary['agent_name']:<52} ║",
        f"║ 耗时: {summary['duration_seconds']:.1f} 秒{' ' * 38}║",
        f"║ LLM 调用: {summary['llm_calls']} 次{' ' * 36}║",
        f"║ 工具调用: {summary['tool_calls']} 次{' ' * 36}║",
        "╠════════════════════════════════════════════════════════════╣",
        "║ 最近步骤:                                                   ║",
    ]

    for step in summary['last_steps']:
        timestamp = step['timestamp'][-8:]  # 只取时间部分
        step_type = step['type']
        details_str = str(step['details'])[:40]

        line = f"║  {timestamp} [{step_type}] {details_str:<40} ║"
        lines.append(line)

    if summary['is_looping']:
        lines.append("╠════════════════════════════════════════════════════════════╣")
        lines.append("║ ⚠️  警告: 检测到疑似死循环！                                  ║")
        lines.append("║ 建议: 检查 max_iterations 参数或 should_continue 函数         ║")

    lines.append("╚════════════════════════════════════════════════════════════╝")

    return "\n".join(lines)


# ============================================================
# 循环检测器
# ============================================================

class LoopDetector:
    """死循环检测器

    【技术点】滑动窗口算法
        维护最近 N 次调用的状态，检测重复模式

    Attributes:
        window_size: 滑动窗口大小
        state_history: 状态历史记录
    """

    def __init__(self, window_size: int = 5):
        """初始化检测器

        Args:
            window_size: 滑动窗口大小
        """
        self.window_size = window_size
        self.state_history: List[Dict[str, Any]] = []

    def add_state(self, state: Dict[str, Any]) -> None:
        """添加状态到历史

        Args:
            state: 当前状态
        """
        # 简化状态（只保留关键字段）
        simplified = {
            "current_task": state.get("current_task"),
            "next_action": state.get("next_action"),
            "message_count": len(state.get("messages", []))
        }

        self.state_history.append(simplified)

        # 保持窗口大小
        if len(self.state_history) > self.window_size:
            self.state_history.pop(0)

    def detect_loop(self) -> Optional[Dict[str, Any]]:
        """检测循环模式

        Returns:
            如果检测到循环，返回循环信息；否则返回 None
        """
        if len(self.state_history) < self.window_size:
            return None

        # 检查所有状态是否相同
        first = self.state_history[0]
        all_same = all(
            s == first
            for s in self.state_history[1:]
        )

        if all_same:
            return {
                "type": "stuck_state",
                "state": first,
                "repetition_count": len(self.state_history)
            }

        # 检查是否在两个状态之间振荡
        unique_states = len(set(str(s) for s in self.state_history))
        if unique_states == 2:
            return {
                "type": "oscillation",
                "states": list(set(str(s) for s in self.state_history)),
                "frequency": self.state_history.count(self.state_history[0])
            }

        return None


# ============================================================
# 性能监控
# ============================================================

@dataclass
class PerformanceStats:
    """性能统计

    Attributes:
        llm_total_time: LLM 总调用时间
        tool_total_time: 工具总执行时间
        llm_call_count: LLM 调用次数
        tool_call_count: 工具调用次数
    """

    llm_total_time: float = 0.0
    tool_total_time: float = 0.0
    llm_call_count: int = 0
    tool_call_count: int = 0

    def get_llm_avg_time(self) -> float:
        """获取 LLM 平均调用时间"""
        return (
            self.llm_total_time / self.llm_call_count
            if self.llm_call_count > 0
            else 0.0
        )

    def get_tool_avg_time(self) -> float:
        """获取工具平均执行时间"""
        return (
            self.tool_total_time / self.tool_call_count
            if self.tool_call_count > 0
            else 0.0
        )

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            "llm_total_time": self.llm_total_time,
            "tool_total_time": self.tool_total_time,
            "llm_call_count": self.llm_call_count,
            "tool_call_count": self.tool_call_count,
            "llm_avg_time": self.get_llm_avg_time(),
            "tool_avg_time": self.get_tool_avg_time()
        }


# ============================================================
# 导出
# ============================================================

__all__ = [
    "ExecutionTrace",
    "format_trace_debug",
    "LoopDetector",
    "PerformanceStats",
]
