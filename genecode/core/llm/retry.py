"""
============================================================
GeneCode - LLM 重试策略
============================================================

【设计模式】策略模式 (Strategy Pattern)
    不同的重试策略：指数退避、固定延迟、线性退避

【技术点】装饰器模式
    使用 @retry 装饰器简化重试逻辑

【使用示例】
    >>> from genecode.core.llm.retry import call_with_retry, DEFAULT_CONFIG
    >>>
    >>> async def my_llm_call():
    ...     return await client.messages.create(...)
    >>>
    >>> result = await call_with_retry(my_llm_call, config=DEFAULT_CONFIG)
"""

import asyncio
import logging
from typing import Callable, TypeVar, Any, Optional
from dataclasses import dataclass, field

# 导入异常类
from genecode.core.exceptions import (
    LLMTimeoutError,
    LLMRateLimitError,
    LLMError
)


logger = logging.getLogger(__name__)

T = TypeVar('T')


# ============================================================
# 重试配置
# ============================================================

@dataclass
class RetryConfig:
    """重试配置

    Attributes:
        max_attempts: 最大重试次数（含首次调用）
        min_wait: 最小等待时间（秒）
        max_wait: 最大等待时间（秒）
        exponential_base: 指数退避基数
        jitter: 是否添加随机抖动
    """

    max_attempts: int = 3
    min_wait: float = 1.0
    max_wait: float = 60.0
    exponential_base: int = 2
    jitter: bool = True


# 默认配置
DEFAULT_CONFIG = RetryConfig()

# 激进配置（更多重试）
AGGRESSIVE_CONFIG = RetryConfig(
    max_attempts=5,
    min_wait=0.5,
    max_wait=120.0
)

# 保守配置（更少重试）
CONSERVATIVE_CONFIG = RetryConfig(
    max_attempts=2,
    min_wait=2.0,
    max_wait=30.0
)


# ============================================================
# 重试函数
# ============================================================

async def call_with_retry(
    func: Callable[..., T],
    *args: Any,
    config: RetryConfig = DEFAULT_CONFIG,
    **kwargs: Any
) -> T:
    """带重试的函数调用

    【执行流程】
    ╔════════════════════════════════════════════════════════════╗
    ║ 调用函数                                                   ║
    ╠════════════════════════════════════════════════════════════╣
    ║ 成功 → 返回结果                                            ║
    ║ 失败 → 检查异常类型                                        ║
    ║   → 可重试 → 等待（指数退避）→ 重试                      ║
    ║   → 不可重试 → 立即抛出                                  ║
    ╠════════════════════════════════════════════════════════════╣
    ║ 达到最大重试次数 → 抛出最后一次异常                      ║
    ╚════════════════════════════════════════════════════════════╝

    Args:
        func: 要调用的异步函数
        config: 重试配置
        *args: 位置参数
        **kwargs: 关键字参数

    Returns:
        函数执行结果

    Raises:
        最后一次执行的异常

    Examples:
        >>> result = await call_with_retry(
        ...     llm_provider.generate,
        ...     messages,
        ...     config=AGGRESSIVE_CONFIG
        ... )
    """
    last_exception: Optional[Exception] = None

    for attempt in range(1, config.max_attempts + 1):
        try:
            return await func(*args, **kwargs)

        except (LLMTimeoutError, LLMRateLimitError, asyncio.TimeoutError) as e:
            last_exception = e

            if attempt >= config.max_attempts:
                logger.error(
                    f"LLM 调用失败，已达最大重试次数 {config.max_attempts}: {str(e)}"
                )
                raise

            # 计算等待时间（指数退避）
            wait_time = min(
                config.min_wait * (config.exponential_base ** (attempt - 1)),
                config.max_wait
            )

            # 添加随机抖动
            if config.jitter:
                import random
                wait_time = wait_time * (0.8 + random.random() * 0.4)

            logger.warning(
                f"LLM 调用失败（第 {attempt}/{config.max_attempts} 次）,"
                f"{wait_time:.1f}秒后重试: {str(e)[:100]}"
            )

            await asyncio.sleep(wait_time)

        except Exception as e:
            # 不在重试列表中的异常，直接抛出
            logger.debug(f"不可重试的异常类型: {type(e).__name__}")
            raise

    # 理论上不会到这里，但为了类型检查
    if last_exception:
        raise last_exception
    raise RuntimeError("Unexpected state in retry logic")


# ============================================================
# 重试装饰器
# ============================================================

def with_retry(
    config: RetryConfig = DEFAULT_CONFIG
):
    """LLM 调用重试装饰器

    Args:
        config: 重试配置

    Examples:
        >>> @with_retry()
        ... async def my_llm_call(messages):
        ...     return await client.messages.create(...)
    """

    def decorator(func: Callable[..., T]) -> Callable[..., T]:
        async def wrapper(*args: Any, **kwargs: Any) -> T:
            return await call_with_retry(
                func,
                *args,
                config=config,
                **kwargs
            )

        return wrapper

    return decorator


# ============================================================
# 导出
# ============================================================

__all__ = [
    "RetryConfig",
    "DEFAULT_CONFIG",
    "AGGRESSIVE_CONFIG",
    "CONSERVATIVE_CONFIG",
    "call_with_retry",
    "with_retry",
]
