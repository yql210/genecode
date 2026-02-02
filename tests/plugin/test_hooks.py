"""
============================================================
钩子系统测试 (Plugin Hooks Tests)
===========================================================

【模块说明】
    测试插件钩子系统的功能

【测试覆盖】
    - 事件类型模型
    - PluginHooks 钩子接口
    - 钩子执行
"""

import pytest
from datetime import datetime
from genecode.plugin import (
    PluginHooks,
    Event,
    Message,
    PermissionRequest,
    PermissionResponse,
    ToolContext,
)


# ============================================================
# 测试钩子类
# ============================================================

class TestHooks(PluginHooks):
    """用于测试的钩子实现"""

    def __init__(self):
        self.events = []
        self.before_calls = []
        self.after_calls = []

    async def on_load(self, context):
        self.events.append("load")

    async def on_unload(self):
        self.events.append("unload")

    async def on_event(self, event: Event):
        self.events.append(("event", event.type, event.data))

    async def on_tool_execute_before(self, tool, args, context):
        self.before_calls.append((tool, args))

    async def on_tool_execute_after(self, tool, result, context):
        self.after_calls.append((tool, result))

    async def on_message(self, message: Message):
        self.events.append(("message", message.id, message.content))

    async def on_permission_ask(self, request):
        self.events.append(("permission", request.permission))
        return None


# ============================================================
# 事件类型测试
# ============================================================

class TestEventTypes:
    """事件类型模型测试"""

    def test_event_model(self):
        """测试 Event 模型"""
        event = Event(
            type="test.event",
            timestamp=datetime.now(),
            data={"key": "value"}
        )

        assert event.type == "test.event"
        assert event.data == {"key": "value"}

    def test_message_model(self):
        """测试 Message 模型"""
        msg = Message(
            id="msg-123",
            role="user",
            content="Hello"
        )

        assert msg.id == "msg-123"
        assert msg.role == "user"
        assert msg.content == "Hello"

    def test_permission_request_model(self):
        """测试 PermissionRequest 模型"""
        req = PermissionRequest(
            permission="bash",
            patterns=["git *"],
            always=["git status"]
        )

        assert req.permission == "bash"
        assert req.patterns == ["git *"]
        assert req.always == ["git status"]

    def test_permission_response_model(self):
        """测试 PermissionResponse 模型"""
        resp = PermissionResponse(
            allowed=True,
            reason="安全命令"
        )

        assert resp.allowed is True
        assert resp.reason == "安全命令"


# ============================================================
# 钩子接口测试
# ============================================================

class TestPluginHooks:
    """插件钩子接口测试"""

    @pytest.mark.asyncio
    async def test_on_load(self):
        """测试 on_load 钩子"""
        hooks = TestHooks()
        context = {
            "client": None,
            "project": {"name": "test", "path": "/tmp", "description": None},
            "directory": "/tmp",
            "worktree": "",
            "server_url": ""
        }

        await hooks.on_load(context)

        assert "load" in hooks.events

    @pytest.mark.asyncio
    async def test_on_unload(self):
        """测试 on_unload 钩子"""
        hooks = TestHooks()

        await hooks.on_unload()

        assert "unload" in hooks.events

    @pytest.mark.asyncio
    async def test_on_event(self):
        """测试 on_event 钩子"""
        hooks = TestHooks()
        event = Event(
            type="test.event",
            timestamp=datetime.now(),
            data={"test": "data"}
        )

        await hooks.on_event(event)

        assert ("event", "test.event", {"test": "data"}) in hooks.events

    @pytest.mark.asyncio
    async def test_on_tool_execute_before(self):
        """测试 on_tool_execute_before 钩子"""
        hooks = TestHooks()
        context = ToolContext(cwd="/", session_id="test", project_path="/")

        await hooks.on_tool_execute_before("read", {"file": "/test.txt"}, context)

        assert len(hooks.before_calls) == 1
        assert hooks.before_calls[0] == ("read", {"file": "/test.txt"})

    @pytest.mark.asyncio
    async def test_on_tool_execute_after(self):
        """测试 on_tool_execute_after 钩子"""
        hooks = TestHooks()
        context = ToolContext(cwd="/", session_id="test", project_path="/")
        result = {"success": True, "data": "test"}

        await hooks.on_tool_execute_after("read", result, context)

        assert len(hooks.after_calls) == 1
        assert hooks.after_calls[0] == ("read", result)

    @pytest.mark.asyncio
    async def test_on_message(self):
        """测试 on_message 钩子"""
        hooks = TestHooks()
        msg = Message(id="msg-1", role="user", content="Hello")

        await hooks.on_message(msg)

        assert ("message", "msg-1", "Hello") in hooks.events

    @pytest.mark.asyncio
    async def test_on_permission_ask(self):
        """测试 on_permission_ask 钩子"""
        hooks = TestHooks()
        req = PermissionRequest(permission="bash", patterns=[], always=[])

        result = await hooks.on_permission_ask(req)

        assert ("permission", "bash") in hooks.events
        assert result is None  # 默认不干预
