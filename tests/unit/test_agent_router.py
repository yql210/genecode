"""
============================================================
GeneCode - 代理路由单元测试
============================================================

测试自动代理路由功能。
"""

import pytest

from genecode.core.agent.router import AgentRouter, get_agent_router


# ============================================================
# 测试夹具 (Test Fixtures)
# ============================================================

@pytest.fixture
def router():
    """创建代理路由器"""
    return AgentRouter()


# ============================================================
# AgentRouter 测试
# ============================================================

class TestAgentRouter:
    """代理路由器测试"""

    def test_route_with_user_preference(self, router):
        """测试用户指定代理"""
        result = router.route("任何任务", user_preference="plan")
        assert result == "plan"

    def test_route_with_invalid_user_preference(self, router):
        """测试无效用户偏好时使用默认路由"""
        result = router.route("写代码", user_preference="invalid")
        assert result == "build"

    def test_route_debug_task(self, router):
        """测试路由调试任务"""
        tasks = [
            "调试这个bug",
            "debug this error",
            "修复错误",
            "定位问题"
        ]
        for task in tasks:
            result = router.route(task)
            assert result == "debug"

    def test_route_readonly_task(self, router):
        """测试路由只读任务"""
        tasks = [
            "分析代码结构",
            "查看文件",
            "探索 API",
            "explain this code",
            "搜索函数"
        ]
        for task in tasks:
            result = router.route(task)
            assert result == "explore"

    def test_route_build_task(self, router):
        """测试路由构建任务"""
        tasks = [
            "写一个函数",
            "修改这个文件",
            "创建新类",
            "重构代码"
        ]
        for task in tasks:
            result = router.route(task)
            assert result == "build"

    def test_route_default_to_build(self, router):
        """测试默认路由到 build"""
        # 不匹配任何关键词的任务
        tasks = [
            "帮我处理这个",
            "执行任务",
            "开始工作"
        ]
        for task in tasks:
            result = router.route(task)
            assert result == "build"


# ============================================================
# 全局路由器测试
# ============================================================

class TestGlobalAgentRouter:
    """全局代理路由器测试"""

    def test_get_router_singleton(self):
        """测试全局路由器单例"""
        router1 = get_agent_router()
        router2 = get_agent_router()
        assert router1 is router2


# ============================================================
# 关键词匹配测试
# ============================================================

class TestKeywordMatching:
    """关键词匹配测试"""

    def test_readonly_keywords(self, router):
        """测试只读关键词匹配"""
        for keyword in ["分析", "查看", "探索", "explain", "analyze"]:
            task = f"{keyword}代码结构"
            result = router.route(task)
            assert result == "explore"

    def test_debug_keywords(self, router):
        """测试调试关键词匹配"""
        for keyword in ["调试", "debug", "错误", "bug", "修复"]:
            task = f"{keyword}程序"
            result = router.route(task)
            assert result == "debug"

    def test_combined_keywords(self, router):
        """测试组合关键词"""
        # 调试关键词优先
        result = router.route("调试并分析代码")
        assert result == "debug"
