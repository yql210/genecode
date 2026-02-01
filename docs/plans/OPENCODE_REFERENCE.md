# OpenCode 参考说明

## 项目关系

GeneCode 是一个**教培性质**的项目，在设计上参考了 [OpenCode](https://github.com/anomalyco/opencode) 的架构和功能理念。

### 核心差异

| 方面 | OpenCode | GeneCode |
|------|----------|----------|
| **技术栈** | TypeScript + Bun + SolidJS | Python + LangChain + LangGraph |
| **目标** | 生产级 AI 编程代理 | 教学性质，学习现代 Python 后端开发 |
| **架构** | 客户端/服务器模式，TUI 为主要客户端 | 分层架构，支持多种客户端类型 |
| **状态管理** | 自定义状态机 | LangGraph 状态机 |
| **代码风格** | 生产代码，强调简洁 | 教培代码，强调注释和说明 |

### 设计借鉴

GeneCode 在以下方面参考了 OpenCode 的设计：

#### 1. 代理系统
```
OpenCode:
  - build 代理：完全访问权限
  - plan 代理：只读，探索和分析
  - general 代理：复杂搜索和多步骤任务

GeneCode:
  - BuildAgent：完全访问权限的开发代理
  - PlanAgent（规划中）：任务规划代理
  - ExploreAgent（规划中）：代码探索代理
```

#### 2. 工具系统
```
OpenCode 工具:
  - bash：执行 shell 命令
  - edit：编辑文件
  - grep：搜索内容
  - glob：文件匹配
  - read：读取文件
  - write：写入文件

GeneCode 工具（对应实现）:
  - BashTool：genecode/core/tool/tools/bash.py
  - WriteTool：genecode/core/tool/tools/write.py
  - GrepTool：genecode/core/tool/tools/grep.py
  - GlobTool：genecode/core/tool/tools/glob.py
  - ReadTool：genecode/core/tool/tools/read.py
```

#### 3. 权限系统
```
OpenCode 权限模式:
  - ALLOW：直接允许
  - DENY：拒绝执行
  - ASK：询问用户

GeneCode 权限引擎:
  - PermissionAction.ALLOW
  - PermissionAction.DENY
  - PermissionAction.ASK
  实现：genecode/permission/__init__.py
```

#### 4. 会话管理
```
OpenCode:
  - 会话持久化
  - 消息历史记录
  - 多会话支持

GeneCode:
  - Phase 1：内存存储（简化实现）
  - Phase 2：文件持久化
  实现：genecode/session/__init__.py
```

### 实现差异

#### 1. 技术栈选择
```
OpenCode 选择 TypeScript 是为了：
  - 类型安全的客户端代码
  - 跨平台桌面应用
  - 前端框架生态

GeneCode 选择 Python 是为了：
  - AI/ML 生态系统的丰富性
  - LangChain/LangGraph 的成熟度
  - 教学友好性
  - 快速原型开发
```

#### 2. 状态机实现
```
OpenCode: 自定义状态机实现
  - 更轻量级
  - 完全控制
  - TypeScript 特定优化

GeneCode: LangGraph 状态机
  - 标准化工作流定义
  - 可视化调试
  - 更好的扩展性
```

#### 3. 架构差异
```
OpenCode 架构:
  ┌─────────┐    ┌─────────┐    ┌─────────┐
  │   TUI   │    │   Web   │    │ Desktop │
  │  Client │    │  Client │    │  App    │
  └────┬────┘    └────┬────┘    └────┬────┘
       │              │              │
       └──────────────┼──────────────┘
                      │
              ┌───────▼────────┐
              │  HTTP/WebSocket │
              │     Server      │
              └─────────────────┘

GeneCode 架构（Phase 2）:
  ┌─────────┐    ┌─────────┐    ┌─────────┐
  │   CLI   │    │   Web   │    │   SDK   │
  │  Client │    │  Client │    │         │
  └────┬────┘    └────┬────┘    └────┬────┘
       │              │              │
       └──────────────┼──────────────┘
                      │
              ┌───────▼────────┐
              │  FastAPI Server │
              │ + WebSocket     │
              └───────┬─────────┘
                      │
      ┌───────────────┼───────────────┐
      ▼               ▼               ▼
┌───────────┐  ┌───────────┐  ┌───────────┐
│ Agent     │  │ Session   │  │ Permission│
│ Router    │  │ Manager   │  │ Engine    │
└───────────┘  └───────────┘  └───────────┘
```

### 学习价值

GeneCode 作为教培项目，参考 OpenCode 的设计有以下学习价值：

1. **架构设计**：学习如何设计一个可扩展的 AI Agent 系统
2. **权限控制**：理解细粒度权限控制的重要性
3. **多代理协作**：学习不同代理角色的设计
4. **工具系统**：掌握可扩展工具注册表的实现

### 代码对比示例

#### 工具注册（OpenCode 风格）
```typescript
// OpenCode: TypeScript 实现
class ToolRegistry {
  private tools = new Map<string, Tool>();

  register(tool: Tool): void {
    this.tools.set(tool.name, tool);
  }

  get(name: string): Tool | undefined {
    return this.tools.get(name);
  }
}
```

#### 工具注册（GeneCode 实现）
```python
# GeneCode: Python 实现（带教培注释）
class ToolRegistry:
    """工具注册表

    【设计模式】注册表模式
        集中管理所有可用工具

    【技术点】单例模式
        全局只有一个注册表实例
    """

    def __init__(self):
        self._tools: Dict[str, Tool] = {}

    def register(self, tool: Tool) -> None:
        """注册工具

        Args:
            tool: 工具实例

        Raises:
            ValueError: 工具名称已存在
        """
        if tool.name in self._tools:
            raise ValueError(f"工具已存在: {tool.name}")
        self._tools[tool.name] = tool
```

### 致谢与参考

- **OpenCode 项目**: https://github.com/anomalyco/opencode
- **OpenCode 文档**: https://opencode.ai/docs
- **设计灵感**: GeneCode 的代理类型、工具系统、权限控制设计受到 OpenCode 的启发

### 许可证说明

GeneCode 使用 MIT 许可证，与 OpenCode 的许可证兼容。
