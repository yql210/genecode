# 变更日志

本文档记录 GeneCode 项目的所有重要变更。

格式基于 [Keep a Changelog](https://keepachangelog.com/zh-CN/1.0.0/)，
版本号遵循 [语义化版本](https://semver.org/lang/zh-CN/)。

## [Unreleased]

### 计划中
- OpenAI/Google 等多 LLM 提供商支持
- 持久化存储扩展

## [0.2.0] - 2025-02-XX

### Phase 6: 高级功能 ✅

#### 新增
- **LSP 集成**
  - Language Server Protocol 支持
  - Python LSP (pylsp) 客户端
  - 代码诊断、符号查找、自动补全
  - JSON-RPC 2.0 通信

- **MCP 集成**
  - Model Context Protocol 双向支持
  - 客户端模式：调用外部 MCP 工具
  - 服务器模式：对外暴露 GeneCode 工具
  - stdio/SSE 传输层支持

- **PTY 支持**
  - 伪终端支持交互式命令
  - ptyprocess 封装
  - 非阻塞流式输出
  - 会话管理器

- **会话高级功能**
  - LLM 摘要压缩（滑动窗口算法）
  - 会话回滚到指定消息
  - 会话分叉创建副本
  - SQLite 分享存储（访问限制、过期机制）

- **命令系统**
  - 命令注册表
  - 模板渲染执行器
  - 声明式命令配置

- **事件总线**
  - 发布-订阅事件系统
  - 异步事件分发
  - 优先级队列

#### 测试
- 新增 855+ 测试用例
- 总计 945 个测试通过
- 代码覆盖率 75%

#### 文档
- 新增 9 章 LangChain/LangGraph 教程
- 新增验收测试报告
- 新增代码审计报告
- 新增最佳实践文档

## [0.1.5] - 2025-01-XX

### Phase 5: 插件系统 ✅

#### 新增
- **插件架构**
  - 插件基类和生命周期管理
  - 插件上下文定义
  - 插件管理器（单例模式）

- **钩子系统**
  - 生命周期钩子：on_load, on_unload
  - 事件钩子：on_event
  - 工具钩子：on_tool_execute_before/after
  - 消息钩子：on_message
  - 权限钩子：on_permission_ask

- **工具系统**
  - Tool[T] 泛型工具基类
  - @tool 装饰器简化工具创建
  - 工具注册和发现

#### 示例
- Hello World 示例插件
- Git 助手示例插件

#### 测试
- 新增 39 个插件系统测试
- 插件模块覆盖率 85-95%

## [0.1.4] - 2025-01-XX

### Phase 4: Bash 命令解析 ✅

#### 新增
- **命令解析器**
  - 基于 tree-sitter 的 Bash 解析器
  - 语法树遍历和命令提取

- **BashArity 系统**
  - 命令元数字典
  - 智能前缀生成（最长匹配优先）

- **访问模式提取器**
  - 目录访问检测
  - 项目边界判断
  - 权限模式生成

#### 集成
- BashTool 集成解析器
- 解析前权限检查
- 外部目录访问控制

#### 测试
- 新增 23 个解析器测试

## [0.1.3] - 2025-01-XX

### Phase 3: ACP 协议 ✅

#### 新增
- **ACP 协议实现**
  - 请求/响应类型定义
  - ACP 会话管理（装饰器模式）
  - ACP 代理接口

- **REST API 端点**
  - POST /acp/initialize - 初始化连接
  - POST /acp/sessions - 创建会话
  - GET /acp/sessions/{id} - 加载会话
  - PUT /acp/sessions/{id}/model - 设置模型
  - PUT /acp/sessions/{id}/mode - 设置模式
  - POST /acp/sessions/{id}/prompt - 发送消息（流式）
  - POST /acp/sessions/{id}/cancel - 取消操作
  - GET /acp/tools - 获取工具列表

- **事件系统**
  - 事件映射到 ACP 类型
  - WebSocket 实时广播
  - 权限请求、工具调用、结果事件

- **工具适配器**
  - 内部工具转 ACP 格式
  - JSON Schema 生成
  - 工具种类映射

## [0.1.2] - 2025-01-XX

### Phase 2: 服务器与多代理 ✅

#### 新增
- **FastAPI Web 服务器**
  - 应用工厂模式
  - CORS 中间件
  - 生命周期管理

- **WebSocket 支持**
  - 实时消息流
  - 会话事件广播
  - 连接管理

- **多代理系统**
  - AgentRouter 自动代理选择
  - 5 种专业代理类型
  - 代理权限配置

- **REST API**
  - 会话管理端点
  - TODO 管理端点
  - 健康检查端点

#### 增强
- 会话历史持久化
- 流式响应优化
- 错误处理改进

## [0.1.1] - 2025-01-XX

### Phase 1: MVP 核心 ✅

#### 初始版本
- **LLM 集成**
  - Anthropic Claude 支持
  - 流式响应
  - 提供商抽象层

- **代理系统**
  - Agent 基类
  - AgentFactory 工厂
  - 自定义工作流实现

- **工具系统**
  - 5 个核心工具：read, write, bash, grep, glob
  - 工具注册表
  - 权限控制集成

- **权限引擎**
  - ALLOW/DENY/ASK 三级权限
  - 模式匹配规则
  - 通配符支持

- **会话管理**
  - 内存会话存储
  - 多会话支持
  - 历史记录

- **配置管理**
  - 多源配置（全局/项目/环境变量）
  - YAML 配置文件
  - Pydantic 设置

- **CLI 客户端**
  - Typer + Rich 实现
  - 交互式 REPL
  - 符合教培标准

#### 测试
- 初始测试套件
- pytest 集成
- 异步测试支持

## 版本说明

- **主版本号 (Major)**：不兼容的 API 变更
- **次版本号 (Minor)**：向下兼容的功能新增
- **修订号 (Patch)**：向下兼容的问题修复

## 链接

- [当前版本](https://github.com/genecode/genecode/releases/latest)
- [所有版本](https://github.com/genecode/genecode/releases)
- [贡献指南](CONTRIBUTING.md)
- [开发路线图](docs/plans/README.md)
