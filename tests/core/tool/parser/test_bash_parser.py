"""
============================================================
GeneCode - Bash 解析器测试
============================================================

【测试说明】
    测试 Phase 4 的 Bash 命令解析和权限检查功能

【测试范围】
    1. BashArity 元数计算
    2. BashCommandParser 命令解析
    3. AccessPatternExtractor 访问模式提取
"""

import pytest
from genecode.core.tool.parser import (
    BashArity,
    BashCommandParser,
    AccessPatternExtractor,
    AccessInfo
)


# ============================================================
# BashArity 测试
# ============================================================

class TestBashArity:
    """BashArity 元数系统测试"""

    def test_simple_command_arity(self):
        """测试简单命令的元数"""
        assert BashArity.prefix(["cat", "file.txt"]) == "cat *"
        assert BashArity.prefix(["ls", "-la"]) == "ls *"
        assert BashArity.prefix(["rm", "file.txt"]) == "rm *"

    def test_git_command_arity(self):
        """测试 Git 命令的元数"""
        # git 默认 arity=2，需要 2 个 token 唯一识别
        assert BashArity.prefix(["git", "status"]) == "git status *"

        # git config 有专门的 arity=3 定义
        # 需要 3 个 token 唯一识别 "git config --global"
        assert BashArity.prefix(["git", "config", "user.name"]) == "git config user.name *"

        # 短于 arity 的情况
        assert BashArity.prefix(["git", "config"]) == "git config *"

    def test_npm_command_arity(self):
        """测试 NPM 命令的元数"""
        # npm 默认 arity=2
        assert BashArity.prefix(["npm", "install", "react"]) == "npm install *"

        # npm run arity=3
        assert BashArity.prefix(["npm", "run", "dev"]) == "npm run dev *"

    def test_unknown_command(self):
        """测试未知命令使用默认策略"""
        assert BashArity.prefix(["unknown", "cmd", "arg"]) == "unknown *"

    def test_empty_tokens(self):
        """测试空 token 列表"""
        assert BashArity.prefix([]) == "*"

    def test_add_custom_command(self):
        """测试添加自定义命令"""
        BashArity.add_command("custom", 3)
        # arity=3，输入有 3 个 token，所以取全部 3 个
        assert BashArity.prefix(["custom", "cmd", "arg"]) == "custom cmd arg *"
        # 输入只有 2 个 token 时，取全部 2 个
        assert BashArity.prefix(["custom", "cmd"]) == "custom cmd *"


# ============================================================
# BashCommandParser 测试
# ============================================================

class TestBashCommandParser:
    """Bash 命令解析器测试"""

    def test_simple_command(self):
        """测试简单命令解析"""
        parser = BashCommandParser()
        tree = parser.parse("git status")
        commands = parser.extract_commands(tree)
        assert commands == [["git", "status"]]

    def test_command_with_options(self):
        """测试带选项的命令解析"""
        parser = BashCommandParser()
        tree = parser.parse("ls -la /tmp")
        commands = parser.extract_commands(tree)
        assert commands == [["ls", "-la", "/tmp"]]

    def test_chained_commands(self):
        """测试链式命令解析"""
        parser = BashCommandParser()
        tree = parser.parse("git status && ls -la")
        commands = parser.extract_commands(tree)
        assert len(commands) == 2
        assert ["git", "status"] in commands
        assert ["ls", "-la"] in commands

    def test_piped_commands(self):
        """测试管道命令解析"""
        parser = BashCommandParser()
        tree = parser.parse("cat file.txt | grep pattern")
        commands = parser.extract_commands(tree)
        assert len(commands) == 2
        assert ["cat", "file.txt"] in commands
        assert ["grep", "pattern"] in commands

    def test_empty_command(self):
        """测试空命令"""
        parser = BashCommandParser()
        tree = parser.parse("")
        commands = parser.extract_commands(tree)
        assert commands == []

    def test_none_root_node(self):
        """测试 None 根节点"""
        parser = BashCommandParser()
        commands = parser.extract_commands(None)
        assert commands == []


# ============================================================
# AccessPatternExtractor 测试
# ============================================================

class TestAccessPatternExtractor:
    """访问模式提取器测试"""

    def setup_method(self):
        """设置测试环境"""
        self.extractor = AccessPatternExtractor("/home/user/project")
        self.parser = BashCommandParser()

    def test_git_command_pattern(self):
        """测试 Git 命令模式提取"""
        tree = self.parser.parse("git status")
        info = self.extractor.extract_from_command(tree, "/home/user/project")

        assert "git status" in info.patterns
        # always 模式使用 BashArity 生成
        assert len(info.always) > 0

    def test_external_directory_access(self):
        """测试外部目录访问检测"""
        tree = self.parser.parse("cd /tmp")
        info = self.extractor.extract_from_command(tree, "/home/user/project")

        assert "/tmp" in info.directories

    def test_project_internal_directory(self):
        """测试项目内目录（不触发外部访问）"""
        tree = self.parser.parse("cd /home/user/project/src")
        info = self.extractor.extract_from_command(tree, "/home/user/project")

        # 项目内路径不应出现在 directories 中
        assert len(info.directories) == 0

    def test_copy_to_external_directory(self):
        """测试复制到外部目录"""
        tree = self.parser.parse("cp file.txt /tmp/backup/")
        info = self.extractor.extract_from_command(tree, "/home/user/project")

        assert "/tmp/backup" in info.directories

    def test_npm_run_pattern(self):
        """测试 npm run 命令模式"""
        tree = self.parser.parse("npm run dev")
        info = self.extractor.extract_from_command(tree, "/home/user/project")

        assert "npm run dev" in info.patterns
        # always 模式使用 BashArity 生成
        # "npm run dev" 的 arity 是 3，所以 always 模式是 "npm run dev *"
        assert "npm run dev *" in info.always

    def test_cd_command_no_pattern(self):
        """测试 cd 命令不生成模式（由目录访问覆盖）"""
        tree = self.parser.parse("cd /tmp")
        info = self.extractor.extract_from_command(tree, "/home/user/project")

        # cd 命令不生成 patterns（由目录访问检测处理）
        assert "cd" not in [p.split()[0] for p in info.patterns if p]

    def test_empty_tree(self):
        """测试空语法树"""
        info = self.extractor.extract_from_command(None, "/home/user/project")

        assert info.directories == []
        assert info.patterns == []
        assert info.always == []

    def test_path_resolution(self):
        """测试路径解析"""
        # 相对路径
        resolved = self.extractor._resolve_path("file.txt", "/home/user/project")
        assert resolved == "/home/user/project/file.txt"

        # 绝对路径
        resolved = self.extractor._resolve_path("/tmp/file.txt", "/home/user/project")
        assert resolved == "/tmp/file.txt"

    def test_is_within_project(self):
        """测试项目边界判断"""
        # 项目内
        assert self.extractor._is_within_project("/home/user/project/file.txt")
        assert self.extractor._is_within_project("/home/user/project/src/main.py")

        # 项目外
        assert not self.extractor._is_within_project("/tmp/file.txt")
        assert not self.extractor._is_within_project("/home/user/other")


# ============================================================
# 集成测试
# ============================================================

class TestBashParsingIntegration:
    """Bash 解析系统集成测试"""

    def test_full_parsing_workflow(self):
        """测试完整的解析工作流"""
        # 初始化
        parser = BashCommandParser()
        extractor = AccessPatternExtractor("/home/user/project")

        # 解析命令
        command = "git status && npm run dev"
        tree = parser.parse(command)
        info = extractor.extract_from_command(tree, "/home/user/project")

        # 验证
        assert "git status" in info.patterns
        assert "npm run dev" in info.patterns
        assert len(info.always) >= 2  # 至少有两个 always 模式

    def test_complex_command_with_external_access(self):
        """测试复杂命令（包含外部访问）"""
        parser = BashCommandParser()
        extractor = AccessPatternExtractor("/home/user/project")

        # 复杂命令：状态检查 + 复制到外部
        command = "git status && cp result.txt /tmp/output/"
        tree = parser.parse(command)
        info = extractor.extract_from_command(tree, "/home/user/project")

        # 验证
        assert "git status" in info.patterns
        assert "cp result.txt /tmp/output/" in info.patterns
        assert "/tmp/output" in info.directories


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
