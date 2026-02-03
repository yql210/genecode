# Agent 调试指南

## 目录

- [症状识别](#症状识别)
- [诊断步骤](#诊断步骤)
- [常见模式](#常见模式)
- [性能分析](#性能分析)
- [LangGraph 图可视化](#langgraph-图可视化)

---

## 症状识别

### 常见问题症状

```
┌─────────────────────────────────────────────────────────────────┐
│                    问题症状识别                              │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  死循环症状:                                                    │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │ • Agent 长时间运行无响应                                │   │
│  │ • LLM 调用次数异常高 (超过 10 次)                       │   │
│  │ • 工具调用模式重复 (同一工具多次调用)                    │   │
│  │ • CPU/内存持续占用                                      │   │
│  │ • 状态无变化，迭代次数不断增加                          │   │
│  └─────────────────────────────────────────────────────────┘   │
│                                                                 │
│  性能问题:                                                      │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │ • 响应时间过长 (超过 30 秒)                              │   │
│  │ • 单次工具执行耗时过高                                  │   │
│  │ • 内存占用持续增长                                      │   │
│  └─────────────────────────────────────────────────────────┘   │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

---

## 诊断步骤

### 步骤 1: 启用执行跟踪

```python
from genecode.core.debug import ExecutionTrace, format_trace_debug

# 创建跟踪器
trace = ExecutionTrace(
    session_id="test-session-123",
    agent_name="build"
)

# 在 Agent.run() 中添加跟踪
async def run_with_trace(self, session_id: str, user_message: str):
    # 添加起始步骤
    trace.add_step("start", {"message": user_message})

    # LLM 调用前
    trace.add_step("llm_call", {"iteration": 1})

    # 工具调用前
    trace.add_step("tool_call", {"tool": "read", "file": "test.py"})

    # 检查循环
    if trace.check_looping(max_iterations=10):
        print(format_trace_debug(trace))
        raise Exception("检测到死循环")
```

### 步骤 2: 检查循环条件

```python
# ❌ 错误: 总是返回 "continue"
def should_continue(state: AgentState) -> str:
    return "continue"  # 永远不结束！

# ✅ 正确: 检查终止条件
def should_continue(state: AgentState) -> str:
    if state.get("done", False):
        return "end"
    if state.get("error"):
        return "end"
    if state.get("iteration", 0) >= state.get("max_iterations", 10):
        return "end"
    return "continue"
```

### 步骤 3: 使用 max_iterations 限制

```python
# genecode/core/agent/__init__.py:315-317
async def run(self, session_id: str, user_message: str):
    max_iterations = 10  # 防止无限循环
    iteration = 0

    while iteration < max_iterations:
        iteration += 1

        # ... 执行逻辑

        # 正常退出条件
        if not needs_tool:
            break
```

### 步骤 4: 检查工具调用结果

```python
async def _handle_tool_call(self, session, tool_name, tool_args):
    # 执行工具
    result = await tool.execute(input, context)

    # ✅ 检查工具是否成功
    if not result.success:
        # 返回明确的错误信息，让 LLM 知道出了问题
        return f"工具执行失败: {result.error}"

    return result.data
```

---

## 常见模式

| 模式 | 原因 | 解决方案 |
|------|------|---------|
| **重复调用同一工具** | LLM 未理解工具结果 | 改进工具描述/返回格式 |
| **状态无变化** | should_continue 逻辑错误 | 添加明确的终止条件 |
| **工具调用失败** | 参数验证失败 | 添加详细的错误提示 |
| **内存持续增长** | 消息历史未压缩 | 实现 Token 限制 |

### 模式 1: 重复工具调用

**症状：** Agent 重复调用 `read` 工具读取同一文件

```python
# 日志显示
[tool_call] read config.yaml
[tool_call] read config.yaml
[tool_call] read config.yaml
```

**原因：** 工具返回格式不清晰，LLM 不知道操作已完成

**解决方案：**

```python
# genecode/core/tool/tools/read.py
async def execute(self, input, context):
    result = await self._read_file(file_path)

    # ✅ 返回明确的完成消息
    return ToolOutput.success_result(
        f"文件读取成功，共 {len(result)} 字符",
        file_path=file_path,
        size=len(result)
    )
```

### 模式 2: 状态卡住

**症状：** `next_action` 始终是 "tools" 但实际不需要工具

```python
# 调试输出
state = {"next_action": "tools", "done": False}
# 下一轮还是
state = {"next_action": "tools", "done": False}
```

**解决方案：**

```python
# 在 llm_node 中设置明确的结束条件
if not tool_calls:
    new_state["done"] = True
    new_state["next_action"] = "end"
```

---

## 性能分析

### 使用性能监控

```python
from genecode.core.debug import PerformanceStats
import time

stats = PerformanceStats()

async def monitored_tool_call(tool, input, context):
    start = time.time()
    result = await tool.execute(input, context)
    duration = time.time() - start

    stats.tool_total_time += duration
    stats.tool_call_count += 1

    if duration > 5:
        print(f"⚠️  {tool.name} 执行耗时 {duration:.1f} 秒")

    return result
```

### 性能阈值建议

| 操作 | 正常耗时 | 警告阈值 | 处理建议 |
|------|---------|---------|---------|
| LLM 调用 | 2-10 秒 | > 30 秒 | 检查网络/模型 |
| read 工具 | < 1 秒 | > 5 秒 | 文件过大或网络 IO |
| write 工具 | < 1 秒 | > 5 秒 | 大文件写入 |
| bash 工具 | < 5 秒 | > 30 秒 | 命令执行过久 |
| grep 工具 | < 3 秒 | > 15 秒 | 搜索范围过大 |

---

## LangGraph 图可视化

### Phase 2 集成后

```python
from genecode.core.graph import get_agent_graph, visualize_graph

# 获取图
graph = get_agent_graph()

# 打印 ASCII 图结构
print(visualize_graph())
```

**输出示例：**

```
+-----------+      +-----------+      +-----------+
|   START   |----->|    LLM    |----->|   Tools   |
+-----------+      +-----------+      +-----------+
                           |                   |
                           +------->------+
                                  |
                            +-----------+
                            |    END    |
                            +-----------+
```

### Mermaid 格式

```python
from genecode.core.graph import get_graph_mermaid

mermaid_code = get_graph_mermaid()
print(mermaid_code)
```

**复制到 [Mermaid Live Editor](https://mermaid.live) 可视化。**

---

## 调试技巧

### 1. 使用环境变量启用调试

```bash
# 启用调试日志
export GENECODE_DEBUG=1
export GENECODE_LOG_LEVEL=DEBUG

# 运行
genecode run "帮我调试"
```

### 2. 保存执行日志

```python
import logging

logging.basicConfig(
    level=logging.DEBUG,
    filename='genecode_debug.log',
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
```

### 3. 使用 Python 调试器

```bash
# 使用 pdb 调试
python -m pdb -m genecode.core.agent

# 使用 ipdb (增强版)
pip install ipdb
python -m ipdb -m genecode.core.agent
```

---

## 故障排除清单

### 检查项

- [ ] `max_iterations` 是否设置合理值
- [ ] `should_continue` 是否有明确的终止条件
- [ ] 工具返回信息是否清晰
- [ ] 错误消息是否包含有用的上下文
- [ ] 是否有无限重试的情况
- [ ] LLM 温度设置是否合理

### 快速诊断命令

```bash
# 检查测试是否通过
pytest tests/unit/test_agent.py -v

# 检查导入是否正常
python -c "from genecode.core.agent import BuildAgent; print('OK')"

# 检查配置
genecode config -s
```

---

**相关文档：**
- [README.md](../README.md) - 项目概述
- [fix-plan.md](./fix-plan.md) - 修复计划
- [fix-tasks.md](./fix-tasks.md) - 任务清单
