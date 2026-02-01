# 教培性质代码模板

本目录提供符合《[教培性质代码开发指南](../EDUCATIONAL_CODING_GUIDE.md)》的代码模板。

## 模板文件

| 模板文件 | 用途 | 说明 |
|---------|------|------|
| `class_template.py` | 类定义模板 | 展示如何编写具有教培性质的类，包括数据模型、抽象基类、工厂模式等 |
| `function_template.py` | 函数定义模板 | 展示如何编写各种类型的函数，包括同步、异步、生成器、装饰器等 |

## 使用方法

### 1. 复制模板

```bash
# 复制类模板
cp docs/plans/templates/class_template.py genecode/core/my_module.py

# 复制函数模板
cp docs/plans/templates/function_template.py genecode/utils/my_helpers.py
```

### 2. 修改模板

按照模板中的注释指示，修改类名、函数名和业务逻辑。

### 3. 删除不需要的部分

模板中包含多种设计模式和函数类型，根据需要保留需要的部分，删除其余的。

## 模板特点

每个模板都包含：

- ✅ **完整的中文文档字符串**
- ✅ **设计模式标注**
- ✅ **技术点说明**（使用【技术点】标签）
- ✅ **源码引用指引**（相关文件位置）
- ✅ **使用示例**（Examples 部分）
- ✅ **ASCII 流程图**（复杂逻辑）

## 模板内容

### class_template.py

包含以下类的示例：

```
class_template.py
├── 数据模型 (Pydantic BaseModel)
│   ├── ExampleInput
│   └── ExampleOutput
├── 抽象基类 (ABC)
│   └── ExampleProcessor
├── 具体实现类
│   └── ConcreteExampleProcessor
└── 工厂类
    └── ExampleProcessorFactory
```

### function_template.py

包含以下函数的示例：

```
function_template.py
├── 同步函数
│   └── calculate_metrics()
├── 异步函数
│   └── async_calculate_metrics()
├── 生成器函数
│   └── stream_calculate_metrics()
├── 高阶函数
│   └── process_with_strategy()
├── 装饰器函数
│   └── log_execution()
├── 错误处理函数
│   └── safe_execute()
└── 回调函数模式
    └── async_with_callbacks()
```

## 快速参考

### 类定义结构

```python
"""
============================================================
模块说明
============================================================
"""

# ============================================================
# 数据模型
# ============================================================

class InputModel(BaseModel):
    """输入模型"""
    pass

class OutputModel(BaseModel):
    """输出模型"""
    pass

# ============================================================
# 抽象基类
# ============================================================

class BaseProcessor(ABC):
    """处理器抽象基类"""
    pass

# ============================================================
# 具体实现
# ============================================================

class ConcreteProcessor(BaseProcessor):
    """具体处理器实现"""
    pass

# ============================================================
# 工厂类
# ============================================================

class ProcessorFactory:
    """处理器工厂"""
    pass
```

### 函数定义结构

```python
def function_name(
    param1: type,
    param2: type
) -> return_type:
    """函数简要说明

    【技术点】技术点说明
    详细解释...

    Args:
        param1: 参数说明
        param2: 参数说明

    Returns:
        返回值说明

    Raises:
        Exception: 异常说明

    Examples:
        示例代码...

    See Also:
        相关函数...

    源码位置:
        - 实现: 文件位置
    """
    # Step 1: ...
    # Step 2: ...
    pass
```

## 相关文档

- [教培性质代码开发指南](../EDUCATIONAL_CODING_GUIDE.md)
- [Phase 1: MVP 核心](../phase-01-mvp-core.md)
- [主设计文档](../2025-01-31-genecode-design.md)
