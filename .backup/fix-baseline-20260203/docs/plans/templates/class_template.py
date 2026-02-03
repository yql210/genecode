"""
============================================================
GeneCode - 类定义模板
============================================================

本文件展示如何编写符合教培性质的类定义。

【模板用途】
    创建新的类时，参考此模板的结构和注释风格

【复制本模板】
    1. 复制本文件到目标位置
    2. 修改类名和功能
    3. 填写你的业务逻辑
    4. 删除不需要的注释

【相关文档】
    - 教培性质代码开发指南: ../EDUCATIONAL_CODING_GUIDE.md
    - Python 文档字符串规范: PEP 257
"""

from abc import ABC, abstractmethod
from typing import Any, Dict, Optional
from datetime import datetime
from pydantic import BaseModel, Field


# ============================================================
# 数据模型 (Data Models)
# ============================================================
# 说明: 使用 Pydantic BaseModel 定义数据结构
# 优点: 自动验证、类型检查、文档生成
# ============================================================

class ExampleInput(BaseModel):
    """示例输入模型

    【设计模式】构建器模式 - 使用 Field 定义约束

    属性说明:
        name: 输入的名称，用于标识
        value: 输入的值
        options: 可选参数字典

    验证规则:
        - name: 不能为空
        - value: 必须是正整数
    """

    name: str = Field(
        ...,
        description="输入名称",
        min_length=1,
        max_length=100
    )
    value: int = Field(
        ...,
        description="输入值",
        gt=0,  # 必须大于 0
        description="必须为正整数"
    )
    options: Dict[str, Any] = Field(
        default_factory=dict,
        description="可选参数"
    )


class ExampleOutput(BaseModel):
    """示例输出模型

    属性说明:
        success: 操作是否成功
        data: 返回的数据
        error: 错误信息（如果失败）
    """

    success: bool = Field(
        default=True,
        description="操作是否成功"
    )
    data: Optional[Any] = Field(
        default=None,
        description="返回数据"
    )
    error: Optional[str] = Field(
        default=None,
        description="错误信息"
    )


# ============================================================
# 抽象基类 (Abstract Base Class)
# ============================================================
# 说明: 定义接口规范，子类必须实现抽象方法
# 设计模式: 模板方法模式
# ============================================================

class ExampleProcessor(ABC):
    """示例处理器抽象基类

    【设计模式】模板方法模式 (Template Method Pattern)
        定义算法骨架，子类实现具体步骤

    为什么用抽象基类:
        1. 强制子类实现必要方法
        2. 提供类型检查和 IDE 提示
        3. 统一接口规范

    使用场景:
        - 有多个相似的处理流程
        - 需要强制子类实现某些方法
        - 代码复用和扩展

    源码位置:
        - 抽象类: genecode/core/base.py
        - 实现示例: genecode/core/processors/example.py
    """

    def __init__(self, config: Dict[str, Any]):
        """初始化处理器

        Args:
            config: 配置字典，包含初始化参数

        配置项:
            - timeout: 超时时间（秒）
            - retries: 重试次数
        """
        self.config = config
        self.timeout = config.get("timeout", 30)
        self.retries = config.get("retries", 3)

    @abstractmethod
    async def process(
        self,
        input_data: ExampleInput
    ) -> ExampleOutput:
        """处理输入数据（抽象方法）

        【技术点】异步方法 (async/await)
            使用异步编程避免阻塞，提高并发性能

        Args:
            input_data: 输入数据

        Returns:
            ExampleOutput: 处理结果

        Raises:
            ValueError: 输入数据无效
            RuntimeError: 处理过程出错

        Note:
            子类必须实现此方法
        """
        pass

    def validate_input(self, input_data: ExampleInput) -> bool:
        """验证输入数据（模板方法）

        这是模板方法的一个示例，定义了验证的通用逻辑。
        子类可以覆盖此方法来添加特定的验证规则。

        Args:
            input_data: 要验证的输入数据

        Returns:
            bool: 验证是否通过

        验证流程:
            1. 检查必填字段
            2. 检查数据类型
            3. 调用子类自定义验证
        """
        # 步骤 1: Pydantic 自动验证基础约束
        try:
            ExampleInput.model_validate(input_data)
        except Exception as e:
            print(f"验证失败: {e}")
            return False

        # 步骤 2: 调用子类自定义验证
        return self._custom_validate(input_data)

    def _custom_validate(self, input_data: ExampleInput) -> bool:
        """自定义验证（钩子方法）

        子类可以覆盖此方法添加特定验证逻辑。

        【设计模式】钩子方法 (Hook Method)
            在基类中预留扩展点，子类可以选择性实现
        """
        return True


# ============================================================
# 具体实现类 (Concrete Implementation)
# ============================================================
# 说明: 继承抽象基类，实现具体业务逻辑
# ============================================================

class ConcreteExampleProcessor(ExampleProcessor):
    """具体的示例处理器实现

    【设计模式】策略模式 (Strategy Pattern)
        不同的处理器实现不同的处理策略

    类职责:
        1. 实现抽象方法
        2. 添加特定的业务逻辑
        3. 可以覆盖钩子方法

    使用示例:
        >>> processor = ConcreteExampleProcessor({"timeout": 60})
        >>> input_data = ExampleInput(name="test", value=42)
        >>> result = await processor.process(input_data)
        >>> print(result.data)
    """

    async def process(
        self,
        input_data: ExampleInput
    ) -> ExampleOutput:
        """处理输入数据

        【处理流程】
        ╔══════════════════════════════════════════════════════╗
        ║ 输入: ExampleInput                                  ║
        ╠══════════════════════════════════════════════════════╣
        ║ Step 1: 验证输入                                   ║
        ║   → self.validate_input(input_data)                ║
        ╠══════════════════════════════════════════════════════╣
        ║ Step 2: 执行处理逻辑                               ║
        ║   → result = self._do_process(input_data)          ║
        ╠══════════════════════════════════════════════════════╣
        ║ Step 3: 构建输出                                   ║
        ║   → return ExampleOutput(success=True, data=result) ║
        ╚══════════════════════════════════════════════════════╝

        Args:
            input_data: 输入数据

        Returns:
            ExampleOutput: 处理结果

        Raises:
            ValueError: 输入验证失败
            RuntimeError: 处理过程出错

        Examples:
            >>> processor = ConcreteExampleProcessor({})
            >>> input = ExampleInput(name="test", value=100)
            >>> result = await processor.process(input)
            >>> assert result.success == True
        """
        # Step 1: 验证输入
        if not self.validate_input(input_data):
            return ExampleOutput(
                success=False,
                error=f"输入验证失败: {input_data.name}"
            )

        # Step 2: 执行处理逻辑
        try:
            result = await self._do_process(input_data)
        except Exception as e:
            return ExampleOutput(
                success=False,
                error=f"处理失败: {str(e)}"
            )

        # Step 3: 返回成功结果
        return ExampleOutput(
            success=True,
            data=result
        )

    async def _do_process(
        self,
        input_data: ExampleInput
    ) -> Any:
        """执行实际的处理逻辑

        【技术点】异步 I/O
            使用 asyncio.sleep 模拟耗时操作
            在实际应用中，这里可能是网络请求、文件操作等

        Args:
            input_data: 输入数据

        Returns:
            处理结果

        相关代码:
            - 异步工具: genecode/utils/asyncio.py
            - 重试逻辑: genecode/utils/retry.py
        """
        # 模拟异步处理
        await asyncio.sleep(0.1)

        # 返回处理结果
        return {
            "name": input_data.name,
            "value": input_data.value * 2,
            "timestamp": datetime.now().isoformat()
        }

    def _custom_validate(self, input_data: ExampleInput) -> bool:
        """自定义验证逻辑

        这里添加特定于 ConcreteExampleProcessor 的验证规则。

        验证规则:
            - name 不能包含特殊字符
            - value 不能超过 1000
        """
        # 检查 name
        if not input_data.name.isalnum():
            return False

        # 检查 value
        if input_data.value > 1000:
            return False

        return True


# ============================================================
# 工厂类 (Factory Class)
# ============================================================
# 说明: 根据配置创建不同的处理器实例
# 设计模式: 工厂模式
# ============================================================

class ExampleProcessorFactory:
    """示例处理器工厂

    【设计模式】工厂模式 (Factory Pattern)
        将对象创建逻辑封装在工厂类中

    优点:
        1. 解耦: 客户端不需要知道具体创建细节
        2. 扩展: 添加新处理器只需注册
        3. 集中: 所有创建逻辑在一处

    使用示例:
        >>> processor = ExampleProcessorFactory.create("concrete", {})
        >>> result = await processor.process(input_data)

    相关文件:
        - 基类: genecode/core/processor.py
        - 工厂基类: genecode/core/factory.py
    """

    # 处理器类型映射表
    _processors: Dict[str, type[ExampleProcessor]] = {
        "concrete": ConcreteExampleProcessor,
        # 可以在这里添加更多处理器类型
    }

    @classmethod
    def create(
        cls,
        processor_type: str,
        config: Dict[str, Any]
    ) -> ExampleProcessor:
        """创建处理器实例

        Args:
            processor_type: 处理器类型 ("concrete" 等)
            config: 配置字典

        Returns:
            ExampleProcessor 实例

        Raises:
            ValueError: 未知的处理器类型

        Examples:
            >>> factory = ExampleProcessorFactory()
            >>> processor = factory.create("concrete", {"timeout": 60})
        """
        processor_class = cls._processors.get(processor_type)

        if not processor_class:
            # 列出可用的处理器类型
            available = ", ".join(cls._processors.keys())
            raise ValueError(
                f"未知的处理器类型: {processor_type}. "
                f"可用类型: {available}"
            )

        return processor_class(config)

    @classmethod
    def register(
        cls,
        name: str,
        processor_class: type[ExampleProcessor]
    ) -> None:
        """注册新的处理器类型

        【技术点】动态注册
            运行时动态添加新的处理器类型

        Args:
            name: 处理器类型名称
            processor_class: 处理器类

        Examples:
            >>> class MyProcessor(ExampleProcessor):
            ...     async def process(self, input_data):
            ...         return ExampleOutput(success=True)
            >>>
            >>> ExampleProcessorFactory.register("my", MyProcessor)
        """
        cls._processors[name] = processor_class


# ============================================================
# 使用示例
# ============================================================

async def main():
    """主函数示例

    展示如何使用上述类。
    """
    # 创建处理器
    processor = ExampleProcessorFactory.create(
        "concrete",
        {"timeout": 60, "retries": 3}
    )

    # 创建输入
    input_data = ExampleInput(
        name="test",
        value=42,
        options={"debug": True}
    )

    # 处理数据
    result = await processor.process(input_data)

    # 输出结果
    if result.success:
        print(f"处理成功: {result.data}")
    else:
        print(f"处理失败: {result.error}")


if __name__ == "__main__":
    import asyncio
    asyncio.run(main())
