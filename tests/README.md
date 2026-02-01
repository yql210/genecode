# GeneCode 测试指南

## 测试环境设置

### 使用 Conda 创建测试环境

```bash
# 从项目根目录创建环境
conda env create -f environment.yml

# 激活环境
conda activate genecode
```

### 使用 pip 安装（开发模式）

```bash
# 安装项目及其依赖
pip install -e .[dev]
```

## 运行测试

### 运行所有测试

```bash
# 从项目根目录运行
pytest
```

### 运行特定测试文件

```bash
# 运行单元测试
pytest tests/unit/

# 运行集成测试
pytest tests/integration/

# 运行特定文件
pytest tests/unit/test_config.py -v
```

### 运行特定测试用例

```bash
# 运行特定测试类
pytest tests/unit/test_config.py::TestConfigModel -v

# 运行特定测试方法
pytest tests/unit/test_config.py::TestConfigModel::test_create_config -v
```

### 测试覆盖率

```bash
# 生成覆盖率报告
pytest --cov=genecode --cov-report=html

# 查看报告
open htmlcov/index.html
```

## 测试结构

```
tests/
├── unit/               # 单元测试
│   ├── test_config.py      # 配置管理测试
│   ├── test_permission.py  # 权限系统测试
│   ├── test_session.py     # 会话管理测试
│   ├── test_tool.py        # 工具系统测试
│   ├── test_llm.py         # LLM 集成测试
│   └── test_agent.py       # 代理系统测试
└── integration/        # 集成测试
    └── test_agent_workflow.py  # 代理工作流集成测试
```

## 测试规范

### 单元测试规范

- 测试文件命名：`test_<module>.py`
- 测试类命名：`Test<ClassName>`
- 测试方法命名：`test_<feature>_<scenario>`

### 测试文档字符串

每个测试都应包含：
```python
def test_something(self):
    """测试功能描述

    【测试目标】验证什么行为
    【测试场景】具体的测试场景（可选）
    """
```

### 使用 Mock

对于外部依赖（如 API 调用），使用 Mock：

```python
from unittest.mock import patch, AsyncMock

@patch('genecode.llm.AsyncAnthropic')
def test_with_mock(self, mock_anthropic):
    # 使用 mock 进行测试
    pass
```

## 持续集成

在 CI/CD 中运行的测试命令：

```bash
# 运行所有测试并生成覆盖率报告
pytest --cov=genecode --cov-report=xml --cov-report=term

# 检查代码风格
black --check genecode tests
ruff check genecode tests

# 类型检查
mypy genecode
```

## 故障排除

### ImportError: No module named 'genecode'

```bash
# 确保在开发模式下安装
pip install -e .
```

### AsyncIO 测试失败

```bash
# 确保 pytest-asyncio 已安装
pip install pytest-asyncio
```

### 权限错误

```bash
# 确保有权限写入测试目录
chmod +w tests/
```

## 贡献指南

提交代码前，请确保：

1. 所有测试通过：`pytest`
2. 代码覆盖率不低于 80%
3. 遵循代码风格规范：`black .` 和 `ruff check .`
4. 添加新功能的测试用例
