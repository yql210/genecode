#!/usr/bin/env python
# ============================================================
# ACP 协议使用示例 (ACP Protocol Usage Example)
# ============================================================
# 【设计模式】单例模式 (Singleton Pattern) - ACP Agent 和 SessionManager 全局唯一
# 【设计模式】适配器模式 (Adapter Pattern) - 将内部模型转换为 ACP 协议格式
# 【相关文件】
#   - genecode/acp/agent.py: ACP Agent 接口实现
#   - genecode/acp/session.py: ACP 会话管理
#   - genecode/acp/types.py: ACP 类型定义
# ============================================================

"""
ACP (Agent Client Protocol) 使用示例

本示例展示如何使用 GeneCode 的 ACP 模块来:
1. 初始化 ACP 连接
2. 创建新会话
3. 发送消息并获取流式响应
4. 动态切换模型和代理模式
5. 取消正在进行的操作

【技术点】异步编程
    所有 ACP 操作都是异步的，使用 async/await 语法

【技术点】流式响应
    prompt() 方法返回异步生成器，逐块返回响应内容
"""

import asyncio
from pathlib import Path

from genecode.acp import (
    get_acp_agent,
    GeneCodeACPAgent,
    InitializeRequest,
    NewSessionRequest,
    PromptRequest,
    ModelConfig,
    SetSessionModelRequest,
    SetSessionModeRequest,
    CancelNotification,
)
from genecode.core.agent import AgentType


async def main() -> None:
    """主函数：演示 ACP 协议的完整使用流程

    【执行流程】
        ╔════════════════════════════════════════════════════════════╗
        ║ Step 1: 获取 ACP Agent 单例                               ║
        ║ Step 2: 初始化 ACP 连接                                   ║
        ║ Step 3: 创建新会话                                        ║
        ║ Step 4: 发送消息并接收流式响应                            ║
        ║ Step 5: 动态切换模型和模式                                ║
        ║ Step 6: 取消操作（可选）                                  ║
        ╚════════════════════════════════════════════════════════════╝

    Raises:
        Exception: ACP 操作失败时抛出异常
    """

    # ============================================================
    # Step 1: 获取 ACP Agent 单例
    # ============================================================
    # 【技术点】单例模式
    #     get_acp_agent() 返回全局唯一的 ACP Agent 实例
    #     确保整个应用只有一个 ACP 连接点
    agent: GeneCodeACPAgent = get_acp_agent()

    # ============================================================
    # Step 2: 初始化 ACP 连接
    # ============================================================
    # 【技术点】协议握手
    #     initialize() 方法执行客户端-服务器握手
    #     交换能力和配置信息

    print("🔄 正在初始化 ACP 连接...")
    init_response = await agent.initialize(InitializeRequest(
        # 客户端标识
        client_name="genecode-example",
        client_version="1.0.0",
        # 协议版本
        protocol_version="1.0.0",
        # 声明支持的功能
        capabilities={
            "tools": True,  # 支持工具调用
            "models": True,  # 支持模型切换
            "modes": True,  # 支持代理模式切换
            "cancel": True,  # 支持操作取消
        }
    ))
    print(f"✅ ACP 初始化成功: {init_response.session_id}")

    # ============================================================
    # Step 3: 创建新会话
    # ============================================================
    # 【技术点】会话创建
    #     new_session() 创建一个新的 ACP 会话
    #     可以指定工作目录、模型配置等

    print("\n📂 正在创建新会话...")
    session_response = await agent.new_session(NewSessionRequest(
        # 工作目录
        cwd=str(Path.cwd()),
        # MCP 服务器配置（可选）
        mcp_servers=[],
        # 模型配置
        model=ModelConfig(
            provider="anthropic",
            model="claude-sonnet-4"
        )
    ))
    session_id = session_response.session_id
    print(f"✅ 会话创建成功: {session_id}")
    print(f"   工作目录: {session_response.session.cwd}")

    # ============================================================
    # Step 4: 发送消息并接收流式响应
    # ============================================================
    # 【技术点】异步生成器
    #     prompt() 返回异步生成器，逐块产生响应
    #     允许在接收到完整响应前就开始处理

    print("\n💬 正在发送消息...")
    prompt_response = await agent.prompt(PromptRequest(
        session_id=session_id,
        content="请用 Python 实现一个计算斐波那契数列的函数，包含中文注释。"
    ))

    print("📨 响应内容:\n")
    print("-" * 60)

    # 【技术点】流式处理
    #     使用 async for 遍历响应块
    #     每个块是响应的一部分内容
    async for chunk in prompt_response.content:
        print(chunk, end="", flush=True)

    print("\n" + "-" * 60)
    print(f"✅ 消息处理完成，使用模型: {prompt_response.model_used}")

    # ============================================================
    # Step 5: 动态切换模型
    # ============================================================
    # 【技术点】动态配置
    #     可以在会话过程中随时切换模型
    #     不需要创建新会话

    print("\n🔄 正在切换模型...")
    model_response = await agent.set_session_model(SetSessionModelRequest(
        session_id=session_id,
        model=ModelConfig(
            provider="anthropic",
            model="claude-opus-4"
        )
    ))
    print(f"✅ 模型已切换至: {model_response.model.model}")

    # ============================================================
    # Step 6: 动态切换代理模式
    # ============================================================
    # 【技术点】模式切换
    #     GeneCode 支持多种代理模式：
    #     - build: 构建代理（完整权限）
    #     - plan: 规划代理（只读）
    #     - explore: 探索代理（快速搜索）
    #     - debug: 调试代理（交互式）
    #     - general: 通用代理（受限权限）

    print("\n🔄 正在切换代理模式...")
    mode_response = await agent.set_session_mode(SetSessionModeRequest(
        session_id=session_id,
        mode_id=AgentType.PLAN  # 切换到规划模式
    ))
    print(f"✅ 代理模式已切换至: {mode_response.mode}")

    # ============================================================
    # Step 7: 使用新模式再次发送消息
    # ============================================================

    print("\n💬 使用规划模式发送消息...")
    prompt_response = await agent.prompt(PromptRequest(
        session_id=session_id,
        content="请分析刚才生成的斐波那契函数的时间复杂度。"
    ))

    print("📨 响应内容:\n")
    print("-" * 60)

    async for chunk in prompt_response.content:
        print(chunk, end="", flush=True)

    print("\n" + "-" * 60)
    print(f"✅ 消息处理完成")

    # ============================================================
    # Step 8: 取消操作示例（仅在需要时使用）
    # ============================================================
    # 【技术点】操作取消
    #     可以通过 cancel() 方法取消正在进行的操作
    #     这对于长时间运行的任务很有用

    # 取消示例（注释掉，避免影响正常流程）
    # print("\n🛑 正在取消操作...")
    # await agent.cancel(CancelNotification(
    #     session_id=session_id,
    #     reason="用户取消"
    # ))
    # print("✅ 操作已取消")

    print("\n" + "=" * 60)
    print("🎉 ACP 示例执行完成！")
    print("=" * 60)


# ============================================================
# 辅助示例：加载现有会话
# ============================================================

async def load_existing_session_example(session_id: str) -> None:
    """加载现有会话的示例

    【技术点】会话持久化
        GeneCode 支持会话持久化，可以恢复之前的会话

    Args:
        session_id: 要加载的会话 ID

    Examples:
        >>> await load_existing_session_example("abc-123-def")
    """

    agent = get_acp_agent()

    print(f"📂 正在加载会话: {session_id}")
    response = await agent.load_session(session_id)
    print(f"✅ 会话已加载")
    print(f"   工作目录: {response.session.cwd}")
    print(f"   创建时间: {response.session.created_at}")


# ============================================================
# 辅助示例：获取工具列表
# ============================================================

async def list_tools_example() -> None:
    """获取可用工具列表的示例

    【技术点】工具发现
        ACP 协议支持工具发现机制
        客户端可以查询服务器支持的所有工具

    Examples:
        >>> await list_tools_example()
    """

    agent = get_acp_agent()

    print("\n🔧 正在获取可用工具列表...")
    tools_response = await agent.get_tool_capabilities()

    print(f"✅ 共有 {len(tools_response.tools)} 个工具可用:")
    for tool in tools_response.tools[:5]:  # 只显示前 5 个
        print(f"   - {tool.name}: {tool.description or '无描述'}")

    if len(tools_response.tools) > 5:
        print(f"   ... 还有 {len(tools_response.tools) - 5} 个工具")


# ============================================================
# 程序入口
# ============================================================

if __name__ == "__main__":
    """程序入口点

    【技术点】异步主函数
        使用 asyncio.run() 运行异步主函数
        这是 Python 异步编程的标准模式
    """

    # 【技术点】事件循环
    #     asyncio.run() 创建新的事件循环并运行协程
    #     在程序退出时自动清理资源

    asyncio.run(main())

    # 如果需要测试其他功能，可以取消下面的注释

    # asyncio.run(load_existing_session_example("your-session-id"))
    # asyncio.run(list_tools_example())
