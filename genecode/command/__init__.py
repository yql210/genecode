"""命令系统模块"""

from __future__ import annotations
from typing import Any, Callable, Dict, List, Optional
from pydantic import BaseModel


class Command(BaseModel):
    """命令定义"""

    name: str
    description: str
    template: str
    agent: str
    subtask: bool = False


class CommandRegistry:
    """命令注册表"""

    def __init__(self):
        self.commands: Dict[str, Command] = {}

    def load_from_config(self, config: dict) -> None:
        for name, cmd_config in config.get("commands", {}).items():
            self.commands[name] = Command(name=name, **cmd_config)

    def get_command(self, name: str) -> Optional[Command]:
        return self.commands.get(name)

    def list_commands(self) -> List[Command]:
        return list(self.commands.values())


class CommandExecutor:
    """命令执行器"""

    def __init__(self, registry: CommandRegistry):
        self.registry = registry

    async def execute(self, command_name: str, arguments: Optional[str] = None) -> str:
        command = self.registry.get_command(command_name)
        if not command:
            raise ValueError(f"Command not found: {command_name}")
        return f"执行命令: {command_name} 参数: {arguments}"


__all__ = ["CommandRegistry", "CommandExecutor", "Command"]
