"""
============================================================
GeneCode - 存储后端模块
============================================================

本模块提供会话持久化功能。

【模块职责】
    1. StorageBackend 抽象基类：定义存储接口
    2. FileStorage 实现：基于文件系统的存储
    3. 会话序列化：将 Session 对象序列化为 JSON

【设计模式】
    - 策略模式: 不同存储后端（文件、数据库等）
    - 仓储模式: 封装数据访问逻辑

【存储格式】
    JSON 格式，包含：
    - 会话元数据
    - 消息列表
    - 任务列表
    - 代理信息

【相关文件】
    - 会话: genecode/session/
    - 任务: genecode/core/todo/
"""

from abc import ABC, abstractmethod
from typing import Optional, List, Any, Dict
from pathlib import Path
from datetime import datetime
from pydantic import BaseModel, Field
import json
import logging
import asyncio

import aiofiles

from genecode.session import Session, Message
from genecode.core.todo import Task, get_todo_manager


# ============================================================
# 日志配置 (Logging)
# ============================================================

logger = logging.getLogger(__name__)


# ============================================================
# 存储后端抽象 (Storage Backend Abstract)
# ============================================================

class StorageBackend(ABC):
    """存储后端抽象基类

    【设计模式】策略模式 (Strategy Pattern)
        定义存储接口，不同实现提供不同的存储策略

    【接口方法】
        - save_session: 保存会话
        - load_session: 加载会话
        - delete_session: 删除会话
        - list_sessions: 列出所有会话
    """

    @abstractmethod
    async def save_session(self, session: Session) -> None:
        """保存会话

        Args:
            session: 会话对象

        Raises:
            Exception: 保存失败
        """
        pass

    @abstractmethod
    async def load_session(self, session_id: str) -> Optional[Session]:
        """加载会话

        Args:
            session_id: 会话 ID

        Returns:
            Session: 会话对象，不存在返回 None

        Raises:
            Exception: 加载失败
        """
        pass

    @abstractmethod
    async def delete_session(self, session_id: str) -> bool:
        """删除会话

        Args:
            session_id: 会话 ID

        Returns:
            bool: 是否删除成功
        """
        pass

    @abstractmethod
    async def list_sessions(self) -> List[str]:
        """列出所有会话 ID

        Returns:
            List[str]: 会话 ID 列表
        """
        pass


# ============================================================
# 文件存储实现 (File Storage Implementation)
# ============================================================

class FileStorage(StorageBackend):
    """文件存储实现

    【存储格式】JSON 文件

    【文件组织】
        {base_dir}/{session_id}.json

    【技术点】异步 I/O
        使用 aiofiles 进行异步文件操作

    使用示例:
        >>> storage = FileStorage("~/.genecode/sessions")
        >>> await storage.save_session(session)
        >>> session = await storage.load_session(session_id)
    """

    def __init__(self, base_dir: str):
        """初始化文件存储

        Args:
            base_dir: 存储目录路径

        Raises:
            ValueError: 目录无法创建
        """
        self.base_dir = Path(base_dir).expanduser()

        # 创建目录
        self.base_dir.mkdir(parents=True, exist_ok=True)

        logger.info(f"文件存储初始化: {self.base_dir}")

    def _get_session_path(self, session_id: str) -> Path:
        """获取会话文件路径

        Args:
            session_id: 会话 ID

        Returns:
            Path: 文件路径
        """
        return self.base_dir / f"{session_id}.json"

    def _serialize_session(self, session: Session) -> dict:
        """序列化会话

        【转换】将 Session 对象转换为可序列化的字典

        Args:
            session: 会话对象

        Returns:
            dict: 序列化后的字典
        """
        # 获取任务列表
        todo_manager = get_todo_manager()
        tasks = todo_manager.list_tasks(session.id)

        return {
            "id": session.id,
            "project_path": session.project_path,
            "agent_name": session.agent_name,
            "messages": [
                {
                    "id": m.id,
                    "role": m.role,
                    "content": m.content,
                    "created_at": m.created_at.isoformat(),
                    "metadata": m.metadata
                }
                for m in session.messages
            ],
            "tasks": [
                {
                    "id": t.id,
                    "subject": t.subject,
                    "description": t.description,
                    "active_form": t.active_form,
                    "status": t.status,
                    "owner": t.owner,
                    "blocks": t.blocks,
                    "blocked_by": t.blocked_by,
                    "created_at": t.created_at.isoformat(),
                    "updated_at": t.updated_at.isoformat()
                }
                for t in tasks
            ],
            "created_at": session.created_at.isoformat(),
            "updated_at": session.updated_at.isoformat()
        }

    def _deserialize_session(self, data: dict) -> Session:
        """反序列化会话

        【转换】将字典转换为 Session 对象

        Args:
            data: 序列化的字典

        Returns:
            Session: 会话对象
        """
        from pydantic import BaseModel, Field
        from typing import List

        # 创建消息对象
        messages = []
        for msg_data in data.get("messages", []):
            messages.append(Message(
                id=msg_data["id"],
                role=msg_data["role"],
                content=msg_data["content"],
                created_at=datetime.fromisoformat(msg_data["created_at"]),
                metadata=msg_data.get("metadata", {})
            ))

        # 创建会话对象
        session = Session(
            id=data["id"],
            project_path=data["project_path"],
            agent_name=data["agent_name"],
            messages=messages,
            created_at=datetime.fromisoformat(data["created_at"]),
            updated_at=datetime.fromisoformat(data["updated_at"])
        )

        # 恢复任务列表
        todo_manager = get_todo_manager()
        for task_data in data.get("tasks", []):
            task = Task(
                id=task_data["id"],
                subject=task_data["subject"],
                description=task_data["description"],
                active_form=task_data["active_form"],
                status=task_data["status"],
                owner=task_data.get("owner"),
                blocks=task_data.get("blocks", []),
                blocked_by=task_data.get("blocked_by", []),
                created_at=datetime.fromisoformat(task_data["created_at"]),
                updated_at=datetime.fromisoformat(task_data["updated_at"])
            )
            # 直接添加到管理器
            tasks = todo_manager._get_session_tasks(session.id)
            tasks.append(task)

        return session

    async def save_session(self, session: Session) -> None:
        """保存会话

        【技术点】异步文件写入
            使用 aiofiles.aresize 和 awrite

        Args:
            session: 会话对象

        Raises:
            Exception: 保存失败
        """
        path = self._get_session_path(session.id)

        try:
            # 序列化会话
            data = self._serialize_session(session)

            # 异步写入文件
            async with aiofiles.open(path, "w", encoding="utf-8") as f:
                await f.write(json.dumps(data, indent=2, ensure_ascii=False))

            logger.debug(f"会话已保存: {session.id}")

        except Exception as e:
            logger.error(f"保存会话失败 {session.id}: {e}")
            raise

    async def load_session(self, session_id: str) -> Optional[Session]:
        """加载会话

        Args:
            session_id: 会话 ID

        Returns:
            Session: 会话对象，不存在返回 None
        """
        path = self._get_session_path(session_id)

        if not path.exists():
            return None

        try:
            # 异步读取文件
            async with aiofiles.open(path, "r", encoding="utf-8") as f:
                content = await f.read()

            data = json.loads(content)
            session = self._deserialize_session(data)

            logger.debug(f"会话已加载: {session_id}")
            return session

        except Exception as e:
            logger.error(f"加载会话失败 {session_id}: {e}")
            return None

    async def delete_session(self, session_id: str) -> bool:
        """删除会话

        Args:
            session_id: 会话 ID

        Returns:
            bool: 是否删除成功
        """
        path = self._get_session_path(session_id)

        if not path.exists():
            return False

        try:
            # 异步删除文件
            await asyncio.to_thread(path.unlink)

            logger.info(f"会话已删除: {session_id}")
            return True

        except Exception as e:
            logger.error(f"删除会话失败 {session_id}: {e}")
            return False

    async def list_sessions(self) -> List[str]:
        """列出所有会话 ID

        Returns:
            List[str]: 会话 ID 列表
        """
        try:
            # 获取所有 JSON 文件
            files = await asyncio.to_thread(
                lambda: list(self.base_dir.glob("*.json"))
            )

            # 提取会话 ID
            session_ids = [
                f.stem for f in files
                if f.stem != ".gitkeep"
            ]

            return session_ids

        except Exception as e:
            logger.error(f"列出会话失败: {e}")
            return []


# ============================================================
# 全局存储后端 (Global Storage Backend)
# ============================================================

_backend: Optional[StorageBackend] = None


def get_storage_backend() -> Optional[StorageBackend]:
    """获取全局存储后端

    Returns:
        StorageBackend: 存储后端实例，未初始化返回 None
    """
    global _backend
    return _backend


def init_storage_backend(backend: StorageBackend) -> None:
    """初始化存储后端

    Args:
        backend: 存储后端实例
    """
    global _backend
    _backend = backend
    logger.info(f"存储后端已初始化: {type(backend).__name__}")


def init_file_storage(base_dir: str) -> None:
    """初始化文件存储后端

    【便捷方法】创建并初始化 FileStorage

    Args:
        base_dir: 存储目录路径
    """
    init_storage_backend(FileStorage(base_dir))


# ============================================================
# 自动保存功能 (Auto-save)
# ============================================================

async def auto_save_session(session: Session) -> None:
    """自动保存会话

    【功能】如果存储后端已初始化，自动保存会话

    Args:
        session: 会话对象
    """
    backend = get_storage_backend()
    if backend:
        try:
            await backend.save_session(session)
        except Exception as e:
            logger.warning(f"自动保存会话失败 {session.id}: {e}")
