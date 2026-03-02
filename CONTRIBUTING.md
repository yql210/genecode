# 贡献指南

感谢您对 GeneCode 项目的关注！我们欢迎各种形式的贡献。

## 项目定位

**重要提示**：GeneCode 是一个**教培性质项目**，主要用于学习现代 Python 后端开发和 AI 代理系统设计。

- ✅ **适合**：学习 LangChain/LangGraph、AI Agent 架构、工具系统、权限引擎
- ❌ **不适合**：生产环境部署、高性能场景

如需生产级实现，请参考 [OpenCode](https://github.com/anomalyco/opencode)。

## 贡献方式

### 报告问题

如果您发现 bug 或有功能建议：

1. 在 [Issues](https://github.com/genecode/genecode/issues) 中搜索是否已有类似问题
2. 如果没有，创建新的 Issue，包含：
   - 清晰的标题
   - 详细的问题描述
   - 复现步骤（如果是 bug）
   - 预期行为 vs 实际行为
   - 环境信息（Python 版本、操作系统等）

### 提交代码

1. **Fork 项目**
   ```bash
   # 在 GitHub 上 fork 项目
   git clone https://github.com/YOUR_USERNAME/genecode.git
   cd genecode
   ```

2. **创建分支**
   ```bash
   git checkout -b feature/your-feature-name
   # 或 fix/your-bug-fix
   ```

3. **安装开发依赖**
   ```bash
   pip install -e .[dev]
   ```

4. **编写代码**
   - 遵循[教培代码规范](docs/plans/EDUCATIONAL_CODING_GUIDE.md)
   - 添加中文注释和设计模式标注
   - 编写测试

5. **运行测试**
   ```bash
   # 运行所有测试
   pytest

   # 运行特定测试
   pytest tests/unit/test_agent.py

   # 检查覆盖率
   pytest --cov=genecode --cov-report=html
   ```

6. **代码格式化**
   ```bash
   # 格式化代码（line-length: 100）
   black genecode tests

   # 检查代码风格
   ruff check genecode tests

   # 类型检查
   mypy genecode
   ```

7. **提交更改**
   ```bash
   git add .
   git commit -m "feat: add XXX feature"
   ```

8. **推送到 Fork**
   ```bash
   git push origin feature/your-feature-name
   ```

9. **创建 Pull Request**
   - 在 GitHub 上创建 PR
   - 填写 PR 模板
   - 等待代码审查

### 代码规范

#### 教培代码标准

所有代码必须遵循《[教培性质代码开发指南](docs/plans/EDUCATIONAL_CODING_GUIDE.md)》：

1. **中文注释**：所有注释使用中文
2. **设计模式标注**：使用 `【设计模式】` 标签
3. **技术点说明**：使用 `【技术点】` 标签
4. **执行流程图**：复杂函数包含 ASCII 流程图
5. **完整文档字符串**：Args/Returns/Examples/See Also

#### 代码模板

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

#### Commit 消息规范

使用语义化提交消息：

- `feat:` 新功能
- `fix:` Bug 修复
- `docs:` 文档更新
- `style:` 代码格式（不影响功能）
- `refactor:` 重构
- `test:` 测试相关
- `chore:` 构建/工具相关

示例：
```bash
git commit -m "feat: add MCP client support"
git commit -m "fix: resolve session memory leak"
git commit -m "docs: update ACP protocol documentation"
```

## 测试要求

- 新功能必须包含测试
- 测试覆盖率应保持在 75% 以上
- 使用 pytest 和 pytest-asyncio
- 测试文件应与源文件结构对应

```
genecode/
├── core/
│   └── agent/
│       └── __init__.py
tests/
├── unit/
│   └── test_agent.py
```

## 文档贡献

- 更新相关文档以反映代码变更
- 教学内容应包含详细解释
- 使用中文撰写文档
- 更新 CHANGELOG.md

## 开发路线图

项目分为 6 个开发阶段（参见 [docs/plans/README.md](docs/plans/README.md)）：

1. ✅ Phase 1: MVP 核心
2. ✅ Phase 2: 服务器与多代理
3. ✅ Phase 3: ACP 协议
4. ✅ Phase 4: Bash 解析
5. ✅ Phase 5: 插件系统
6. ✅ Phase 6: 高级功能

所有阶段已完成，欢迎提出 Phase 7+ 的建议！

## 代码审查

所有 Pull Request 需要通过：

1. **代码检查**：black、ruff、mypy 无错误
2. **测试通过**：所有测试必须通过
3. **审查批准**：至少一名维护者批准

## 行为准则

- 尊重所有贡献者
- 建设性讨论
- 专注于项目改进
- 帮助新贡献者

## 获取帮助

- 查看 [文档](docs/)
- 阅读 [FAQ](docs/FAQ.md)（如有）
- 在 Issues 中提问
- 加入讨论（如有社区渠道）

## 许可证

通过贡献代码，您同意您的贡献将在 [MIT License](LICENSE) 下发布。

---

再次感谢您的贡献！🎉
