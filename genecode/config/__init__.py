"""
============================================================
GeneCode - 配置管理模块
============================================================

本模块负责加载和管理应用配置。

【模块职责】
    1. 从多个来源加载配置（全局、项目、环境变量）
    2. 提供配置访问接口
    3. 配置验证和默认值处理

【优先级顺序】
    全局配置 < 项目配置 < 环境变量
    高优先级覆盖低优先级

【配置文件位置】
    - 全局: ~/.config/genecode/config.yaml
    - 项目: ./genecode.yaml

【相关文件】
    - 使用方: genecode/core/agent/ (读取代理配置)
    - 使用方: genecode/core/llm/ (读取模型配置)
"""

import os
from pathlib import Path
from typing import Any, Dict, Optional
from pydantic import BaseModel, Field
from pydantic_settings import BaseSettings


# ============================================================
# 配置模型 (Configuration Models)
# ============================================================


class ProviderConfig(BaseModel):
    """LLM 提供商配置

    【设计模式】构建器模式 - 使用 Field 定义约束

    属性说明:
        api_key: API 密钥，支持环境变量引用
                 例如: "${ANTHROPIC_API_KEY}"
        base_url: API 基础 URL（可选，用于自定义端点）
        timeout: 请求超时时间（秒）

    验证规则:
        - api_key: 不能为空（在使用时展开环境变量后检查）
        - timeout: 必须为正数
    """

    api_key: str = Field(..., description="API 密钥，支持 ${ENV_VAR} 格式")
    base_url: Optional[str] = Field(default=None, description="API 基础 URL")
    timeout: int = Field(default=60, gt=0, description="请求超时时间（秒）")


class PermissionAction(BaseModel):
    """权限操作配置

    【类型说明】
        使用 str 而不是 Enum，因为配置文件中是字符串
        在加载后转换为 PermissionAction 枚举

    可能的值:
        - "allow": 无需询问即允许
        - "deny": 阻止操作
        - "ask": 请求用户批准
    """

    action: str = Field(..., description="权限操作: allow/deny/ask")
    patterns: Dict[str, str] = Field(default_factory=dict, description="模式到操作的映射")


class AgentConfig(BaseModel):
    """代理配置

    属性说明:
        model: 使用的模型名称
        temperature: 温度参数（0-1）
        top_p: Top-p 采样参数
        permission: 权限规则
        prompt: 自定义系统提示词
    """

    model: Optional[str] = Field(default=None, description="模型名称，覆盖默认设置")
    temperature: Optional[float] = Field(default=None, ge=0, le=1, description="温度参数")
    top_p: Optional[float] = Field(default=None, ge=0, le=1, description="Top-p 采样参数")
    permission: Dict[str, Any] = Field(default_factory=dict, description="权限规则覆盖")
    prompt: Optional[str] = Field(default=None, description="自定义系统提示词")


class Config(BaseModel):
    """应用配置

    【设计模式】单例模式 - 全局只有一个配置实例

    属性说明:
        model: 默认模型名称
        default_agent: 默认代理名称
        provider: LLM 提供商配置
        permission: 全局权限配置
        agent: 各代理的配置

    配置优先级:
        1. 环境变量 (GENECODE_*)
        2. 项目配置 (./genecode.yaml)
        3. 全局配置 (~/.config/genecode/config.yaml)
        4. 默认值
    """

    model: str = Field(default="anthropic/claude-sonnet-4", description="默认模型名称")
    default_agent: str = Field(default="build", description="默认代理名称")
    provider: Dict[str, ProviderConfig] = Field(default_factory=dict, description="LLM 提供商配置")
    permission: Dict[str, Any] = Field(
        default_factory=lambda: {
            "bash": "ask",
            "write": {"patterns": {"*.env": "ask", "*": "allow"}},
        },
        description="全局权限配置",
    )
    agent: Dict[str, AgentConfig] = Field(default_factory=dict, description="各代理配置")


# ============================================================
# 配置加载器 (Configuration Loader)
# ============================================================


class ConfigLoader:
    """配置加载器

    【职责】负责从多个来源加载和合并配置

    【加载顺序】优先级从低到高
        1. 加载默认配置
        2. 合并全局配置文件
        3. 合并项目配置文件
        4. 应用环境变量覆盖

    【技术点】配置合并策略
        字典使用深度合并，标量值直接覆盖

    使用示例:
        >>> loader = ConfigLoader()
        >>> config = loader.load()
        >>> print(config.model)
    """

    # 配置文件路径
    GLOBAL_CONFIG_PATH = Path.home() / ".config" / "genecode" / "config.yaml"
    PROJECT_CONFIG_PATH = Path.cwd() / "genecode.yaml"

    def __init__(self):
        """初始化配置加载器"""
        self.config = Config()  # 从默认值开始

    def load(self) -> Config:
        """加载配置

        【加载流程】
        ╔══════════════════════════════════════════════════════════════╗
        ║ Step 1: 创建默认配置                                   ║
        ║   → self.config = Config()                              ║
        ╠══════════════════════════════════════════════════════════════╣
        ║ Step 2: 加载全局配置                                   ║
        ║   → self._merge_file(self.GLOBAL_CONFIG_PATH)          ║
        ╠══════════════════════════════════════════════════════════════╣
        ║ Step 3: 加载项目配置                                   ║
        ║   → self._merge_file(self.PROJECT_CONFIG_PATH)         ║
        ╠══════════════════════════════════════════════════════════════╣
        ║ Step 4: 应用环境变量                                   ║
        ║   → self._apply_env_overrides()                        ║
        ╠══════════════════════════════════════════════════════════════╣
        ║ Step 5: 展开环境变量引用                               ║
        ║   → self._expand_env_vars()                            ║
        ╚══════════════════════════════════════════════════════════════╝

        Returns:
            Config: 加载后的配置对象

        Raises:
            ValueError: 配置文件格式错误
        """
        # Step 2: 加载全局配置
        if self.GLOBAL_CONFIG_PATH.exists():
            self._merge_file(self.GLOBAL_CONFIG_PATH)

        # Step 3: 加载项目配置
        if self.PROJECT_CONFIG_PATH.exists():
            self._merge_file(self.PROJECT_CONFIG_PATH)

        # Step 4: 应用环境变量
        self._apply_env_overrides()

        # Step 5: 展开环境变量引用
        self._expand_env_vars()

        return self.config

    def _merge_file(self, path: Path) -> None:
        """从文件合并配置

        【技术点】YAML 解析
            使用 yaml.safe_load 安全解析 YAML 文件

        Args:
            path: 配置文件路径

        Raises:
            ValueError: 文件格式错误
        """
        try:
            import yaml

            with open(path, "r", encoding="utf-8") as f:
                data = yaml.safe_load(f)

            if data:
                self._merge_dict(data)

        except Exception as e:
            raise ValueError(f"配置文件解析失败 {path}: {e}")

    def _merge_dict(self, data: Dict[str, Any]) -> None:
        """深度合并字典配置

        【算法】深度合并
            - 对于字典: 递归合并
            - 对于列表: 覆盖
            - 对于其他: 直接覆盖

        Args:
            data: 要合并的配置字典

        Examples:
            >>> 原配置: {"a": {"x": 1, "y": 2}}
            >>> 新配置: {"a": {"y": 3, "z": 4}}
            >>> 结果: {"a": {"x": 1, "y": 3, "z": 4}}
        """

        # ===== 定义内部递归函数 =====
        def deep_merge(base: Dict, update: Dict) -> Dict:  # 定义一个函数，接收两个字典，返回合并后的字典
            """深度递归合并"""  # 函数的文档字符串，说明这个函数的作用
            result = base.copy()  # 复制 base 字典，避免修改原字典；base.copy() 创建一个新字典
            for key, value in update.items():  # 遍历 update 字典中的每一个键值对
                # key 是键，value 是对应的值
                # 判断条件：
                # 1. key 在 result 中存在
                # 2. result[key] 是字典
                # 3. value 也是字典
                if key in result and isinstance(result[key], dict) and isinstance(value, dict):
                    # 如果  三个条件都满足，说明两个值都是字典，需要递归合并
                    result[key] = deep_merge(result[key], value)  # 递归调用自己，合并子字典
                else:  # 如果不是两个字典，直接覆盖
                    result[key] = value  # 用 update 中的值覆盖 result 中的值
            return result  # 返回合并后的字典

        # ===== 执行合并操作 =====
        config_dict = self.config.model_dump()  # 将 Config 对象转换为普通字典；model_dump() 是 Pydantic 的方法
        merged = deep_merge(config_dict, data)  # 调用上面定义的函数，合并两个字典
        self.config = Config(**merged)  # 将合并后的字典转换回 Config 对象；**merged 是解包操作，把字典的键值对作为参数传递

    def _apply_env_overrides(self) -> None:
        """应用环境变量覆盖

        【环境变量命名规则】
            GENECODE_MODEL → model
            GENECODE_DEFAULT_AGENT → default_agent
            GENECODE_PROVIDER_ANTHROPIC_API_KEY → provider.anthropic.api_key

        技术点:
            - 双下划线 __ 表示嵌套层级
            - 自动转换为小写
        """
        # 模型名称
        if "GENECODE_MODEL" in os.environ:
            self.config.model = os.environ["GENECODE_MODEL"]

        # 默认代理
        if "GENECODE_DEFAULT_AGENT" in os.environ:
            self.config.default_agent = os.environ["GENECODE_DEFAULT_AGENT"]

    def _expand_env_vars(self) -> None:
        """展开环境变量引用

        【格式说明】
            配置文件中的 "${VAR_NAME}" 会被替换为环境变量的值

        Examples:
            配置: api_key: "${ANTHROPIC_API_KEY}"
            环境变量: ANTHROPIC_API_KEY=sk-ant-xxx
            结果: api_key: "sk-ant-xxx"
        """

        def expand_value(value: Any) -> Any:
            """递归展开值中的环境变量"""
            if isinstance(value, str):
                # 匹配 ${VAR_NAME} 格式
                if value.startswith("${") and value.endswith("}"):
                    env_var = value[2:-1]  # 去掉 ${ 和 }
                    return os.environ.get(env_var, value)
                return value
            elif isinstance(value, dict):
                return {k: expand_value(v) for k, v in value.items()}
            elif isinstance(value, list):
                return [expand_value(item) for item in value]
            return value

        # 展开所有配置值
        config_data = self.config.model_dump()
        expanded = expand_value(config_data)
        self.config = Config(**expanded)


# ============================================================
# 配置访问接口 (Configuration Access)
# ============================================================

# 全局配置缓存
_config_cache: Optional[Config] = None


def get_config(reload: bool = False) -> Config:
    """获取配置对象

    【设计模式】单例模式 - 缓存配置对象

    Args:
        reload: 是否重新加载配置

    Returns:
        Config: 配置对象

    Examples:
        >>> config = get_config()
        >>> print(config.model)
        'anthropic/claude-sonnet-4'

        >>> # 强制重新加载
        >>> config = get_config(reload=True)
    """
    global _config_cache

    if _config_cache is None or reload:
        loader = ConfigLoader()
        _config_cache = loader.load()

    return _config_cache


# ============================================================
# 使用示例
# ============================================================


def example_usage():
    """配置系统使用示例"""

    # 获取配置
    config = get_config()

    # 访问配置
    print(f"默认模型: {config.model}")
    print(f"默认代理: {config.default_agent}")

    # 访问提供商配置
    if "anthropic" in config.provider:
        anthropic = config.provider["anthropic"]
        print(f"Anthropic API Key: {anthropic.api_key[:10]}...")

    # 访问权限配置
    print(f"Bash 权限: {config.permission.get('bash')}")


if __name__ == "__main__":
    example_usage()
