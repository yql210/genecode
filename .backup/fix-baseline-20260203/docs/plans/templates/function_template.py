"""
============================================================
GeneCode - 函数定义模板
============================================================

本文件展示如何编写符合教培性质的函数定义。

【模板用途】
    定义新函数时，参考此模板的结构和注释风格

【函数类型】
    1. 普通函数
    2. 异步函数
    3. 生成器函数
    4. 装饰器函数

【相关文档】
    - 教培性质代码开发指南: ../EDUCATIONAL_CODING_GUIDE.md
    - Python 类型注解: PEP 484
"""

from typing import (
    Any,
    AsyncIterator,
    Callable,
    Dict,
    List,
    Optional,
    TypeVar,
    Union,
)
from functools import wraps
from datetime import datetime
import asyncio


# ============================================================
# 类型变量 (Type Variables)
# ============================================================
# 说明: 用于泛型函数，保持类型安全
# ============================================================

T = TypeVar("T", bound=str)  # T 必须是 str 的子类
R = TypeVar("R")  # R 可以是任何类型


# ============================================================
# 同步函数 (Synchronous Function)
# ============================================================
# 说明: 普通的同步函数，适合快速操作
# ============================================================

def calculate_metrics(
    data: List[Dict[str, Any]],
    keys: Optional[List[str]] = None
) -> Dict[str, float]:
    """计算数据集的指标

    【功能说明】
        从数据集中计算各种统计指标，如平均值、总和等。

    【算法复杂度】
        时间复杂度: O(n * m)，其中 n 是数据量，m 是 key 数量
        空间复杂度: O(m)，其中 m 是 key 数量

    Args:
        data: 输入数据列表，每个元素是一个字典
               例如: [{"value": 10}, {"value": 20}]
        keys: 要计算的键列表，如果为 None 则计算所有数值键
              例如: ["value", "count"]

    Returns:
        Dict[str, float]: 计算结果，包含以下键:
            - "avg": 平均值
            - "sum": 总和
            - "min": 最小值
            - "max": 最大值

    Raises:
        ValueError: 当 data 为空时
        TypeError: 当数据类型不正确时

    Examples:
        >>> data = [{"value": 10}, {"value": 20}, {"value": 30}]
        >>> result = calculate_metrics(data, ["value"])
        >>> print(result)
        {'avg': 20.0, 'sum': 60, 'min': 10, 'max': 30}

    See Also:
        - 异步版本: async_calculate_metrics
        - 流式版本: stream_calculate_metrics

    源码位置:
        - 实现: 本文件
        - 测试: tests/test_metrics.py:42
    """
    # 输入验证
    if not data:
        raise ValueError("数据不能为空")

    # 确定 keys
    if keys is None:
        # 提取所有键（从第一个元素）
        keys = list(data[0].keys())

    results = {}

    # 对每个 key 计算指标
    for key in keys:
        # 提取值列表
        values = []
        for item in data:
            if key in item and isinstance(item[key], (int, float)):
                values.append(item[key])

        if not values:
            continue

        # 计算指标
        results[key] = {
            "avg": sum(values) / len(values),
            "sum": sum(values),
            "min": min(values),
            "max": max(values),
        }

    return results


# ============================================================
# 异步函数 (Asynchronous Function)
# ============================================================
# 说明: 使用 async/await 的异步函数
# 技术点: 异步编程
# ============================================================

async def async_calculate_metrics(
    data: List[Dict[str, Any]],
    keys: Optional[List[str]] = None
) -> Dict[str, float]:
    """异步计算数据集的指标

    【技术点】异步函数 (async/await)
        使用 async def 定义异步函数，使用 await 等待异步操作

    为什么用异步:
        1. 非阻塞: 不会阻塞事件循环
        2. 并发: 可以同时处理多个请求
        3. 适合 I/O 密集型操作

    与同步函数的区别:
        - 定义: async def vs def
        - 调用: await func() vs func()
        - 返回: 返回 Coroutine 对象，需要 await

    Args:
        data: 输入数据列表
        keys: 要计算的键列表

    Returns:
        Dict[str, float]: 计算结果

    Examples:
        >>> result = await async_calculate_metrics(data)
        >>> print(result)

    相关代码:
        - 同步版本: calculate_metrics
        - 异步工具: genecode/utils/asyncio.py
    """
    # 模拟异步 I/O 操作
    await asyncio.sleep(0.01)

    # 调用同步计算函数
    return calculate_metrics(data, keys)


# ============================================================
# 生成器函数 (Generator Function)
# ============================================================
# 说明: 使用 yield 逐个产生结果
# 技术点: 生成器、惰性求值
# ============================================================

def stream_calculate_metrics(
    data: List[Dict[str, Any]],
    batch_size: int = 10
) -> AsyncIterator[Dict[str, Any]]:
    """流式计算数据集的指标

    【技术点】异步生成器 (Async Generator)
        使用 "async for" 和 "yield" 逐批返回结果

    优点:
        1. 内存友好: 不需要一次性加载所有数据
        2. 实时响应: 每批计算完立即返回
        3. 可中断: 调用者可以提前终止

    【处理流程】
        ╔══════════════════════════════════════════════════════╗
        ║ 输入: data = [item1, item2, ..., item100]            ║
        ╠══════════════════════════════════════════════════════╣
        ║ Batch 1: [item1...item10] → yield batch1_result      ║
        ║ Batch 2: [item11...item20] → yield batch2_result     ║
        ║ ...                                                   ║
        ║ Batch 10: [item91...item100] → yield batch10_result  ║
        ╚══════════════════════════════════════════════════════╝

    Args:
        data: 输入数据列表
        batch_size: 每批处理的数据量

    Yields:
        Dict[str, Any]: 每批的计算结果

    Examples:
        >>> async for batch in stream_calculate_metrics(data):
        ...     print(f"批处理完成: {batch}")

    相关代码:
        - 批处理工具: genecode/utils/batch.py
    """
    for i in range(0, len(data), batch_size):
        # 获取当前批次
        batch = data[i : i + batch_size]

        # 模拟异步处理
        await asyncio.sleep(0.01)

        # 计算并返回结果
        yield {
            "batch_index": i // batch_size,
            "batch_size": len(batch),
            "metrics": calculate_metrics(batch)
        }


# ============================================================
# 高阶函数 (Higher-Order Function)
# ============================================================
# 说明: 接受函数作为参数或返回函数
# 设计模式: 策略模式
# ============================================================

def process_with_strategy(
    data: List[Any],
    strategy: Callable[[Any], bool],
    transform: Optional[Callable[[Any], Any]] = None
) -> List[Any]:
    """使用策略处理数据

    【设计模式】策略模式 (Strategy Pattern)
        将算法封装成函数，可以灵活替换

    【函数式编程】
        strategy 和 transform 是高阶函数
        可以灵活组合不同的处理逻辑

    Args:
        data: 输入数据列表
        strategy: 过滤策略函数，返回 True 保留元素
                 例如: lambda x: x > 0 (保留正数)
        transform: 转换函数，对每个元素进行处理
                   例如: lambda x: x * 2 (翻倍)

    Returns:
        List[Any]: 处理后的数据

    Examples:
        >>> # 过滤正数并翻倍
        >>> data = [-1, 2, -3, 4]
        >>> result = process_with_strategy(
        ...     data,
        ...     strategy=lambda x: x > 0,
        ...     transform=lambda x: x * 2
        ... )
        >>> print(result)
        [4, 8]

    See Also:
        - 内置函数: filter(), map()
    """
    # 步骤 1: 应用策略过滤
    filtered = [item for item in data if strategy(item)]

    # 步骤 2: 应用转换（如果提供）
    if transform:
        filtered = [transform(item) for item in filtered]

    return filtered


# ============================================================
# 装饰器函数 (Decorator Function)
# ============================================================
# 说明: 修改函数行为的装饰器
# 设计模式: 装饰器模式
# ============================================================

def log_execution(
    func: Optional[Callable] = None,
    *,
    log_args: bool = True,
    log_result: bool = True
) -> Callable:
    """记录函数执行的装饰器

    【设计模式】装饰器模式 (Decorator Pattern)
        在不修改原函数的情况下，添加额外的行为

    【技术点】带参数的装饰器
        使用三层嵌套函数实现带参数的装饰器

    结构说明:
        def log_execution(func=None, *, log_args=True, log_result=True):
            def decorator(f):              # 实际的装饰器
                @wraps(f)
                def wrapper(*args, **kwargs):  # 包装函数
                    # 添加日志逻辑
                    return f(*args, **kwargs)
                return wrapper
            if func is None:
                return decorator
            else:
                return decorator(func)

    Args:
        func: 被装饰的函数（自动传入）
        log_args: 是否记录参数
        log_result: 是否记录返回值

    Examples:
        >>> @log_execution(log_args=True, log_result=True)
        ... def my_function(x, y):
        ...     return x + y

    相关代码:
        - 其他装饰器: genecode/utils/decorators.py
    """
    def decorator(f: Callable) -> Callable:
        @wraps(f)
        def wrapper(*args: Any, **kwargs: Any) -> Any:
            # 记录函数调用
            func_name = f.__name__
            timestamp = datetime.now().isoformat()

            print(f"[{timestamp}] 调用函数: {func_name}")

            # 记录参数
            if log_args:
                args_str = ", ".join(str(a) for a in args)
                kwargs_str = ", ".join(f"{k}={v}" for k, v in kwargs.items())
                print(f"  参数: args=({args_str}), kwargs=({{kwargs_str}})")

            # 调用原函数
            result = f(*args, **kwargs)

            # 记录结果
            if log_result:
                print(f"  返回: {result}")

            return result

        return wrapper

    # 处理带参数和不带参数的情况
    if func is None:
        # @log_execution(log_args=True)
        return decorator
    else:
        # @log_execution
        return decorator(func)


# ============================================================
# 错误处理函数 (Error Handling Function)
# ============================================================
# 说明: 演示完整的错误处理模式
# ============================================================

def safe_execute(
    func: Callable,
    *args: Any,
    default: Any = None,
    raise_on_error: bool = False,
    **kwargs: Any
) -> Any:
    """安全执行函数，处理可能的异常

    【错误处理模式】
        使用 try-except 捕获异常，根据参数决定行为

    Args:
        func: 要执行的函数
        *args: 函数的位置参数
        default: 发生错误时的默认返回值
        raise_on_error: 是否重新抛出异常
        **kwargs: 函数的关键字参数

    Returns:
        Any: 函数执行结果，或默认值

    Raises:
        Exception: 当 raise_on_error=True 时

    Examples:
        >>> result = safe_execute(int, "42", default=0)
        >>> print(result)
        42
        >>> result = safe_execute(int, "abc", default=0)
        >>> print(result)
        0
    """
    try:
        return func(*args, **kwargs)
    except ValueError as e:
        # 特定异常处理
        print(f"值错误: {e}")
        if raise_on_error:
            raise
        return default
    except Exception as e:
        # 通用异常处理
        print(f"未知错误: {e}")
        if raise_on_error:
            raise
        return default


# ============================================================
# 回调函数模式 (Callback Pattern)
# ============================================================
# 说明: 演示如何使用回调函数
# ============================================================

def async_with_callbacks(
    data: List[Any],
    on_progress: Optional[Callable[[int, int], None]] = None,
    on_complete: Optional[Callable[[List[Any]], None]] = None,
    on_error: Optional[Callable[[Exception], None]] = None
) -> List[Any]:
    """带回调的异步处理

    【设计模式】观察者模式 (Observer Pattern)
        通过回调函数通知观察者事件

    回调函数:
        - on_progress: 进度更新回调 (current, total)
        - on_complete: 完成回调 (results)
        - on_error: 错误回调 (exception)

    Args:
        data: 输入数据
        on_progress: 进度回调
        on_complete: 完成回调
        on_error: 错误回调

    Returns:
        List[Any]: 处理结果

    Examples:
        >>> def progress_cb(current, total):
        ...     print(f"进度: {current}/{total}")
        >>>
        >>> result = async_with_callbacks(data, on_progress=progress_cb)
    """
    results = []
    total = len(data)

    try:
        for i, item in enumerate(data):
            # 处理数据
            result = str(item).upper()
            results.append(result)

            # 触发进度回调
            if on_progress:
                on_progress(i + 1, total)

        # 触发完成回调
        if on_complete:
            on_complete(results)

        return results

    except Exception as e:
        # 触发错误回调
        if on_error:
            on_error(e)
        raise


# ============================================================
# 使用示例
# ============================================================

def example_sync_function():
    """同步函数示例"""
    data = [
        {"value": 10},
        {"value": 20},
        {"value": 30}
    ]
    result = calculate_metrics(data, ["value"])
    print(f"同步结果: {result}")


async def example_async_function():
    """异步函数示例"""
    data = [
        {"value": 10},
        {"value": 20},
        {"value": 30}
    ]
    result = await async_calculate_metrics(data, ["value"])
    print(f"异步结果: {result}")


async def example_generator():
    """生成器示例"""
    data = [{"value": i} for i in range(100)]
    async for batch in stream_calculate_metrics(data, batch_size=20):
        print(f"批处理: {batch['batch_index']}, 指标: {batch['metrics']}")


def example_decorator():
    """装饰器示例"""
    @log_execution(log_args=True, log_result=True)
    def add(a: int, b: int) -> int:
        return a + b

    result = add(10, 20)
    print(f"装饰器结果: {result}")


if __name__ == "__main__":
    import asyncio

    # 运行所有示例
    print("=" * 50)
    print("同步函数示例")
    print("=" * 50)
    example_sync_function()

    print("\n" + "=" * 50)
    print("异步函数示例")
    print("=" * 50)
    asyncio.run(example_async_function())

    print("\n" + "=" * 50)
    print("生成器示例")
    print("=" * 50)
    asyncio.run(example_generator())

    print("\n" + "=" * 50)
    print("装饰器示例")
    print("=" * 50)
    example_decorator()
