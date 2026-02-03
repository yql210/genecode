"""
============================================================
会话压缩器 (Session Compactor)
============================================================

【设计模式】策略模式 (Strategy Pattern)
    不同的压缩策略（按消息数、按 Token 数）

【技术点】LLM 摘要生成
    使用 LLM 对历史消息进行摘要，减少 Token 消耗。

    【算法】滑动窗口压缩
        1. 保留最近 N 条消息（保证上下文连贯）
        2. 旧消息生成摘要（保留关键信息）
        3. 替换为系统消息插入历史

    【技术要点】
        - 摘要提示词设计
        - 消息格式转换
        - Token 数量估算

【架构说明】
    ╔═══════════════════════════════════════════════════════════════════╗
    ║                        会话压缩算法                                ║
    ╠═══════════════════════════════════════════════════════════════════╣
    ║                                                                 ║
    ║   输入: session.messages (100 条, 约 15000 tokens)                 ║
    ╠═══════════════════════════════════════════════════════════════════╣
    ║ Step 1: 分割消息                                                ║
    ║   ┌─────────────────────────────────────────────────────────┐   ║
    ║   │  旧消息 (50 条)    │    最近消息 (50 条, 保留)          │   ║
    ║   │  约 7500 tokens    │    约 7500 tokens                  │   ║
    ║   └─────────────────────────────────────────────────────────┘   ║
    ╠═══════════════════════════════════════════════════════════════════╣
    ║ Step 2: 生成摘要                                                ║
    ║   → summary_prompt = "请总结以下对话..."                      ║
    ║   → summary = await llm.generate_summary(old_messages)         ║
    ╠═══════════════════════════════════════════════════════════════════╣
    ║ Step 3: 重建历史                                                ║
    ║   → summary_msg = Message(role="system", content=summary)      ║
    ║   → session.messages = [summary_msg] + recent_messages         ║
    ╠═══════════════════════════════════════════════════════════════════╣
    ║ 输出: 约 8000 tokens (压缩 47%)                                 ║
    ╚═══════════════════════════════════════════════════════════════════╝

【执行流程】
    ╔═══════════════════════════════════════════════════════════════════╗
    ║ compact(session, keep_recent=50)                                 ║
    ╠═══════════════════════════════════════════════════════════════════╣
    ║ Step 1: 检查是否需要压缩                                      ║
    ║   → if len(messages) <= keep_recent: return session              ║
    ╠═══════════════════════════════════════════════════════════════════╣
    ║ Step 2: 分割消息                                              ║
    ║   → old = messages[:-keep_recent]                              ║
    ║   → recent = messages[-keep_recent:]                            ║
    ╠═══════════════════════════════════════════════════════════════════╣
    ║ Step 3: 生成摘要                                              ║
    ║   → summary = await self._generate_summary(old)                  ║
    ╠═══════════════════════════════════════════════════════════════════╣
    ║ Step 4: 重建历史                                              ║
    ║   → summary_msg = Message(role="system", content=summary)        ║
    ║   → session.messages = [summary_msg] + recent                   ║
    ╠═══════════════════════════════════════════════════════════════════╣
    ║ Step 5: 返回结果                                              ║
    ║   → return session                                             ║
    ╚═══════════════════════════════════════════════════════════════════╝

【功能】
    - 压缩会话历史
    - 估算 Token 数量
    - 生成摘要

【使用示例】
    >>> from genecode.session.compactor import SessionCompactor
    >>>
    >>> compactor = SessionCompactor(llm_provider)
    >>> compressed = await compactor.compact(session, keep_recent=50)
    >>>
    >>> # 查看压缩效果
    >>> original_count = len(session.messages)
    >>> compressed_count = len(compressed.messages)
    >>> print(f"压缩: {original_count} -> {compressed_count}")

【相关文件】
    - Session: genecode/session/__init__.py
    - LLMProvider: genecode/core/llm/__init__.py
    - 单元测试: tests/session/test_compactor.py
"""

from __future__ import annotations

from typing import List, Optional

from genecode.core.llm import LLMProvider, LLMessage as Message


class SessionCompactor:
    """会话压缩器

    【策略模式】
        不同的压缩策略：
        - 按消息数压缩
        - 按 Token 数压缩（预留）

    【技术点】LLM 摘要生成
        使用 LLM 对历史消息进行智能摘要。

    Args:
        llm_provider: LLM 提供商实例

    Attributes:
        llm_provider: LLM 提供商

    Examples:
        >>> compactor = SessionCompactor(llm_provider)
        >>> compressed = await compactor.compact(session, keep_recent=50)
    """

    def __init__(self, llm_provider: LLMProvider) -> None:
        """初始化会话压缩器

        Args:
            llm_provider: LLM 提供商实例
        """
        self.llm_provider = llm_provider

    async def compact(
        self,
        session: "Session",
        keep_recent: int = 50,
        strategy: str = "message_count"
    ) -> "Session":
        """压缩会话历史

        【执行流程】
            ╔═══════════════════════════════════════════════════════════════════╗
            ║ 输入: session, keep_recent=50                                ║
            ╠═══════════════════════════════════════════════════════════════════╣
            ║ Step 1: 检查是否需要压缩                                    ║
            ║   → if len(messages) <= keep_recent: return                ║
            ╠═══════════════════════════════════════════════════════════════════╣
            ║ Step 2: 根据策略分割消息                                    ║
            ║   → old, recent = self._split_messages(messages, strategy)    ║
            ╠═══════════════════════════════════════════════════════════════════╣
            ║ Step 3: 生成摘要                                            ║
            ║   → summary = await self._generate_summary(old)              ║
            ╠═══════════════════════════════════════════════════════════════════╣
            ║ Step 4: 重建历史                                            ║
            ║   → summary_msg = Message(role="system", content=summary)   ║
            ║   → session.messages = [summary_msg] + recent               ║
            ╠═══════════════════════════════════════════════════════════════════╣
            ║ Step 5: 返回结果                                            ║
            ║   → return session                                           ║
            ╚═══════════════════════════════════════════════════════════════════╝

        Args:
            session: 会话对象
            keep_recent: 保留最近的消息数
            strategy: 压缩策略（message_count 或 token_count）

        Returns:
            压缩后的会话对象

        Examples:
            >>> compressed = await compactor.compact(session, keep_recent=50)
        """
        messages = session.messages

        # 检查是否需要压缩
        if len(messages) <= keep_recent:
            return session

        # 分割消息
        if strategy == "message_count":
            old_messages = messages[:-keep_recent]
            recent_messages = messages[-keep_recent:]
        else:
            # TODO: 实现 token_count 策略
            old_messages = messages[:-keep_recent]
            recent_messages = messages[-keep_recent:]

        # 生成摘要
        summary = await self._generate_summary(old_messages)

        # 创建摘要消息
        summary_message = Message(
            role="system",
            content=f"[会话摘要] {summary}"
        )

        # 重建消息列表
        session.messages = [summary_message] + recent_messages

        return session

    def _split_messages(
        self,
        messages: List[Message],
        strategy: str
    ) -> tuple[List[Message], List[Message]]:
        """根据策略分割消息

        Args:
            messages: 消息列表
            strategy: 分割策略

        Returns:
            (旧消息, 最近消息) 元组
        """
        if strategy == "message_count":
            keep_recent = 50
            if len(messages) <= keep_recent:
                return [], messages
            return messages[:-keep_recent], messages[-keep_recent:]
        else:
            # 默认行为
            return [], messages

    async def _generate_summary(
        self,
        messages: List[Message]
    ) -> str:
        """生成消息摘要

        【技术点】摘要提示词
            设计有效的提示词是获得高质量摘要的关键。

        Args:
            messages: 要总结的消息列表

        Returns:
            摘要文本

        Examples:
            >>> summary = await compactor._generate_summary(messages)
        """
        # 构造摘要提示词
        summary_prompt = Message(
            role="user",
            content=self._build_summary_prompt(messages)
        )

        # 调用 LLM 生成摘要
        chunks = []
        async for chunk in self.llm_provider.generate(
            [summary_prompt],
            []
        ):
            chunks.append(chunk.content)

        return "".join(chunks)

    def _build_summary_prompt(self, messages: List[Message]) -> str:
        """构造摘要提示词

        【技术点】提示词工程
            清晰的指令和结构化的输出要求。

        Args:
            messages: 要总结的消息列表

        Returns:
            提示词字符串
        """
        # 格式化消息为文本
        messages_text = self._format_messages(messages)

        return f"""请总结以下对话的关键内容和决策：

{messages_text}

请提供简洁的摘要，包括：
1. 主要目标或任务
2. 关键决策或结论
3. 重要的代码变更或文件操作
4. 待解决的问题（如果有）

摘要："""

    def _format_messages(self, messages: List[Message]) -> str:
        """格式化消息为文本

        Args:
            messages: 消息列表

        Returns:
            格式化后的文本
        """
        parts = []
        for msg in messages:
            role = msg.role.upper()
            content = msg.content[:200]  # 限制长度
            if len(msg.content) > 200:
                content += "..."
            parts.append(f"[{role}] {content}")
        return "\n\n".join(parts)

    def estimate_tokens(self, messages: List[Message]) -> int:
        """估算消息的 Token 数量

        【技术点】Token 估算
            简单估算：约 4 个字符 = 1 Token（中文约 1.5-2 字符 = 1 Token）

        Args:
            messages: 消息列表

        Returns:
            估算的 Token 数量

        Examples:
            >>> tokens = compactor.estimate_tokens(messages)
            >>> print(f"约 {tokens} tokens")
        """
        total_chars = sum(len(msg.content) for msg in messages)
        # 粗略估算：英文 4 字符 = 1 token，中文 2 字符 = 1 token
        # 取平均值 3 字符 = 1 token
        return total_chars // 3

    def should_compact(
        self,
        session: "Session",
        threshold: int = 10000
    ) -> bool:
        """检查是否应该压缩会话

        Args:
            session: 会话对象
            threshold: Token 阈值

        Returns:
            是否应该压缩

        Examples:
            >>> if compactor.should_compact(session, threshold=5000):
            ...     await compactor.compact(session)
        """
        estimated = self.estimate_tokens(session.messages)
        return estimated > threshold


__all__ = [
    "SessionCompactor",
]
