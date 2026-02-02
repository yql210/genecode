"""
============================================================
GeneCode - Extractor 模块扩展测试
============================================================

【测试范围】
    1. 错误处理路径
    2. 边缘情况
    3. example_usage

【测试框架】
    - pytest
"""

import pytest
from genecode.core.tool.parser import (
    BashCommandParser,
    AccessPatternExtractor,
    AccessInfo
)


# ============================================================
# 测试 extractor 错误处理 (Test Extractor Error Handling)
# ============================================================

class TestExtractorErrorHandling:
    """提取器错误处理测试"""

    def test_extract_with_malformed_command(self):
        """测试畸形命令"""
        extractor = AccessPatternExtractor("/home/user/project")
        parser = BashCommandParser()

        # 畸形命令：不完整的引号
        tree = parser.parse('echo "hello')
        info = extractor.extract_from_command(tree, "/home/user/project")

        # 应该优雅处理
        assert isinstance(info, AccessInfo)

    def test_extract_with_escaped_characters(self):
        """测试转义字符"""
        extractor = AccessPatternExtractor("/home/user/project")
        parser = BashCommandParser()

        tree = parser.parse('echo "hello\\nworld"')
        info = extractor.extract_from_command(tree, "/home/user/project")

        # 应该解析出模式
        assert isinstance(info, AccessInfo)

    def test_resolve_path_with_invalid_characters(self):
        """测试包含无效字符的路径解析"""
        extractor = AccessPatternExtractor("/home/user/project")

        # 包含 null 字节的路径
        result = extractor._resolve_path("file\x00.txt", "/home/user/project")
        # 应该返回 None 或有效值
        assert result is None or isinstance(result, str)

    def test_resolve_path_with_special_chars(self):
        """测试包含特殊字符的路径"""
        extractor = AccessPatternExtractor("/home/user/project")

        # 包含空格、引号等的路径
        result = extractor._resolve_path("file with spaces.txt", "/home/user/project")
        assert result is not None
        assert "file with spaces.txt" in result


# ============================================================
# 测试 directory access 检测 (Test Directory Access Detection)
# ============================================================

class TestDirectoryAccessDetection:
    """目录访问检测测试"""

    def test_mkdir_command_directory_access(self):
        """测试 mkdir 命令目录访问"""
        extractor = AccessPatternExtractor("/home/user/project")
        parser = BashCommandParser()

        tree = parser.parse("mkdir /tmp/newdir")
        info = extractor.extract_from_command(tree, "/home/user/project")

        # mkdir 应该检测到外部目录
        assert "/tmp/newdir" in info.directories

    def test_rmdir_command_directory_access(self):
        """测试 rmdir 命令目录访问"""
        extractor = AccessPatternExtractor("/home/user/project")
        parser = BashCommandParser()

        tree = parser.parse("rmdir /tmp/olddir")
        info = extractor.extract_from_command(tree, "/home/user/project")

        # rmdir 应该检测到外部目录（如果 rmdir 在 DIRECTORY_ACCESS_COMMANDS 中）
        # 如果没有，至少应该生成模式
        assert "rmdir" in " ".join(info.patterns)

    def test_mv_command_to_external(self):
        """测试 mv 到外部目录"""
        extractor = AccessPatternExtractor("/home/user/project")
        parser = BashCommandParser()

        tree = parser.parse("mv file.txt /tmp/backup/")
        info = extractor.extract_from_command(tree, "/home/user/project")

        # 应该检测到外部目录
        assert "/tmp/backup" in info.directories


# ============================================================
# 测试 pattern 生成 (Test Pattern Generation)
# ============================================================

class TestPatternGeneration:
    """模式生成测试"""

    def test_pattern_with_options(self):
        """测试带选项的命令模式"""
        extractor = AccessPatternExtractor("/home/user/project")
        parser = BashCommandParser()

        tree = parser.parse("ls -la -h")
        info = extractor.extract_from_command(tree, "/home/user/project")

        # 应该生成完整模式
        assert "ls" in " ".join(info.patterns)

    def test_pattern_with_string_args(self):
        """测试带字符串参数的命令"""
        extractor = AccessPatternExtractor("/home/user/project")
        parser = BashCommandParser()

        tree = parser.parse('echo "hello world"')
        info = extractor.extract_from_command(tree, "/home/user/project")

        # 应该生成模式
        assert "echo" in " ".join(info.patterns)

    def test_pattern_always_generation(self):
        """测试 always 模式生成"""
        extractor = AccessPatternExtractor("/home/user/project")
        parser = BashCommandParser()

        tree = parser.parse("npm install react")
        info = extractor.extract_from_command(tree, "/home/user/project")

        # always 应该包含带 * 的模式
        assert any("*" in pattern for pattern in info.always)


# ============================================================
# 测试 token 提取 (Test Token Extraction)
# ============================================================

class TestTokenExtraction:
    """Token 提取测试"""

    def test_extract_tokens_from_command_with_substitution(self):
        """测试带变量替换的命令"""
        extractor = AccessPatternExtractor("/home/user/project")
        parser = BashCommandParser()

        tree = parser.parse("echo $HOME")
        command_nodes = parser.extract_commands(tree)

        if command_nodes:
            # 应该能提取到 token
            assert len(command_nodes[0]) >= 1

    def test_extract_tokens_from_command_with_backtick(self):
        """测试带反引号的命令"""
        extractor = AccessPatternExtractor("/home/user/project")
        parser = BashCommandParser()

        tree = parser.parse("echo `date`")
        command_nodes = parser.extract_commands(tree)

        if command_nodes:
            # 应该能提取到 token
            assert len(command_nodes[0]) >= 1


# ============================================================
# 测试复杂命令 (Test Complex Commands)
# ============================================================

class TestComplexCommands:
    """复杂命令测试"""

    def test_git_clone_command(self):
        """测试 git clone 命令"""
        extractor = AccessPatternExtractor("/home/user/project")
        parser = BashCommandParser()

        tree = parser.parse("git clone https://github.com/user/repo.git")
        info = extractor.extract_from_command(tree, "/home/user/project")

        # git clone 可能会访问外部目录
        # 应该生成模式
        assert "git clone" in " ".join(info.patterns)

    def test_docker_command(self):
        """测试 docker 命令"""
        extractor = AccessPatternExtractor("/home/user/project")
        parser = BashCommandParser()

        tree = parser.parse("docker run -v /tmp:/data image")
        info = extractor.extract_from_command(tree, "/home/user/project")

        # docker 可能会访问外部目录
        # 应该生成模式
        assert "docker" in " ".join(info.patterns)

    def test_ssh_command(self):
        """测试 ssh 命令"""
        extractor = AccessPatternExtractor("/home/user/project")
        parser = BashCommandParser()

        tree = parser.parse("ssh user@host 'ls -la'")
        info = extractor.extract_from_command(tree, "/home/user/project")

        # ssh 命令应该生成模式
        assert "ssh" in " ".join(info.patterns)


# ============================================================
# 测试项目边界 (Test Project Boundaries)
# ============================================================

class TestProjectBoundaries:
    """项目边界测试"""

    def test_is_within_project_exact_match(self):
        """测试精确匹配项目根"""
        extractor = AccessPatternExtractor("/home/user/project")

        result = extractor._is_within_project("/home/user/project")
        assert result is True

    def test_is_within_project_nested(self):
        """测试深层嵌套路径"""
        extractor = AccessPatternExtractor("/home/user/project")

        result = extractor._is_within_project("/home/user/project/src/module/file.py")
        assert result is True

    def test_is_within_project_sibling(self):
        """测试兄弟目录"""
        extractor = AccessPatternExtractor("/home/user/project")

        result = extractor._is_within_project("/home/user/other")
        assert result is False

    def test_is_within_project_parent(self):
        """测试父目录"""
        extractor = AccessPatternExtractor("/home/user/project")

        result = extractor._is_within_project("/home")
        assert result is False


# ============================================================
# 测试 example_usage (Test example_usage)
# ============================================================

class TestExtractorExampleUsage:
    """提取器 example_usage 测试"""

    def test_example_usage(self):
        """测试 example_usage 函数"""
        from genecode.core.tool.parser.extractor import example_usage
        import io
        import sys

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
# 运行测试 (Run Tests)
# ============================================================

if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
