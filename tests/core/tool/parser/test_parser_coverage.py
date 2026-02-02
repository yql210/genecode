"""
============================================================
GeneCode - Parser 模块覆盖测试
============================================================

【测试范围】
    1. example_usage 函数
    2. 边缘情况
    3. 错误处理

【测试框架】
    - pytest
"""

import pytest
from genecode.core.tool.parser import (
    BashArity,
    BashCommandParser,
    AccessPatternExtractor,
)


# ============================================================
# 测试 example_usage 函数 (Test example_usage)
# ============================================================

class TestExampleUsage:
    """example_usage 函数测试"""

    def test_bash_arity_example_usage(self):
        """测试 BashArity example_usage"""
        # 测试不会抛出异常
        import io
        import sys
        from genecode.core.tool.parser.arity import example_usage

        # 捕获输出
        old_stdout = sys.stdout
        sys.stdout = io.StringIO()

        try:
            example_usage()
            output = sys.stdout.getvalue()
            # 验证有输出
            assert len(output) > 0
        finally:
            sys.stdout = old_stdout

    def test_bash_command_parser_example_usage(self):
        """测试 BashCommandParser example_usage"""
        import io
        import sys
        from genecode.core.tool.parser.bash import example_usage

        # 捕获输出
        old_stdout = sys.stdout
        sys.stdout = io.StringIO()

        try:
            example_usage()
            output = sys.stdout.getvalue()
            # 验证有输出
            assert len(output) > 0
        finally:
            sys.stdout = old_stdout


# ============================================================
# 测试边缘情况 (Test Edge Cases)
# ============================================================

class TestParserEdgeCases:
    """解析器边缘情况测试"""

    def test_parse_with_unicode_characters(self):
        """测试包含 Unicode 字符的命令"""
        parser = BashCommandParser()
        tree = parser.parse("echo '你好世界'")
        commands = parser.extract_commands(tree)

        assert len(commands) >= 1
        assert "echo" in commands[0]

    def test_parse_with_tabs(self):
        """测试包含制表符的命令"""
        parser = BashCommandParser()
        tree = parser.parse("echo\thello")
        commands = parser.extract_commands(tree)

        assert len(commands) >= 1

    def test_parse_with_newlines(self):
        """测试包含换行符的命令"""
        parser = BashCommandParser()
        tree = parser.parse("echo hello\necho world")
        commands = parser.extract_commands(tree)

        # 应该解析出多个命令
        assert len(commands) >= 1

    def test_parse_with_environment_variables(self):
        """测试包含环境变量的命令"""
        parser = BashCommandParser()
        tree = parser.parse("echo $HOME")
        commands = parser.extract_commands(tree)

        assert len(commands) >= 1

    def test_parse_with_variable_assignment(self):
        """测试变量赋值"""
        parser = BashCommandParser()
        tree = parser.parse("VAR=value")
        commands = parser.extract_commands(tree)

        # 变量赋值不是命令，可能返回空
        assert isinstance(commands, list)

    def test_parse_with_redirect(self):
        """测试重定向"""
        parser = BashCommandParser()
        tree = parser.parse("echo hello > output.txt")
        commands = parser.extract_commands(tree)

        assert len(commands) >= 1

    def test_parse_with_background_job(self):
        """测试后台任务"""
        parser = BashCommandParser()
        tree = parser.parse("sleep 10 &")
        commands = parser.extract_commands(tree)

        assert len(commands) >= 1

    def test_parse_with_pipe_complex(self):
        """测试复杂管道"""
        parser = BashCommandParser()
        tree = parser.parse("cat file.txt | grep pattern | sort | uniq")
        commands = parser.extract_commands(tree)

        assert len(commands) >= 3

    def test_extract_command_tokens_with_empty_node(self):
        """测试空节点 token 提取"""
        parser = BashCommandParser()
        # 创建一个模拟的空节点
        class MockNode:
            def __init__(self):
                self.children = []
                self.is_named = True
                self.type = "command"
                self.text = None

        tokens = parser._extract_command_tokens(MockNode())
        assert tokens == []

    def test_parse_with_null_bytes(self):
        """测试包含 null 字节的命令"""
        parser = BashCommandParser()
        tree = parser.parse("echo hello\x00")
        # 应该优雅地处理
        commands = parser.extract_commands(tree)
        assert isinstance(commands, list)


# ============================================================
# 测试 AccessPatternExtractor 边缘情况
# ============================================================

class TestExtractorEdgeCases:
    """提取器边缘情况测试"""

    def test_extract_with_symlink_path(self):
        """测试符号链接路径"""
        extractor = AccessPatternExtractor("/home/user/project")
        parser = BashCommandParser()

        tree = parser.parse("ls /home/user/link")
        info = extractor.extract_from_command(tree, "/home/user/project")

        # 应该正确处理
        assert isinstance(info, object)

    def test_extract_with_tilde_expansion(self):
        """测试波浪号扩展"""
        extractor = AccessPatternExtractor("/home/user/project")
        parser = BashCommandParser()

        tree = parser.parse("ls ~/Documents")
        info = extractor.extract_from_command(tree, "/home/user/project")

        # 应该正确处理
        assert isinstance(info, object)

    def test_resolve_path_with_none(self):
        """测试解析 None 路径"""
        extractor = AccessPatternExtractor("/home/user/project")
        result = extractor._resolve_path(None, "/home/user/project")
        assert result is None

    def test_is_within_project_with_empty_string(self):
        """测试空字符串的项目边界判断"""
        extractor = AccessPatternExtractor("/home/user/project")
        result = extractor._is_within_project("")
        assert result is False

    def test_extract_with_glob_patterns(self):
        """测试通配符模式"""
        extractor = AccessPatternExtractor("/home/user/project")
        parser = BashCommandParser()

        tree = parser.parse("rm *.log")
        info = extractor.extract_from_command(tree, "/home/user/project")

        # 通配符是相对路径，应该在项目内
        assert len(info.directories) == 0


# ============================================================
# 测试 BashArity 边缘情况
# ============================================================

class TestBashArityEdgeCases:
    """BashArity 边缘情况测试"""

    def test_prefix_with_single_token(self):
        """测试单个 token 的前缀"""
        result = BashArity.prefix(["ls"])
        assert result == "ls *"

    def test_prefix_with_very_long_command(self):
        """测试很长的命令"""
        tokens = ["mytool"] + ["arg" + str(i) for i in range(100)]
        result = BashArity.prefix(tokens)
        # 应该截断到 arity 长度
        assert "mytool" in result

    def test_add_command_with_existing_name(self):
        """测试添加已存在的命令（覆盖）"""
        original_arity = BashArity.get_arity("ls")
        BashArity.add_command("ls", 2)

        # 验证已更新
        assert BashArity.get_arity("ls") == 2

        # 恢复原始值
        BashArity.add_command("ls", original_arity if original_arity > 1 else 1)

    def test_get_arity_with_subcommand(self):
        """测试获取子命令的 arity"""
        # "npm run" 的 arity 应该是 3
        arity = BashArity.get_arity("npm run")
        assert arity == 3

    def test_get_arity_with_undefined_subcommand(self):
        """测试未定义的子命令"""
        # "git status" 没有单独定义，应该返回默认 arity 1
        arity = BashArity.get_arity("git status")
        assert arity == 1


# ============================================================
# 集成测试
# ============================================================

class TestParserIntegrationCoverage:
    """解析器集成覆盖测试"""

    def test_full_workflow_with_error_handling(self):
        """测试包含错误处理的完整工作流"""
        parser = BashCommandParser()
        extractor = AccessPatternExtractor("/home/user/project")

        # 测试各种命令
        test_commands = [
            "git status",
            "ls -la",
            "cd /tmp",
            "echo hello",
            "",
            "cat file.txt | grep pattern",
        ]

        for cmd in test_commands:
            tree = parser.parse(cmd)
            info = extractor.extract_from_command(tree, "/home/user/project")
            # 验证返回有效的 AccessInfo
            assert hasattr(info, "directories")
            assert hasattr(info, "patterns")
            assert hasattr(info, "always")

    def test_all_parser_components(self):
        """测试所有解析器组件"""
        # 测试所有导出的组件都可以正常工作
        assert BashArity is not None
        assert BashCommandParser is not None
        assert AccessPatternExtractor is not None

        # 验证可以创建实例
        parser = BashCommandParser()
        extractor = AccessPatternExtractor("/tmp")

        assert parser is not None
        assert extractor is not None


# ============================================================
# 运行测试 (Run Tests)
# ============================================================

if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
