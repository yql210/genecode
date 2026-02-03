"""事件总线模块"""

from __future__ import annotations
import asyncio
from typing import Any, Callable, Dict, List


class EventBus:
    """事件总线（发布-订阅模式）"""

    def __init__(self):
        self._subscribers: Dict[str, List[Callable]] = {}

    def subscribe(self, event: str, handler: Callable) -> None:
        if event not in self._subscribers:
            self._subscribers[event] = []
        self._subscribers[event].append(handler)

    def unsubscribe(self, event: str, handler: Callable) -> None:
        if event in self._subscribers and handler in self._subscribers[event]:
            self._subscribers[event].remove(handler)

    async def publish(self, event: str, data: Any) -> None:
        if event in self._subscribers:
            for handler in self._subscribers[event]:
                if asyncio.iscoroutinefunction(handler):
                    await handler(data)
                else:
                    handler(data)


_event_bus: Optional[EventBus] = None


def get_event_bus() -> EventBus:
    global _event_bus
    if _event_bus is None:
        _event_bus = EventBus()
    return _event_bus


__all__ = ["EventBus", "get_event_bus"]
