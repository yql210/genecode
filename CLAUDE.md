# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

GeneCode is an **educational AI coding agent platform** (Python教培性质项目) inspired by OpenCode. It teaches LangChain/LangGraph, AI Agent development, tool systems, permission engines, and multi-agent collaboration patterns.

**Key characteristics:**
- Educational focus with Chinese comments (中文注释)
- Phase 6 complete: LSP/MCP/PTY integration, plugin system, ACP protocol, advanced session features
- Not production-ready - use OpenCode for production deployments
- 945 tests passing, 75% coverage

## Common Development Commands

```bash
# Installation
pip install -e .              # Install in development mode
pip install -e ".[dev]"       # Install with dev dependencies
pip install -e ".[langgraph]" # Install with LangGraph (Phase 2)

# CLI Usage
genecode run                  # Start interactive session
genecode run "message"        # Single message
genecode run -s <session-id>  # Resume session
genecode run -a plan "task"   # Use specific agent
genecode session -l           # List sessions
genecode session -d <id>      # Delete session
genecode config -s            # Show config

# Testing
pytest                        # Run all tests
pytest tests/unit/            # Run unit tests
pytest tests/unit/test_agent.py -v  # Run specific file
pytest --cov=genecode --cov-report=html  # Coverage report

# Code Quality
black genecode tests          # Format code (line-length: 100)
ruff check genecode tests     # Lint code
mypy genecode                 # Type check
```

## Architecture Overview

### Core Components

```
genecode/
├── core/                     # Core agent system
│   ├── agent/               # 5 agent types: build, plan, explore, debug, general
│   ├── llm/                 # LLM providers (Anthropic, OpenAI, Zhipu)
│   ├── tool/                # Tool system with registry
│   ├── subagent/            # Subagent system
│   └── graph/               # LangGraph workflows (Phase 2)
├── session/                  # Session management
│   ├── advanced.py          # Compression, rollback, fork, share
│   ├── compactor.py         # LLM summary compression
│   └── share.py             # SQLite shared sessions
├── permission/               # ALLOW/DENY/ASK permission engine
├── plugin/                   # Plugin system with hooks
├── extensions/               # Phase 6 extensions
│   ├── lsp/                 # Language Server Protocol
│   ├── mcp/                 # Model Context Protocol (client/server)
│   └── pty/                 # Pseudo-terminal for interactive commands
├── acp/                      # Agent Client Protocol (REST API)
├── server/                   # FastAPI + WebSocket server
├── command/                  # Command system with templates
├── event/                    # Event bus (pub/sub)
├── storage/                  # SQLite storage for shared sessions
└── config/                   # Multi-source configuration

client/
└── cli/                      # Typer + Rich CLI client
```

### Agent Types

| Agent | Permissions | Use Case |
|-------|-------------|----------|
| `build` | Full access | Writing code, modifying files, running commands |
| `plan` | Read-only | Requirements analysis, planning, code review |
| `explore` | Read-only | Fast codebase exploration, file search |
| `debug` | Ask permissions | Debugging, error location, fix suggestions |
| `general` | Allow write/bash, ask | Multi-step task execution |

### Key Design Patterns

- **Strategy Pattern**: Different agents have different execution strategies
- **Factory Pattern**: AgentFactory, LLMProviderFactory, tool registry
- **Singleton Pattern**: SessionManager, ToolRegistry, PluginManager
- **Repository Pattern**: SessionManager for session storage
- **Template Method**: Agent base class defines workflow, subclasses customize
- **Observer Pattern**: Plugin hooks system
- **Facade Pattern**: CLI output functions, unified interfaces

### Tool System

Tools are registered in a global registry and can be restricted per agent:

```python
# Core tools (5): read, write, bash, glob, grep
registry = get_tool_registry()
tool = registry.get("read")
await tool.execute(input, context)
```

Tools must implement:
- `name`: Tool identifier
- `description`: For LLM understanding
- `input_schema`: Pydantic model for validation
- `execute()`: Async execution method

### Permission Engine

Three-tier permission system with pattern matching:

```python
# Actions: ALLOW, DENY, ASK
permission:
  bash: "ask"
  write:
    patterns:
      "*.env": "ask"
      "*": "allow"
```

Pattern matching supports:
- Exact: `".env"`
- Wildcard: `"*.py"`
- Prefix: `"git *"`

### LLM Providers

Model name format: `provider/model` or just `model` (defaults to anthropic)

```python
# Examples
"anthropic/claude-sonnet-4"  # Anthropic Claude
"zhipu/GLM-4.7"              # Zhipu AI
"gpt-4"                      # Defaults to anthropic provider
```

Factory dynamically loads providers:
- `anthropic`: Native Anthropic SDK
- `openai`, `zhipu`: OpenAI-compatible (uses `openai` package)

### Session Management

- **Storage**: In-memory (Phase 1), SQLite for sharing (Phase 6)
- **ID**: UUID v4 for distributed friendliness
- **Messages**: Immutable value objects
- **Advanced features** (Phase 6):
  - Compression: LLM summary with sliding window
  - Rollback: Revert to specific message
  - Fork: Create session copy
  - Share: SQLite storage with expiration

### Plugin System

Plugins extend functionality with:
- Lifecycle hooks (`on_load`, `on_unload`)
- Event hooks (`on_event`, `on_message`, `on_tool_execute_*`)
- Tool registration with `@tool` decorator
- Configuration in `~/.config/genecode/plugins.yaml`

### ACP Protocol

REST API endpoints at `/acp/*`:
- `POST /acp/initialize` - Initialize connection
- `POST /acp/sessions` - Create session
- `GET /acp/sessions/{id}` - Load session
- `PUT /acp/sessions/{id}/model` - Set model
- `POST /acp/sessions/{id}/prompt` - Send message (streaming)
- `GET /acp/tools` - List tools

### Configuration Loading Priority

1. Environment variables (`ANTHROPIC_API_KEY`)
2. Global config (`~/.config/genecode/config.yaml`)
3. Project config (`./.genecode/config.yaml`)
4. Default values

## Code Conventions

This is an **educational codebase** (教培性质代码) with specific conventions:

- **Comments**: All comments in Chinese
- **Design Pattern Labels**: Mark patterns like `【设计模式】工厂模式`
- **Technical Point Labels**: Mark techniques like `【技术点】异步 I/O`
- **Flow Diagrams**: ASCII art for complex functions
- **Cross-references**: Link related files like `genecode/core/agent/__init__.py:52`
- **Complete Docstrings**: Args/Returns/Examples/See Also

Example:
```python
"""函数描述

【设计模式】策略模式 - 不同输入采用不同处理策略
【技术点】异步生成器 - 使用 async for 和 yield

Args:
    param1: 参数说明

Returns:
    返回值说明

Examples:
    >>> example_call()

See Also:
    - related_function: description
"""
```

## Testing Conventions

- Test files: `test_<module>.py` in `tests/unit/`, `tests/core/`, `tests/extensions/`
- Test classes: `Test<ClassName>`
- Test methods: `test_<feature>_<scenario>`
- Use `@patch` for external dependencies (API calls)
- Mock with `AsyncMock` for async functions

## Important Notes

1. **Model name parsing**: `parse_model_name()` in `core/agent/__init__.py` handles `provider/model` format
2. **Tool execution**: All tools must go through permission engine first
3. **Streaming**: LLM responses use `AsyncIterator[Chunk]` for real-time output
4. **Multi-turn tools**: The `_run_llm()` method handles tool calling loops with max_iterations guard
5. **Package discovery**: Uses `find` directive in pyproject.toml - ensure new subpackages are included
6. **CLI entry point**: `client/cli:main` - must import and register commands at module load time
7. **Plugin loading**: Uses `importlib` for dynamic loading - errors should be isolated per plugin
8. **Session compression**: Uses LLM to summarize old messages, keeping recent context
9. **MCP bidirectional**: Can act as both client (calling external MCP tools) and server (exposing GeneCode tools)
10. **LSP object pooling**: Reuses LSP client instances for performance
