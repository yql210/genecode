# GeneCode

> 企业级 AI 编程代理平台 - 教培性质项目

![Python](https://img.shields.io/badge/Python-3.11+-blue.svg)
![License](https://img.shields.io/badge/License-MIT-green.svg)
![Phase](https://img.shields.io/badge/Phase-1%20MVP-yellow.svg)
![Status](https://img.shields.io/badge/Status-90%25%20Complete-green.svg)

## 简介

GeneCode 是一个教培性质的企业级 AI 编程代理平台项目。它不仅是一个功能完整的 AI 编程助手，更是一个学习现代 Python 后端开发的教学资源。

**当前状态：Phase 1 MVP 基本完成** - 核心功能已实现，可以正常与 Claude 对话并使用工具操作文件系统。

### 核心特性

#### 已实现 (Phase 1) ✅

- **LLM 集成** - 支持 Anthropic Claude，流式响应
- **工具系统** - 5 个核心工具：read, write, bash, grep, glob
- **权限控制** - ALLOW/DENY/ASK 三级权限，支持通配符模式匹配
- **会话管理** - 内存会话存储，支持多会话管理
- **CLI 客户端** - 基于 Typer + Rich 的交互式命令行界面
- **配置管理** - 多源配置加载（全局/项目/环境变量）

#### 规划中 (Phase 2+) 🚧

- OpenAI/Google 等多 LLM 提供商支持
- 多代理架构 (PlanAgent, ExploreAgent)
- Web 服务器 + WebSocket 支持
- LangGraph 工作流编排
- 持久化存储
- ACP 协议兼容
- Bash 命令解析 (tree-sitter)
- 插件系统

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
genecode

# 发送单条消息
genecode "帮我写一个 Python 快速排序函数"

# 列出所有会话
genecode session -l

# 查看当前配置
genecode config -s
```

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
│   │   ├── agent/         # 代理系统 (BuildAgent)
│   │   ├── llm/           # LLM 集成 (Anthropic)
│   │   ├── tool/          # 工具系统 (5个核心工具)
│   │   └── graph/         # LangGraph 工作流 (占位)
│   ├── session/           # 会话管理 (内存存储)
│   ├── permission/        # 权限系统 (ALLOW/DENY/ASK)
│   └── config/            # 配置管理
├── client/cli/            # CLI 客户端
├── tests/                 # 测试套件
│   ├── unit/             # 单元测试
│   └── integration/      # 集成测试
└── docs/                  # 文档
    ├── plans/            # 开发计划
    │   ├── phase-01-mvp-core.md         # 当前阶段
    │   ├── phase-02-server-multiagent.md # 下一阶段
    │   └── ...
    └── langchain-langgraph-guide/       # LangChain/LangGraph 教程
```

## 架构概览

```
┌─────────┐     ┌─────────────┐     ┌─────────────┐
│  CLI    │────▶│  BuildAgent │────▶│ LLM Provider│
│ Client  │     │             │     │ (Anthropic) │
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
```

## 教培性质代码

本项目是教培性质的，所有代码都遵循《[教培性质代码开发指南](docs/plans/EDUCATIONAL_CODING_GUIDE.md)》。

### 代码特点

- ✅ **中文注释** - 所有注释使用中文
- ✅ **设计模式标注** - 清楚标注使用的设计模式
- ✅ **技术点说明** - 用【技术点】标签解释实现原理
- ✅ **源码引用指引** - 标注相关文件位置
- ✅ **完整文档字符串** - 每个函数/类都有详细文档

### 代码示例

```python
# ============================================================
# 工具注册器 (Tool Registry)
# ============================================================
# 【设计模式】注册表模式 - 集中管理所有工具
# 【相关文件】
#   - genecode/core/tool/tool.py (工具基类)
#   - genecode/core/tool/tools/ (具体工具实现)
# ============================================================

class ToolRegistry:
    """工具注册表

    【技术点】单例模式 - 确保全局只有一个注册表实例
    """

    _instance: Optional["ToolRegistry"] = None
```

## 开发路线图

项目采用敏捷开发方式，分为 6 个阶段：

| 阶段 | 状态 | 描述 |
|------|------|------|
| [Phase 1: MVP 核心](docs/plans/phase-01-mvp-core.md) | 🟢 90% | 基础功能，当前阶段 |
| [Phase 2: 服务器与多代理](docs/plans/phase-02-server-multiagent.md) | ⚪ 规划 | Web 服务 + 多代理 |
| [Phase 3: ACP 协议](docs/plans/phase-03-acp-protocol.md) | ⚪ 规划 | 标准协议兼容 |
| [Phase 4: Bash 解析](docs/plans/phase-04-bash-parsing.md) | ⚪ 规划 | 命令智能解析 |
| [Phase 5: 插件系统](docs/plans/phase-05-plugin-system.md) | ⚪ 规划 | 插件架构 |
| [Phase 6: 高级功能](docs/plans/phase-06-advanced-features.md) | ⚪ 规划 | LSP/MCP 集成 |

详细设计文档：[2025-01-31-genecode-design.md](docs/plans/2025-01-31-genecode-design.md)

## 技术栈

- **语言**: Python 3.11+
- **AI 框架**: LangChain + LangGraph
- **LLM**: Anthropic Claude
- **CLI**: Typer + Rich
- **数据验证**: Pydantic v2
- **测试**: pytest + pytest-asyncio
- **代码质量**: black, ruff, mypy

## 参考与致谢

### 设计灵感

GeneCode 的设计受到 [OpenCode](https://github.com/anomalyco/opencode) 的启发。

| OpenCode 功能 | GeneCode 对应实现 |
|--------------|-------------------|
| build/plan 代理系统 | `genecode/core/agent/` (当前仅 BuildAgent) |
| 工具系统 (bash/edit/grep) | `genecode/core/tool/` |
| 权限控制 (ALLOW/DENY/ASK) | `genecode/permission/` |
| 会话管理 | `genecode/session/` |
| 客户端/服务器架构 | Phase 2 规划 |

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
