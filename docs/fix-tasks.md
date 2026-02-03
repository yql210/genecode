# GeneCode 修复任务清单

> 基于 2026-02-03 审计报告生成的可执行任务清单

---

## 使用说明

1. **任务优先级：** P0 > P1 > P2 > P3 > P4 > P5
2. **状态标记：** ⬜ 待办 | ⏳ 进行中 | ✅ 完成 | ❌ 失败
3. **依赖关系：** 按顺序执行，确保前置任务完成

---

## Phase 0: 修复准备 (1-2 天)

### P0-1: 创建修复分支
- [ ] `git checkout -b fix/audit-findings`
- [ ] `git push -u origin fix/audit-findings`
- [ ] 确认分支创建成功

### P0-2: 记录测试基线
- [ ] `cd /home/yuanql/code/jupyter/genecode`
- [ ] `pytest --cov=genecode --cov-report=html --cov-report=term > test_baseline.txt`
- [ ] 确认基线报告生成

### P0-3: 备份关键文件
- [ ] `mkdir -p .backup/fix-baseline-$(date +%Y%m%d)`
- [ ] `cp pyproject.toml .backup/fix-baseline-$(date +%Y%m%d)/`
- [ ] `cp -r docs .backup/fix-baseline-$(date +%Y%m%d)/`
- [ ] 验证备份完整性

---

## Phase 1: 紧急修复 (3-5 天)

### P1-1: 修复依赖声明
**文件：** `pyproject.toml`

- [ ] 移除 `dependencies` 中的 `langchain` 和 `langgraph`
- [ ] 添加 `[project.optional-dependencies]` 的 `langgraph` 配置
- [ ] 更新 README.md 添加 LangGraph 集成状态说明
- [ ] 验证：`pip install -e .` 成功
- [ ] 验证：`pytest tests/unit/test_agent.py -v` 通过

### P1-2: 更新项目定位
**文件：** `README.md`

- [ ] 在顶部添加"项目定位"章节
- [ ] 添加与 OpenCode 的对比表
- [ ] 添加适用场景说明
- [ ] 更新 CLAUDE.md 中的项目概述

### P1-3: 修正文档类型定义
**文件：** `docs/langchain-langgraph-guide/01-core-concepts.md`

- [ ] 将 TypedDict 示例改为 BaseModel
- [ ] 添加 Pydantic BaseModel 优势说明
- [ ] 添加 Phase 2 迁移说明
- [ ] 验证文档示例与代码一致

### P1-4: 更新 graph 模块
**文件：** `genecode/core/graph/__init__.py`

- [ ] 添加完整的模块说明文档
- [ ] 说明 Phase 1/Phase 2 差异
- [ ] 添加实际逻辑位置引用
- [ ] 添加 Phase 2 迁移指南

---

## Phase 2: 功能完善 (1-2 周)

### P2-1: 实现异常体系
**新建文件：** `genecode/core/exceptions.py`

- [ ] 创建 `GeneCodeException` 基类
- [ ] 创建 `AgentError` 及子类
- [ ] 创建 `ToolError` 及子类
- [ ] 创建 `PermissionDeniedError`
- [ ] 添加 `to_dict()` 方法
- [ ] 编写单元测试 `tests/unit/test_exceptions.py`
- [ ] 更新 agent 模块使用新异常

### P2-2: 实现重试机制
**新建文件：** `genecode/core/llm/retry.py`

- [ ] 创建 `RetryConfig` 数据类
- [ ] 实现 `call_with_retry` 函数
- [ ] 添加指数退避算法
- [ ] 编写单元测试 `tests/unit/test_retry.py`
- [ ] 更新 LLM Provider 使用重试
- [ ] 添加重试日志记录

### P2-3: 添加调试工具
**新建文件：** `genecode/core/debug.py`

- [ ] 创建 `ExecutionTrace` 类
- [ ] 实现 `check_looping()` 方法
- [ ] 创建 `LoopDetector` 类
- [ ] 实现 `format_trace_debug()` 函数
- [ ] 编写单元测试 `tests/unit/test_debug.py`

### P2-4: 编写调试文档
**新建文件：** `docs/debugging.md`

- [ ] 添加死循环症状识别
- [ ] 添加诊断步骤
- [ ] 添加常见模式说明
- [ ] 添加调试工具使用示例
- [ ] 添加性能分析章节

---

## Phase 3: LangGraph 集成 (2-3 周)

### P3-1: 重写 graph 模块
**文件：** `genecode/core/graph/__init__.py`

- [ ] 定义 `AgentState` TypedDict
- [ ] 实现 `llm_node` 函数
- [ ] 实现 `tool_node` 函数
- [ ] 实现 `should_continue` 函数
- [ ] 实现 `build_agent_graph` 函数
- [ ] 实现 `get_agent_graph` 单例
- [ ] 添加图可视化函数

### P3-2: 创建 GraphAgent
**文件：** `genecode/core/agent/__init__.py`

- [ ] 创建 `GraphAgent` 类
- [ ] 实现 `run()` 方法使用 LangGraph
- [ ] 添加 LangGraph 未安装时的降级处理
- [ ] 更新 `AgentFactory` 注册 GraphAgent

### P3-3: 编写集成测试
**新建文件：** `tests/integration/test_graph.py`

- [ ] 测试图构建成功
- [ ] 测试图执行流程
- [ ] 测试条件边路由
- [ ] 测试循环终止条件
- [ ] 测试与原始 Agent 的兼容性

---

## Phase 4: 文档完善 (1 周)

### P4-1: 对比文档
**新建文件：** `docs/langchain-langgraph-guide/10-comparison.md`

- [ ] 添加类型系统对比
- [ ] 添加并发模型对比
- [ ] 添加模式匹配对比
- [ ] 添加最佳实践建议

### P4-2: 最佳实践文档
**新建文件：** `docs/best-practices.md`

- [ ] Agent 开发最佳实践
- [ ] 工具开发最佳实践
- [ ] 测试建议
- [ ] 性能优化建议

### P4-3: 更新所有教程
- [ ] 更新 01-core-concepts.md
- [ ] 更新 02-llm-implementation.md
- [ ] 更新 03-tool-system.md
- [ ] 更新 04-agent-orchestration.md
- [ ] 更新 05-session-permission.md

---

## Phase 5: 验收测试 (3-5 天)

### P5-1: 依赖测试
- [ ] 运行 `pip check` 无警告
- [ ] 运行 `python -c "import genecode"` 无错误

### P5-2: 单元测试
- [ ] `pytest tests/unit/ -v` 全部通过
- [ ] 新增测试覆盖率 > 80%

### P5-3: 集成测试
- [ ] `pytest tests/integration/ -v` 全部通过
- [ ] 端到端流程测试

### P5-4: 性能测试
- [ ] Agent 响应时间 < 30秒
- [ ] 内存使用合理
- [ ] 无内存泄漏

### P5-5: 文档验证
- [ ] 所有代码示例可运行
- [ ] 所有链接有效
- [ ] 无拼写错误

### P5-6: 回归测试
- [ ] 对比 test_baseline.txt
- [ ] 覆盖率不下降
- [ ] 无新引入的 bug

---

## 合并与发布

### M1: 创建 PR
- [ ] 完善提交信息
- [ ] 创建 Pull Request
- [ ] 关联相关 issue

### M2: 代码审查
- [ ] 至少一人审查通过
- [ ] 所有审查意见解决

### M3: 合并主分支
- [ ] 合并到 main 分支
- [ ] 删除修复分支
- [ ] 创建 release tag

---

## 快速检查表

### 开始前检查
- [ ] 已阅读完整审计报告
- [ ] 已阅读完整修复计划
- [ ] 已创建修复分支
- [ ] 已备份当前代码

### 每日检查
- [ ] 已提交当天工作
- [ ] 测试全部通过
- [ ] 无遗留的 TODO

### 完成检查
- [ ] 所有 Phase 任务完成
- [ ] 测试覆盖率 >= 75%
- [ ] 文档更新完整
- [ ] 代码审查通过

---

## 问题跟踪

| 日期 | 问题描述 | 解决方案 | 状态 |
|------|---------|---------|------|
| | | | |

---

**创建日期：** 2026-02-03
**最后更新：** 2026-02-03
