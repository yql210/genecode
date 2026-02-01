# Phase 2: 服务器与多代理设计

**目标**: 添加 Web 服务、多代理支持和任务列表系统

> **⚠️ 教培性质代码开发要求**
>
> 本项目是教培性质项目，所有代码必须遵循《[教培性质代码开发指南](./EDUCATIONAL_CODING_GUIDE.md)》。
>
> 本阶段重点：
> - **服务器架构**：注释 FastAPI 路由设计、WebSocket 通信流程
> - **多代理模式**：标注代理工厂模式、策略模式的使用
> - **任务系统**：说明任务依赖图的数据结构和算法

## 前置条件

- Phase 1 MVP 核心已完成

## 范围

### 包含
- FastAPI 服务器
- WebSocket 实时通信
- 多个代理（build, plan, explore）
- 子代理系统
- 待办/任务列表
- 会话文件持久化

### 不包含
- ACP 协议
- 插件系统
- LSP/MCP 集成

## 架构扩展

```
genecode/
├── genecode/
│   ├── core/
│   │   ├── agent/          # 多代理支持
│   │   ├── subagent/       # 子代理系统
│   │   └── todo/           # 任务列表
│   ├── server/             # FastAPI 服务器
│   │   ├── routes/
│   │   └── websocket.py
│   └── storage/            # 文件持久化
```

## REST API

### 会话端点

| 方法 | 路径 | 用途 |
|------|------|------|
| GET | `/api/sessions` | 列出会话 |
| POST | `/api/sessions` | 创建会话 |
| GET | `/api/sessions/{id}` | 获取会话 |
| DELETE | `/api/sessions/{id}` | 删除会话 |

### 任务端点

| 方法 | 路径 | 用途 |
|------|------|------|
| GET | `/api/sessions/{id}/todos` | 列出任务 |
| POST | `/api/sessions/{id}/todos` | 创建任务 |
| GET | `/api/sessions/{id}/todos/{tid}` | 获取任务 |
| PUT | `/api/sessions/{id}/todos/{tid}` | 更新任务 |
| DELETE | `/api/sessions/{id}/todos/{tid}` | 删除任务 |

## WebSocket 协议

### 客户端 → 服务器

```python
# 发送消息
{
    "type": "session.message",
    "data": {
        "session_id": "xxx",
        "content": "用户消息"
    }
}

# 取消请求
{
    "type": "session.cancel",
    "data": {"session_id": "xxx"}
}

# 权限响应
{
    "type": "permission.reply",
    "data": {
        "session_id": "xxx",
        "allowed": true
    }
}
```

### 服务器 → 客户端

```python
# 消息流
{
    "type": "session.message.delta",
    "data": {
        "session_id": "xxx",
        "chunk": "文本块"
    }
}

# 工具调用
{
    "type": "session.tool.call",
    "data": {
        "session_id": "xxx",
        "tool": "read",
        "args": {"file_path": "..."}
    }
}

# 权限请求
{
    "type": "permission.asked",
    "data": {
        "session_id": "xxx",
        "permission": "bash",
        "patterns": ["npm install *"]
    }
}
```

## 多代理系统

### 代理类型

```python
class AgentType(Enum):
    BUILD = "build"      # 完全访问权限
    PLAN = "plan"        # 只读，规划模式
    EXPLORE = "explore"  # 只读，快速分析
    DEBUG = "debug"      # 调试专用

class AgentConfig(BaseModel):
    name: str
    description: str
    permissions: Dict[str, PermissionAction]
    system_prompt: str

# 内置代理配置
AGENTS = {
    "build": AgentConfig(
        name="build",
        description="完全访问权限的开发代理",
        permissions={
            "read": PermissionAction.ALLOW,
            "write": PermissionAction.ALLOW,
            "bash": PermissionAction.ASK,
        },
        system_prompt="你是开发代理，可以帮助用户完成编程任务..."
    ),
    "plan": AgentConfig(
        name="plan",
        description="只读规划代理",
        permissions={
            "read": PermissionAction.ALLOW,
            "write": PermissionAction.DENY,
            "bash": PermissionAction.DENY,
        },
        system_prompt="你是规划代理，分析需求并创建实施计划..."
    ),
}
```

### 代理路由

```python
class AgentRouter:
    async def route(
        self,
        task: str,
        user_preference: str | None = None
    ) -> str:
        """根据任务选择合适的代理"""
        # 用户指定
        if user_preference:
            return user_preference

        # 自动路由
        if self._is_read_only(task):
            return "plan"
        return "build"
```

## 子代理系统

### Task 工具

```python
class TaskInput(BaseModel):
    subagent_type: Literal["explore", "general", "plan", "debug"]
    prompt: str
    description: str
    max_turns: int | None = None

class TaskOutput(BaseModel):
    agent_id: str
    result: str
    status: Literal["success", "error", "timeout"]
```

### 子代理生命周期

```
父代理
    ↓
调用 task 工具
    ↓
创建子代理（继承权限 + 上下文）
    ↓
隔离执行
    ↓
返回结果
    ↓
集成到父代理上下文
```

### 子代理权限继承

```python
class SubAgentFactory:
    def create(
        self,
        subagent_type: str,
        parent_state: AgentState
    ) -> Agent:
        """创建子代理"""
        # 继承父代理权限
        permissions = parent_state["permissions"]

        # 根据类型调整
        if subagent_type in ["explore", "plan"]:
            permissions = self._to_read_only(permissions)

        return Agent(
            type=subagent_type,
            permissions=permissions,
            context=parent_state["context"]
        )
```

## 任务列表系统

### Task 工具

| 工具 | 功能 |
|------|------|
| `todowrite` | 创建/更新任务 |
| `todoread` | 读取任务详情 |
| `todolist` | 列出所有任务 |
| `taskcreate` | 创建任务（别名） |
| `taskget` | 获取任务 |
| `taskupdate` | 更新状态 |

### 任务模型

```python
class Task(BaseModel):
    id: str
    subject: str              # "修复认证漏洞"
    description: str          # 详细描述
    active_form: str          # "正在修复认证漏洞..."
    status: Literal["pending", "in_progress", "completed", "deleted"]
    owner: str | None         # 代理 ID
    blocks: List[str]         # 阻塞的任务 ID
    blocked_by: List[str]     # 被阻塞的任务 ID
    created_at: datetime
    updated_at: datetime
```

### 任务管理器

```python
class TodoManager:
    async def create(
        self,
        subject: str,
        description: str,
        active_form: str
    ) -> Task:
        """创建任务"""

    async def update(
        self,
        task_id: str,
        status: Literal["in_progress", "completed"],
        owner: str | None = None
    ) -> Task:
        """更新任务状态"""

    async def get_next(self) -> Task | None:
        """获取下一个可执行任务（无依赖阻塞）"""

    def can_execute(self, task: Task) -> bool:
        """检查任务是否可执行"""
        return len(task.blocked_by) == 0
```

## 持久化

```python
class StorageBackend(ABC):
    @abstractmethod
    async def save_session(self, session: Session) -> None:
        pass

    @abstractmethod
    async def load_session(self, session_id: str) -> Session:
        pass

class FileStorage(StorageBackend):
    def __init__(self, base_dir: str):
        self.base_dir = Path(base_dir)

    async def save_session(self, session: Session) -> None:
        path = self.base_dir / f"{session.id}.json"
        async with aiofiles.open(path, "w") as f:
            await f.write(session.json())

    async def load_session(self, session_id: str) -> Session:
        path = self.base_dir / f"{session_id}.json"
        async with aiofiles.open(path) as f:
            data = await f.read()
            return Session.parse_raw(data)
```

## 配置

```yaml
# genecode.yaml
server:
  host: "0.0.0.0"
  port: 8000
  cors_origins:
    - "http://localhost:3000"

storage:
  type: "file"
  path: "~/.genecode/sessions"

agent:
  default: "build"
```

## 实施步骤

### Sprint 1: FastAPI 服务器
- [ ] FastAPI 应用搭建
- [ ] REST 端点实现
- [ ] CORS 配置

### Sprint 2: WebSocket
- [ ] WebSocket 连接管理
- [ ] 消息流式传输
- [ ] 事件分发

### Sprint 3: 多代理
- [ ] 代理配置系统
- [ ] 代理路由器
- [ ] 权限隔离

### Sprint 4: 子代理
- [ ] Task 工具实现
- [ ] 子代理工厂
- [ ] 上下文继承

### Sprint 5: 任务列表
- [ ] Todo 工具实现
- [ ] 任务依赖管理
- [ ] 状态跟踪

### Sprint 6: 持久化
- [ ] 文件存储实现
- [ ] 会话序列化
- [ ] 自动保存

## 验收标准

- [ ] 可以通过 REST API 管理会话
- [ ] WebSocket 实时通信正常
- [ ] 多个代理可以独立工作
- [ ] 子代理委托正常工作
- [ ] 任务列表可以跟踪进度
- [ ] 会话持久化到文件

## 依赖

- Phase 1 MVP 核心
- FastAPI
- Uvicorn
- WebSockets
- aiofiles

## 后续阶段入口

完成后进入 **Phase 3: ACP 协议**
