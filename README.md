# GeneCode

> 企业级 AI 编程代理平台 - 教培性质项目

![Python](https://img.shields.io/badge/Python-3.11+-blue.svg)
![License](https://img.shields.io/badge/License-MIT-green.svg)
![Phase](https://img.shields.io/badge/Phase-6%20Advanced%20Features-brightgreen.svg)
![Status](https://img.shields.io/badge/Status-Advanced%20Features%20Complete-brightgreen.svg)
![Tests](https://img.shields.io/badge/Tests-848%20Passing-brightgreen.svg)

## 简介

GeneCode 是一个受 [OpenCode](https://github.com/anomalyco/opencode) 启发的 **Python 教育项目**，旨在通过实际代码教授 LangChain 和 LangGraph 等 AI Agent 开发技术。

### 项目定位

| 方面 | OpenCode | GeneCode |
|------|----------|----------|
| **主要语言** | TypeScript | Python |
| **核心目标** | 生产环境使用 | 教育学习 |
| **AI 框架** | 自定义实现 | LangGraph (Phase 2) |
| **代码风格** | 专业标准 | 教学注释 (中文) |

### 适用场景

✅ **适合学习：**
- LangChain/LangGraph 基础概念
- AI Agent 架构设计
- 工具系统实现
- 权限引擎设计
- 多代理协作模式

❌ **不适合：**
- 生产环境部署
- 高性能场景
- 大规模团队使用

**当前状态：Phase 6 高级功能已完成** - 核心功能完整，CLI 客户端功能齐全，ACP REST API 已实现，支持标准协议通信，Bash 命令智能解析已完成，可扩展插件系统已实现，LSP/MCP/PTY 集成已完成，会话高级功能已实现。

### 核心特性

#### 已实现 (Phase 1-6) ✅

- **LLM 集成** - 支持 Anthropic Claude，流式响应
- **多代理系统** - 5 种代理类型：build, plan, explore, debug, general
- **工具系统** - 5 个核心工具：read, write, bash, grep, glob
- **Bash 命令解析** - Tree-sitter 解析器，精确权限控制
  - 命令元数系统 (BashArity)
  - 访问模式提取
  - 目录访问检测
  - 项目边界判断
- **权限控制** - ALLOW/DENY/ASK 三级权限，支持通配符模式匹配
- **会话管理** - 内存会话存储，支持多会话管理
- **CLI 客户端** - 基于 Typer + Rich 的交互式命令行界面，符合教培标准
- **配置管理** - 多源配置加载（全局/项目/环境变量）
- **Web 服务器** - FastAPI + WebSocket 支持
- **ACP 协议** - 标准 Agent Client Protocol 支持
  - REST API 端点（初始化、会话管理、提示、工具）
  - 会话状态管理
  - 事件系统与 WebSocket 广播
  - 工具格式适配
- **插件系统** - 可扩展的插件架构
  - 插件生命周期管理
  - 钩子系统（生命周期/事件/工具/消息/权限）
  - 工具注册和装饰器
  - 插件管理器
  - 示例插件（Hello World、Git 助手）
- **LSP 集成** - Language Server Protocol 支持
  - JSON-RPC 2.0 通信
  - Python LSP (pylsp) 客户端
  - 代码诊断、符号查找、自动补全
  - 单例管理器和对象池
- **MCP 集成** - Model Context Protocol 双向支持
  - 客户端模式：调用外部 MCP 工具
  - 服务器模式：对外暴露 GeneCode 工具
  - stdio/SSE 传输层
  - JSON-RPC 2.0 消息协议
- **PTY 支持** - 伪终端支持交互式命令
  - ptyprocess 封装
  - 非阻塞流式输出
  - 会话管理器
- **会话高级功能** - 压缩、回滚、分叉、分享
  - LLM 摘要压缩（滑动窗口算法）
  - 会话回滚到指定消息
  - 会话分叉创建副本
  - SQLite 分享存储（访问限制、过期机制）
- **命令系统** - 命令注册和执行
  - 命令注册表
  - 模板渲染执行器
- **事件总线** - 发布-订阅事件系统
  - 异步事件分发
  - 优先级队列

#### 规划中 (Phase 7+) 🚧

- OpenAI/Google 等多 LLM 提供商支持
- 持久化存储扩展

---

## LangGraph 集成状态

### Phase 1 (当前实现)
- 使用自定义实现的 Agent 工作流
- 核心功能完整可用
- 适合学习 Agent 基础概念
- 位置：`genecode/core/agent/__init__.py:358-433`

### Phase 2 (计划中)
- 完整集成 LangGraph 框架
- 支持可视化工作流 (StateGraph)
- 更强大的状态管理
- 支持条件边、并行边等高级特性

**如需提前体验 Phase 2 功能：**
```bash
pip install -e ".[langgraph]"
```

**说明：** 当前项目声明了 LangChain/LangGraph 依赖，但 Phase 1 使用的是自定义简化实现以降低学习门槛。Phase 2 将完成完整集成。

## 快速开始

### 安装

```bash
# 克隆仓库
git clone https://github.com/genecode/genecode.git
cd genecode

# 创建虚拟环境（推荐）
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# 安装依赖
pip install -e .

# 设置 API 密钥
export ANTHROPIC_API_KEY="sk-ant-xxx"
```

### 使用

```bash
# 启动交互式会话
genecode run

# 发送单条消息
genecode run "帮我写一个 Python 快速排序函数"

# 使用特定代理
genecode run -a plan "分析这个项目的架构"

# 恢复会话
genecode run -s <session-id>

# 列出所有会话
genecode session -l

# 删除指定会话
genecode session -d <session-id>

# 查看当前配置
genecode config -s
```

### CLI 命令参考

| 命令 | 说明 | 示例 |
|------|------|------|
| `genecode run [MSG]` | 启动交互式会话或发送单条消息 | `genecode run "hello"` |
| `genecode prompt [MSG]` | run 命令的别名 | `genecode prompt "help"` |
| `genecode run -s <ID>` | 恢复指定会话 | `genecode run -s abc-123` |
| `genecode run -a <agent>` | 使用指定代理 | `genecode run -a explore` |
| `genecode session -l` | 列出所有会话 | `genecode session -l` |
| `genecode session -d <ID>` | 删除指定会话 | `genecode session -d abc-123` |
| `genecode config -s` | 显示当前配置 | `genecode config -s` |

### 交互式会话命令

在交互式会话中，可以使用以下命令：

- `exit` / `quit` / `q` - 退出会话
- `help` - 显示帮助信息

### 配置

创建配置文件 `~/.config/genecode/config.yaml`：

```yaml
# 模型选择
model: "anthropic/claude-sonnet-4"

# LLM 提供商配置
provider:
  anthropic:
    api_key: "${ANTHROPIC_API_KEY}"

# 权限配置
permission:
  bash: "ask"           # bash 命令需要询问
  write:
    patterns:
      "*.env": "ask"    # 敏感文件询问
      "*": "allow"      # 其他文件允许
```

## 开发

### 运行测试

```bash
# 运行所有测试
pytest

# 运行特定测试文件
pytest tests/unit/test_agent.py

# 查看测试覆盖率
pytest --cov=genecode --cov-report=html
open htmlcov/index.html
```

### 代码质量

```bash
# 格式化代码 (line-length: 100)
black genecode tests

# 检查代码风格
ruff check genecode tests

# 类型检查
mypy genecode
```

### 项目结构

```
genecode/
├── genecode/               # 核心包
│   ├── core/              # 核心组件
│   │   ├── agent/         # 代理系统 (BuildAgent/PlanAgent/...)
│   │   ├── llm/           # LLM 集成 (Anthropic)
│   │   ├── tool/          # 工具系统
│   │   │   ├── parser/    # 命令解析器 (Phase 4)
│   │   │   │   ├── arity.py       # BashArity 元数系统
│   │   │   │   ├── bash.py        # Tree-sitter 解析器
│   │   │   │   └── extractor.py   # 访问模式提取器
│   │   │   └── tools/     # 核心工具 (5个)
│   │   ├── agent/         # 代理路由器
│   │   ├── subagent/      # 子代理系统
│   │   ├── todo/          # TODO 管理系统
│   │   └── graph/         # LangGraph 工作流
│   ├── extensions/        # 扩展模块 (Phase 6 新增)
│   │   ├── lsp/           # LSP 集成
│   │   │   ├── protocol.py    # LSP 协议常量
│   │   │   ├── client.py      # LSP 客户端基类
│   │   │   ├── manager.py     # LSP 管理器
│   │   │   └── python.py      # Python LSP 客户端
│   │   ├── mcp/           # MCP 集成
│   │   │   ├── transport.py   # 传输层抽象
│   │   │   ├── client.py      # MCP 客户端
│   │   │   ├── server.py      # MCP 服务器
│   │   │   └── manager.py     # MCP 管理器
│   │   └── pty/           # PTY 支持
│   │       ├── session.py     # PTY 会话
│   │       └── manager.py     # PTY 管理器
│   ├── plugin/            # 插件系统 (Phase 5)
│   │   ├── base.py        # 插件基类
│   │   ├── manager.py     # 插件管理器
│   │   ├── hooks.py       # 钩子接口
│   │   ├── tool.py        # 工具基类和装饰器
│   │   └── context.py     # 插件上下文
│   ├── session/           # 会话管理
│   │   ├── advanced.py    # 高级功能 (Phase 6)
│   │   ├── compactor.py   # 会话压缩器 (Phase 6)
│   │   └── share.py       # 会话分享 (Phase 6)
│   ├── permission/        # 权限系统 (ALLOW/DENY/ASK)
│   ├── storage/           # 存储层
│   │   └── share_db.py    # SQLite 存储 (Phase 6)
│   ├── server/            # Web 服务器
│   ├── command/           # 命令系统 (Phase 6)
│   └── event/             # 事件总线 (Phase 6)
├── client/                # 客户端
│   └── cli/               # CLI 客户端 (Typer + Rich)
├── examples/              # 示例代码
│   └── plugins/           # 示例插件
├── tests/                 # 测试套件 (848 tests)
│   ├── unit/              # 单元测试
│   ├── core/              # 核心模块测试
│   ├── extensions/        # 扩展模块测试 (Phase 6)
│   ├── session/           # 会话测试 (Phase 6)
│   ├── plugin/            # 插件系统测试
│   └── integration/       # 集成测试 (Phase 6)
└── docs/                  # 文档
    ├── plans/             # 开发计划
    │   ├── phase-01-mvp-core.md         # MVP 核心
    │   ├── phase-02-server-multiagent.md # 服务器与多代理
    │   ├── phase-03-acp-protocol.md       # ACP 协议
    │   ├── phase-04-bash-parsing.md       # Bash 解析
    │   ├── phase-05-plugin-system.md      # 插件系统
    │   ├── phase-06-advanced-features.md  # 高级功能
    │   ├── AGILE_WORKFLOW_CHECKLIST.md    # 敏捷流程检查清单
    │   └── 2025-02-02-phase6-implementation.md  # Phase 6 实施计划
    └── langchain-langgraph-guide/       # LangChain/LangGraph 教程
```

## 架构概览

```
┌─────────┐     ┌─────────────┐     ┌─────────────┐
│  CLI    │────▶│   Agents    │────▶│ LLM Provider│
│ Client  │     │ (5 types)   │     │ (Anthropic) │
└─────────┘     └─────────────┘     └─────────────┘
                     │
                     ▼
              ┌─────────────┐     ┌─────────────┐
              │  Tool Calls │────▶│ Permission  │
              │             │     │   Engine    │
              └─────────────┘     └─────────────┘
                     │
                     ▼
              ┌─────────────────────────┐
              │  Tools (read/write/...  │
              └─────────────────────────┘

ACP REST API 架构:
┌──────────────┐     ┌─────────────────┐     ┌─────────────┐
│ HTTP Client  │────▶│ ACP REST API    │────▶│ ACP Agent   │
│ (REST/WS)    │     │ /acp/* endpoints│     │             │
└──────────────┘     └─────────────────┘     └─────────────┘
                              │
                              ▼
                       ┌─────────────────┐
                       │ ACP Session Mgr │
                       │ + Event System  │
                       └─────────────────┘
```

## 代理类型

| 代理 | 名称 | 权限 | 用途 |
|------|------|------|------|
| `build` | Build 代理 | 完全访问 | 编写代码、修改文件、执行命令 |
| `plan` | Plan 代理 | 只读 | 需求分析、创建计划、代码审查 |
| `explore` | Explore 代理 | 只读 | 快速代码库探索、文件查找 |
| `debug` | Debug 代理 | 询问 | 调试、错误定位、修复建议 |
| `general` | General 代理 | 允许 | 多步骤任务执行 |

## ACP 协议支持

GeneCode 实现了 ACP (Agent Client Protocol)，提供标准化的 REST API 接口。

### ACP REST API 端点

| 端点 | 方法 | 描述 |
|------|------|------|
| `/acp/initialize` | POST | 初始化 ACP 连接 |
| `/acp/sessions` | POST | 创建新会话 |
| `/acp/sessions/{id}` | GET | 加载已有会话 |
| `/acp/sessions/{id}/model` | PUT | 设置会话模型 |
| `/acp/sessions/{id}/mode` | PUT | 设置会话模式 |
| `/acp/sessions/{id}/prompt` | POST | 发送提示（支持流式） |
| `/acp/sessions/{id}/cancel` | POST | 取消操作 |
| `/acp/tools` | GET | 获取可用工具列表 |

### ACP 模块架构

```
genecode/acp/
├── types.py      # 请求/响应类型定义
├── session.py    # ACP 会话管理（装饰器模式）
├── agent.py      # ACP 代理接口
├── events.py     # 事件映射与广播
└── adapter.py    # 工具格式适配器
```

### 核心特性

- **会话装饰模式** - 在现有会话基础上添加 ACP 属性
- **事件系统** - 实时 WebSocket 广播
- **流式响应** - 支持 Server-Sent Events
- **工具适配** - 自动转换为 ACP 格式
- **权限集成** - 映射到内部权限系统

## 教培性质代码

本项目是教培性质的，所有代码都遵循《[教培性质代码开发指南](docs/plans/EDUCATIONAL_CODING_GUIDE.md)》。

### 代码特点

- ✅ **中文注释** - 所有注释使用中文
- ✅ **设计模式标注** - 清楚标注使用的设计模式（如【设计模式】工厂模式）
- ✅ **技术点说明** - 用【技术点】标签解释实现原理
- ✅ **执行流程图** - 复杂函数包含 ASCII 流程图
- ✅ **源码引用指引** - 标注相关文件位置
- ✅ **完整文档字符串** - 每个函数/类都有详细文档（Args/Returns/Examples/See Also）

### 代码示例

CLI 客户端代码示例（符合教培标准）：

```python
# ============================================================
# 命令: 运行 (run)
# ============================================================

def run_command(
    message: Optional[str] = typer.Argument(None),
    session: Optional[str] = typer.Option(None, "--session", "-s"),
    agent: str = typer.Option("build", "--agent", "-a")
) -> None:
    """运行 GeneCode

    【设计模式】命令模式 (Command Pattern)
        将用户请求封装为命令对象

    【执行流程】
        ╔═══════════════════════════════════════════════════════════════╗
        ║ Step 1: 获取 SessionManager (单例)                        ║
        ║ Step 2: 确定会话 (恢复或创建)                             ║
        ║ Step 3: 选择执行模式 (单条消息或交互式)                    ║
        ║ Step 4: REPL 循环 (交互式模式)                            ║
        ╚═════════════════════════════════════════════════════════════════╝

    【技术点】异步 I/O
        使用 asyncio 处理流式输出，避免阻塞

    Args:
        message: 用户消息（可选）
        session: 会话 ID（可选）
        agent: 代理名称

    Examples:
        >>> genecode run "你好"
        >>> genecode run -a plan "分析项目"

    See Also:
        - AgentFactory: 代理工厂
        - SessionManager: 会话管理器
    """
```

## 开发路线图

项目采用敏捷开发方式，分为 6 个阶段：

| 阶段 | 状态 | 描述 |
|------|------|------|
| [Phase 1: MVP 核心](docs/plans/phase-01-mvp-core.md) | ✅ 完成 | 基础功能 |
| [Phase 2: 服务器与多代理](docs/plans/phase-02-server-multiagent.md) | ✅ 完成 | Web 服务 |
| [Phase 3: ACP 协议](docs/plans/phase-03-acp-protocol.md) | ✅ 完成 | 标准协议兼容 |
| [Phase 4: Bash 解析](docs/plans/phase-04-bash-parsing.md) | ✅ 完成 | 命令智能解析 |
| [Phase 5: 插件系统](docs/plans/phase-05-plugin-system.md) | ✅ 完成 | 可扩展插件架构 |
| [Phase 6: 高级功能](docs/plans/phase-06-advanced-features.md) | ✅ 完成 | LSP/MCP/PTY 集成 |

详细设计文档：[2025-01-31-genecode-design.md](docs/plans/2025-01-31-genecode-design.md)

## 技术栈

- **语言**: Python 3.11+
- **LLM**: Anthropic Claude
- **AI 框架**:
  - Phase 1: 自定义工作流实现
  - Phase 2 (计划): LangChain + LangGraph
- **CLI**: Typer + Rich
- **数据验证**: Pydantic v2
- **命令解析**: tree-sitter + tree-sitter-bash
- **插件系统**: 动态模块加载，钩子系统
- **LSP 集成**: python-lsp-server, JSON-RPC 2.0
- **MCP 协议**: stdio/SSE 传输, JSON-RPC 2.0
- **PTY 支持**: ptyprocess
- **存储**: aiosqlite (SQLite)
- **测试**: pytest + pytest-asyncio (917 tests, 78% coverage)
- **代码质量**: black, ruff, mypy

## 插件系统

GeneCode 提供可扩展的插件系统，允许开发者添加自定义工具和钩子。

### 创建插件

```python
from genecode.plugin import Plugin, PluginContext, tool

class MyPlugin(Plugin):
    name = "my-plugin"
    version = "1.0.0"
    description = "My plugin"

    async def on_load(self, context: PluginContext):
        print(f"Loaded in {context['directory']}")

    def register_tools(self):
        @tool({
            "name": "my_tool",
            "description": "My tool",
            "parameters": {"arg": str},
            "execute": lambda args, ctx: f"Result: {args['arg']}"
        })
        class MyToolClass:
            pass

        return {"my_tool": MyToolClass()}
```

### 插件配置

在 `~/.config/genecode/plugins.yaml` 中配置：

```yaml
plugins:
  - name: "my-plugin"
    path: "/path/to/my_plugin.py"
    enabled: true
```

### 可用钩子

- `on_load` / `on_unload` - 生命周期钩子
- `on_event` - 事件监听
- `on_tool_execute_before` / `on_tool_execute_after` - 工具拦截
- `on_message` - 消息处理
- `on_permission_ask` - 权限干预

## 参考与致谢

### 设计灵感

GeneCode 的设计受到 [OpenCode](https://github.com/anomalyco/opencode) 的启发。

| OpenCode 功能 | GeneCode 对应实现 |
|--------------|-------------------|
| build/plan/explore 代理系统 | `genecode/core/agent/` (5 种代理) |
| 工具系统 (bash/edit/grep) | `genecode/core/tool/` (5 个工具) |
| 权限控制 (ALLOW/DENY/ASK) | `genecode/permission/` |
| 会话管理 | `genecode/session/` |
| 客户端/服务器架构 | `client/cli/` + Phase 2 规划 |

### 核心差异

| 项目 | OpenCode | GeneCode |
|------|----------|----------|
| 语言 | TypeScript | Python |
| 运行时 | Bun 1.3+ | CPython 3.11+ |
| 框架 | 自定义 | LangGraph |
| 定位 | 生产级 | 教培性质 |

详细说明请参阅：[OpenCode 参考文档](docs/plans/OPENCODE_REFERENCE.md)

## 许可证

MIT License

---

**注意**: 本项目为教培性质项目，主要用于学习现代 Python 后端开发和 AI 代理系统设计。如需生产环境使用，建议参考 [OpenCode](https://github.com/anomalyco/opencode)。
