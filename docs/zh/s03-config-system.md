# s03: 配置系统 (Config System)

`s01 > s02 > [ s03 ] s04 > s05 > s06 | s07 > s08 > s09 > s10 > s11 > s12`

> *"配置要分层，优先级要清晰"* -- 环境变量覆盖项目配置，项目配置覆盖全局配置。

## 问题

硬编码配置不灵活：API Key 不能提交到版本控制，不同项目需要不同模型，开发环境和生产环境配置不同。每次改配置都要改代码，太麻烦。

关键洞察: **配置应该从代码中分离出来**，支持多来源、有优先级、能动态加载。

## 解决方案

```
+-------------+     +-------------+     +-------------+
| 全局配置    | --> | 项目配置    | --> | 环境变量    |
| ~/.config/  |     | ./          |     | GENECODE_*  |
+-------------+     +-------------+     +-------------+
       │                   │                   │
       └───────────────────┴───────────────────┘
                           │
                           v
                    +-------------+
                    | Config 对象 |
                    +-------------+
```

三层配置按优先级合并：环境变量 > 项目配置 > 全局配置。

## 工作原理

### 1. 配置模型

使用 Pydantic 定义配置结构：

```python
# genecode/config/__init__.py

class ProviderConfig(BaseModel):
    """LLM 提供商配置"""
    api_key: str = Field(..., description="API 密钥，支持 ${ENV_VAR} 格式")
    base_url: Optional[str] = Field(default=None, description="API 基础 URL")
    timeout: int = Field(default=60, gt=0, description="请求超时时间（秒）")

class Config(BaseModel):
    """应用配置"""
    model: str = Field(default="anthropic/claude-sonnet-4")
    default_agent: str = Field(default="build")
    provider: Dict[str, ProviderConfig] = Field(default_factory=dict)
    permission: Dict[str, Any] = Field(default_factory=dict)
```

### 2. 配置加载器

```python
class ConfigLoader:
    """配置加载器"""

    GLOBAL_CONFIG_PATH = Path.home() / ".config" / "genecode" / "config.yaml"
    PROJECT_CONFIG_PATH = Path.cwd() / "genecode.yaml"

    def load(self) -> Config:
        # Step 1: 默认配置
        self.config = Config()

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
```

### 3. 深度合并

```python
def _merge_dict(self, data: Dict[str, Any]) -> None:
    """深度合并字典配置"""

    def deep_merge(base: Dict, update: Dict) -> Dict:
        result = base.copy()
        for key, value in update.items():
            if key in result and isinstance(result[key], dict) and isinstance(value, dict):
                result[key] = deep_merge(result[key], value)
            else:
                result[key] = value
        return result

    config_dict = self.config.model_dump()
    merged = deep_merge(config_dict, data)
    self.config = Config(**merged)
```

### 4. 环境变量展开

```python
def _expand_env_vars(self) -> None:
    """展开环境变量引用

    配置: api_key: "${ANTHROPIC_API_KEY}"
    环境变量: ANTHROPIC_API_KEY=sk-ant-xxx
    结果: api_key: "sk-ant-xxx"
    """
    def expand_value(value: Any) -> Any:
        if isinstance(value, str):
            if value.startswith("${") and value.endswith("}"):
                env_var = value[2:-1]
                return os.environ.get(env_var, value)
            return value
        # ... 递归处理字典和列表
```

### 5. 配置访问

```python
# 全局配置缓存
_config_cache: Optional[Config] = None

def get_config(reload: bool = False) -> Config:
    """获取配置对象（单例）"""
    global _config_cache
    if _config_cache is None or reload:
        loader = ConfigLoader()
        _config_cache = loader.load()
    return _config_cache
```

## 相对 s02 的变更

| 组件 | 之前 (s02) | 之后 (s03) |
|------|------------|------------|
| 配置存储 | 硬编码 | YAML 文件 + 环境变量 |
| 加载方式 | 无 | ConfigLoader 多源加载 |
| 合并策略 | 无 | 深度合并 |
| API Key | 代码中 | 环境变量引用 `${VAR}` |
| 访问方式 | 无 | `get_config()` 单例 |

## 试一试

```bash
cd genecode

# 1. 创建全局配置
mkdir -p ~/.config/genecode
cat > ~/.config/genecode/config.yaml << EOF
model: "anthropic/claude-sonnet-4"
provider:
  anthropic:
    api_key: "\${ANTHROPIC_API_KEY}"
EOF

# 2. 设置环境变量
export ANTHROPIC_API_KEY=sk-ant-xxx

# 3. 测试配置加载
python -c "from genecode.config import get_config; c = get_config(); print(c.model)"
```

## 常见陷阱

### 陷阱 1: 环境变量引用格式错误

```yaml
# 错误示例
provider:
  anthropic:
    api_key: "$ANTHROPIC_API_KEY"  # 缺少花括号

# 正确示例
provider:
  anthropic:
    api_key: "${ANTHROPIC_API_KEY}"
```

**问题**: 不会被识别为环境变量引用
**解决**: 使用 `${VAR_NAME}` 格式

### 陷阱 2: 配置缓存导致更新不生效

```python
# 错误示例
config = get_config()
# 修改了配置文件...
config2 = get_config()  # 还是旧配置！
```

**问题**: `get_config()` 返回缓存
**解决**: 使用 `get_config(reload=True)` 强制重新加载

### 陷阱 3: YAML 格式错误

```yaml
# 错误示例 - 缩进不一致
provider:
  anthropic:
    api_key: "xxx"
   timeout: 60  # 缩进错误
```

**问题**: YAML 解析失败
**解决**: 使用 2 空格缩进，保持一致
