"""
============================================================
GeneCode - FastAPI 主应用
============================================================

【设计模式】
    - 单例模式: FastAPI 应用实例
    - 工厂模式: create_app() 函数

【相关文件】
    - 路由: genecode/server/routes/
    - WebSocket: genecode/server/websocket.py
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from typing import Dict, Any
import logging

from genecode.config import get_config
from genecode.server.routes import sessions, todos, acp
from genecode.server.websocket import websocket_endpoint


# ============================================================
# 日志配置 (Logging Configuration)
# ============================================================

logger = logging.getLogger(__name__)


# ============================================================
# 应用生命周期管理 (Lifespan Management)
# ============================================================

@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理

    【技术点】asynccontextmanager - 异步上下文管理器
        在应用启动时初始化资源，关闭时清理资源

    启动时执行:
        1. 加载配置
        2. 初始化存储后端
        3. 验证 LLM 连接

    关闭时执行:
        1. 保存所有会话
        2. 关闭连接
    """
    # 启动
    logger.info("GeneCode 服务器启动中...")
    config = get_config()

    # 初始化存储（如果有配置）
    # storage = get_storage_backend()

    logger.info(f"运行模式: {config.environment}")
    logger.info(f"模型: {config.model}")
    logger.info("GeneCode 服务器已启动")

    yield

    # 关闭
    logger.info("GeneCode 服务器关闭中...")
    # 清理资源
    logger.info("GeneCode 服务器已关闭")


# ============================================================
# 应用工厂 (App Factory)
# ============================================================

def create_app() -> FastAPI:
    """创建 FastAPI 应用

    【设计模式】工厂模式 (Factory Pattern)
        封装应用创建逻辑，便于测试和配置

    Returns:
        FastAPI: 应用实例
    """
    # 获取配置
    config = get_config()

    # 创建应用
    app = FastAPI(
        title="GeneCode API",
        description="企业级 AI 编程代理平台",
        version="0.2.0",
        lifespan=lifespan,
    )

    # 配置 CORS
    _setup_cors(app, config)

    # 注册路由
    _register_routes(app)

    # 注册 WebSocket
    _register_websocket(app)

    return app


def _setup_cors(app: FastAPI, config: Any) -> None:
    """配置 CORS

    【技术点】CORS (跨域资源共享)
        允许 Web 前端从不同域名访问 API

    Args:
        app: FastAPI 应用
        config: 配置对象
    """
    # 从配置获取允许的源
    cors_origins = getattr(config, "cors_origins", None)
    if cors_origins is None:
        cors_origins = ["http://localhost:3000", "http://localhost:8000"]

    app.add_middleware(
        CORSMiddleware,
        allow_origins=cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    logger.info(f"CORS 允许的源: {cors_origins}")


def _register_routes(app: FastAPI) -> None:
    """注册路由

    【技术点】API 路由分组
        将相关端点组织在一起，便于维护

    Args:
        app: FastAPI 应用
    """
    # 会话管理路由
    app.include_router(
        sessions.router,
        prefix="/api/sessions",
        tags=["sessions"]
    )

    # 任务管理路由 (嵌套在会话路由下)
    app.include_router(
        todos.router,
        prefix="/api/sessions",
        tags=["todos"]
    )

    # ACP 协议路由
    app.include_router(
        acp.router,
        tags=["acp"]
    )


def _register_websocket(app: FastAPI) -> None:
    """注册 WebSocket 端点

    【技术点】WebSocket 路由
        提供 /ws/{session_id} 端点进行实时通信

    Args:
        app: FastAPI 应用
    """
    from fastapi import WebSocket

    @app.websocket("/ws/{session_id}")
    async def websocket_route(
        websocket: WebSocket,
        session_id: str
    ):
        """WebSocket 端点

        【用途】实时消息流和工具调用通知

        Args:
            websocket: WebSocket 连接
            session_id: 会话 ID
        """
        await websocket_endpoint(websocket, session_id)

    # 根路由
    @app.get("/")
    async def root() -> Dict[str, Any]:
        """根端点

        Returns:
            API 信息
        """
        return {
            "name": "GeneCode API",
            "version": "0.2.0",
            "description": "企业级 AI 编程代理平台",
            "docs": "/docs"
        }

    @app.get("/health")
    async def health() -> Dict[str, str]:
        """健康检查端点

        Returns:
            健康状态
        """
        return {"status": "healthy"}


# ============================================================
# 创建应用实例 (Create App Instance)
# ============================================================

# 全局应用实例
app = create_app()


# ============================================================
# 主入口 (Main Entry Point)
# ============================================================

def main():
    """主入口函数

    用于直接运行服务器:
        python -m genecode.server.main
    """
    import uvicorn

    config = get_config()

    # 从配置获取服务器设置
    host = getattr(config, "server_host", "0.0.0.0")
    port = getattr(config, "server_port", 8000)

    uvicorn.run(
        "genecode.server.main:app",
        host=host,
        port=port,
        reload=True,
        log_level="info"
    )


if __name__ == "__main__":
    main()
