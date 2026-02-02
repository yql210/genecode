"""
============================================================
GeneCode - 工具测试
============================================================

【测试说明】
    测试所有核心工具的功能：
    - ReadTool: 读取文件
    - WriteTool: 写入文件
    - GlobTool: 文件匹配
    - GrepTool: 内容搜索
    - BashTool: 命令执行（已单独测试）

【测试覆盖】
    - 正常流程
    - 错误处理
    - 边界情况
    - 路径解析
"""

import asyncio
import tempfile
from pathlib import Path
from unittest.mock import AsyncMock, Mock, patch

import pytest

from genecode.core.tool import ToolContext, ToolOutput
from genecode.core.tool.tools.read import ReadTool, ReadInput
from genecode.core.tool.tools.write import WriteTool, WriteInput
from genecode.core.tool.tools.glob import GlobTool, GlobInput
from genecode.core.tool.tools.grep import GrepTool, GrepInput


# ============================================================
# 测试工具类 (Test Utilities)
# ============================================================

class TempDirFixture:
    """临时目录夹具"""

    def __init__(self):
        self.temp_dir = None

    def __enter__(self):
        self.temp_dir = tempfile.mkdtemp()
        return self.temp_dir

    def __exit__(self, *args):
        if self.temp_dir:
            import shutil
            shutil.rmtree(self.temp_dir, ignore_errors=True)


def create_test_context(cwd: str = "/tmp/test") -> ToolContext:
    """创建测试上下文

    Args:
        cwd: 工作目录

    Returns:
        ToolContext: 测试上下文
    """
    context = ToolContext(
        cwd=cwd,
        session_id="test-session",
        project_path=cwd
    )
    # 设置权限回调
    context.set_ask_callback(AsyncMock(return_value={"allowed": True}))
    return context


# ============================================================
# ReadTool 测试 (Read Tool Tests)
# ============================================================

class TestReadTool:
    """ReadTool 测试类"""

    @pytest.fixture
    def read_tool(self):
        """创建 ReadTool 实例"""
        return ReadTool()

    @pytest.fixture
    def temp_file(self):
        """创建临时文件"""
        fd, path = tempfile.mkstemp(text=True)
        import os
        try:
            with os.fdopen(fd, 'w') as f:
                f.write("Hello, World!\nLine 2\nLine 3")
            yield path
        finally:
            os.unlink(path)

    @pytest.mark.asyncio
    async def test_read_file_success(self, read_tool, temp_file):
        """测试成功读取文件"""
        context = create_test_context("/tmp")

        result = await read_tool.execute(
            ReadInput(file_path=temp_file),
            context
        )

        assert result.success
        assert "Hello, World!" in result.data
        assert result.metadata["size"] == 27

    @pytest.mark.asyncio
    async def test_read_file_with_relative_path(self, read_tool):
        """测试使用相对路径读取文件"""
        with TempDirFixture() as temp_dir:
            # 创建测试文件
            test_file = Path(temp_dir) / "test.txt"
            test_file.write_text("Relative path test")

            context = create_test_context(temp_dir)

            result = await read_tool.execute(
                ReadInput(file_path="test.txt"),
                context
            )

            assert result.success
            assert result.data == "Relative path test"

    @pytest.mark.asyncio
    async def test_read_file_not_found(self, read_tool):
        """测试读取不存在的文件"""
        context = create_test_context("/tmp")

        result = await read_tool.execute(
            ReadInput(file_path="/nonexistent/file.txt"),
            context
        )

        assert not result.success
        assert "文件不存在" in result.error

    @pytest.mark.asyncio
    async def test_read_file_permission_error(self, read_tool):
        """测试权限错误"""
        with TempDirFixture() as temp_dir:
            # 创建文件
            test_file = Path(temp_dir) / "readonly.txt"
            test_file.write_text("Content")

            context = create_test_context(temp_dir)

            # 模拟 open 抛出 PermissionError
            with patch('builtins.open', side_effect=PermissionError("Access denied")):
                result = await read_tool.execute(
                    ReadInput(file_path="readonly.txt"),
                    context
                )

                assert not result.success
                assert "权限不足" in result.error

    @pytest.mark.asyncio
    async def test_read_file_with_encoding(self, read_tool):
        """测试指定编码读取文件"""
        with TempDirFixture() as temp_dir:
            test_file = Path(temp_dir) / "utf8.txt"
            test_file.write_text("中文测试", encoding="utf-8")

            context = create_test_context(temp_dir)

            result = await read_tool.execute(
                ReadInput(file_path="utf8.txt", encoding="utf-8"),
                context
            )

            assert result.success
            assert result.data == "中文测试"

    @pytest.mark.asyncio
    async def test_read_file_unicode_decode_error(self, read_tool):
        """测试编码错误"""
        with TempDirFixture() as temp_dir:
            test_file = Path(temp_dir) / "binary.bin"
            test_file.write_bytes(b'\x80\x81\x82\x83')

            context = create_test_context(temp_dir)

            result = await read_tool.execute(
                ReadInput(file_path="binary.bin", encoding="utf-8"),
                context
            )

            assert not result.success
            assert "编码错误" in result.error

    def test_resolve_path_absolute(self, read_tool):
        """测试解析绝对路径"""
        result = read_tool._resolve_path("/etc/hosts", "/tmp")
        assert result == "/etc/hosts"

    def test_resolve_path_relative(self, read_tool):
        """测试解析相对路径"""
        result = read_tool._resolve_path("file.txt", "/tmp/test")
        assert result == "/tmp/test/file.txt"


# ============================================================
# WriteTool 测试 (Write Tool Tests)
# ============================================================

class TestWriteTool:
    """WriteTool 测试类"""

    @pytest.fixture
    def write_tool(self):
        """创建 WriteTool 实例"""
        return WriteTool()

    @pytest.mark.asyncio
    async def test_write_file_new(self, write_tool):
        """测试写入新文件"""
        with TempDirFixture() as temp_dir:
            context = create_test_context(temp_dir)

            result = await write_tool.execute(
                WriteInput(
                    file_path="test.txt",
                    content="Hello, GeneCode!"
                ),
                context
            )

            assert result.success
            assert result.metadata["overwritten"] is False

            # 验证文件已创建
            test_file = Path(temp_dir) / "test.txt"
            assert test_file.exists()
            assert test_file.read_text() == "Hello, GeneCode!"

    @pytest.mark.asyncio
    async def test_write_file_overwrite(self, write_tool):
        """测试覆盖已存在的文件"""
        with TempDirFixture() as temp_dir:
            test_file = Path(temp_dir) / "test.txt"
            test_file.write_text("Old content")

            context = create_test_context(temp_dir)

            result = await write_tool.execute(
                WriteInput(
                    file_path="test.txt",
                    content="New content"
                ),
                context
            )

            assert result.success
            assert result.metadata["overwritten"] is True
            assert test_file.read_text() == "New content"

    @pytest.mark.asyncio
    async def test_write_file_create_subdirectories(self, write_tool):
        """测试自动创建子目录"""
        with TempDirFixture() as temp_dir:
            context = create_test_context(temp_dir)

            result = await write_tool.execute(
                WriteInput(
                    file_path="subdir/nested/file.txt",
                    content="Nested file"
                ),
                context
            )

            assert result.success

            # 验证目录和文件已创建
            nested_file = Path(temp_dir) / "subdir" / "nested" / "file.txt"
            assert nested_file.exists()
            assert nested_file.read_text() == "Nested file"

    @pytest.mark.asyncio
    async def test_write_file_with_encoding(self, write_tool):
        """测试使用指定编码写入"""
        with TempDirFixture() as temp_dir:
            context = create_test_context(temp_dir)

            result = await write_tool.execute(
                WriteInput(
                    file_path="utf8.txt",
                    content="中文测试",
                    encoding="utf-8"
                ),
                context
            )

            assert result.success
            test_file = Path(temp_dir) / "utf8.txt"
            assert test_file.read_text(encoding="utf-8") == "中文测试"

    @pytest.mark.asyncio
    async def test_write_file_permission_error(self, write_tool):
        """测试权限错误"""
        with TempDirFixture() as temp_dir:
            context = create_test_context(temp_dir)

            # 使用模拟来测试权限错误
            with patch('pathlib.Path.mkdir', side_effect=PermissionError("Access denied")):
                result = await write_tool.execute(
                    WriteInput(
                        file_path="readonly/file.txt",
                        content="Content"
                    ),
                    context
                )

                assert not result.success
                assert "权限不足" in result.error

    def test_resolve_path_absolute(self, write_tool):
        """测试解析绝对路径"""
        result = write_tool._resolve_path("/tmp/output.txt", "/cwd")
        assert result == "/tmp/output.txt"

    def test_resolve_path_relative(self, write_tool):
        """测试解析相对路径"""
        result = write_tool._resolve_path("output.txt", "/cwd")
        assert result == "/cwd/output.txt"


# ============================================================
# GlobTool 测试 (Glob Tool Tests)
# ============================================================

class TestGlobTool:
    """GlobTool 测试类"""

    @pytest.fixture
    def glob_tool(self):
        """创建 GlobTool 实例"""
        return GlobTool()

    @pytest.fixture
    def test_files_dir(self):
        """创建测试文件目录"""
        temp_dir = tempfile.mkdtemp()
        Path(temp_dir, "file1.py").write_text("# file1")
        Path(temp_dir, "file2.py").write_text("# file2")
        Path(temp_dir, "test.txt").write_text("test")
        subdir = Path(temp_dir, "subdir")
        subdir.mkdir()
        Path(subdir, "file3.py").write_text("# file3")
        Path(subdir, "file4.ts").write_text("// file4")
        yield temp_dir
        import shutil
        shutil.rmtree(temp_dir, ignore_errors=True)

    @pytest.mark.asyncio
    async def test_glob_simple_pattern(self, glob_tool, test_files_dir):
        """测试简单通配符模式"""
        context = create_test_context(test_files_dir)

        result = await glob_tool.execute(
            GlobInput(pattern="*.py"),
            context
        )

        assert result.success
        assert result.metadata["count"] == 2
        assert any("file1.py" in f for f in result.data)
        assert any("file2.py" in f for f in result.data)

    @pytest.mark.asyncio
    async def test_glob_recursive_pattern(self, glob_tool, test_files_dir):
        """测试递归通配符模式"""
        context = create_test_context(test_files_dir)

        result = await glob_tool.execute(
            GlobInput(pattern="**/*.py"),
            context
        )

        assert result.success
        assert result.metadata["count"] == 3
        assert any("file3.py" in f for f in result.data)

    @pytest.mark.asyncio
    async def test_glob_no_matches(self, glob_tool, test_files_dir):
        """测试没有匹配的情况"""
        context = create_test_context(test_files_dir)

        result = await glob_tool.execute(
            GlobInput(pattern="*.md"),
            context
        )

        assert result.success
        assert result.metadata["count"] == 0
        assert result.data == []

    @pytest.mark.asyncio
    async def test_glob_multiple_extensions(self, glob_tool, test_files_dir):
        """测试多个扩展名"""
        context = create_test_context(test_files_dir)

        result = await glob_tool.execute(
            GlobInput(pattern="*.*"),
            context
        )

        assert result.success
        assert result.metadata["count"] >= 3

    @pytest.mark.asyncio
    async def test_glob_with_subdirectory(self, glob_tool, test_files_dir):
        """测试子目录模式"""
        context = create_test_context(test_files_dir)

        result = await glob_tool.execute(
            GlobInput(pattern="subdir/*"),
            context
        )

        assert result.success
        assert result.metadata["count"] == 2


# ============================================================
# GrepTool 测试 (Grep Tool Tests)
# ============================================================

class TestGrepTool:
    """GrepTool 测试类"""

    @pytest.fixture
    def grep_tool(self):
        """创建 GrepTool 实例"""
        return GrepTool()

    @pytest.fixture
    def test_files_dir(self):
        """创建测试文件目录"""
        temp_dir = tempfile.mkdtemp()
        Path(temp_dir, "file1.py").write_text("""
def hello():
    # TODO: implement this
    pass

class MyClass:
    '''FIXME: add docs'''
    pass
""")
        Path(temp_dir, "file2.py").write_text("""
# Another file
print('hello world')
""")
        Path(temp_dir, "notes.txt").write_text("""
TODO: finish testing
FIXME: fix bug
""")
        yield temp_dir
        import shutil
        shutil.rmtree(temp_dir, ignore_errors=True)

    @pytest.mark.asyncio
    async def test_grep_simple_pattern(self, grep_tool, test_files_dir):
        """测试简单模式搜索"""
        context = create_test_context(test_files_dir)

        result = await grep_tool.execute(
            GrepInput(pattern="TODO", file_pattern="*.py"),
            context
        )

        assert result.success
        assert result.metadata["count"] == 1
        assert result.data[0]["file"].endswith("file1.py")
        assert "TODO" in result.data[0]["content"]

    @pytest.mark.asyncio
    async def test_grep_case_insensitive(self, grep_tool, test_files_dir):
        """测试不区分大小写搜索"""
        context = create_test_context(test_files_dir)

        result = await grep_tool.execute(
            GrepInput(
                pattern="todo",
                file_pattern="*.py",
                case_sensitive=False
            ),
            context
        )

        assert result.success
        assert result.metadata["count"] >= 1

    @pytest.mark.asyncio
    async def test_grep_regex_pattern(self, grep_tool, test_files_dir):
        """测试正则表达式模式"""
        context = create_test_context(test_files_dir)

        result = await grep_tool.execute(
            GrepInput(
                pattern="def \\w+",
                file_pattern="*.py"
            ),
            context
        )

        assert result.success
        assert result.metadata["count"] == 1
        assert "def hello" in result.data[0]["content"]

    @pytest.mark.asyncio
    async def test_grep_multiple_patterns(self, grep_tool, test_files_dir):
        """测试多个模式（OR）"""
        context = create_test_context(test_files_dir)

        result = await grep_tool.execute(
            GrepInput(
                pattern="TODO|FIXME",
                file_pattern="*.py"
            ),
            context
        )

        assert result.success
        assert result.metadata["count"] == 2

    @pytest.mark.asyncio
    async def test_grep_no_matches(self, grep_tool, test_files_dir):
        """测试没有匹配的情况"""
        context = create_test_context(test_files_dir)

        result = await grep_tool.execute(
            GrepInput(
                pattern="NOTFOUND",
                file_pattern="*.py"
            ),
            context
        )

        assert result.success
        assert result.metadata["count"] == 0
        assert result.data == []

    @pytest.mark.asyncio
    async def test_grep_invalid_regex(self, grep_tool, test_files_dir):
        """测试无效的正则表达式"""
        context = create_test_context(test_files_dir)

        result = await grep_tool.execute(
            GrepInput(
                pattern="[invalid(",
                file_pattern="*.py"
            ),
            context
        )

        assert not result.success
        assert "无效的正则表达式" in result.error

    @pytest.mark.asyncio
    async def test_grep_nonexistent_path(self, grep_tool):
        """测试不存在的路径"""
        context = create_test_context("/tmp")

        result = await grep_tool.execute(
            GrepInput(
                pattern="test",
                path="/nonexistent/path"
            ),
            context
        )

        assert not result.success
        assert "搜索路径不存在" in result.error

    @pytest.mark.asyncio
    async def test_grep_all_files(self, grep_tool, test_files_dir):
        """测试搜索所有文件类型"""
        context = create_test_context(test_files_dir)

        result = await grep_tool.execute(
            GrepInput(
                pattern="TODO|FIXME",
                file_pattern="*"
            ),
            context
        )

        assert result.success
        assert result.metadata["count"] == 4  # 2 in .py (TODO + FIXME) + 2 in .txt


# ============================================================
# 集成测试 (Integration Tests)
# ============================================================

class TestToolsIntegration:
    """工具集成测试"""

    @pytest.mark.asyncio
    async def test_write_then_read(self):
        """测试写入后读取"""
        with TempDirFixture() as temp_dir:
            context = create_test_context(temp_dir)

            # 写入
            write_tool = WriteTool()
            write_result = await write_tool.execute(
                WriteInput(
                    file_path="test.txt",
                    content="Integration test"
                ),
                context
            )
            assert write_result.success

            # 读取
            read_tool = ReadTool()
            read_result = await read_tool.execute(
                ReadInput(file_path="test.txt"),
                context
            )
            assert read_result.success
            assert read_result.data == "Integration test"

    @pytest.mark.asyncio
    async def test_glob_then_grep(self):
        """测试查找后搜索"""
        with TempDirFixture() as temp_dir:
            # 创建测试文件
            Path(temp_dir, "test1.py").write_text("# TODO: task1")
            Path(temp_dir, "test2.py").write_text("# TODO: task2")
            Path(temp_dir, "test3.txt").write_text("TODO: notes")

            context = create_test_context(temp_dir)

            # Glob 查找 Python 文件
            glob_tool = GlobTool()
            glob_result = await glob_tool.execute(
                GlobInput(pattern="*.py"),
                context
            )
            assert glob_result.success
            assert glob_result.metadata["count"] == 2

            # Grep 搜索 TODO
            grep_tool = GrepTool()
            grep_result = await grep_tool.execute(
                GrepInput(
                    pattern="TODO",
                    file_pattern="*.py"
                ),
                context
            )
            assert grep_result.success
            assert grep_result.metadata["count"] == 2
