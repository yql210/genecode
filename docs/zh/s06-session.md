# s06: 会话管理 (Session Management)

`s01 > s02 > s03 > s04 > s05 > [ s06 ] | s07 > s08 > s09 > s10 > s11 > s12`

> *"对话需要记忆，记忆需要管理"* -- 会话保存上下文，让 AI 记住之前的对话。

## 问题

每次对话都是全新的，AI 不记得之前说了什么。用户每次都要重复背景信息，体验很差。多轮对话需要保存历史消息。

关键洞察: **会话是消息的容器**，管理消息的生命周期，提供持久化和恢复能力。

## 解决方案

```
+--------+     +---------+     +---------------+
| User   | --> | Session | --> | SessionManager|
| Message|     | Messages|     | (单例)        |
+--------+     +---------+     +---------------+
                    │                 │
                    v                 v
              +----------+      +----------+
              | Message  |      | Storage  |
              | (不可变) |      | (内存)   |
              +----------+      +----------+
```

会话管理消息历史，SessionManager 管理所有会话。

## 工作原理

### 1. 消息模型

```python
# genecode/session/__init__.py

class Message(BaseModel):
    """消息模型（值对象 - 不可变）"""

    id: str = Field(default_factory=lambda: str(uuid4()))
    role: str  # user/assistant/system
    content: str
    created_at: datetime = Field(default_factory=datetime.now)
    metadata: Dict[str, Any] = Field(default_factory=dict)

    def to_llm_format(self) -> Dict[str, str]:
        return {"role": self.role, "content": self.content}
```

### 2. 会话模型

```python
class Session(BaseModel):
    """会话模型（聚合根）"""

    id: str = Field(default_factory=lambda: str(uuid4()))
    project_path: str
    agent_name: str = "build"
    messages: List[Message] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)

    def add_message(self, message: Message) -> None:
        """添加消息到会话"""
        self.messages.append(message)
        self.updated_at = datetime.now()

    def get_messages(
        self,
        role: Optional[str] = None,
        limit: Optional[int] = None
    ) -> List[Message]:
        """获取消息列表（支持过滤和限制）"""
        messages = self.messages

        if role:
            messages = [m for m in messages if m.role == role]

        if limit:
            messages = messages[-limit:]

        return messages

    def to_llm_messages(self) -> List[Dict[str, str]]:
        """转换为 LLM API 格式"""
        return [m.to_llm_format() for m in self.messages]
```

### 3. 会话管理器

```python
class SessionManager:
    """会话管理器（仓储模式）"""

    def __init__(self):
        self._sessions: Dict[str, Session] = {}

    def create_session(
        self,
        project_path: str,
        agent_name: str = "build"
    ) -> Session:
        """创建新会话"""
        session = Session(
            project_path=project_path,
            agent_name=agent_name
        )
        self._sessions[session.id] = session
        return session

    def get_session(self, session_id: str) -> Optional[Session]:
        """获取会话"""
        return self._sessions.get(session_id)

    def delete_session(self, session_id: str) -> bool:
        """删除会话"""
        if session_id in self._sessions:
            del self._sessions[session_id]
            return True
        return False

    def list_sessions(self) -> List[Session]:
        """列出所有会话"""
        return list(self._sessions.values())


# 全局单例
_session_manager: Optional[SessionManager] = None

def get_session_manager() -> SessionManager:
    """获取会话管理器单例"""
    global _session_manager
    if _session_manager is None:
        _session_manager = SessionManager()
    return _session_manager
```

### 4. 高级功能 (Phase 6)

GeneCode 提供了会话高级功能模块：

```python
# genecode/session/advanced.py

class SessionAdvanced:
    """会话高级功能

    【设计模式】原型模式 - 通过复制现有会话创建新会话

    功能:
        - 回滚: 撤销到历史状态
        - 分叉: 创建会话副本
    """

    async def revert(
        self, session: Session, message_id: str, part_id: Optional[str] = None
    ) -> Session:
        """回滚会话到指定状态

        Args:
            session: 会话对象
            message_id: 目标消息 ID
            part_id: 部分 ID（可选，用于部分回滚）

        Returns:
            回滚后的会话
        """
        # 找到目标消息位置
        message_index = None
        for i, msg in enumerate(session.messages):
            if msg.id == message_id:
                message_index = i
                break

        # 删除目标之后的所有消息
        session.messages = session.messages[: message_index + 1]
        return session

    async def fork(self, session: Session) -> Session:
        """分叉会话（创建副本）

        Returns:
            新的会话副本（新的 ID）
        """
        new_session = session.model_copy(deep=True)
        new_session.id = str(uuid4())
        return new_session
```

#### 会话压缩

```python
# genecode/session/compactor.py

class SessionCompactor:
    """会话压缩器

    【功能】使用 LLM 压缩旧消息，保留关键信息
    """

    async def compact(self, session: Session, keep_recent: int = 10) -> Session:
        """压缩会话历史

        策略:
            1. 保留最近 N 条消息
            2. 对旧消息生成 LLM 摘要
            3. 用摘要替换旧消息
        """
        if len(session.messages) <= keep_recent:
            return session

        old_messages = session.messages[:-keep_recent]
        recent_messages = session.messages[-keep_recent:]

        # 生成摘要
        summary = await self._summarize(old_messages)

        # 用摘要替换旧消息
        session.messages = [
            Message(role="system", content=f"[历史摘要]\n{summary}"),
            *recent_messages
        ]
        return session
```

#### 会话共享

```python
# genecode/session/share.py

class SharedSessionManager:
    """共享会话管理器

    【存储】SQLite 持久化，支持跨进程共享
    """

    async def share(self, session: Session, expires_in: int = 3600) -> str:
        """共享会话

        Args:
            session: 会话对象
            expires_in: 过期时间（秒）

        Returns:
            共享 ID（其他用户可以用此 ID 恢复会话）
        """
        share_id = str(uuid4())
        # 存储到 SQLite
        await self._store.save(share_id, session, expires_in)
        return share_id

    async def load_shared(self, share_id: str) -> Optional[Session]:
        """加载共享会话"""
        return await self._store.load(share_id)
```

### 5. 在代理中使用

```python
# genecode/core/agent/__init__.py

class BuildAgent(Agent):
    async def run(self, session_id: str, user_message: str) -> AsyncIterator[Chunk]:
        # 获取会话
        session_manager = get_session_manager()
        session = session_manager.get_session(session_id)

        if not session:
            raise ValueError(f"会话不存在: {session_id}")

        # 添加用户消息
        session.add_message(Message(role="user", content=user_message))

        # 准备 LLM 消息
        messages = self._prepare_messages(session)

        # 调用 LLM
        full_response = ""
        async for chunk in self._run_llm(session, messages):
            if chunk.type == "text":
                full_response += chunk.content
                yield chunk

        # 添加助手消息
        session.add_message(Message(role="assistant", content=full_response))
```

### 6. CLI 使用示例

```python
# client/cli/main.py

# 创建新会话
session_manager = get_session_manager()
session = session_manager.create_session(
    project_path=os.getcwd(),
    agent_name="build"
)

# 运行代理
agent = BuildAgent()
async for chunk in agent.run(session.id, "你好"):
    print(chunk.content, end="")

# 恢复会话
session = session_manager.get_session(session_id)
# 继续对话...
```

## 相对 s05 的变更

| 组件 | 之前 (s05) | 之后 (s06) |
|------|------------|------------|
| 消息存储 | 无 | Session.messages |
| 消息类型 | 无 | Message 值对象 |
| 会话管理 | 无 | SessionManager |
| 持久化 | 无 | 内存存储 |
| 恢复能力 | 无 | 通过 session_id 恢复 |
| 高级功能 | 无 | 回滚、分叉、压缩、共享 |

## 试一试

```bash
cd genecode

# 测试会话管理
pytest tests/unit/test_session.py -v

# 手动测试
python -c "
from genecode.session import get_session_manager, Message

# 创建会话
manager = get_session_manager()
session = manager.create_session('/tmp/test', 'build')
print(f'会话 ID: {session.id}')

# 添加消息
session.add_message(Message(role='user', content='你好'))
session.add_message(Message(role='assistant', content='你好！有什么可以帮助你的？'))

# 查看消息
for msg in session.get_messages():
    print(f'{msg.role}: {msg.content}')

# 恢复会话
restored = manager.get_session(session.id)
print(f'恢复的会话有 {len(restored.messages)} 条消息')
"
```

## 常见陷阱

### 陷阱 1: 忘记添加助手消息

```python
# 错误示例
session.add_message(Message(role="user", content=user_message))
async for chunk in agent.run(session.id, user_message):
    yield chunk
# 没有保存助手的响应！下次对话 AI 不知道之前说了什么
```

**问题**: 助手响应未保存到会话
**解决**: 响应完成后调用 `session.add_message(Message(role="assistant", content=response))`

### 陷阱 2: 直接修改消息列表

```python
# 错误示例
session.messages[0].content = "修改后的内容"
# 违反了消息不可变的原则
```

**问题**: 消息应该是不可变的
**解决**: 如需修改，创建新消息而不是修改旧消息

### 陷阱 3: 会话 ID 未持久化

```python
# 错误示例
session = manager.create_session(...)
# 程序重启后 session_id 丢失，无法恢复会话
```

**问题**: 内存存储，程序重启后会话丢失
**解决**: 将 session_id 保存到文件或数据库（Phase 6 扩展）

### 陷阱 4: 回滚后消息丢失

```python
# 错误示例
advanced = SessionAdvanced()
await advanced.revert(session, "msg-123")
# 回滚后，msg-123 之后的消息被删除了！

# 正确示例 - 先备份
backup = session.model_copy(deep=True)
await advanced.revert(session, "msg-123")
# 如需恢复，可以使用 backup
```

**问题**: 回滚是不可逆操作
**解决**: 回滚前先备份会话
