# 05. 会话与权限管理

`01 > 02 > 03 > 04 > [ 05 ] > 06 > 07 > 08 > 09`

> *"对话需要记忆，操作需要约束"* —— 状态管理与安全控制并重

---

## 为什么需要会话与权限管理？

**问题**：无状态、无约束的 AI Agent 存在两大隐患：

```
┌─────────────────────────────────────────────────────────────────┐
│  问题 1: 无会话状态                                            │
├─────────────────────────────────────────────────────────────────┤
│  用户: "帮我写一个函数"                                         │
│  AI: 写了 function foo() {}                                     │
│  用户: "改个名字"                                               │
│  AI: 写了什么名字？（不知道上下文）                              │
└─────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────┐
│  问题 2: 无权限约束                                            │
├─────────────────────────────────────────────────────────────────┤
│  用户: "删除所有文件"                                           │
│  AI: [执行 rm -rf /]  ← 灾难性后果！                           │
└─────────────────────────────────────────────────────────────────┘
```

**答案**：会话管理维护对话历史，权限引擎控制危险操作。

---

## 目录

- [5.1 会话管理](#51-会话管理)
- [5.2 权限引擎](#52-权限引擎)
- [5.3 配置系统](#53-配置系统)
- [5.4 会话高级功能 (Phase 6)](#54-会话高级功能-phase-6)
- [5.5 实战案例](#55-实战案例)

---

## 5.1 会话管理

### 会话的作用

```
┌─────────────────────────────────────────────────────────────────┐
│                    会话管理的作用                                │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  无会话状态（问题）                                             │
│  ─────────────────                                             │
│  用户: "帮我写一个函数"                                         │
│  AI: 写了 function foo() {}                                     │
│  用户: "改个名字"                                               │
│  AI: 写了什么名字？（不知道上下文）                              │
│                                                                 │
│  有会话状态（正确）                                             │
│  ─────────────────                                             │
│  用户: "帮我写一个函数"                                         │
│  AI: 写了 function foo() {}  [保存到会话]                       │
│  用户: "改个名字"                                               │
│  AI: 好的，把 foo 改为 bar  [从会话读取历史]                    │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

### 会话数据模型

```python
# genecode/session/__init__.py

class Message(BaseModel):
    """消息模型

    【设计模式】值对象模式
        消息是不可变的，创建后不能修改
    """
    id: str = Field(default_factory=lambda: str(uuid4()))
    role: str              # "user" | "assistant" | "system"
    content: str           # 消息内容
    created_at: datetime   # 创建时间
    metadata: dict = {}    # 元数据

    def to_llm_format(self) -> Dict[str, str]:
        """转换为 LLM API 格式"""
        return {"role": self.role, "content": self.content}


class Session(BaseModel):
    """会话模型

    【设计模式】聚合根模式
        会话是消息列表的聚合根，管理消息的生命周期
    """
    id: str                           # 会话 ID
    project_path: str                 # 项目路径
    agent_name: str = "build"         # 代理名称
    messages: List[Message] = []     # 消息列表
    created_at: datetime             # 创建时间
    updated_at: datetime             # 更新时间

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
```

### 会话管理器

```python
class SessionManager:
    """会话管理器

    【设计模式】仓储模式
        封装会话的存储和检索逻辑

    【存储方式】
        Phase 1: 内存存储（字典）
        Phase 2: 文件持久化
    """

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

    def add_message(
        self,
        session_id: str,
        message: Message
    ) -> bool:
        """添加消息到会话"""
        session = self.get_session(session_id)
        if not session:
            return False
        session.add_message(message)
        return True

    def list_sessions(self) -> List[Session]:
        """列出所有会话（按创建时间倒序）"""
        return sorted(
            self._sessions.values(),
            key=lambda s: s.created_at,
            reverse=True
        )

    def delete_session(self, session_id: str) -> bool:
        """删除会话"""
        if session_id in self._sessions:
            del self._sessions[session_id]
            return True
        return False


# 全局单例
_global_manager: Optional[SessionManager] = None

def get_session_manager() -> SessionManager:
    """获取全局会话管理器"""
    global _global_manager
    if _global_manager is None:
        _global_manager = SessionManager()
    return _global_manager
```

### 会话生命周期

```
┌─────────────────────────────────────────────────────────────────┐
│                    会话生命周期                                  │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  ┌─────────┐                                                   │
│  │  创建   │ session_manager.create_session()                  │
│  │Created  │                                                  │
│  └────┬────┘                                                   │
│       │                                                        │
│       ▼                                                        │
│  ┌─────────┐                                                   │
│  │  活跃   │ 持续添加消息                                       │
│  │ Active  │ session.add_message()                            │
│  │         │                                                  │
│  │ ┌─────┐ │                                                  │
│  │ │用户 │ │ ←──────────────────────────────────────┐        │
│  │ │消息 │ │                                         │        │
│  │ └─────┘ │                                         │        │
│  │ ┌─────┐ │                                         │        │
│  │ │AI   │ │ ──────────────────────────────────────┐│        │
│  │ │响应 │ │                                       ││        │
│  │ └─────┘ │                                       ││        │
│  └────┬────┘                                       ││        │
│       │                                            ││        │
│       │ 用户退出 / 会话超时                          ││        │
│       ▼                                            ││        │
│  ┌─────────┐                                       ││        │
│  │  归档   │ session_manager.delete_session()      ││        │
│  │Archived │──────────────────────────────────────┘│        │
│  └─────────┘                                       │        │
│       │                                             │        │
│       │ Phase 2: 持久化到磁盘                        │        │
│       ▼                                             │        │
│  ┌─────────┐                                       │        │
│  │  持久化  │ save_to_disk(session)                  │        │
│  │Persisted│────────────────────────────────────────┘        │
│  └─────────┘                                                │
│                                                             │
└─────────────────────────────────────────────────────────────────┘
```

---

## 5.2 权限引擎

### 权限系统设计

```
┌─────────────────────────────────────────────────────────────────┐
│                    权限系统架构                                  │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  工具调用 ──► 权限检查 ──► 决策                                 │
│                                                                 │
│  1. ALLOW  ──► 直接执行                                        │
│  2. DENY   ──► 拒绝执行                                        │
│  3. ASK    ──► 询问用户                                        │
│                                                                 │
│  ┌─────────────────────────────────────────────────────┐      │
│  │              PermissionEngine                        │      │
│  │  ┌─────────────────────────────────────────────┐    │      │
│  │  │ 权限规则 (Rules)                              │    │      │
│  │  │ ┌─────────────────────────────────────┐      │    │      │
│  │  │ │ bash: "ask"                           │      │    │      │
│  │  │ │ write:                                │      │    │      │
│  │  │ │   patterns:                           │      │    │      │
│  │  │ │     "*.env": "ask"                    │      │    │      │
│  │  │ │     "*": "allow"                       │      │    │      │
│  │  │ │ read: "allow"                          │      │    │      │
│  │  │ └─────────────────────────────────────┘      │    │      │
│  │  └─────────────────────────────────────────────┘    │      │
│  │  ┌─────────────────────────────────────────────┐    │      │
│  │  │ 已批准模式 (Approved Patterns)               │    │      │
│  │  │ "git status" → ALLOW                        │    │      │
│  │  │ "git diff" → ALLOW                          │    │      │
│  │  └─────────────────────────────────────────────┘    │      │
│  └─────────────────────────────────────────────────────┘      │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

### 权限枚举

```python
# genecode/permission/__init__.py

class PermissionAction(Enum):
    """权限操作类型"""
    ALLOW = "allow"    # 无需询问，直接允许
    DENY = "deny"      # 拒绝操作
    ASK = "ask"        # 询问用户

    def is_allowed(self) -> bool:
        """检查是否允许操作"""
        return self == PermissionAction.ALLOW

    def requires_confirmation(self) -> bool:
        """检查是否需要用户确认"""
        return self == PermissionAction.ASK
```

### 权限规则

```python
class PermissionRule(BaseModel):
    """权限规则

    【设计模式】规格模式
        将权限检查规则封装为对象
    """
    permission: str              # 权限名称："bash", "read", "write"
    pattern: str = "*"           # 匹配模式："*.py", "git *"
    action: PermissionAction     # 权限操作

    def matches(self, permission: str, pattern: str) -> bool:
        """检查规则是否匹配

        【匹配算法】
            1. 权限名称精确匹配或通配符
            2. 模式匹配（支持通配符）
        """
        # 权限名称匹配
        if self.permission != "*" and self.permission != permission:
            return False

        # 模式匹配
        if self.pattern == "*":
            return True

        import fnmatch
        return fnmatch.fnmatch(pattern, self.pattern)
```

### 权限引擎

```python
class PermissionEngine:
    """权限引擎

    【设计模式】责任链模式
        规则按优先级依次匹配，找到第一个匹配的规则
    """

    def __init__(self):
        self.rules: List[PermissionRule] = []
        self._approved_patterns: Dict[str, PermissionRule] = {}

    def add_rule(self, rule: PermissionRule) -> None:
        """添加权限规则"""
        self.rules.append(rule)

    def add_rules_from_config(self, config: Dict[str, Any]) -> None:
        """从配置添加规则

        【配置格式】
            permission:
                bash: "ask"                    # 简单格式
                write:                          # 带模式的格式
                    patterns:
                        "*.env": "ask"
                        "*": "allow"
        """
        for permission, value in config.items():
            if isinstance(value, str):
                # 简单格式
                self.add_rule(PermissionRule(
                    permission=permission,
                    pattern="*",
                    action=PermissionAction(value)
                ))
            elif isinstance(value, dict):
                # 带模式的格式
                patterns = value.get("patterns", {})
                for pattern, action in patterns.items():
                    self.add_rule(PermissionRule(
                        permission=permission,
                        pattern=pattern,
                        action=PermissionAction(action)
                    ))

    def check(
        self,
        permission: str,
        pattern: str
    ) -> PermissionAction:
        """检查权限

        【匹配流程】
            1. 检查已批准的模式
            2. 查找匹配的规则（倒序遍历）
            3. 默认询问
        """
        # Step 1: 检查已批准的模式
        key = f"{permission}:{pattern}"
        if key in self._approved_patterns:
            return self._approved_patterns[key].action

        # Step 2: 查找匹配的规则
        for rule in reversed(self.rules):
            if rule.matches(permission, pattern):
                return rule.action

        # Step 3: 默认询问
        return PermissionAction.ASK

    def approve_pattern(
        self,
        permission: str,
        pattern: str
    ) -> None:
        """批准一个模式（总是允许）"""
        key = f"{permission}:{pattern}"
        self._approved_patterns[key] = PermissionRule(
            permission=permission,
            pattern=pattern,
            action=PermissionAction.ALLOW
        )
```

### 权限检查流程

```
┌─────────────────────────────────────────────────────────────────┐
│                  权限检查详细流程                                │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  工具调用: bash("rm -rf /")                                      │
│    │                                                            │
│    ▼                                                            │
│  ┌─────────────────────────────────────────────────────┐       │
│  │ Step 1: 检查已批准的模式                              │       │
│  │ key = "bash:rm -rf /"                                 │       │
│  │ if key in _approved_patterns:                       │       │
│  │     return cached_action                             │       │
│  │                                                       │       │
│  │ 结果: 未找到，继续下一步                              │       │
│  └─────────────────┬───────────────────────────────────┘       │
│                    │                                            │
│                    ▼                                            │
│  ┌─────────────────────────────────────────────────────┐       │
│  │ Step 2: 遍历规则（倒序，后添加优先）                  │       │
│  │                                                       │       │
│  │ 规则 1: bash, pattern="rm -rf *", action=DENY        │       │
│  │   → fnmatch("rm -rf /", "rm -rf *") = False          │       │
│  │                                                       │       │
│  │ 规则 2: bash, pattern="rm *", action=DENY            │       │
│  │   → fnmatch("rm -rf /", "rm *") = False              │       │
│  │                                                       │       │
│  │ 规则 3: bash, pattern="*", action=ASK                │       │
│  │   → fnmatch("rm -rf /", "*") = True ✓                │       │
│  │   → return PermissionAction.ASK                      │       │
│  └─────────────────┬───────────────────────────────────┘       │
│                    │                                            │
│                    ▼                                            │
│  ┌─────────────────────────────────────────────────────┐       │
│  │ Step 3: 返回 ASK                                     │       │
│  │ action = PermissionAction.ASK                        │       │
│  │                                                       │       │
│  │ 系统行为: 询问用户                                    │       │
│  │ "要执行 'rm -rf /' 吗？这很危险！"                     │       │
│  └─────────────────────────────────────────────────────┘       │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

---

## 5.3 配置系统

### 配置优先级

```
┌─────────────────────────────────────────────────────────────────┐
│                    配置加载优先级                                │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  优先级 4（最低）: 默认值                                       │
│  ─────────────────────────────                                 │
│  model: "anthropic/claude-sonnet-4"                             │
│  permission: {...}                                              │
│                                                                 │
│  优先级 3: 全局配置文件                                         │
│  ──────────────────────────                                     │
│  ~/.config/genecode/config.yaml                                 │
│                                                                 │
│  优先级 2: 项目配置文件                                         │
│  ──────────────────────────                                     │
│  ./genecode.yaml                                                │
│                                                                 │
│  优先级 1（最高）: 环境变量                                     │
│  ──────────────────────────                                     │
│  GENECODE_MODEL=...                                             │
│  GENECODE_PROVIDER_ANTHROPIC_API_KEY=...                        │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

### 配置模型

```python
# genecode/config/__init__.py

class ProviderConfig(BaseModel):
    """LLM 提供商配置"""
    api_key: str           # API 密钥，支持 ${ENV_VAR} 格式
    base_url: str | None = None     # API 基础 URL
    timeout: int = 60      # 请求超时时间（秒）

class Config(BaseModel):
    """应用配置

    【设计模式】单例模式
        全局只有一个配置实例
    """
    model: str = "anthropic/claude-sonnet-4"
    default_agent: str = "build"
    provider: Dict[str, ProviderConfig] = {}
    permission: Dict[str, Any] = {
        "bash": "ask",
        "write": {
            "patterns": {
                "*.env": "ask",
                "*": "allow"
            }
        }
    }
```

### 配置加载器

```python
class ConfigLoader:
    """配置加载器

    【职责】从多个来源加载和合并配置
    """

    GLOBAL_CONFIG_PATH = Path.home() / ".config" / "genecode" / "config.yaml"
    PROJECT_CONFIG_PATH = Path.cwd() / "genecode.yaml"

    def load(self) -> Config:
        """加载配置

        【加载流程】
            1. 创建默认配置
            2. 合并全局配置文件
            3. 合并项目配置文件
            4. 应用环境变量覆盖
            5. 展开环境变量引用
        """
        # 1. 默认配置
        self.config = Config()

        # 2. 加载全局配置
        if self.GLOBAL_CONFIG_PATH.exists():
            self._merge_file(self.GLOBAL_CONFIG_PATH)

        # 3. 加载项目配置
        if self.PROJECT_CONFIG_PATH.exists():
            self._merge_file(self.PROJECT_CONFIG_PATH)

        # 4. 应用环境变量
        self._apply_env_overrides()

        # 5. 展开环境变量引用
        self._expand_env_vars()

        return self.config

    def _merge_file(self, path: Path) -> None:
        """从文件合并配置"""
        import yaml
        with open(path, "r", encoding="utf-8") as f:
            data = yaml.safe_load(f)
        if data:
            self._merge_dict(data)

    def _merge_dict(self, data: Dict) -> None:
        """深度合并字典"""
        def deep_merge(base: Dict, update: Dict) -> Dict:
            result = base.copy()
            for key, value in update.items():
                if key in result and isinstance(result[key], dict) and isinstance(value, dict):
                    result[key] = deep_merge(result[key], value)
                else:
                    result[key] = value
            return result

        config_dict = self.config.model_dump()
        merged = deep_merge(config_dict, data)
        self.config = Config(**merged)

    def _apply_env_overrides(self) -> None:
        """应用环境变量覆盖"""
        import os
        if "GENECODE_MODEL" in os.environ:
            self.config.model = os.environ["GENECODE_MODEL"]
        if "GENECODE_DEFAULT_AGENT" in os.environ:
            self.config.default_agent = os.environ["GENECODE_DEFAULT_AGENT"]

    def _expand_env_vars(self) -> None:
        """展开环境变量引用

        【格式说明】
            ${VAR_NAME} → os.environ.get("VAR_NAME")
        """
        def expand_value(value: Any) -> Any:
            if isinstance(value, str):
                if value.startswith("${") and value.endswith("}"):
                    env_var = value[2:-1]
                    return os.environ.get(env_var, value)
                return value
            elif isinstance(value, dict):
                return {k: expand_value(v) for k, v in value.items()}
            elif isinstance(value, list):
                return [expand_value(item) for item in value]
            return value

        config_data = self.config.model_dump()
        expanded = expand_value(config_data)
        self.config = Config(**expanded)
```

---

## 5.4 会话高级功能 (Phase 6)

### 5.4.1 会话压缩 (Session Compactor)

#### 为什么需要会话压缩？

```
┌─────────────────────────────────────────────────────────────────┐
│                 Token 使用量增长问题                            │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  长会话的 Token 消耗：                                          │
│  ──────────────────────                                        │
│  消息数: 100 条                                                 │
│  平均每条: 150 tokens                                          │
│  总计: ~15,000 tokens (每次请求都发送全部历史)                  │
│                                                                 │
│  问题:                                                          │
│  - API 调用成本高                                              │
│  - 响应速度慢                                                   │
│  - 超出上下文限制                                               │
│                                                                 │
│  解决方案: 会话压缩                                             │
│  ─────────────────                                             │
│  将旧消息摘要为一条系统消息                                      │
│  100 条 → 1 条摘要 + 50 条最近消息                              │
│  ~15,000 tokens → ~8,000 tokens (压缩 47%)                     │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

#### 滑动窗口压缩算法

```python
# genecode/session/compactor.py

class SessionCompactor:
    """会话压缩器

    【设计模式】策略模式
        - message_count: 按消息数量压缩
        - token_count: 按 Token 数量压缩（预留）

    【技术点】LLM 摘要生成
        使用 LLM 对历史消息进行智能摘要
    """

    def __init__(self, llm_provider: "LLMProvider"):
        self.llm = llm_provider

    async def compact(
        self,
        session: Session,
        keep_recent: int = 50
    ) -> Session:
        """压缩会话历史

        【执行流程】
        ╔════════════════════════════════════════════════════════════╗
        ║ Step 1: 检查是否需要压缩                                  ║
        ║   → if len(messages) <= keep_recent: return              ║
        ╠════════════════════════════════════════════════════════════╣
        ║ Step 2: 分割消息                                          ║
        ║   → old = messages[:-keep_recent]                        ║
        ║   → recent = messages[-keep_recent:]                      ║
        ╠════════════════════════════════════════════════════════════╣
        ║ Step 3: 生成摘要                                          ║
        ║   → summary = await self._generate_summary(old)          ║
        ╠════════════════════════════════════════════════════════════╣
        ║ Step 4: 重建历史                                          ║
        ║   → summary_msg = Message(role="system", content=summary)║
        ║   → session.messages = [summary_msg] + recent            ║
        ╚════════════════════════════════════════════════════════════╝
        """
        messages = session.messages

        # Step 1: 检查是否需要压缩
        if len(messages) <= keep_recent:
            return session

        # Step 2: 分割消息
        old_messages = messages[:-keep_recent]
        recent_messages = messages[-keep_recent:]

        # Step 3: 生成摘要
        summary = await self._generate_summary(old_messages)

        # Step 4: 重建历史
        summary_message = Message(
            role="system",
            content=f"[会话摘要] {summary}"
        )
        session.messages = [summary_message] + recent_messages
        session.updated_at = Session._now()

        return session

    async def _generate_summary(self, messages: List[Message]) -> str:
        """生成消息摘要

        【技术点】LLM 摘要生成
            使用专门的摘要提示词生成简洁摘要
        """
        # 格式化消息
        conversation = "\n".join([
            f"{msg.role}: {msg.content}"
            for msg in messages
        ])

        # 摘要提示词
        summary_prompt = f"""请将以下对话历史摘要为一段简洁的描述（200字以内）：

{conversation}

摘要要点：
1. 用户的主要需求
2. 已完成的工作
3. 重要的上下文信息
4. 待解决的问题

摘要："""

        # 调用 LLM 生成摘要
        response = await self.llm.generate([
            {"role": "user", "content": summary_prompt}
        ])

        return response.strip()
```

#### 使用示例

```python
from genecode.session.compactor import SessionCompactor

# 创建压缩器
compactor = SessionCompactor(llm_provider)

# 压缩会话（保留最近 50 条消息）
await compactor.compact(session, keep_recent=50)

# 检查压缩效果
print(f"压缩前: 100 条消息")
print(f"压缩后: {len(session.messages)} 条消息（1 条摘要 + 50 条最近）")
```

### 5.4.2 会话回滚 (Session Rollback)

#### 回滚场景

```
┌─────────────────────────────────────────────────────────────────┐
│                    会话回滚使用场景                              │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  场景 1: AI 生成错误代码                                        │
│  ─────────────────────────                                      │
│  用户: "创建一个 API 端点"                                       │
│  AI: [生成错误的代码]  ← 回滚到这里                             │
│  用户: "这个代码有问题"                                         │
│  AI: [尝试修复但失败]                                           │
│  用户: "回滚到第一条消息，重新开始"                              │
│                                                                 │
│  场景 2: 探索不同实现方案                                        │
│  ─────────────────────────────                                  │
│  用户: "实现用户认证"                                           │
│  AI: [方案 A: JWT]  ← 在这里分叉                               │
│  用户: "试试用 Session 实现"                                    │
│  AI: [方案 B: Session] (从分叉点开始)                          │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

#### 回滚实现

```python
# genecode/session/advanced.py

class SessionAdvanced:
    """会话高级功能

    【设计模式】原型模式
        通过复制创建新会话（用于分叉）
    """

    async def revert(
        self,
        session: Session,
        message_id: str
    ) -> Session:
        """回滚会话到指定消息

        【执行流程】
        ╔════════════════════════════════════════════════════════════╗
        ║ Step 1: 找到目标消息位置                                   ║
        ║   → message_index = find_index(message_id)                 ║
        ╠════════════════════════════════════════════════════════════╣
        ║ Step 2: 删除目标之后的所有消息                             ║
        ║   → session.messages = messages[:message_index + 1]       ║
        ╠════════════════════════════════════════════════════════════╣
        ║ Step 3: 更新时间戳                                        ║
        ║   → session.updated_at = Session._now()                   ║
        ╚════════════════════════════════════════════════════════════╝
        """
        # Step 1: 找到目标消息位置
        message_index = None
        for i, msg in enumerate(session.messages):
            if msg.id == message_id:
                message_index = i
                break

        if message_index is None:
            raise ValueError(f"消息不存在: {message_id}")

        # Step 2: 删除目标之后的所有消息
        session.messages = session.messages[:message_index + 1]
        session.updated_at = Session._now()

        return session
```

### 5.4.3 会话分叉 (Session Fork)

#### 分叉场景

```
┌─────────────────────────────────────────────────────────────────┐
│                    会话分叉使用场景                              │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  原会话:                                                        │
│  ───────                                                        │
│  msg1: "创建用户认证系统"                                        │
│  msg2: "使用 JWT 实现"  ← 分叉点                                │
│  msg3: "生成代码..."                                            │
│                                                                 │
│  分叉会话 A (继续 JWT):                                         │
│  ─────────────────────                                          │
│  msg1, msg2, msg3 + [继续 JWT 实现]                            │
│                                                                 │
│  分叉会话 B (尝试 Session):                                     │
│  ──────────────────────────                                      │
│  msg1, msg2 + [使用 Session 实现]                               │
│                                                                 │
│  优势:                                                          │
│  - 保留探索历史                                                 │
│  - 对比不同方案                                                 │
│  - 不影响原会话                                                 │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

#### 分叉实现

```python
class SessionAdvanced:
    # ... (继续上面的类定义)

    async def fork(self, session: Session) -> Session:
        """分叉会话

        【设计模式】原型模式
            复制现有会话创建副本

        【执行流程】
        ╔════════════════════════════════════════════════════════════╗
        ║ Step 1: 复制消息                                           ║
        ║   → new_messages = session.messages.copy()                ║
        ╠════════════════════════════════════════════════════════════╣
        ║ Step 2: 创建新会话                                         ║
        ║   → child = Session(id=uuid(), parent_id=session.id, ...)  ║
        ╠════════════════════════════════════════════════════════════╣
        ║ Step 3: 注册到管理器                                       ║
        ║   → session_manager.create_session(...)                    ║
        ╠════════════════════════════════════════════════════════════╣
        ║ Step 4: 返回新会话                                         ║
        ║   → return child                                          ║
        ╚════════════════════════════════════════════════════════════╝
        """
        import uuid as uuid_module
        from genecode.session import get_session_manager

        manager = get_session_manager()

        # Step 1-2: 创建新会话（深拷贝消息）
        child = Session(
            id=str(uuid_module.uuid4()),
            project_path=session.project_path,
            agent_name=session.agent_name,
            messages=[msg.model_copy() for msg in session.messages],
            parent_id=session.id
        )

        # Step 3: 注册到管理器
        manager._sessions[child.id] = child

        # Step 4: 返回新会话
        return child
```

### 5.4.4 会话分享 (Session Share)

#### 分享功能

```
┌─────────────────────────────────────────────────────────────────┐
│                    会话分享架构                                  │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  用户 A (创建者)                    用户 B (访问者)              │
│      │                                   ▲                      │
│      ▼                                   │                      │
│  ┌─────────┐    share_id           ┌─────────┐                 │
│  │ Session │ ──────────────────► │ Session │                 │
│  │   A     │                       │   B     │                 │
│  └─────────┘                       └─────────┘                 │
│      │                                   │                      │
│      │ 1. 创建分享                      │ 4. 访问分享           │
│      ▼                                   │                      │
│  ┌─────────────────┐                   │                      │
│  │ ShareDatabase   │                   │                      │
│  │ (SQLite)        │                   │                      │
│  │ ┌─────────────┐ │                   │                      │
│  │ │ share_id    │ │                   │                      │
│  │ │ session_id  │ │                   │                      │
│  │ │ expires_at  │ │                   │                      │
│  │ │ max_access  │ │                   │                      │
│  │ │ access_count│ │                   │                      │
│  │ └─────────────┘ │                   │                      │
│  └─────────────────┘                   │                      │
│      ▲                                   │                      │
│      │ 3. 验证分享                       │                      │
│      └───────────────────────────────────┘                      │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

#### 分享实现

```python
# genecode/session/share.py

class SessionShareManager:
    """会话分享管理器

    【设计模式】单例模式
        全局唯一的分享管理器

    【技术点】aiosqlite 异步数据库
        使用 aiosqlite 进行异步数据库操作
    """

    def __init__(self, db_path: str = "~/.genecode/shares.db"):
        import aiosqlite
        self.db = ShareDatabase(db_path)

    async def create_share(
        self,
        session_id: str,
        expires_hours: Optional[int] = None,
        max_access: Optional[int] = None
    ) -> str:
        """创建分享链接

        【执行流程】
        ╔════════════════════════════════════════════════════════════╗
        ║ Step 1: 生成分享 ID                                       ║
        ║   → share_id = str(uuid.uuid4())                          ║
        ╠════════════════════════════════════════════════════════════╣
        ║ Step 2: 计算过期时间                                       ║
        ║   → expires_at = now() + timedelta(hours=expires_hours)   ║
        ╠════════════════════════════════════════════════════════════╣
        ║ Step 3: 插入数据库                                         ║
        ║   → INSERT INTO shares VALUES (...)                       ║
        ╠════════════════════════════════════════════════════════════╣
        ║ Step 4: 返回分享 ID                                       ║
        ║   → return share_id                                       ║
        ╚════════════════════════════════════════════════════════════╝
        """
        share_id = await self.db.create_share(
            session_id=session_id,
            expires_hours=expires_hours,
            max_access=max_access
        )
        return share_id

    async def load_session(self, share_id: str) -> Optional[str]:
        """通过分享 ID 加载会话

        【执行流程】
        ╔════════════════════════════════════════════════════════════╗
        ║ Step 1: 查询数据库                                         ║
        ║   → session_id = db.get_session_id(share_id)                ║
        ╠════════════════════════════════════════════════════════════╣
        ║ Step 2: 检查分享有效性                                     ║
        ║   → if session_id is None: return None                     ║
        ╠════════════════════════════════════════════════════════════╣
        ║ Step 3: 增加访问计数                                       ║
        ║   → db.increment_access(share_id)                          ║
        ╠════════════════════════════════════════════════════════════╣
        ║ Step 4: 加载会话                                           ║
        ║   → session = session_manager.get(session_id)              ║
        ╚════════════════════════════════════════════════════════════╝
        """
        # Step 1-2: 查询数据库
        session_id = await self.db.get_session_id(share_id)
        if session_id is None:
            return None

        # Step 3: 增加访问计数
        success = await self.db.increment_access(share_id)
        if not success:
            return None  # 已达到最大访问次数或已过期

        # Step 4: 加载会话
        from genecode.session import get_session_manager
        manager = get_session_manager()
        session = manager.get_session(session_id)

        if session:
            # 创建会话副本（不影响原始会话）
            return await self._fork_session(session)
        return None

    async def _fork_session(self, session: Session) -> str:
        """创建会话副本供分享使用"""
        from genecode.session.advanced import SessionAdvanced
        advanced = SessionAdvanced()
        forked = await advanced.fork(session)
        return forked.id
```

#### SQLite 数据库实现

```python
# genecode/storage/share_db.py

import aiosqlite
from datetime import datetime, timedelta

class ShareDatabase:
    """分享数据库

    【技术点】aiosqlite
        - 异步 SQLite 操作
        - 避免阻塞主线程
    """

    def __init__(self, db_path: str):
        self.db_path = db_path

    async def initialize(self) -> None:
        """初始化数据库表"""
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute("""
                CREATE TABLE IF NOT EXISTS shares (
                    share_id TEXT PRIMARY KEY,
                    session_id TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    expires_at TEXT,
                    max_access INTEGER,
                    access_count INTEGER DEFAULT 0
                )
            """)
            await db.commit()

    async def create_share(
        self,
        session_id: str,
        expires_hours: Optional[int] = None,
        max_access: Optional[int] = None
    ) -> str:
        """创建分享记录"""
        import uuid
        share_id = str(uuid.uuid4())

        created_at = datetime.now().isoformat()
        expires_at = None
        if expires_hours:
            expires_at = (datetime.now() + timedelta(hours=expires_hours)).isoformat()

        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                "INSERT INTO shares (share_id, session_id, created_at, expires_at, max_access) VALUES (?, ?, ?, ?, ?)",
                (share_id, session_id, created_at, expires_at, max_access)
            )
            await db.commit()

        return share_id

    async def get_session_id(self, share_id: str) -> Optional[str]:
        """获取分享对应的会话 ID"""
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute(
                "SELECT session_id, expires_at, max_access, access_count FROM shares WHERE share_id = ?",
                (share_id,)
            )
            row = await cursor.fetchone()

            if row is None:
                return None

            session_id, expires_at, max_access, access_count = row

            # 检查过期
            if expires_at:
                if datetime.now() > datetime.fromisoformat(expires_at):
                    await self._delete_share(share_id)
                    return None

            # 检查访问次数
            if max_access and access_count >= max_access:
                return None

            return session_id

    async def increment_access(self, share_id: str) -> bool:
        """增加访问计数"""
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                "UPDATE shares SET access_count = access_count + 1 WHERE share_id = ?",
                (share_id,)
            )
            await db.commit()
            return True

    async def _delete_share(self, share_id: str) -> None:
        """删除分享记录"""
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute("DELETE FROM shares WHERE share_id = ?", (share_id,))
            await db.commit()
```

#### 使用示例

```python
from genecode.session.share import SessionShareManager

share_manager = SessionShareManager()

# 创建分享（24小时有效，最多访问10次）
share_id = await share_manager.create_share(
    session_id="abc-123",
    expires_hours=24,
    max_access=10
)

# 用户 A 分享链接给用户 B
print(f"分享链接: https://genecode.app/share/{share_id}")

# 用户 B 访问分享
session_id = await share_manager.load_session(share_id)
if session_id:
    print(f"成功加载会话: {session_id}")
else:
    print("分享链接无效或已过期")
```

---

## 5.5 实战案例

### 案例：安全的文件操作

```python
"""
场景：用户想要写入 .env 文件

默认配置:
  write:
    patterns:
      "*.env": "ask"
      "*": "allow"
"""

# 1. 用户请求
user_input = "将数据库密码写入 .env 文件"

# 2. LLM 决定使用工具
tool_call = {"name": "write", "args": {"file_path": ".env", "content": "DB_PASS=..."}}

# 3. 权限检查
action = permission_engine.check("write", ".env")
# action = PermissionAction.ASK

# 4. 系统询问用户
print(f"警告：.env 文件包含敏感信息")
print(f"确定要写入 {file_path} 吗？(y/n)")

# 5. 用户选择
if user_confirms:
    # 执行操作
    result = await tool.execute(...)
    # 记录用户选择
    permission_engine.approve_pattern("write", ".env")
    # 下次不再询问
else:
    # 拒绝操作
    return "操作已取消"
```

### 案例：Bash 命令分级

```python
"""
场景：不同级别的 bash 命令需要不同权限
"""

# 配置
permission_rules = [
    PermissionRule("bash", "git status", PermissionAction.ALLOW),
    PermissionRule("bash", "git diff", PermissionAction.ALLOW),
    PermissionRule("bash", "git *", PermissionAction.ASK),
    PermissionRule("bash", "cat *", PermissionAction.ALLOW),
    PermissionRule("bash", "ls *", PermissionAction.ALLOW),
    PermissionRule("bash", "rm *", PermissionAction.ASK),
    PermissionRule("bash", "rm -rf *", PermissionAction.DENY),
]

# 用例
commands = [
    "git status",     # ALLOW - 直接执行
    "git push",       # ASK - 询问用户
    "cat README.md",  # ALLOW - 直接执行
    "rm test.txt",    # ASK - 询问用户
    "rm -rf /",       # DENY - 拒绝执行
]
```

### 案例：配置继承

```python
"""
场景：项目配置覆盖全局配置
"""

# 全局配置 (~/.config/genecode/config.yaml)
# model: "anthropic/claude-sonnet-4"
# provider:
#   anthropic:
#     api_key: "${ANTHROPIC_API_KEY}"

# 项目配置 (./genecode.yaml)
# model: "anthropic/claude-opus-4"  # 覆盖全局模型

# 环境变量
# GENECODE_MODEL="anthropic/claude-haiku-4"  # 最高优先级

# 最终配置
# model = "anthropic/claude-haiku-4"
```

---

## 小结与思考

### 关键要点

1. **会话管理**：维护对话历史，支持多轮对话
2. **仓储模式**：SessionManager 封装会话存储
3. **权限系统**：ALLOW/DENY/ASK 三级控制
4. **责任链模式**：权限规则按优先级匹配
5. **配置系统**：多来源加载，优先级覆盖

### 安全最佳实践

| 实践 | 说明 | 实现 |
|------|------|------|
| **最小权限原则** | 默认拒绝，显式允许 | 默认 ASK，配置 ALLOW |
| **模式匹配** | 细粒度控制 | `*.env`, `rm -rf *` |
| **用户确认** | 危险操作需确认 | ASK 操作 |
| **记忆选择** | 记住用户批准 | `approve_pattern()` |
| **敏感文件保护** | 特殊文件特殊处理 | `.env`, `.git/*` |

### 面试准备要点

- 如何设计会话管理系统？
- 如何实现灵活的权限控制？
- 配置优先级如何设计？
- 如何防止敏感信息泄露？
- 如何实现配置的热重载？

**[相关文件]**
- `genecode/session/compactor.py` - 会话压缩器
- `genecode/session/advanced.py` - 会话回滚和分叉
- `genecode/session/share.py` - 会话分享管理
- `genecode/storage/share_db.py` - SQLite 持久化

---

## 试一试

### 运行命令
```sh
cd genecode

# 运行会话和权限测试
pytest tests/unit/test_session.py tests/unit/test_permission.py -v

# 测试会话管理
python -c "
from genecode.session import get_session_manager, Message

# 创建会话
manager = get_session_manager()
session = manager.create_session('/tmp/test')
print(f'会话 ID: {session.id}')

# 添加消息
session.add_message(Message(role='user', content='你好'))
session.add_message(Message(role='assistant', content='你好！'))
print(f'消息数: {len(session.messages)}')
"

# 测试权限引擎
python -c "
from genecode.permission import PermissionEngine, PermissionAction

engine = PermissionEngine()
engine.add_rules_from_config({
    'bash': 'ask',
    'write': {'patterns': {'*.env': 'ask', '*': 'allow'}}
})

# 检查权限
print('git status:', engine.check('bash', 'git status'))
print('write .env:', engine.check('write', '.env'))
print('write test.py:', engine.check('write', 'test.py'))
"
```

### 示例 Prompt
1. `让 AI 尝试写入 .env 文件，观察权限提示`
2. `让 AI 执行 git status，观察是否需要确认`
3. `连续发送多条消息，验证会话历史保持`

### 预期输出
```
会话 ID: abc-123-def
消息数: 2
git status: PermissionAction.ASK
write .env: PermissionAction.ASK
write test.py: PermissionAction.ALLOW
```

### 验证方法
- [ ] 会话能正确创建和管理
- [ ] 消息历史正确保存
- [ ] 权限引擎正确匹配规则
- [ ] 敏感文件 (.env) 需要 ASK

---

**[下一章：06. 设计模式](./06-design-patterns.md)**
