# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

GeneCode is an educational AI programming agent platform built with Python, LangChain, and LangGraph. It serves as a teaching project with comprehensive Chinese documentation, implementing concepts inspired by [OpenCode](https://github.com/anomalyco/opencode) (a production-grade TypeScript implementation).

**Key Characteristics:**
- Educational project with extensive Chinese comments and documentation
- Multi-agent architecture with different permission levels
- Extensible tool system (read, write, bash, glob, grep)
- Provider-agnostic LLM support (Anthropic, OpenAI planned)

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
genecode

# Send single message
genecode "help me write a function"

# List sessions
genecode session -l

# Resume session
genecode -s <session-id>
```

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
│   ├── agent/         # Agent system (BuildAgent, AgentFactory)
│   ├── llm/           # LLM providers (Anthropic, streaming support)
│   ├── tool/          # Tool system (base, registry, implementations)
│   └── graph/         # LangGraph workflows (placeholder for Phase 2)
├── session/           # Session management (in-memory)
├── permission/        # Permission engine (ALLOW/DENY/ASK actions)
└── config/            # Configuration loading (global, project, env)
```

**Data Flow:**
```
User CLI → Agent.run() → LLM Provider → Response Stream
                     ↓
              Tool Calls → Permission Check → Tool Execution → Results
```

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

## Educational Code Standards

**This is an educational project.** All code must follow these standards:

1. **Chinese Comments**: All comments and docstrings use Chinese
2. **Design Pattern Annotations**: Label patterns used (e.g., `【设计模式】工厂模式`)
3. **Technical Point Labels**: Explain concepts with `【技术点】` tags
4. **File References**: Link related files in docstrings
5. **Complete Documentation**: Every public function/class has full docstrings with Examples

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

    Args:
        参数说明

    See Also:
        相关文件引用
    """
    pass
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

1. **Phase 1**: MVP Core (current) - Basic agent + tools + permissions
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
- **Testing**: pytest + pytest-asyncio
- **Code Quality**: black (100 char line length), ruff, mypy

## Key Design Patterns

- **Strategy Pattern**: Different agent types (BuildAgent, PlanAgent, ExploreAgent)
- **Factory Pattern**: AgentFactory, LLMProviderFactory
- **Registry Pattern**: ToolRegistry for tool discovery
- **State Pattern**: AgentState for execution state
- **Chain of Responsibility**: Permission rule matching

## Comparison with OpenCode

| Aspect | OpenCode | GeneCode |
|--------|----------|----------|
| Language | TypeScript | Python |
| Runtime | Bun 1.3+ | CPython 3.11+ |
| Agent Framework | Custom | LangGraph |
| Purpose | Production | Educational |

See `docs/plans/OPENCODE_REFERENCE.md` for detailed design comparisons.
