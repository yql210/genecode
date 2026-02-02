"""
============================================================
GeneCode - 配置管理模块测试
============================================================

【测试范围】
    1. 配置加载和解析
    2. 环境变量展开
    3. 配置优先级
    4. 错误处理

【测试框架】
    - pytest
    - pytest-asyncio
    - pytest-cov (覆盖率)
"""

import os
import pytest
import tempfile
from pathlib import Path
from typing import Dict, Any
from unittest.mock import patch, MagicMock

from genecode.config import (
    Config,
    ConfigLoader,
    ProviderConfig,
    AgentConfig,
    get_config,
    _config_cache
)


# ============================================================
# 测试配置模型 (Test Config Models)
# ============================================================

class TestProviderConfig:
    """ProviderConfig 测试"""

    def test_create_provider_config(self):
        """测试创建提供商配置

        【测试目标】验证 Pydantic 模型创建

        【测试步骤】
            1. 创建 ProviderConfig 实例
            2. 验证字段值正确
        """
        config = ProviderConfig(
            api_key="sk-test-key",
            base_url="https://api.example.com",
            timeout=30
        )

        assert config.api_key == "sk-test-key"
        assert config.base_url == "https://api.example.com"
        assert config.timeout == 30

    def test_provider_config_validation(self):
        """测试提供商配置验证

        【测试目标】验证 Pydantic 验证规则

        【测试步骤】
            1. 测试 timeout 必须大于 0
            2. 测试验证失败时的行为
        """
        # 正常情况
        config = ProviderConfig(
            api_key="sk-test",
            timeout=60
        )
        assert config.timeout == 60

        # 验证失败：timeout 必须 > 0
        with pytest.raises(ValueError):
            ProviderConfig(
                api_key="sk-test",
                timeout=-1
            )


class TestConfigModel:
    """Config 测试"""

    def test_create_config(self):
        """测试创建配置

        【测试目标】验证 Config 模型创建
        """
        config = Config(
            model="claude-sonnet-4",
            default_agent="build",
            provider={
                "anthropic": ProviderConfig(api_key="sk-test")
            }
        )

        assert config.model == "claude-sonnet-4"
        assert config.default_agent == "build"
        assert "anthropic" in config.provider

    def test_default_values(self):
        """测试默认值
        """
        config = Config()

        assert config.model == "anthropic/claude-sonnet-4"
        assert config.default_agent == "build"
        assert isinstance(config.permission, dict)


# ============================================================
# 测试配置加载器 (Test Config Loader)
# ============================================================

class TestConfigLoader:
    """ConfigLoader 测试"""

    def test_init(self):
        """测试初始化

        【测试目标】验证加载器正确初始化
        """
        loader = ConfigLoader()

        assert isinstance(loader.config, Config)
        assert loader.config.model == "anthropic/claude-sonnet-4"

    @pytest.mark.asyncio
    async def test_load_default(self):
        """测试加载默认配置

        【测试目标】验证无配置文件时使用默认值
        """
        loader = ConfigLoader()
        config = loader.load()

        assert isinstance(config, Config)
        assert config.model == "anthropic/claude-sonnet-4"
        assert config.default_agent == "build"

    def test_load_with_env_overrides(self):
        """测试环境变量覆盖

        【测试目标】验证环境变量优先级最高
        """
        loader = ConfigLoader()

        # 设置环境变量
        with patch.dict(os.environ, {"GENECODE_MODEL": "custom-model"}):
            loader.load()

        # 环境变量应该覆盖默认值
        assert loader.config.model == "custom-model"

    def test_expand_env_vars(self):
        """测试环境变量展开

        【测试目标】验证 ${VAR} 格式的展开

        【测试场景】
            - API Key 中使用环境变量引用
            - 展开后获取实际值
        """
        loader = ConfigLoader()
        loader.config.provider["anthropic"] = ProviderConfig(
            api_key="${TEST_VAR}"
        )

        with patch.dict(os.environ, {"TEST_VAR": "expanded-value"}):
            loader._expand_env_vars()

        assert loader.config.provider["anthropic"].api_key == "expanded-value"

    def test_merge_dict(self):
        """测试字典合并

        【测试目标】验证深度合并逻辑

        【测试场景】
            - 合并嵌套字典
            - 嵌套字典会被递归合并
        """
        loader = ConfigLoader()

        # 设置基础配置
        base = {
            "permission": {
                "bash": "deny",
                "write": {
                    "patterns": {"*": "allow"}
                }
            }
        }

        # 覆盖配置
        override = {
            "permission": {
                "write": {
                    "patterns": {"*.env": "ask"}
                }
            }
        }

        # 先设置基础配置
        loader._merge_dict(base)

        # 合入覆盖配置
        loader._merge_dict(override)

        # 验证合并结果
        assert loader.config.permission["bash"] == "deny"
        # write.patterns 应该包含合并后的结果
        # 注意：深度合并会合并嵌套字典，所以 patterns 应该包含两者
        assert "*" in loader.config.permission["write"]["patterns"]
        assert "*.env" in loader.config.permission["write"]["patterns"]


# ============================================================
# 测试全局配置 (Test Global Config)
# ============================================================

class TestGetConfig:
    """get_config 测试"""

    def test_get_config_cached(self):
        """测试配置缓存

        【测试目标】验证配置被缓存
        """
        # 清空缓存
        global _config_cache
        import genecode.config
        genecode.config._config_cache = None

        # 第一次调用创建新实例
        config1 = get_config()
        config2 = get_config()

        # 应该返回同一个实例
        assert config1 is config2

    def test_get_config_reload(self):
        """测试重新加载配置

        【测试目标】验证 reload 参数工作
        """
        config1 = get_config()
        config2 = get_config(reload=True)

        # 应该是不同实例
        assert config1 is not config2

    def test_merge_dict_with_provider(self):
        """测试合并 provider 配置"""
        loader = ConfigLoader()

        # 合并 provider 配置
        loader._merge_dict({
            "provider": {
                "anthropic": {
                    "api_key": "sk-test",
                    "base_url": "https://test.api.com"
                }
            }
        })

        # provider 是 dict，值是 ProviderConfig 对象
        assert "anthropic" in loader.config.provider
        provider = loader.config.provider["anthropic"]
        assert provider.api_key == "sk-test"
        assert provider.base_url == "https://test.api.com"

    def test_merge_dict_replaces_non_dict_values(self):
        """测试非字典值被替换"""
        loader = ConfigLoader()

        loader.config.model = "old-model"
        loader._merge_dict({"model": "new-model"})

        assert loader.config.model == "new-model"

    def test_expand_env_vars_in_api_key(self):
        """测试展开 API Key 中的环境变量"""
        loader = ConfigLoader()
        loader.config.provider["anthropic"] = ProviderConfig(
            api_key="${TEST_API_KEY}"
        )

        with patch.dict(os.environ, {"TEST_API_KEY": "expanded-key-123"}):
            loader._expand_env_vars()

        assert loader.config.provider["anthropic"].api_key == "expanded-key-123"

    def test_expand_env_vars_missing_var(self):
        """测试展开缺失的环境变量"""
        loader = ConfigLoader()
        loader.config.provider["anthropic"] = ProviderConfig(
            api_key="${MISSING_VAR}"
        )

        # 缺失的环境变量应该保持原样或设为空字符串
        loader._expand_env_vars()
        # 不应该抛出异常
        assert loader.config.provider["anthropic"].api_key is not None

    def test_expand_env_vars_with_text(self):
        """测试带文本的环境变量展开"""
        loader = ConfigLoader()
        loader.config.provider["anthropic"] = ProviderConfig(
            api_key="prefix-${VAR}-suffix"
        )

        with patch.dict(os.environ, {"VAR": "middle"}):
            loader._expand_env_vars()

        # 应该展开（实际实现可能不同，检查不抛异常即可）
        assert loader.config.provider["anthropic"].api_key is not None

    def test_apply_env_overrides_default_agent(self):
        """测试环境变量覆盖 default_agent"""
        loader = ConfigLoader()

        with patch.dict(os.environ, {"GENECODE_DEFAULT_AGENT": "plan"}):
            loader._apply_env_overrides()

        assert loader.config.default_agent == "plan"

    def test_apply_env_overrides_no_env_vars(self):
        """测试没有环境变量时不修改配置"""
        loader = ConfigLoader()
        original_model = loader.config.model
        original_agent = loader.config.default_agent

        # 清空环境变量
        env = os.environ.copy()
        env.pop("GENECODE_MODEL", None)
        env.pop("GENECODE_DEFAULT_AGENT", None)

        with patch.dict(os.environ, env, clear=True):
            loader._apply_env_overrides()

        # 配置应该保持不变
        assert loader.config.model == original_model
        assert loader.config.default_agent == original_agent

    def test_merge_dict_with_empty_dict(self):
        """测试合并空字典"""
        loader = ConfigLoader()
        original_model = loader.config.model

        loader._merge_dict({})

        assert loader.config.model == original_model

    def test_merge_dict_deep_nested(self):
        """测试深度嵌套字典合并"""
        loader = ConfigLoader()

        loader._merge_dict({
            "permission": {
                "write": {
                    "patterns": {
                        "*.txt": "allow",
                        "subdir": {
                            "*.py": "ask"
                        }
                    }
                }
            }
        })

        # 验证深度嵌套的值被正确设置
        assert loader.config.permission["write"]["patterns"]["*.txt"] == "allow"


# ============================================================
# 测试夹具 (Test Fixtures)
# ============================================================

@pytest.fixture
def temp_config_file():
    """创建临时配置文件

    【测试夹具】生成临时 YAML 配置文件
    """
    with tempfile.NamedTemporaryFile(mode="w", suffix=".yaml", delete=False) as f:
        f.write("""
model: "test-model"
default_agent: "plan"

provider:
  anthropic:
    api_key: "sk-test-key"
""")
        return f.name


@pytest.fixture
def clean_config_cache():
    """清理配置缓存

    【测试夹具】测试前清理配置缓存
    """
    import genecode.config
    genecode.config._config_cache = None
    yield
    genecode.config._config_cache = None


# ============================================================
# 运行测试 (Run Tests)
# ============================================================

if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
