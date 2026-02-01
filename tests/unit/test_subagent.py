"""
============================================================
GeneCode - 子代理系统单元测试
============================================================

测试子代理委托功能。
"""

import pytest
from unittest.mock import Mock, AsyncMock, patch
from datetime import datetime
from types import SimpleNamespace

from genecode.core.subagent import (
    SubAgentType,
    TaskInput,
    TaskOutput,
    SubAgentFactory,
    get_subagent_factory
)
from genecode.session import get_session_manager, Session


# ============================================================
# 测试夹具 (Test Fixtures)
# ============================================================

@pytest.fixture
def factory():
    """创建子代理工厂"""
    return SubAgentFactory()


@pytest.fixture
def sample_session():
    """创建示例会话"""
    manager = get_session_manager()
    return manager.create_session("/tmp/test", "build")


# ============================================================
# SubAgentType 测试
# ============================================================

class TestSubAgentType:
    """子代理类型枚举测试"""

    def test_explore_value(self):
        """测试 EXPLORE 类型"""
        assert SubAgentType.EXPLORE == "explore"

    def test_general_value(self):
        """测试 GENERAL 类型"""
        assert SubAgentType.GENERAL == "general"

    def test_plan_value(self):
        """测试 PLAN 类型"""
        assert SubAgentType.PLAN == "plan"

    def test_debug_value(self):
        """测试 DEBUG 类型"""
        assert SubAgentType.DEBUG == "debug"


# ============================================================
# TaskInput/Output 测试
# ============================================================

class TestTaskModels:
    """任务模型测试"""

    def test_task_input_creation(self):
        """测试创建任务输入"""
        input = TaskInput(
            subagent_type="explore",
            prompt="探索代码",
            description="探索 API"
        )
        assert input.subagent_type == SubAgentType.EXPLORE

    def test_task_output_creation(self):
        """测试创建任务输出"""
        output = TaskOutput(
            agent_id="test-agent",
            result="执行完成",
            status="success"
        )
        assert output.agent_id == "test-agent"
        assert output.status == "success"


# ============================================================
# SubAgentFactory 测试
# ============================================================

class TestSubAgentFactory:
    """子代理工厂测试"""

    @pytest.mark.asyncio
    async def test_create_subagent(self, factory, sample_session):
        """测试创建子代理"""
        with patch('genecode.core.subagent.AgentFactory') as MockFactory:
            mock_agent = Mock()
            mock_factory_instance = Mock()
            mock_factory_instance.create = Mock(return_value=mock_agent)
            MockFactory.return_value = mock_factory_instance

            sub_id = await factory.create(
                "explore",
                sample_session.id,
                "探索代码"
            )

            assert sub_id is not None
            # 验证子会话已创建
            manager = get_session_manager()
            sub_session = manager.get_session(sub_id)
            assert sub_session is not None

    @pytest.mark.asyncio
    async def test_create_invalid_type(self, factory, sample_session):
        """测试创建无效类型的子代理"""
        with pytest.raises(ValueError, match="无效的子代理类型"):
            await factory.create(
                "invalid_type",
                sample_session.id,
                "测试"
            )

    @pytest.mark.asyncio
    async def test_execute_success(self, factory, sample_session):
        """测试成功执行子代理"""
        # 创建异步生成器函数
        async def mock_run_gen(session_id, prompt):
            yield SimpleNamespace(content="结果", type="text")

        # 模拟代理
        mock_agent = Mock()
        mock_agent.run = mock_run_gen

        with patch('genecode.core.subagent.AgentFactory') as MockFactory:
            # 当 AgentFactory() 被调用时，返回一个 mock 工厂实例
            # 当该工厂实例的 .create() 被调用时，返回 mock_agent
            mock_factory_instance = Mock()
            mock_factory_instance.create = Mock(return_value=mock_agent)
            MockFactory.return_value = mock_factory_instance

            result = await factory.execute(
                "explore",
                sample_session.id,
                "探索代码"
            )

            assert result.status == "success"
            assert "结果" in result.result

    @pytest.mark.asyncio
    async def test_execute_error(self, factory, sample_session):
        """测试执行出错"""
        with patch('genecode.core.subagent.AgentFactory') as MockFactory:
            # 创建一个 mock 类，其实例的 create 方法会抛出异常
            mock_instance = Mock()
            mock_instance.create.side_effect = Exception("测试错误")
            MockFactory.return_value = mock_instance

            result = await factory.execute(
                "explore",
                sample_session.id,
                "探索代码"
            )

            assert result.status == "error"


# ============================================================
# 全局工厂测试
# ============================================================

class TestGlobalSubAgentFactory:
    """全局子代理工厂测试"""

    def test_get_factory_singleton(self):
        """测试全局工厂单例"""
        factory1 = get_subagent_factory()
        factory2 = get_subagent_factory()
        assert factory1 is factory2
