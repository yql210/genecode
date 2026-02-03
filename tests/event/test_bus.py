"""
============================================================
测试: 事件总线 (Event)
============================================================
"""

import pytest
import asyncio
from typing import Optional
from genecode.event import EventBus, get_event_bus


@pytest.mark.asyncio
class TestEventBus:
    """EventBus 测试类"""

    def test_create_bus(self):
        """测试创建事件总线"""
        bus = EventBus()
        assert bus is not None
        assert bus._subscribers == {}

    async def test_subscribe_and_publish(self):
        """测试订阅和发布事件"""
        bus = EventBus()
        received = []

        def handler(data):
            received.append(data)

        bus.subscribe("test-event", handler)
        await bus.publish("test-event", {"key": "value"})

        assert len(received) == 1
        assert received[0]["key"] == "value"

    async def test_async_handler(self):
        """测试异步处理器"""
        bus = EventBus()
        received = []

        async def handler(data):
            received.append(data)

        bus.subscribe("test-event", handler)
        await bus.publish("test-event", "test")

        assert len(received) == 1

    async def test_multiple_subscribers(self):
        """测试多个订阅者"""
        bus = EventBus()
        results = []

        def handler1(data):
            results.append("handler1")

        def handler2(data):
            results.append("handler2")

        bus.subscribe("test-event", handler1)
        bus.subscribe("test-event", handler2)

        await bus.publish("test-event", None)

        assert len(results) == 2
        assert "handler1" in results
        assert "handler2" in results

    async def test_unsubscribe(self):
        """测试取消订阅"""
        bus = EventBus()
        received = []

        def handler(data):
            received.append(data)

        bus.subscribe("test-event", handler)
        bus.unsubscribe("test-event", handler)

        await bus.publish("test-event", {"test": 1})

        assert len(received) == 0

    async def test_different_event_types(self):
        """测试不同事件类型"""
        bus = EventBus()
        received = []

        def handler1(data):
            received.append(("type1", data))

        def handler2(data):
            received.append(("type2", data))

        bus.subscribe("type1", handler1)
        bus.subscribe("type2", handler2)

        await bus.publish("type1", "a")
        await bus.publish("type2", "b")

        assert len(received) == 2
        assert ("type1", "a") in received
        assert ("type2", "b") in received

    async def test_publish_with_no_subscribers(self):
        """测试发布到没有订阅者的事件"""
        bus = EventBus()

        # 不应该报错
        await bus.publish("no-subs", "data")

    async def test_concurrent_publish(self):
        """测试并发发布"""
        bus = EventBus()
        counter = [0]

        def handler(data):
            counter[0] += 1

        bus.subscribe("test", handler)

        # 并发发布
        tasks = [
            bus.publish("test", None)
            for _ in range(10)
        ]
        await asyncio.gather(*tasks)

        assert counter[0] == 10


@pytest.mark.asyncio
class TestEventBusSingleton:
    """EventBus 单例测试"""

    def test_get_event_bus(self):
        """测试获取事件总线单例"""
        bus1 = get_event_bus()
        bus2 = get_event_bus()

        assert bus1 is bus2

    def test_get_event_bus_returns_instance(self):
        """测试获取事件总线返回正确实例"""
        bus = get_event_bus()

        assert isinstance(bus, EventBus)

    async def test_publish_via_singleton(self):
        """测试通过单例发布"""
        bus = get_event_bus()
        received = []

        def handler(data):
            received.append(data)

        bus.subscribe("singleton-test", handler)
        await bus.publish("singleton-test", "data")

        assert len(received) == 1


@pytest.mark.asyncio
class TestEventBusAdvanced:
    """高级事件总线测试"""

    async def test_handler_receives_correct_data(self):
        """测试处理器接收正确数据"""
        bus = EventBus()
        received_data = None

        def handler(data):
            nonlocal received_data
            received_data = data

        await bus.publish("test", {"nested": {"value": 123}})

        # 先订阅
        bus.subscribe("test", handler)

        # 再发布
        await bus.publish("test", {"message": "hello"})

        assert received_data == {"message": "hello"}

    async def test_sync_and_async_handlers(self):
        """测试同步和异步处理器混合"""
        bus = EventBus()
        results = []

        def sync_handler(data):
            results.append("sync")

        async def async_handler(data):
            results.append("async")

        bus.subscribe("test", sync_handler)
        bus.subscribe("test", async_handler)

        await bus.publish("test", None)

        assert "sync" in results
        assert "async" in results

    async def test_multiple_subscriptions_same_handler(self):
        """测试同一处理器多次订阅"""
        bus = EventBus()
        counter = [0]

        def handler(data):
            counter[0] += 1

        bus.subscribe("test", handler)
        bus.subscribe("test", handler)

        await bus.publish("test", None)

        # 同一处理器应该被调用两次
        assert counter[0] == 2
