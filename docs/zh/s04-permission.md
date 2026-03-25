# s04: 权限引擎 (Permission Engine)

`s01 > s02 > s03 > [ s04 ] s05 > s06 | s07 > s08 > s09 > s10 > s11 > s12`

> *"不是所有操作都应该自动执行"* -- 危险命令要询问，敏感文件要确认。

## 问题

`rm -rf /` 这种命令如果自动执行，后果不堪设想。AI 代理有强大的能力，但也需要安全边界。不能所有操作都无脑执行。

关键洞察: **权限控制是安全的基础**。不同操作需要不同级别的确认。

## 解决方案

```
+--------+     +--------+     +------------------+
| 工具   | --> | 权限   | --> | ALLOW / DENY /   |
| 调用   |     | 引擎   |     | ASK              |
+--------+     +--------+     +------------------+
                    |
                    v
              +------------+
              | 规则匹配   |
              | fnmatch    |
              +------------+
```

三级权限操作：ALLOW（允许）、DENY（拒绝）、ASK（询问用户）。

## 工作原理

### 1. 权限操作枚举

```python
# genecode/permission/__init__.py

class PermissionAction(Enum):
    """权限操作类型"""

    ALLOW = "allow"  # 无需询问，直接允许
    DENY = "deny"    # 拒绝操作，不允许执行
    ASK = "ask"      # 询问用户，等待批准

    def is_allowed(self) -> bool:
        return self == PermissionAction.ALLOW

    def requires_confirmation(self) -> bool:
        return self == PermissionAction.ASK
```

### 2. 权限规则

```python
class PermissionRule(BaseModel):
    """权限规则"""

    permission: str  # 权限名称，如 "bash", "write"
    pattern: str     # 匹配模式，如 "*.py", "git *"
    action: PermissionAction

    def matches(self, permission: str, pattern: str) -> bool:
        # 权限名称匹配
        if self.permission != "*" and self.permission != permission:
            return False

        # 模式匹配
        if self.pattern == "*":
            return True

        import fnmatch
        return fnmatch.fnmatch(pattern, self.pattern)
```

### 3. 权限引擎

```python
class PermissionEngine:
    """权限引擎"""

    def __init__(self):
        self.rules: List[PermissionRule] = []
        self._approved_patterns: Dict[str, PermissionRule] = {}

    def check(self, permission: str, pattern: str) -> PermissionAction:
        """检查权限"""

        # Step 1: 检查已批准的模式
        key = f"{permission}:{pattern}"
        if key in self._approved_patterns:
            return self._approved_patterns[key].action

        # Step 2: 查找匹配的规则（后添加的优先）
        for rule in reversed(self.rules):
            if rule.matches(permission, pattern):
                return rule.action

        # Step 3: 默认询问
        return PermissionAction.ASK

    def approve_pattern(self, permission: str, pattern: str) -> None:
        """批准一个模式（总是允许）"""
        key = f"{permission}:{pattern}"
        self._approved_patterns[key] = PermissionRule(
            permission=permission,
            pattern=pattern,
            action=PermissionAction.ALLOW
        )
```

### 4. 从配置加载规则

```python
def add_rules_from_config(self, config: Dict[str, Any]) -> None:
    """从配置添加权限规则

    配置格式:
        permission:
            bash: "ask"                    # 简单格式
            write:                          # 带模式的格式
                patterns:
                    "*.env": "ask"
                    "*": "allow"
    """
    for permission, value in config.items():
        if isinstance(value, str):
            # 简单格式: "bash": "ask"
            self.add_rule(PermissionRule(
                permission=permission,
                pattern="*",
                action=PermissionAction(value)
            ))
        elif isinstance(value, dict):
            # 带模式的格式
            patterns = value.get("patterns", {})
            for pattern, action in patterns.items():
                self.add_rule(PermissionRule(
                    permission=permission,
                    pattern=pattern,
                    action=PermissionAction(action)
                ))
```

### 5. 在工具调用中使用

```python
# genecode/core/agent/__init__.py

async def _handle_tool_call(self, session, tool_name, tool_args):
    # Step 1: 获取工具
    tool = registry.get(tool_name)

    # Step 2: 检查权限
    action = self.permission_engine.check(tool_name, str(tool_args))

    if action == PermissionAction.DENY:
        return f"错误: 权限不足，不允许使用 {tool_name}"

    if action == PermissionAction.ASK:
        # TODO: 请求用户批准
        pass

    # Step 3: 执行工具
    result = await tool.execute(input_obj, context)
    return result.data
```

## 相对 s03 的变更

| 组件 | 之前 (s03) | 之后 (s04) |
|------|------------|------------|
| 权限检查 | 无 | PermissionEngine |
| 操作类型 | 无 | ALLOW/DENY/ASK |
| 规则匹配 | 无 | fnmatch 模式匹配 |
| 缓存 | 无 | _approved_patterns |

## 试一试

```bash
cd genecode

# 运行权限引擎测试
pytest tests/unit/test_permission.py -v

# 或手动测试
python -c "
from genecode.permission import PermissionEngine, PermissionRule, PermissionAction

engine = PermissionEngine()
engine.add_rule(PermissionRule(
    permission='bash',
    pattern='git *',
    action=PermissionAction.ASK
))

print(engine.check('bash', 'git status'))  # ASK
print(engine.check('bash', 'ls'))          # ASK (默认)
"
```

## 常见陷阱

### 陷阱 1: 规则顺序错误

```python
# 错误示例
engine.add_rule(PermissionRule(permission="bash", pattern="*", action=ALLOW))
engine.add_rule(PermissionRule(permission="bash", pattern="rm *", action=DENY))
# rm 命令还是会被允许！因为 "*" 先匹配

# 正确示例 - 特殊规则后添加
engine.add_rule(PermissionRule(permission="bash", pattern="rm *", action=DENY))
engine.add_rule(PermissionRule(permission="bash", pattern="*", action=ALLOW))
```

**问题**: 后添加的规则优先级更高
**解决**: 特殊规则后添加，或者使用更具体的模式

### 陷阱 2: 忘记处理 ASK

```python
# 错误示例
action = engine.check("bash", "rm -rf /")
if action == PermissionAction.ALLOW:
    execute()
# 忽略了 ASK 情况，操作被跳过
```

**问题**: ASK 情况未处理
**解决**: 必须处理所有三种情况

### 陷阱 3: 模式匹配语法错误

```python
# 错误示例
pattern = "*.env"  # 这是对的
pattern = "*env"   # 这会匹配 "myenv", "tenv" 等
pattern = "*.env*" # 这会匹配 ".env", "my.env.bak" 等
```

**问题**: fnmatch 语义和正则不同
**解决**: 记住 `*` 匹配任意字符，`?` 匹配单个字符
