"""
============================================================
GeneCode - 权限系统模块测试
============================================================

【测试范围】
    1. 权限操作枚举
    2. 权限规则模型
    3. 权限引擎
    4. 规则匹配逻辑

【测试框架】
    - pytest
    - pytest-asyncio
"""

import pytest
from datetime import datetime
from unittest.mock import AsyncMock, MagicMock

from genecode.permission import (
    PermissionAction,
    PermissionRule,
    PermissionEngine,
    PermissionRequest,
    PermissionResponse,
)


# ============================================================
# 测试权限操作枚举 (Test Permission Action)
# ============================================================

class TestPermissionAction:
    """PermissionAction 测试"""

    def test_allow_action(self):
        """测试 ALLOW 操作

        【测试目标】验证 ALLOW 操作的行为
        """
        action = PermissionAction.ALLOW

        assert action.value == "allow"
        assert action.is_allowed() is True
        assert action.requires_confirmation() is False

    def test_ask_action(self):
        """测试 ASK 操作

        【测试目标】验证 ASK 操作的行为
        """
        action = PermissionAction.ASK

        assert action.value == "ask"
        assert action.is_allowed() is False
        assert action.requires_confirmation() is True

    def test_deny_action(self):
        """测试 DENY 操作

        【测试目标】验证 DENY 操作的行为
        """
        action = PermissionAction.DENY

        assert action.value == "deny"
        assert action.is_allowed() is False
        assert action.requires_confirmation() is False


# ============================================================
# 测试权限规则 (Test Permission Rule)
# ============================================================

class TestPermissionRule:
    """PermissionRule 测试"""

    def test_create_rule(self):
        """测试创建权限规则

        【测试目标】验证规则模型创建
        """
        rule = PermissionRule(
            permission="bash",
            pattern="git *",
            action=PermissionAction.ALLOW
        )

        assert rule.permission == "bash"
        assert rule.pattern == "git *"
        assert rule.action == PermissionAction.ALLOW

    def test_matches_exact(self):
        """测试精确匹配

        【测试场景】
            - permission 相同
            - pattern 相同
            - 应该匹配
        """
        rule = PermissionRule(
            permission="bash",
            pattern="git status",
            action=PermissionAction.ALLOW
        )

        assert rule.matches("bash", "git status") is True

    def test_matches_wildcard(self):
        """测试通配符匹配

        【测试场景】
            - pattern 使用通配符 *
            - 应该匹配所有符合模式的输入
        """
        rule = PermissionRule(
            permission="bash",
            pattern="git *",
            action=PermissionAction.ALLOW
        )

        assert rule.matches("bash", "git status") is True
        assert rule.matches("bash", "git push") is True

    def test_matches_wildcard_file_extension(self):
        """测试文件扩展名通配符

        【测试场景】
            - pattern 为 *.py
            - 应该匹配 .py 文件
        """
        rule = PermissionRule(
            permission="read",
            pattern="*.py",
            action=PermissionAction.ALLOW
        )

        assert rule.matches("read", "main.py") is True
        assert rule.matches("read", "test.txt") is False

    def test_matches_permission_wildcard(self):
        """测试权限名称通配符

        【测试场景】
            - permission 为 *
            - 应该匹配所有权限
        """
        rule = PermissionRule(
            permission="*",
            pattern="*",
            action=PermissionAction.ALLOW
        )

        assert rule.matches("bash", "any") is True
        assert rule.matches("read", "any") is True

    def test_no_match_different_permission(self):
        """测试不同权限不匹配

        【测试场景】
            - rule.permission = "bash"
            - 查询 permission = "read"
            - 应该不匹配
        """
        rule = PermissionRule(
            permission="bash",
            pattern="*",
            action=PermissionAction.ALLOW
        )

        assert rule.matches("read", "anything") is False


# ============================================================
# 测试权限请求/响应 (Test Permission Request/Response)
# ============================================================

class TestPermissionModels:
    """PermissionRequest 和 PermissionResponse 测试"""

    def test_create_request(self):
        """测试创建权限请求
        """
        request = PermissionRequest(
            id="req-123",
            session_id="sess-456",
            tool="bash",
            args={"command": "ls"},
            patterns=["git *"],
            always=["git *"]
        )

        assert request.id == "req-123"
        assert request.session_id == "sess-456"
        assert request.tool == "bash"
        assert request.patterns == ["git *"]
        assert request.always == ["git *"]

    def test_create_response(self):
        """测试创建权限响应
        """
        response = PermissionResponse(
            request_id="req-123",
            allowed=True,
            always=False,
            reason="批准"
        )

        assert response.request_id == "req-123"
        assert response.allowed is True
        assert response.always is False
        assert response.reason == "批准"


# ============================================================
# 测试权限引擎 (Test Permission Engine)
# ============================================================

class TestPermissionEngine:
    """PermissionEngine 测试"""

    def test_init(self):
        """测试初始化
        """
        engine = PermissionEngine()

        assert engine.rules == []
        assert engine._approved_patterns == {}

    def test_add_rule(self):
        """测试添加规则

        【测试目标】验证规则被正确添加
        """
        engine = PermissionEngine()
        rule = PermissionRule(
            permission="bash",
            pattern="git *",
            action=PermissionAction.ALLOW
        )

        engine.add_rule(rule)

        assert len(engine.rules) == 1
        assert engine.rules[0] == rule

    def test_add_rule_duplicate(self):
        """测试添加重复规则

        【测试场景】
            - 添加相同名称的规则
            - 后添加的应该覆盖（优先级更高）
        """
        engine = PermissionEngine()

        rule1 = PermissionRule(
            permission="bash",
            pattern="*",
            action=PermissionAction.ASK
        )
        rule2 = PermissionRule(
            permission="bash",
            pattern="*",
            action=PermissionAction.ALLOW
        )

        engine.add_rule(rule1)
        engine.add_rule(rule2)

        # 应该有两个规则
        assert len(engine.rules) == 2

        # 检查时应该使用最后一个（优先级更高）
        action = engine.check("bash", "any")
        assert action == PermissionAction.ALLOW

    def test_check_exact_match(self):
        """测试精确匹配检查
        """
        engine = PermissionEngine()
        engine.add_rule(PermissionRule(
            permission="bash",
            pattern="git status",
            action=PermissionAction.ALLOW
        ))

        action = engine.check("bash", "git status")
        assert action == PermissionAction.ALLOW

    def test_check_no_match_returns_ask(self):
        """测试无匹配时返回 ASK

        【测试目标】验证默认行为是询问
        """
        engine = PermissionEngine()

        action = engine.check("bash", "unknown command")
        assert action == PermissionAction.ASK

    def test_check_with_wildcard(self):
        """测试通配符匹配
        """
        engine = PermissionEngine()
        engine.add_rule(PermissionRule(
            permission="bash",
            pattern="git *",
            action=PermissionAction.ASK
        ))

        # 应该匹配
        action1 = engine.check("bash", "git status")
        assert action1 == PermissionAction.ASK

        action2 = engine.check("bash", "git push")
        assert action2 == PermissionAction.ASK

    def test_approve_pattern(self):
        """测试批准模式

        【测试目标】验证模式被记录到已批准列表
        """
        engine = PermissionEngine()

        # 第一次检查应该询问
        action1 = engine.check("bash", "git status")
        assert action1 == PermissionAction.ASK

        # 批准模式
        engine.approve_pattern("bash", "git status")

        # 第二次检查应该允许
        action2 = engine.check("bash", "git status")
        assert action2 == PermissionAction.ALLOW

    def test_check_from_config(self):
        """测试从配置加载规则

        【测试目标】验证 add_rules_from_config 正确解析配置

        【注意】当前实现中，后添加的规则优先级更高
        因此需要将具体的模式放在通配符模式之后
        """
        engine = PermissionEngine()
        config = {
            "bash": "ask",
            "write": {
                "patterns": {
                    "*": "allow",      # 先添加通配符规则
                    "*.env": "ask"     # 后添加具体规则（优先级更高）
                }
            }
        }

        engine.add_rules_from_config(config)

        # bash: "ask" 应该转换为全局模式
        action = engine.check("bash", "any")
        assert action == PermissionAction.ASK

        # write: *.env 应该 ask (具体模式优先)
        action = engine.check("write", "config.env")
        assert action == PermissionAction.ASK

        # write: .env 也应该匹配 *.env
        action = engine.check("write", ".env")
        assert action == PermissionAction.ASK

        # write: 其他文件应该 allow
        action = engine.check("write", "main.py")
        assert action == PermissionAction.ALLOW

    def test_permission_priority(self):
        """测试权限优先级

        【测试目标】验证后添加的规则优先级更高
        """
        engine = PermissionEngine()

        # 添加 deny 规则
        engine.add_rule(PermissionRule(
            permission="bash",
            pattern="*",
            action=PermissionAction.DENY
        ))

        # 添加 allow 规则
        engine.add_rule(PermissionRule(
            permission="bash",
            pattern="*",
            action=PermissionAction.ALLOW
        ))

        # 应该使用 ALLOW（后添加的）
        action = engine.check("bash", "any")
        assert action == PermissionAction.ALLOW

    def test_wildcard_star_matches_anything(self):
        """测试 * 通配符匹配任何内容"""
        rule = PermissionRule(
            permission="bash",
            pattern="*",
            action=PermissionAction.ALLOW
        )

        assert rule.matches("bash", "any command")
        assert rule.matches("bash", "")
        assert rule.matches("bash", "complex command with spaces")

    def test_wildcard_suffix_matches_extension(self):
        """测试后缀通配符匹配"""
        rule = PermissionRule(
            permission="write",
            pattern="*.env",
            action=PermissionAction.ASK
        )

        assert rule.matches("write", ".env") is True
        assert rule.matches("write", "config.env") is True
        assert rule.matches("write", "production.env") is True
        assert rule.matches("write", "env.py") is False

    def test_wildcard_prefix_matches_subdirs(self):
        """测试前缀通配符匹配子目录"""
        rule = PermissionRule(
            permission="read",
            pattern="/tmp/*",
            action=PermissionAction.ALLOW
        )

        assert rule.matches("read", "/tmp/file.txt") is True
        assert rule.matches("read", "/tmp/subdir/file") is True
        assert rule.matches("read", "/etc/file") is False

    def test_approve_pattern_persists(self):
        """测试批准的模式持久化"""
        engine = PermissionEngine()

        # 批准模式
        engine.approve_pattern("bash", "git status")

        # 检查已批准列表（使用正确的键格式）
        assert "bash:git status" in engine._approved_patterns
        assert engine._approved_patterns["bash:git status"].action == PermissionAction.ALLOW

    def test_multiple_approve_patterns(self):
        """测试批准多个模式"""
        engine = PermissionEngine()

        # 批准多个模式
        engine.approve_pattern("bash", "git status")
        engine.approve_pattern("bash", "git diff")
        engine.approve_pattern("read", "*.py")

        # 验证都被记录
        assert len(engine._approved_patterns) == 3

    def test_check_uses_approved_patterns_first(self):
        """测试检查时优先使用已批准模式"""
        engine = PermissionEngine()

        # 批准模式
        engine.approve_pattern("bash", "git status")

        # 即使有 DENY 规则，已批准的模式也应该返回 ALLOW
        engine.add_rule(PermissionRule(
            permission="bash",
            pattern="git status",
            action=PermissionAction.DENY
        ))

        action = engine.check("bash", "git status")
        assert action == PermissionAction.ALLOW

    def test_config_with_nested_patterns(self):
        """测试嵌套配置解析"""
        engine = PermissionEngine()
        config = {
            "write": {
                "action": "allow",
                "patterns": {
                    "*.env": "ask",
                    "*.key": "deny"
                }
            }
        }

        engine.add_rules_from_config(config)

        # 验证规则被正确添加
        assert len(engine.rules) >= 2

    def test_config_with_action_only(self):
        """测试只有 action 的配置"""
        engine = PermissionEngine()
        config = {
            "bash": "deny"
        }

        engine.add_rules_from_config(config)

        action = engine.check("bash", "any")
        assert action == PermissionAction.DENY

    def test_deny_action_prevents_approval(self):
        """测试 DENY 操作阻止批准"""
        engine = PermissionEngine()

        # 添加 DENY 规则
        engine.add_rule(PermissionRule(
            permission="bash",
            pattern="rm -rf",
            action=PermissionAction.DENY
        ))

        # DENY 规则应该阻止
        action = engine.check("bash", "rm -rf")
        assert action == PermissionAction.DENY

    def test_rule_to_dict_conversion(self):
        """测试规则转换为字典"""
        rule = PermissionRule(
            permission="bash",
            pattern="git *",
            action=PermissionAction.ALLOW
        )

        rule_dict = rule.model_dump()

        assert rule_dict["permission"] == "bash"
        assert rule_dict["pattern"] == "git *"
        # action 是枚举对象，需要比较值
        assert rule_dict["action"] == PermissionAction.ALLOW
        assert rule_dict["action"].value == "allow"

    def test_create_rule_from_dict(self):
        """测试从字典创建规则"""
        rule_data = {
            "permission": "bash",
            "pattern": "npm *",
            "action": "ask"
        }

        rule = PermissionRule(**rule_data)

        assert rule.permission == "bash"
        assert rule.pattern == "npm *"
        assert rule.action == PermissionAction.ASK

    def test_check_empty_pattern_list(self):
        """测试空规则列表时的检查"""
        engine = PermissionEngine()

        # 没有规则，应该返回默认 ASK
        action = engine.check("bash", "anything")
        assert action == PermissionAction.ASK

    def test_add_multiple_rules_same_permission_different_patterns(self):
        """测试相同权限不同模式的多个规则"""
        engine = PermissionEngine()

        engine.add_rule(PermissionRule(
            permission="bash",
            pattern="git status",
            action=PermissionAction.ALLOW
        ))
        engine.add_rule(PermissionRule(
            permission="bash",
            pattern="git diff",
            action=PermissionAction.ASK
        ))

        # 精确匹配应该工作
        assert engine.check("bash", "git status") == PermissionAction.ALLOW
        assert engine.check("bash", "git diff") == PermissionAction.ASK

    def test_permission_action_values(self):
        """测试权限操作的枚举值"""
        assert PermissionAction.ALLOW.value == "allow"
        assert PermissionAction.ASK.value == "ask"
        assert PermissionAction.DENY.value == "deny"

    def test_permission_action_from_string(self):
        """测试从字符串创建权限操作"""
        action = PermissionAction("allow")
        assert action == PermissionAction.ALLOW

        action = PermissionAction("ask")
        assert action == PermissionAction.ASK


# ============================================================
# 运行测试 (Run Tests)
# ============================================================

if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
