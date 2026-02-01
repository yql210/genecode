# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

GeneCode is an educational AI programming agent platform built with Python, LangChain, and LangGraph. It serves as a teaching project with comprehensive Chinese documentation, implementing concepts inspired by [OpenCode](https://github.com/anomalyco/opencode) (a production-grade TypeScript implementation).

**Key Characteristics:**
- Educational project with extensive Chinese comments and documentation
- Multi-agent architecture with 5 agent types (build, plan, explore, debug, general)
- Extensible tool system (read, write, bash, glob, grep)
- Provider-agnostic LLM support (Anthropic, OpenAI planned)
- CLI client with full educational standard annotations

## Development Commands

### Installation

```bash
# Install in editable mode with dev dependencies
pip install -e .[dev]

# Or using conda
conda env create -f environment.yml
conda activate genecode
```

### Running

```bash
# Start interactive session
genecode run

# Send single message
genecode run "help me write a function"

# Use specific agent
genecode run -a plan "analyze this project"

# List sessions
genecode session -l

# Resume session
genecode run -s <session-id>

# View configuration
genecode config -s
```

### CLI Commands Reference

| Command | Description | Example |
|---------|-------------|---------|
| `genecode run [MSG]` | Start interactive session or send message | `genecode run "hello"` |
| `genecode prompt [MSG]` | Alias for run command | `genecode prompt "help"` |
| `genecode run -s <ID>` | Resume existing session | `genecode run -s abc-123` |
| `genecode run -a <agent>` | Use specific agent | `genecode run -a explore` |
| `genecode session -l` | List all sessions | `genecode session -l` |
| `genecode session -d <ID>` | Delete session | `genecode session -d abc-123` |
| `genecode config -s` | Show configuration | `genecode config -s` |

### Testing

```bash
# Run all tests
pytest

# Run specific test file
pytest tests/unit/test_config.py

# Run with coverage
pytest --cov=genecode --cov-report=html

# Run only unit/integration tests
pytest tests/unit/
pytest tests/integration/

# Run specific test class or method
pytest tests/unit/test_config.py::TestConfigModel::test_create_config
```

### Code Quality

```bash
# Format code (line length: 100)
black genecode tests

# Check code style
ruff check genecode tests

# Type checking
mypy genecode
```

## Architecture

### Core Components

```
genecode/
├── core/
│   ├── agent/         # Agent system (5 agent types, AgentFactory)
│   ├── llm/           # LLM providers (Anthropic, streaming support)
│   ├── tool/          # Tool system (base, registry, implementations)
│   ├── agent/         # Agent router for automatic agent selection
│   ├── subagent/      # Subagent system for task delegation
│   ├── todo/          # TODO management system
│   └── graph/         # LangGraph workflows (placeholder for Phase 2)
├── session/           # Session management (in-memory)
├── permission/        # Permission engine (ALLOW/DENY/ASK actions)
├── storage/           # Storage layer (for Phase 2 persistence)
├── server/            # Web server (FastAPI, WebSocket - Phase 2)
└── config/            # Configuration loading (global, project, env)

client/
└── cli/               # CLI client (Typer + Rich, fully annotated)
```

**Data Flow:**
```
User CLI → Agent.run() → LLM Provider → Response Stream
                     ↓
              Tool Calls → Permission Check → Tool Execution → Results
```

### CLI Client Architecture

```
client/cli/__init__.py
├── Module Header
│   ├── Architecture diagram (ASCII)
│   ├── Design patterns list
│   ├── Technical points list
│   └── Related files
├── Output Utilities (Facade Pattern)
│   ├── print_markdown()
│   ├── print_info()
│   ├── print_success()
│   └── print_error()
├── Commands (Command Pattern)
│   ├── run_command() - Main entry point
│   ├── session_command() - Session management
│   └── config_command() - Configuration display
└── Main Entry (Facade Pattern)
    └── main()
```

**CLI Educational Features:**
- Full architecture diagram in module header
- Design pattern annotations (【设计模式】)
- Technical point labels (【技术点】)
- Execution flow diagrams (ASCII art)
- Complete docstrings (Args/Examples/See Also)

### Tool System

Tools use a registry pattern with automatic discovery:

1. **Base Class**: `Tool[T]` - Generic base with `execute()` method
2. **Registration**: Use `@register_tool` decorator or `ToolRegistry.register()`
3. **Permission**: Set `permission_required=True` for permission-gated tools

Adding a new tool:
```python
from genecode.core.tool import Tool, register_tool
from pydantic import BaseModel

class MyInput(BaseModel):
    file_path: str

@register_tool("my_tool")
class MyTool(Tool[MyInput]):
    async def execute(self, input: MyInput, context: ToolContext) -> ToolOutput:
        # Implementation here
        pass
```

### Permission Engine

Three action types: `ALLOW`, `DENY`, `ASK`

Pattern-based rule matching with wildcards:
```yaml
permission:
  write:
    patterns:
      "*.env": "ask"
      "*": "allow"
  bash: "ask"
```

Rules are checked in priority order; first match wins.

### LLM Integration

Provider-agnostic abstraction via `LLMProvider` interface:

```python
# Create provider
provider = LLMProviderFactory.create("anthropic", config)

# Stream response
async for chunk in provider.stream(messages):
    print(chunk, end="")
```

Supported providers (Phase 1):
- Anthropic (Claude)

### Agent Types

| Agent | Name | Permissions | Use Case |
|-------|------|-------------|----------|
| `build` | Build Agent | Full access | Writing code, modifying files, executing commands |
| `plan` | Plan Agent | Read-only | Requirements analysis, planning, code review |
| `explore` | Explore Agent | Read-only | Fast codebase exploration, file search |
| `debug` | Debug Agent | Ask | Debugging, error location, fix suggestions |
| `general` | General Agent | Allow | Multi-step task execution |

## Educational Code Standards

**This is an educational project.** All code must follow these standards:

1. **Chinese Comments**: All comments and docstrings use Chinese
2. **Design Pattern Annotations**: Label patterns used (e.g., `【设计模式】工厂模式`)
3. **Technical Point Labels**: Explain concepts with `【技术点】` tags
4. **Execution Flow Diagrams**: Complex functions include ASCII flow diagrams
5. **File References**: Link related files in docstrings
6. **Complete Documentation**: Every public function/class has full docstrings with Examples

See `docs/plans/EDUCATIONAL_CODING_GUIDE.md` for detailed templates and examples.

### Code Template

```python
# ============================================================
# 功能名称 (English Name)
# ============================================================
# 【设计模式】Pattern Name - Purpose
# 【相关文件】Related files listed here
# ============================================================

class MyClass:
    """类描述

    【设计模式】设计模式名称 - 用途说明

    【技术点】关键实现原理

    【执行流程】
        ╔════════════════════════════════════════════════════════════╗
        ║ Step 1: 第一步                                           ║
        ║   → action                                                ║
        ╠════════════════════════════════════════════════════════════╣
        ║ Step 2: 第二步                                           ║
        ╚════════════════════════════════════════════════════════════╝

    Args:
        参数说明

    Raises:
        可能抛出的异常

    Examples:
        >>> 使用示例

    See Also:
        相关文件引用
    """
    pass
```

### CLI Module Template

The CLI module (`client/cli/__init__.py`) demonstrates the highest educational standard with:

1. **Module Header** containing:
   - Architecture diagram
   - Design patterns used (5 patterns)
   - Technical points (6 categories)
   - Related files list

2. **Function Documentation** containing:
   - Design pattern annotation
   - Execution flow diagram (for complex functions)
   - Technical point explanation
   - Args with detailed descriptions
   - Examples section
   - See Also section

Example from the CLI:
```python
def run_command(...) -> None:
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
        message: 用户消息（可选）。提供则进入单条消息模式
        session: 会话 ID（可选）。提供则恢复现有会话
        agent: 代理名称。默认 "build"

    Examples:
        >>> genecode run "你好"
        >>> genecode run -a plan "分析项目"

    See Also:
        - AgentFactory: 代理工厂，创建不同类型的代理
        - SessionManager: 会话管理器，管理会话生命周期
    """
```

## Configuration

Config sources (low to high priority):
1. `~/.config/genecode/config.yaml` - Global config
2. `./genecode.yaml` - Project config
3. Environment variables `GENECODE_*`

Example config:
```yaml
model: "anthropic/claude-sonnet-4"

provider:
  anthropic:
    api_key: "${ANTHROPIC_API_KEY}"

permission:
  bash: "ask"
  write:
    patterns:
      "*.env": "ask"
      "*": "allow"
```

## Development Phases

The project follows a 6-phase development plan (see `docs/plans/README.md`):

1. **Phase 1**: MVP Core (current) - Basic agent + tools + permissions + CLI
2. **Phase 2**: Server + Multi-Agent - Web service + specialized agents
3. **Phase 3**: ACP Protocol - Standard protocol compatibility
4. **Phase 4**: Bash Parsing - Command parsing with tree-sitter
5. **Phase 5**: Plugin System - Extensible plugin architecture
6. **Phase 6**: Advanced Features - LSP/MCP integration

## Technology Stack

- **Language**: Python 3.11+
- **AI Framework**: LangChain + LangGraph
- **LLM Providers**: Anthropic (primary), OpenAI (planned)
- **Web**: FastAPI + Uvicorn (Phase 2)
- **CLI**: Typer + Rich
- **Data Validation**: Pydantic v2
- **Testing**: pytest + pytest-asyncio (214 tests)
- **Code Quality**: black (100 char line length), ruff, mypy

## Key Design Patterns

- **Strategy Pattern**: Different agent types (BuildAgent, PlanAgent, ExploreAgent, DebugAgent, GeneralAgent)
- **Factory Pattern**: AgentFactory, LLMProviderFactory
- **Registry Pattern**: ToolRegistry for tool discovery
- **State Pattern**: AgentState for execution state
- **Chain of Responsibility**: Permission rule matching
- **Command Pattern**: CLI commands (run, session, config)
- **Facade Pattern**: print_* functions, main() entry point
- **Singleton Pattern**: get_session_manager(), console

## Comparison with OpenCode

| Aspect | OpenCode | GeneCode |
|--------|----------|----------|
| Language | TypeScript | Python |
| Runtime | Bun 1.3+ | CPython 3.11+ |
| Agent Framework | Custom | LangGraph |
| Purpose | Production | Educational |

See `docs/plans/OPENCODE_REFERENCE.md` for detailed design comparisons.
