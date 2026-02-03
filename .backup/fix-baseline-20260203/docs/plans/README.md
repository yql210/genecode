# GeneCode 敏捷开发计划

本文档将 GeneCode 的完整设计拆分为 6 个可独立交付的阶段，每个阶段都可以独立实现和测试。

## ⚠️ 教培性质项目

**GeneCode 是一个教培性质项目！**

本项目不仅是一个功能完整的 AI 编程代理系统，更是一个学习现代 Python 后端开发的教学资源。所有代码都按照《[教培性质代码开发指南](./EDUCATIONAL_CODING_GUIDE.md)》编写，具有以下特点：

- 📖 **中文注释**：所有注释使用中文，便于理解
- 🏗️ **设计模式标注**：清楚标注使用的设计模式
- 💡 **技术点说明**：用【技术点】标签解释实现原理
- 🔗 **源码引用指引**：标注相关文件位置，方便跳转
- ✅ **完整文档字符串**：每个函数/类都有详细文档

在开始编码前，请务必阅读《[教培性质代码开发指南](./EDUCATIONAL_CODING_GUIDE.md)》。

## 开发阶段概览

```
Phase 1: MVP 核心              ────  2-3 周
    ├── 基础会话管理
    ├── 核心工具（read/write/bash/glob/grep）
    ├── LLM 集成（单一提供商）
    ├── 基础权限系统
    └── CLI 客户端
           ↓
Phase 2: 服务器与多代理        ────  3-4 周
    ├── FastAPI 服务器
    ├── WebSocket 实时通信
    ├── 多个代理（build/plan/explore）
    ├── 子代理系统
    ├── 待办/任务列表
    └── 会话文件持久化
           ↓
Phase 3: ACP 协议              ────  ✅ 2-3 周 (已完成)
    ├── ACP 会话状态管理
    ├── ACP Agent 接口
    ├── 事件映射和转换
    ├── 工具类型映射
    └── ACP REST/WebSocket API
           ↓
Phase 4: Bash 命令解析         ────  ✅ 2-3 周 (已完成)
    ├── Tree-sitter 解析器
    ├── 访问模式提取
    ├── BashArity 系统
    └── 权限检查集成
           ↓
Phase 5: 插件系统              ────  ✅ 2-3 周 (已完成)
    ├── 插件生命周期管理
    ├── 插件钩子系统
    ├── 工具插件注册
    └── 插件管理器
           ↓
Phase 6: 高级功能集成          ────  ✅ 3-4 周 (已完成)
    ├── LSP 集成
    ├── MCP 集成
    ├── PTY 支持
    ├── 会话高级功能
    └── 命令系统
```

## 各阶段详细说明

### Phase 1: MVP 核心

**目标**: 构建最小可行产品

**核心文件**:
- `genecode/core/agent/` - 代理核心
- `genecode/core/llm/` - LLM 抽象
- `genecode/core/tool/` - 工具系统
- `genecode/session/` - 会话管理（内存）
- `genecode/permission/` - 权限引擎
- `client/cli/` - CLI 客户端

**验收标准**:
- 可以通过 CLI 发送消息并获得响应
- 可以执行 read/write/bash 操作
- 权限检查正常工作
- 支持 Claude 模型

**预估时间**: 2-3 周

---

### Phase 2: 服务器与多代理

**目标**: 添加 Web 服务和多代理支持

**核心文件**:
- `genecode/core/subagent/` - 子代理系统
- `genecode/core/todo/` - 任务列表
- `genecode/server/` - FastAPI 服务器
- `genecode/storage/` - 文件持久化

**验收标准**:
- 可以通过 REST API 管理会话
- WebSocket 实时通信正常
- 多个代理可以独立工作
- 子代理委托正常工作
- 任务列表可以跟踪进度

**预估时间**: 3-4 周

---

### Phase 3: ACP 协议 ✅ (已完成)

**目标**: 实现标准化的客户端-代理通信协议

**核心文件**:
- `genecode/acp/agent.py` - ACP Agent 实现
- `genecode/acp/session.py` - 会话管理
- `genecode/acp/types.py` - 类型定义
- `genecode/acp/events.py` - 事件映射
- `genecode/acp/adapter.py` - 工具适配器
- `genecode/server/routes/acp.py` - REST API 端点

**验收标准**:
- ✅ ACP Agent 接口完整实现
- ✅ 会话管理正常工作
- ✅ 事件正确映射和转换
- ✅ 与 OpenCode 客户端兼容
- ✅ 60 个单元测试全部通过
- ✅ 使用示例代码 (`examples/acp_example.py`)

**预估时间**: 2-3 周

**完成时间**: 2025-02-02

---

### Phase 4: Bash 命令解析 ✅ (已完成)

**目标**: 精确的 Bash 命令解析和权限控制

**核心文件**:
- `genecode/core/tool/parser/bash.py` - Bash 解析器
- `genecode/core/tool/parser/extractor.py` - 访问模式提取
- `genecode/core/tool/parser/arity.py` - BashArity

**验收标准**:
- ✅ 可以解析常见 Bash 命令
- ✅ 正确识别目录访问
- ✅ 正确生成命令模式
- ✅ 权限检查精确工作
- ✅ 23 个单元测试全部通过

**预估时间**: 2-3 周

**完成时间**: 2025-02-03

---

### Phase 5: 插件系统 ✅ (已完成)

**目标**: 实现可扩展的插件系统

**核心文件**:
- `genecode/plugin/base.py` - 插件基类
- `genecode/plugin/manager.py` - 插件管理器
- `genecode/plugin/hooks.py` - 钩子接口
- `genecode/plugin/tool.py` - 工具装饰器

**验收标准**:
- ✅ 可以加载和卸载插件
- ✅ 插件可以注册工具
- ✅ 钩子正常触发
- ✅ 示例插件正常工作
- ✅ 39 个单元测试全部通过

**预估时间**: 2-3 周

**完成时间**: 2025-02-03

---

### Phase 6: 高级功能集成 ✅ (已完成)

**目标**: 集成 LSP、MCP、PTY 等高级功能

**核心文件**:
- `genecode/extensions/lsp/` - LSP 集成
- `genecode/extensions/mcp/` - MCP 集成
- `genecode/extensions/pty/` - PTY 支持
- `genecode/session/advanced.py` - 高级会话功能
- `genecode/session/compactor.py` - 会话压缩器
- `genecode/session/share.py` - 会话分享
- `genecode/command/` - 命令系统
- `genecode/event/` - 事件总线

**验收标准**:
- ✅ LSP 功能正常工作
- ✅ MCP 工具可以调用
- ✅ PTY 支持交互式命令
- ✅ 会话可以压缩/回滚/分叉/分享
- ✅ 命令系统正常运行
- ✅ 事件总线正常工作
- ✅ 855+ 个单元测试全部通过

**预估时间**: 3-4 周

**完成时间**: 2025-02-03

---

## 实施建议

### 1. 顺序开发

建议按照 Phase 1 → Phase 2 → ... → Phase 6 的顺序开发，因为每个阶段都依赖于前一个阶段的基础设施。

### 2. 敏捷迭代

每个阶段内部可以再拆分为多个 Sprint（1-2 周），每个 Sprint 完成一组功能并进行测试。

### 3. 持续集成

建议在每个阶段完成后：
- 运行完整的测试套件
- 进行代码审查
- 更新文档
- 标记版本（v0.1.0, v0.2.0, ...）

### 4. 可选路径

如果你需要更快地获得特定功能，可以考虑：
- **跳过 Phase 3**: 如果不需要 ACP 协议兼容性
- **跳过 Phase 4**: 如果不需要精确的 Bash 解析
- **优先 Phase 6**: 如果需要 LSP/MCP 功能

### 5. 最小可用产品

最快获得可用系统的路径：
```
Phase 1 → Phase 2
```
完成后你将拥有一个功能完整的 AI 编程代理。

## 总预估时间

- **Phase 1**: ✅ 2-3 周 (已完成)
- **Phase 2**: ✅ 3-4 周 (已完成)
- **Phase 3**: ✅ 2-3 周 (已完成)
- **Phase 4**: ✅ 2-3 周 (已完成)
- **Phase 5**: ✅ 2-3 周 (已完成)
- **Phase 6**: ✅ 3-4 周 (已完成)

**总计**: 约 14-20 周（3.5-5 个月）

**当前进度**: Phase 1-6 全部完成 (100%) 🎉

**测试统计**: 917 个单元测试，78% 代码覆盖率

## 设计文档

每个阶段的详细设计文档：

1. [Phase 1: MVP 核心](./phase-01-mvp-core.md)
2. [Phase 2: 服务器与多代理](./phase-02-server-multiagent.md)
3. [Phase 3: ACP 协议](./phase-03-acp-protocol.md)
4. [Phase 4: Bash 命令解析](./phase-04-bash-parsing.md)
5. [Phase 5: 插件系统](./phase-05-plugin-system.md)
6. [Phase 6: 高级功能集成](./phase-06-advanced-features.md)

完整设计文档：[2025-01-31-genecode-design.md](./2025-01-31-genecode-design.md)

## 开始开发

### 前置准备

1. **阅读开发指南**
   ```bash
   # 必读！了解代码编写规范
   cat docs/plans/EDUCATIONAL_CODING_GUIDE.md
   ```

2. **查看代码模板**
   ```bash
   # 查看可用的代码模板
   ls docs/plans/templates/

   # 阅读模板说明
   cat docs/plans/templates/README.md
   ```

3. **准备开发环境**
   ```bash
   # 创建项目结构
   mkdir -p genecode/{genecode,client,tests}

   # 复制模板到项目
   cp docs/plans/templates/class_template.py genecode/core/base.py
   ```

### 从 Phase 1 开始

```bash
# 1. 阅读 Phase 1 设计文档
cat docs/plans/phase-01-mvp-core.md

# 2. 复制相关模板
cp docs/plans/templates/class_template.py genecode/core/agent/

# 3. 开始第一个 Sprint
```

### 代码审查清单

提交代码前，确保：

- [ ] 所有公开函数都有中文文档字符串
- [ ] 复杂逻辑有分步注释
- [ ] 使用的设计模式有标注
- [ ] 相关文件位置有指引
- [ ] 技术点有【技术点】标注
- [ ] 类型注释完整且正确
- [ ] 有使用示例（Examples 部分）

祝你开发顺利！
