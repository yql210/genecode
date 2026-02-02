"""
============================================================
GeneCode - 入口脚本单元测试
============================================================

【测试范围】
    1. 模块路径设置
    2. 导入行为

【测试框架】
    - pytest
"""

import pytest
import sys
import os


# ============================================================
# 测试路径操作 (Test Path Operations)
# ============================================================

class TestPathSetup:
    """路径设置测试"""

    def test_project_root_detection(self):
        """测试项目根目录检测"""
        import genecode

        # genecode 包的位置
        genecode_path = os.path.dirname(genecode.__file__)
        assert genecode_path is not None
        assert os.path.exists(genecode_path)

    def test_genecode_module_exists(self):
        """测试 genecode 模块存在"""
        import genecode

        # 验证模块已导入
        assert genecode is not None
        assert hasattr(genecode, "__file__")

    def test_module_structure(self):
        """测试模块结构"""
        import genecode

        # 验证关键子模块存在
        assert hasattr(genecode, "config")
        assert hasattr(genecode, "core")
        assert hasattr(genecode, "session")
        assert hasattr(genecode, "permission")


# ============================================================
# 测试模块内容 (Test Module Contents)
# ============================================================

class TestModuleContents:
    """模块内容测试"""

    def test_genecode_has_core(self):
        """测试 genecode.core 存在"""
        import genecode.core

        assert genecode.core is not None

    def test_genecode_has_config(self):
        """测试 genecode.config 存在"""
        import genecode.config

        assert genecode.config is not None

    def test_genecode_has_session(self):
        """测试 genecode.session 存在"""
        import genecode.session

        assert genecode.session is not None

    def test_genecode_has_server(self):
        """测试 genecode.server 存在"""
        import genecode.server

        assert genecode.server is not None


# ============================================================
# 测试 __main__ 模块行为 (Test __main__ Module Behavior)
# ============================================================

class TestMainModuleBehavior:
    """__main__ 模块行为测试"""

    def test_module_file_exists(self):
        """测试 __main__.py 文件存在"""
        import genecode

        main_path = os.path.join(os.path.dirname(genecode.__file__), "__main__.py")
        assert os.path.exists(main_path)

    def test_module_path_accessible(self):
        """测试模块路径可访问"""
        import genecode

        # 获取 genecode 的目录
        genecode_dir = os.path.dirname(genecode.__file__)
        assert os.path.isdir(genecode_dir)


# ============================================================
# 测试系统路径 (Test System Path)
# ============================================================

class TestSystemPath:
    """系统路径测试"""

    def test_genecode_in_sys_path(self):
        """测试 genecode 在 sys.path 中"""
        import genecode

        # genecode 包目录应该在 sys.path 中
        genecode_dir = os.path.dirname(genecode.__file__)
        parent_dir = os.path.dirname(genecode_dir)

        # 父目录或 genecode 目录应该在 sys.path 中
        assert parent_dir in sys.path or genecode_dir in sys.path

    def test_can_import_genecode(self):
        """测试可以导入 genecode"""
        # 重新导入
        import importlib
        import genecode

        importlib.reload(genecode)

        assert genecode is not None


# ============================================================
# 运行测试 (Run Tests)
# ============================================================

if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
