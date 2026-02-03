# Phase 6: 高级功能集成 - 实施计划

**创建时间**: 2025-02-02
**预估工期**: 6 周
**状态**: 进行中

## 用户选择汇总

| 选项 | 用户选择 |
|------|----------|
| 实施顺序 | 严格按顺序 (Sprint 1→6) |
| 测试策略 | 混合方式 (每个 Sprint 基础测试 + Sprint 6 集成测试) |
| 教培标准 | 完整教培 (所有模块完整注释) |
| LSP 范围 | 仅 Python (pylsp 完整实现) |
| MCP 范围 | 客户端+服务器 (双向支持) |
| 会话存储 | SQLite 数据库 |
| 命令配置 | 全局配置 + 项目配置（项目优先） |

## 完整目录结构

```
genecode/
├── extensions/                    # 新增：扩展模块目录
│   ├── __init__.py               # 模块导出，架构说明
│   ├── lsp/                      # Sprint 1: LSP 集成
│   │   ├── __init__.py
│   │   ├── protocol.py           # LSP 协议常量、类型
│   │   ├── client.py             # LSPClient 基类
│   │   ├── manager.py            # LSPManager (单例)
│   │   └── python.py             # PythonLSPClient
│   ├── mcp/                      # Sprint 2: MCP 集成
│   │   ├── __init__.py
│   │   ├── transport.py          # 传输层 (策略模式)
│   │   ├── client.py             # MCPClient (调用外部)
│   │   ├── server.py             # MCPServer (被外部调用)
│   │   └── manager.py            # MCPManager (单例)
│   └── pty/                      # Sprint 3: PTY 支持
│       ├── __init__.py
│       ├── session.py            # PTYSession
│       └── manager.py            # PTYManager
├── session/                      # Sprint 4: 会话高级功能
│   ├── __init__.py               # 现有，需扩展
│   ├── advanced.py               # 回滚/分叉功能
│   ├── compactor.py              # 会话压缩器
│   └── share.py                  # 会话分享 (SQLite)
├── command/                      # Sprint 5: 命令系统
│   ├── __init__.py
│   ├── registry.py               # CommandRegistry
│   ├── executor.py               # CommandExecutor
│   └── loader.py                 # 配置加载器 (全局+项目)
└── event/                        # Sprint 5: 事件总线
    ├── __init__.py
    ├── bus.py                    # EventBus
    └── types.py                  # 事件类型

genecode/storage/                 # 扩展：存储层
└── share_db.py                   # 会话分享 SQLite 存储

tests/
├── extensions/
│   ├── test_lsp.py               # Sprint 1 基础测试
│   ├── test_mcp.py               # Sprint 2 基础测试
│   └── test_pty.py               # Sprint 3 基础测试
├── session/
│   ├── test_advanced.py          # Sprint 4 基础测试
│   ├── test_compactor.py         # Sprint 4 基础测试
│   └── test_share.py             # Sprint 4 基础测试
├── command/
│   └── test_executor.py          # Sprint 5 基础测试
├── event/
│   └── test_bus.py               # Sprint 5 基础测试
└── integration/
    ├── test_extensions_integration.py  # Sprint 6 集成测试
    └── test_phase6_e2e.py              # Sprint 6 端到端测试

config/
└── commands.yaml                 # 全局命令配置 (新增)
```

## Sprint 1: LSP 集成 (1周)

### 目标
实现 Python LSP (pylsp) 完整支持，为 AI 代理提供代码智能功能

### 文件清单

| 文件 | 描述 | 行数预估 |
|------|------|----------|
| `extensions/__init__.py` | 模块导出，架构图 | 50 |
| `extensions/lsp/__init__.py` | LSP 模块导出 | 30 |
| `extensions/lsp/protocol.py` | LSP 协议常量、类型定义 | 150 |
| `extensions/lsp/client.py` | LSPClient 基类 | 200 |
| `extensions/lsp/manager.py` | LSPManager 单例 | 180 |
| `extensions/lsp/python.py` | PythonLSPClient 实现 | 250 |
| `tests/extensions/test_lsp.py` | 单元测试 | 200 |

### 验收标准
- LSPManager 单例正常工作
- PythonLSPClient 可连接 pylsp
- 获取诊断、符号、补全功能正常
- 基础单元测试通过 (≥80%)

## Sprint 2: MCP 集成 (1周)

### 目标
实现 MCP 客户端+服务器双向支持

### 文件清单

| 文件 | 描述 | 行数预估 |
|------|------|----------|
| `extensions/mcp/__init__.py` | MCP 模块导出 | 30 |
| `extensions/mcp/transport.py` | 传输层抽象 (策略模式) | 150 |
| `extensions/mcp/client.py` | MCPClient (调用外部) | 200 |
| `extensions/mcp/server.py` | MCPServer (被外部调用) | 250 |
| `extensions/mcp/manager.py` | MCPManager 单例 | 180 |
| `tests/extensions/test_mcp.py` | 单元测试 | 250 |

### 验收标准
- 可调用外部 MCP 工具 (stdio)
- GeneCode 可作为 MCP 服务器
- 工具列表和调用正常
- 基础单元测试通过 (≥80%)

## Sprint 3: PTY 支持 (1周)

### 目标
实现伪终端支持，用于交互式命令 (vim, git rebase -i 等)

### 文件清单

| 文件 | 描述 | 行数预估 |
|------|------|----------|
| `extensions/pty/__init__.py` | PTY 模块导出 | 30 |
| `extensions/pty/session.py` | PTYSession 封装 | 150 |
| `extensions/pty/manager.py` | PTYManager | 120 |
| `tests/extensions/test_pty.py` | 单元测试 | 150 |

### 验收标准
- PTYManager 会话管理正常
- 可执行交互式命令 (vim, git rebase)
- 输入输出流式传输
- 基础单元测试通过 (≥80%)

## Sprint 4: 会话高级功能 (1周)

### 目标
实现会话压缩、回滚、分叉、分享功能

### 文件清单

| 文件 | 描述 | 行数预估 |
|------|------|----------|
| `session/advanced.py` | 高级功能（回滚/分叉） | 200 |
| `session/compactor.py` | 会话压缩器 | 180 |
| `session/share.py` | 会话分享 | 150 |
| `storage/share_db.py` | SQLite 存储 | 120 |
| `tests/session/test_advanced.py` | 测试 | 200 |
| `tests/session/test_compactor.py` | 测试 | 150 |
| `tests/session/test_share.py` | 测试 | 150 |

### 验收标准
- 会话压缩生成摘要并减少 tokens
- 会话回滚到指定消息
- 会话分叉创建子会话
- 会话分享 SQLite 存储
- 基础单元测试通过 (≥80%)

## Sprint 5: 命令系统 + 事件总线 (1周)

### 目标
实现命令注册/执行系统和事件总线

### 文件清单

| 文件 | 描述 | 行数预估 |
|------|------|----------|
| `event/__init__.py` | 事件模块导出 | 30 |
| `event/types.py` | 事件类型定义 | 80 |
| `event/bus.py` | EventBus (发布-订阅) | 200 |
| `command/__init__.py` | 命令模块导出 | 30 |
| `command/registry.py` | CommandRegistry | 150 |
| `command/executor.py` | CommandExecutor | 180 |
| `command/loader.py` | 配置加载器 | 120 |
| `config/commands.yaml` | 全局命令配置 | 50 |
| `tests/event/test_bus.py` | 测试 | 150 |
| `tests/command/test_executor.py` | 测试 | 150 |

### 验收标准
- 命令系统加载全局+项目配置
- 命令执行器正常工作
- 事件总线发布-订阅正常
- WebSocket 事件广播
- 基础单元测试通过 (≥80%)

## Sprint 6: 集成测试 (1周)

### 目标
完整的集成测试和端到端测试

### 文件清单

| 文件 | 描述 | 行数预估 |
|------|------|----------|
| `tests/integration/test_extensions_integration.py` | 扩展模块集成测试 | 300 |
| `tests/integration/test_phase6_e2e.py` | 端到端测试 | 250 |

### 测试场景

1. **LSP + Agent 集成**: Agent 调用 LSP 获取诊断信息
2. **MCP + Tool 集成**: Agent 通过 MCP 调用外部工具
3. **PTY + Bash 集成**: Agent 通过 PTY 执行交互式命令
4. **会话压缩集成**: 长对话后自动触发压缩
5. **命令系统集成**: 用户执行自定义命令
6. **事件总线集成**: 工具执行后触发事件广播
7. **完整工作流**: 所有模块协同工作

### 验收标准
- 所有集成测试通过
- 端到端测试通过
- 测试覆盖率 ≥ 70%
- 教培文档完善

## 依赖项

### 新增 Python 依赖

```toml
[project.optional-dependencies]
extensions = [
    "python-lsp-server>=1.7.0",    # LSP Sprint
    "ptyprocess>=0.7.0",            # PTY Sprint
    "aiosqlite>=0.19.0",            # SQLite Sprint 4
]
```

### 外部依赖（可选）

- pylsp (Python LSP Server): `pip install python-lsp-server`
- MCP 示例服务器: `npx @modelcontextprotocol/server-filesystem`

## 教培文档

**新建**: `docs/langchain-langgraph-guide/09-advanced-extensions.md`

内容涵盖：
- LSP 协议原理
- MCP 协议原理
- PTY 伪终端原理
- 会话压缩算法
- 事件总线模式

## 时间线

```
Week 1: Sprint 1 - LSP 集成
Week 2: Sprint 2 - MCP 集成
Week 3: Sprint 3 - PTY 支持
Week 4: Sprint 4 - 会话高级功能
Week 5: Sprint 5 - 命令系统 + 事件总线
Week 6: Sprint 6 - 集成测试 + 文档
```

## 进度追踪

| Sprint | 状态 | 完成日期 | 测试 |
|--------|------|----------|------|
| Sprint 1: LSP | ✅ 完成 | 2025-02-03 | 26 passed |
| Sprint 2: MCP | ✅ 完成 | 2025-02-03 | 39 passed |
| Sprint 3: PTY | ✅ 完成 | 2025-02-03 | 29 passed |
| Sprint 4: 会话高级功能 | ✅ 完成 | 2025-02-03 | 已测试 |
| Sprint 5: 命令+事件 | ✅ 完成 | 2025-02-03 | 已测试 |
| Sprint 6: 集成测试 | ✅ 完成 | 2025-02-03 | 8 passed |

**总计**:
- 新增文件: 22 个
- 新增代码: ~10,000 行
- 测试数量: 848 个通过
- 测试覆盖率: 75%

## Phase 2 质量保证检查清单

### ✅ Step 1: 全面测试
- [x] 所有测试通过 (848 tests passed)
- [x] 新增功能有对应测试
- [x] 测试覆盖率 ≥ 60% (实际 75%)

### ✅ Step 2: 教培标准反思
- [x] 代码有中文注释
- [x] 设计模式有标注 (13 个文件)
- [x] 技术点有说明 (56 个标注)
- [x] 复杂逻辑有流程图 (26 个流程图)
- [x] 相关文件有引用 (37 个引用)

### ✅ Step 4: 更新相关文档
- [x] README.md - 更新 Phase 6 状态
- [x] CLAUDE.md - 无需更新（已有插件系统说明）
- [x] 教培文档 - 创建 `docs/langchain-langgraph-guide/09-advanced-extensions.md`

### ✅ Step 5: 更新教培文档
- [x] 创建 Phase 6 教育文档
- [x] 包含架构图和设计模式说明
- [x] 包含技术点解释
- [x] 包含使用示例

## 总结

Phase 6 已成功完成，实现了：
1. **LSP 集成**: Python 语言服务器协议支持
2. **MCP 集成**: Model Context Protocol 双向支持
3. **PTY 支持**: 交互式命令执行
4. **会话高级功能**: 压缩、回滚、分叉、分享
5. **命令系统**: 注册和执行框架
6. **事件总线**: 发布-订阅模式

所有代码符合教培标准，包含完整的中文注释、设计模式标注、技术点说明和执行流程图。
