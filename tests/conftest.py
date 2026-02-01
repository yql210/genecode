"""
============================================================
GeneCode - Pytest 配置和共享夹具
============================================================

【文件说明】
    本文件包含 pytest 的配置和共享测试夹具（fixtures）

【共享夹具】
    - clean_cache: 清理全局缓存
    - temp_dir: 临时目录
    - mock_config: Mock 配置
"""

import os
import sys
import tempfile
import shutil
from pathlib import Path
from typing import Generator
import pytest


# ============================================================
# 测试路径设置 (Test Path Setup)
# ============================================================

# 确保可以导入 genecode 模块
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))


# ============================================================
# 共享夹具 (Shared Fixtures)
# ============================================================

@pytest.fixture
def clean_cache():
    """清理全局缓存

    【测试夹具】
        在测试前清理全局缓存，测试后恢复

    【使用场景】
        - 测试单例模式时需要重置状态
        - 测试配置加载时需要清除缓存
    """
    import genecode.config
    import genecode.session
    import genecode.core.tool

    # 保存原始值
    original_config = getattr(genecode.config, '_config_cache', None)
    original_session = getattr(genecode.session, '_global_manager', None)
    original_tool = getattr(genecode.core.tool, '_global_registry', None)

    # 清理
    genecode.config._config_cache = None
    genecode.session._global_manager = None
    genecode.core.tool._global_registry = None

    yield

    # 恢复
    genecode.config._config_cache = original_config
    genecode.session._global_manager = original_session
    genecode.core.tool._global_registry = original_tool


@pytest.fixture
def temp_dir() -> Generator[Path, None, None]:
    """创建临时目录

    【测试夹具】
        创建一个临时目录，测试后自动清理

    【使用场景】
        - 测试文件读写操作
        - 测试项目创建

    Yields:
        Path: 临时目录路径
    """
    temp_path = Path(tempfile.mkdtemp())

    yield temp_path

    # 清理
    if temp_path.exists():
        shutil.rmtree(temp_path)


@pytest.fixture
def mock_config():
    """Mock 配置

    【测试夹具】
        提供一个标准的测试配置

    【使用场景】
        - 单元测试中需要配置对象
        - 避免读取实际配置文件

    Returns:
        MagicMock: Mock 配置对象
    """
    from unittest.mock import MagicMock

    config = MagicMock()
    config.model = "test-model"
    config.default_agent = "build"
    config.provider = {
        "anthropic": MagicMock(
            api_key="test-key",
            base_url="https://api.test.com"
        )
    }
    config.permission = {}

    return config


@pytest.fixture
def mock_session():
    """Mock 会话

    【测试夹具】
        提供一个标准的测试会话

    Returns:
        Session: 测试会话对象
    """
    from genecode.session import Session

    return Session(
        project_path="/tmp/test_project",
        agent_name="build"
    )


@pytest.fixture
def sample_files(temp_dir: Path):
    """创建示例文件

    【测试夹具】
        在临时目录中创建一些示例文件

    【文件结构】
        temp_dir/
        ├── main.py
        ├── utils.py
        └── subdir/
            └── helper.py

    Yields:
        Path: 临时目录路径
    """
    # 创建文件
    (temp_dir / "main.py").write_text('print("Hello")')
    (temp_dir / "utils.py").write_text('def add(a, b): return a + b')

    # 创建子目录和文件
    subdir = temp_dir / "subdir"
    subdir.mkdir()
    (subdir / "helper.py").write_text('def helper(): pass')

    yield temp_dir


# ============================================================
# 异步测试配置 (Async Test Configuration)
# ============================================================

@pytest.fixture(scope="session")
def event_loop():
    """创建事件循环

    【测试夹具】
        为异步测试提供事件循环
    """
    import asyncio

    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


# ============================================================
# Pytest 钩子 (Pytest Hooks)
# ============================================================

def pytest_configure(config):
    """Pytest 配置钩子

    【钩子说明】
        在 pytest 开始前运行，用于注册自定义标记
    """
    config.addinivalue_line(
        "markers", "slow: 标记慢速测试"
    )
    config.addinivalue_line(
        "markers", "integration: 标记集成测试"
    )
    config.addinivalue_line(
        "markers", "unit: 标记单元测试"
    )


def pytest_collection_modifyitems(config, items):
    """修改测试项

    【钩子说明】
        在测试收集后运行，可以自动添加标记
    """
    # 为集成测试自动添加标记
    for item in items:
        if "integration" in str(item.fspath):
            item.add_marker(pytest.mark.integration)
        elif "unit" in str(item.fspath):
            item.add_marker(pytest.mark.unit)
