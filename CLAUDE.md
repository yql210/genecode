# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

GeneCode is an educational AI programming agent platform built with Python. It serves as a teaching project with comprehensive Chinese documentation, implementing concepts inspired by [OpenCode](https://github.com/anomalyco/opencode) (a production-grade TypeScript implementation).

**Key Characteristics:**
- Educational project with extensive Chinese comments and documentation
- Multi-agent architecture with 5 agent types (build, plan, explore, debug, general)
- Extensible tool system (read, write, bash, glob, grep)
- Provider-agnostic LLM support (Anthropic, OpenAI, 智谱AI)
- CLI client with full educational standard annotations

**Current Git Branch:** `fix/audit-findings`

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

### ACP REST API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/acp/initialize` | POST | Initialize ACP connection |
| `/acp/sessions` | POST | Create new session |
| `/acp/sessions/{id}` | GET | Load existing session |
| `/acp/sessions/{id}/model` | PUT | Set session model |
| `/acp/sessions/{id}/mode` | PUT | Set session mode |
| `/acp/sessions/{id}/prompt` | POST | Send prompt to agent |
| `/acp/sessions/{id}/cancel` | POST | Cancel operation |
| `/acp/tools` | GET | List available tools |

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

### Web Server

```bash
# Start FastAPI server
uvicorn genecode.server.main:app --reload

# With custom host/port
uvicorn genecode.server.main:app --host 0.0.0.0 --port 8000

# Or run directly
python -m genecode.server.main
```

## Architecture

### Core Components

```
genecode/
├── core/
│   ├── agent/         # Agent system (5 agent types, AgentFactory)
│   ├── llm/           # LLM providers (Anthropic, OpenAI, 智谱AI, streaming support)
│   ├── tool/          # Tool system
│   │   ├── parser/    # Command parser (Phase 4 - complete)
│   │   │   ├── arity.py       # BashArity system for command prefix generation
│   │   │   ├── bash.py        # Tree-sitter Bash parser
│   │   │   └── extractor.py   # Access pattern extractor
│   │   └── tools/     # Core tools (5 tools)
│   ├── agent/         # Agent router for automatic agent selection
│   ├── subagent/      # Subagent system for task delegation
│   ├── todo/          # TODO management system
│   └── graph/         # LangGraph workflows (placeholder for Phase 2)
├── acp/               # ACP protocol support (Phase 3 - complete)
│   ├── types.py       # ACP request/response types
│   ├── session.py     # ACP session management
│   ├── agent.py       # ACP agent interface
│   ├── events.py      # Event mapping system
│   └── adapter.py     # Tool adapter for ACP
├── session/           # Session management (in-memory)
├── permission/        # Permission engine (ALLOW/DENY/ASK actions)
├── storage/           # Storage layer (for Phase 2 persistence)
├── server/            # Web server (FastAPI, WebSocket, ACP REST API)
└── config/            # Configuration loading (global, project, env)

client/
└── cli/               # CLI client (Typer + Rich, fully annotated)
```

**Data Flow:**
```
User CLI → Agent.run() → LLM Provider → Response Stream
                     ↓
              Tool Calls → Permission Check → Tool Execution → Results

ACP REST API Flow:
HTTP Client → /acp/* endpoints → ACPAgent → Internal Agent → LLM
                                 ↓
                          ACPSessionManager → Session + ACP State
                                 ↓
                          Event Publisher → WebSocket Broadcast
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

Supported providers:
- **Anthropic** (Claude) - `anthropic`
- **OpenAI** (GPT-4, GPT-3.5) - `openai`
- **智谱AI** (GLM-4.7, GLM-4.6) - `zhipu`

#### 智谱AI (ZhipuAI) Configuration

智谱AI兼容 OpenAI 协议，只需指定 `base_url`:

```yaml
# ~/.config/genecode/config.yaml
model: "zhipu/GLM-4.7"

provider:
  zhipu:
    api_key: "${ZHIPUAI_API_KEY}"
    base_url: "https://open.bigmodel.cn/api/coding/paas/v4"
    timeout: 60
```

Or using environment variables:
```bash
export ZHIPUAI_API_KEY="your-api-key"
genecode run -a build "你好，请介绍一下自己"
```

**Supported ZhipuAI models:**
- `glm-4.7` (recommended)
- `glm-4.6`
- `glm-4.5-air`
- `glm-4-flash`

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

Example config (Anthropic):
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

Example config (智谱AI/ZhipuAI):
```yaml
model: "zhipu/GLM-4.7"

provider:
  zhipu:
    api_key: "${ZHIPUAI_API_KEY}"
    base_url: "https://open.bigmodel.cn/api/coding/paas/v4"
    timeout: 60

permission:
  bash: "ask"
  write:
    patterns:
      "*.env": "ask"
      "*": "allow"
```

## Development Phases

The project follows a 6-phase development plan (see `docs/plans/README.md`):

1. **Phase 1**: MVP Core ✅ (complete) - Basic agent + tools + permissions + CLI
2. **Phase 2**: Server + Multi-Agent ✅ (complete) - Web service + specialized agents
3. **Phase 3**: ACP Protocol ✅ (complete) - Standard protocol compatibility
4. **Phase 4**: Bash Parsing ✅ (complete) - Command parsing with tree-sitter
5. **Phase 5**: Plugin System ✅ (complete) - Extensible plugin architecture
6. **Phase 6**: Advanced Features ✅ (complete) - LSP/MCP/PTY integration, session features, command/event systems

**All phases complete!** 🎉 - 945 tests passing, 75% coverage

## Technology Stack

- **Language**: Python 3.11+
- **AI Framework**:
  - Phase 1 (current): Custom agent workflow implementation
  - Phase 2 (planned): LangChain + LangGraph integration
- **LLM Providers**: Anthropic, OpenAI, 智谱AI (ZhipuAI/GLM)
- **Web**: FastAPI + Uvicorn + WebSocket
- **CLI**: Typer + Rich
- **Data Validation**: Pydantic v2
- **Command Parsing**: tree-sitter + tree-sitter-bash
- **Testing**: pytest + pytest-asyncio (945 tests, 75% coverage)
- **Code Quality**: black (100 char line length), ruff, mypy
- **Protocol**: ACP (Agent Client Protocol) REST API

## Development Workflow

- **Package Management**: setuptools with editable installs (`pip install -e .`)
- **Testing**: pytest with async support and coverage reporting
- **Code Quality**:
  - black for formatting (line length: 100)
  - ruff for linting
  - mypy for type checking
- **Git Workflow**:
  - Default branch: `main` (verify with `git branch --show-current`)
  - Feature branches: `feature/`, `fix/`, `phase-`
  - Current branch: `fix/audit-findings`

## LangGraph Integration Status

### Phase 1 (Current Implementation)
- Uses custom agent workflow in `genecode/core/agent/__init__.py:358-433`
- Core functionality fully operational
- Suitable for learning basic agent concepts

### Phase 2 (Planned)
- Full LangGraph framework integration
- Visual workflow support (StateGraph)
- Enhanced state management
- Support for conditional edges, parallel edges, and advanced features

**To enable Phase 2 features early:**
```bash
pip install -e ".[langgraph]"
```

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

## ACP Protocol Module (Phase 3)

GeneCode implements the ACP (Agent Client Protocol) for standardized client-server communication.

### ACP Architecture

```
genecode/acp/
├── __init__.py      # Module exports and architecture diagram
├── types.py         # Request/response types (Pydantic models)
├── session.py       # ACP session management with decorator pattern
├── agent.py         # ACP agent interface
├── events.py        # Event mapping to WebSocket broadcasts
└── adapter.py       # Tool format adapter

genecode/server/routes/
└── acp.py           # REST API endpoints
```

### Key Components

1. **ACPSession** - Decorator pattern wrapper adding ACP-specific properties:
   - `mcp_servers`: MCP server configurations
   - `model`: Model configuration
   - `mode_id`: Agent mode selection

2. **ACPSessionManager** - Manages ACP session lifecycle:
   - Create/load sessions with ACP state
   - Set model and mode dynamically
   - Convert to ACP protocol format

3. **ACPAgent** - Protocol interface:
   - `initialize()`: Connection handshake
   - `new_session()`: Create session with ACP properties
   - `load_session()`: Load existing session
   - `prompt()`: Send message with streaming response
   - `set_session_model()`: Change model configuration
   - `set_session_mode()`: Switch agent mode
   - `cancel()`: Cancel ongoing operations

4. **Event System** - Real-time event broadcasting:
   - Maps internal events to ACP event types
   - WebSocket manager for client notifications
   - Support for permission requests, tool calls, results

5. **Tool Adapter** - Format conversion:
   - Converts internal tools to ACP format
   - Generates JSON Schema for tool inputs
   - Maps tools to ACP tool kinds (execute/fetch/edit/search/read)

### ACP Event Types

**Client Requests:**
- `initialize`, `new_session`, `load_session`, `prompt`
- `set_model`, `set_mode`, `cancel`

**Server Responses:**
- `initialized`, `session.created`, `session.loaded`
- `message.delta`, `message.done`, `error`

**Server Push Events:**
- `permission.asked`, `tool.call`, `tool.result`

### Design Patterns Used

- **Adapter Pattern**: Internal models → ACP protocol format
- **Decorator Pattern**: ACPSession wraps Session with ACP properties
- **Singleton Pattern**: Global ACP agent and session manager
- **Factory Pattern**: Agent and session creation
- **Strategy Pattern**: Different request handling strategies
- **Facade Pattern**: Unified ACP interface

### Usage Example

```python
from genecode.acp import get_acp_agent, ACPSessionManager

# Initialize ACP agent
agent = get_acp_agent()

# Create session
response = await agent.new_session(NewSessionRequest(
    cwd="/workspace",
    mcp_servers=[],
    model=ModelConfig(provider="anthropic", model="claude-sonnet-4")
))

# Send prompt
stream_response = await agent.prompt(PromptRequest(
    session_id=response.session_id,
    content="Help me write a function"
))

# Stream response
async for chunk in stream_response.content:
    print(chunk, end="")
```

### Testing

ACP module includes comprehensive tests:
- `tests/unit/test_acp_types.py` - Type validation
- `tests/unit/test_acp_session.py` - Session management
- `tests/unit/test_acp_agent.py` - Agent interface
- `tests/unit/test_acp_events.py` - Event mapping
- `tests/unit/test_acp_adapter.py` - Tool adaptation

## Bash Command Parser (Phase 4)

GeneCode implements intelligent Bash command parsing using tree-sitter for precise permission control.

### Parser Architecture

```
genecode/core/tool/parser/
├── __init__.py      # Module exports
├── arity.py         # BashArity - Command arity definitions
├── bash.py          # BashCommandParser - Tree-sitter wrapper
└── extractor.py     # AccessPatternExtractor - Pattern extraction
```

### Key Components

1. **BashArity** (`arity.py`):
   - Command arity dictionary mapping commands to token counts
   - `prefix(tokens)` - Generates permission pattern prefix
   - Example: `["git", "status"]` → `"git status *"`

2. **BashCommandParser** (`bash.py`):
   - Tree-sitter Bash language parser
   - `parse(command)` - Converts command to syntax tree
   - `extract_commands(tree)` - Extracts command tokens from tree

3. **AccessPatternExtractor** (`extractor.py`):
   - Extracts access patterns from parsed commands
   - Directory access detection (project boundary check)
   - Command pattern generation for permission matching
   - Returns `AccessInfo` with directories, patterns, always-allowed patterns

### Integration with BashTool

The updated BashTool integrates parsing before execution:

```python
async def execute(self, input: BashInput, context: ToolContext) -> ToolOutput:
    # 1. Parse command
    tree = self.parser.parse(input.command)

    # 2. Extract access patterns
    access_info = self.extractor.extract_from_command(tree, cwd)

    # 3. Check directory permissions
    if access_info.directories:
        await context.ask({"permission": "external_directory", ...})

    # 4. Check bash permissions
    if access_info.patterns:
        await context.ask({"permission": "bash", ...})

    # 5. Execute command
    ...
```

### Technical Points

- **Compilation Principles**: Lexical analysis, syntax analysis, syntax tree traversal
- **Algorithm Design**: Arity prefix generation (longest match first)
- **Path Processing**: Relative → absolute path resolution, project boundary detection

### Testing

Parser module includes 23 comprehensive tests:
- `tests/core/tool/parser/test_bash_parser.py`
  - BashArity tests (6 tests)
  - BashCommandParser tests (6 tests)
  - AccessPatternExtractor tests (9 tests)
  - Integration tests (2 tests)

## Plugin System (Phase 5)

GeneCode implements an extensible plugin system that allows adding custom tools and hooks.

### Plugin Architecture

```
genecode/plugin/
├── __init__.py      # Module exports and architecture diagram
├── base.py          # Plugin base class (template method pattern)
├── context.py       # Plugin context definition
├── hooks.py         # Plugin hooks interface (observer pattern)
├── tool.py          # Tool base class and @tool decorator
└── manager.py       # Plugin manager (singleton pattern)

examples/plugins/
├── hello_plugin.py  # Hello World example
└── git_plugin.py    # Git helper example

tests/plugin/
├── test_base.py     # Plugin base tests
├── test_hooks.py    # Hooks system tests
├── test_tool.py     # Tool system tests
└── test_manager.py  # Plugin manager tests
```

### Key Components

1. **Plugin Base Class** (`base.py`):
   - Abstract base class defining plugin lifecycle
   - `on_load(context)`: Called when plugin is loaded
   - `on_unload()`: Called when plugin is unloaded
   - `register_tools()`: Returns dict of tools provided by plugin
   - `register_hooks()`: Returns hooks handler or None

2. **Plugin Context** (`context.py`):
   - `PluginContext`: TypedDict with client, project, directory, worktree, server_url
   - `ProjectInfo`: Project name, path, description
   - `GeneCodeClient`: SDK client placeholder

3. **Hooks Interface** (`hooks.py`):
   - Lifecycle hooks: `on_load`, `on_unload`
   - Event hooks: `on_event`
   - Tool hooks: `on_tool_execute_before`, `on_tool_execute_after`
   - Message hooks: `on_message`
   - Permission hooks: `on_permission_ask`

4. **Tool System** (`tool.py`):
   - `Tool[T]`: Generic tool base class
   - `ToolInput`: Tool input base class (Pydantic model)
   - `ToolOutput`: Tool output with success, data, error fields
   - `@tool`: Decorator for simplified tool creation

5. **Plugin Manager** (`manager.py`):
   - `load_plugins(config)`: Load plugins from configuration
   - `trigger_hook(name, *args, **kwargs)`: Trigger plugin hooks
   - `get_tools()`: Get all registered tools
   - `unload_all()`: Unload all plugins

### Creating a Plugin

```python
from genecode.plugin import Plugin, PluginContext, PluginHooks, tool

class MyPlugin(Plugin):
    """My plugin description"""

    name = "my-plugin"
    version = "1.0.0"
    description = "My awesome plugin"

    async def on_load(self, context: PluginContext):
        # Initialize plugin resources
        print(f"Loaded in {context['directory']}")

    async def on_unload(self):
        # Cleanup resources
        print("Unloaded")

    def register_tools(self):
        # Return tools provided by this plugin
        @tool({
            "name": "my_tool",
            "description": "My tool description",
            "parameters": {"arg1": str},
            "execute": lambda args, ctx: f"Result: {args['arg1']}"
        })
        class MyToolClass:
            pass

        return {"my_tool": MyToolClass()}

    def register_hooks(self):
        # Return hooks handler (optional)
        return MyHooks()
```

### Plugin Configuration

Configure plugins in `~/.config/genecode/plugins.yaml`:

```yaml
plugins:
  - name: "hello"
    path: "~/.genecode/plugins/hello_plugin.py"
    enabled: true

  - name: "git-helper"
    path: "~/.genecode/plugins/git_plugin.py"
    enabled: true
```

### Design Patterns Used

- **Template Method Pattern**: Plugin defines lifecycle skeleton
- **Observer Pattern**: Hooks observe system events
- **Factory Pattern**: Plugin creates tool instances
- **Decorator Pattern**: @tool simplifies tool creation
- **Singleton Pattern**: Global plugin manager instance
- **Facade Pattern**: Unified plugin management interface

### Testing

Plugin module includes 39 comprehensive tests:
- `tests/plugin/test_base.py` - Plugin base class (6 tests)
- `tests/plugin/test_hooks.py` - Hooks system (9 tests)
- `tests/plugin/test_tool.py` - Tool system (11 tests)
- `tests/plugin/test_manager.py` - Plugin manager (13 tests)

Coverage: plugin modules 85-95%

## Advanced Extensions (Phase 6)

GeneCode implements advanced extensions for LSP, MCP, PTY integration and enhanced session features.

### Extensions Architecture

```
genecode/extensions/
├── __init__.py      # Module exports
├── lsp/             # LSP (Language Server Protocol)
│   ├── protocol.py      # LSP constants and encoding
│   ├── client.py        # LSPClient base class
│   ├── manager.py       # LSPManager singleton
│   └── python.py        # PythonLSPClient implementation
├── mcp/             # MCP (Model Context Protocol)
│   ├── transport.py     # MCP transport strategies
│   ├── client.py        # MCPClient for calling external tools
│   ├── server.py        # MCPServer for exposing tools
│   └── manager.py       # MCPManager for bidirectional support
└── pty/             # PTY (Pseudo-Terminal)
    ├── session.py       # PTYSession for interactive commands
    └── manager.py       # PTYManager with object pool

genecode/session/
├── advanced.py     # Rollback, fork (Prototype pattern)
├── compactor.py    # LLM-based message summarization
└── share.py        # Session sharing with SQLite persistence

genecode/command/    # Command system
├── __init__.py      # Command registry and executor
└── models.py        # Command data models

genecode/event/      # Event bus (Observer pattern)
├── __init__.py      # EventBus implementation
└── models.py        # Event data models

genecode/storage/
└── share_db.py      # SQLite database for session sharing
```

### LSP Integration

**Language Server Protocol** support for code intelligence:

```python
from genecode.extensions.lsp import get_lsp_manager, PythonLSPClient

# Get LSP manager
manager = get_lsp_manager()

# Start Python LSP server
await manager.start("python")

# Get LSP client
client: PythonLSPClient = manager.get_client("python")

# Request code completion
result = await client.complete(
    file_path="/workspace/main.py",
    line=10,
    column=5
)
```

**Features**: Diagnostics, completion, hover, go-to-definition

### MCP Integration

**Model Context Protocol** support for AI tool calling:

```python
from genecode.extensions.mcp import MCPManager

# Create MCP client (call external MCP servers)
client = MCPManager.create_client({
    "command": "npx",
    "args": ["-y", "@modelcontextprotocol/server-filesystem"]
})

# List available tools
tools = await client.list_tools()

# Call external tool
result = await client.call_tool("read_file", {"path": "/workspace/README.md"})

# Create MCP server (expose GeneCode tools to external clients)
server = MCPManager.create_server()
await server.start()
```

**Features**: stdio/SSE transport, bidirectional support, tool adaptation

### PTY Support

**Pseudo-Terminal** for interactive command execution:

```python
from genecode.extensions.pty import get_pty_manager

# Get PTY manager
manager = get_pty_manager()

# Start interactive session
session = await manager.start("vim")

# Write input
await session.write("iHello World<Esc>")

# Read output
output = await session.read()

# Resize terminal
await session.resize(rows=40, cols=120)
```

**Features**: Non-blocking I/O, object pooling, signal handling

### Session Advanced Features

**Compactor** - LLM-based message summarization:
```python
from genecode.session.compactor import SessionCompactor

compactor = SessionCompactor(llm_provider)
await compactor.compact(session)  # Reduces token usage
```

**Advanced** - Rollback and fork:
```python
from genecode.session.advanced import SessionAdvanced

# Rollback to previous state
await advanced.rollback(session, checkpoint_id)

# Fork session
forked_session = await advanced.fork(session)
```

**Share** - Session sharing with persistence:
```python
from genecode.session.share import SessionShareManager

# Create shareable link
share_id = await share_manager.create_share(session)

# Load shared session
session_id = await share_manager.load_session(share_id)
```

### Command System

Declarative command configuration:
```yaml
commands:
  build:
    description: "Build the project"
    template: "make build"
    agent: "build"
  test:
    description: "Run tests"
    template: "pytest"
    agent: "debug"
```

### Event Bus

Publish-subscribe pattern for system events:
```python
from genecode.event import EventBus

bus = EventBus()

# Subscribe to events
@bus.subscribe("session.created")
async def on_session_created(event):
    print(f"New session: {event.session_id}")

# Publish events
await bus.publish("session.created", {"session_id": "abc-123"})
```

### Design Patterns Used

- **Template Method Pattern**: LSPClient defines workflow skeleton
- **Strategy Pattern**: MCP transport strategies (stdio/SSE)
- **Facade Pattern**: PTYSession simplifies complex PTY operations
- **Object Pool Pattern**: PTYManager reuses PTY processes
- **Prototype Pattern**: Session fork copies session state
- **Strategy Pattern**: SessionCompactor with different algorithms
- **Observer Pattern**: EventBus publish-subscribe
- **Command Pattern**: Command system for declarative execution
- **Singleton Pattern**: LSPManager, MCPManager, PTYManager
- **Factory Pattern**: Manager creation methods

### Testing

Advanced extensions include 855+ comprehensive tests:
- `tests/extensions/lsp/` - LSP module (26 tests)
- `tests/extensions/mcp/` - MCP module (39 tests)
- `tests/extensions/pty/` - PTY module (29 tests)
- `tests/session/test_compactor.py` - Session compactor (18 tests)
- `tests/session/test_advanced.py` - Session rollback/fork (22 tests)
- `tests/session/test_share.py` - Session sharing (25+ tests)
- `tests/storage/test_share_db.py` - SQLite storage (60+ tests)
- `tests/command/test_executor.py` - Command system (20+ tests)
- `tests/event/test_bus.py` - Event bus (20+ tests)

**Total**: 945 tests passing, 75% coverage

