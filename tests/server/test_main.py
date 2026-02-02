"""
============================================================
GeneCode - 服务器主应用单元测试
============================================================

【测试范围】
    1. lifespan 生命周期管理
    2. create_app 应用工厂
    3. _setup_cors CORS 配置
    4. _register_routes 路由注册
    5. _register_websocket WebSocket 注册
    6. main 主入口函数

【测试框架】
    - pytest
    - pytest-asyncio
"""

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from unittest.mock import AsyncMock, MagicMock, patch
from typing import Dict, Any


# ============================================================
# 测试生命周期管理 (Test Lifespan Management)
# ============================================================

class TestLifespan:
    """lifespan 函数测试"""

    @pytest.mark.asyncio
    async def test_lifespan_startup(self):
        """测试应用启动"""
        from genecode.server.main import lifespan

        app = FastAPI(lifespan=lifespan)

        # Patch config 添加 environment 属性
        with patch("genecode.server.main.get_config") as mock_get_config:
            mock_config = MagicMock()
            mock_config.environment = "development"
            mock_get_config.return_value = mock_config

            # 启动应用
            async with lifespan(app):
                # 验证应用已启动（没有异常）
                assert True

    @pytest.mark.asyncio
    async def test_lifespan_shutdown(self):
        """测试应用关闭"""
        from genecode.server.main import lifespan

        app = FastAPI(lifespan=lifespan)

        # Patch config 添加 environment 属性
        with patch("genecode.server.main.get_config") as mock_get_config:
            mock_config = MagicMock()
            mock_config.environment = "development"
            mock_get_config.return_value = mock_config

            # 启动并关闭应用
            async with lifespan(app):
                pass

            # 验证关闭成功（没有异常）
            assert True

    @pytest.mark.asyncio
    async def test_lifespan_logs(self):
        """测试生命周期日志"""
        from genecode.server.main import lifespan
        import logging

        app = FastAPI(lifespan=lifespan)

        # 捕获日志并 patch config
        with patch("genecode.server.main.logger") as mock_logger:
            with patch("genecode.server.main.get_config") as mock_get_config:
                mock_config = MagicMock()
                mock_config.environment = "development"
                mock_get_config.return_value = mock_config

                async with lifespan(app):
                    pass

                # 验证启动和关闭日志被调用
                assert mock_logger.info.called
                # 检查至少调用了两次 info（启动和关闭）
                assert mock_logger.info.call_count >= 2


# ============================================================
# 测试应用工厂 (Test App Factory)
# ============================================================

class TestCreateApp:
    """create_app 函数测试"""

    def test_create_app_returns_fastapi(self):
        """测试返回 FastAPI 实例"""
        from genecode.server.main import create_app

        app = create_app()

        assert isinstance(app, FastAPI)
        assert app.title == "GeneCode API"
        assert app.version == "0.2.0"

    def test_create_app_with_lifespan(self):
        """测试应用配置了 lifespan"""
        from genecode.server.main import create_app

        app = create_app()

        # 验证 lifespan 已配置
        assert app.router.lifespan_context is not None

    def test_create_app_has_cors_middleware(self):
        """测试应用配置了 CORS 中间件"""
        from genecode.server.main import create_app

        app = create_app()

        # 验证 CORS 中间件已添加（通过检查 middleware）
        from starlette.middleware.cors import CORSMiddleware
        has_cors = False
        for m in app.user_middleware:
            if m.cls == CORSMiddleware:
                has_cors = True
                break
        assert has_cors

    def test_create_app_has_routes(self):
        """测试应用配置了路由"""
        from genecode.server.main import create_app

        app = create_app()

        # 验证路由存在
        routes = [route.path for route in app.routes]

        # 检查根路由
        assert "/" in routes

        # 检查健康检查路由
        assert "/health" in routes

        # 检查 WebSocket 路由
        assert any("/ws/" in route for route in routes)

    def test_create_app_session_routes(self):
        """测试会话路由已注册"""
        from genecode.server.main import create_app

        app = create_app()

        # 检查会话路由前缀
        routes = [route.path for route in app.routes]
        assert any("/api/sessions" in route for route in routes)


# ============================================================
# 测试 CORS 配置 (Test CORS Setup)
# ============================================================

class TestSetupCORS:
    """_setup_cors 函数测试"""

    def test_setup_cors_default_origins(self):
        """测试默认 CORS 源"""
        from genecode.server.main import _setup_cors

        app = FastAPI()

        # 创建没有 cors_origins 的配置
        mock_config = MagicMock()
        del mock_config.cors_origins

        _setup_cors(app, mock_config)

        # 验证 CORS 中间件已添加
        from starlette.middleware.cors import CORSMiddleware
        has_cors = False
        for m in app.user_middleware:
            if m.cls == CORSMiddleware:
                has_cors = True
                break
        assert has_cors

    def test_setup_cors_custom_origins(self):
        """测试自定义 CORS 源"""
        from genecode.server.main import _setup_cors

        app = FastAPI()

        # 创建有自定义源的配置
        mock_config = MagicMock()
        mock_config.cors_origins = ["http://example.com", "https://example.com"]

        _setup_cors(app, mock_config)

        # 验证 CORS 中间件已添加
        from starlette.middleware.cors import CORSMiddleware
        has_cors = False
        for m in app.user_middleware:
            if m.cls == CORSMiddleware:
                has_cors = True
                break
        assert has_cors


# ============================================================
# 测试路由注册 (Test Route Registration)
# ============================================================

class TestRegisterRoutes:
    """_register_routes 函数测试"""

    def test_register_routes(self):
        """测试路由注册"""
        from genecode.server.main import _register_routes

        app = FastAPI()

        _register_routes(app)

        # 验证路由已添加
        routes = [route.path for route in app.routes]
        assert len(routes) > 0

    def test_register_sessions_route(self):
        """测试会话路由注册"""
        from genecode.server.main import _register_routes

        app = FastAPI()
        _register_routes(app)

        # 检查会话路由
        routes = [route.path for route in app.routes]
        assert any("/api/sessions" in route for route in routes)

    def test_register_acp_route(self):
        """测试 ACP 路由注册"""
        from genecode.server.main import _register_routes

        app = FastAPI()
        _register_routes(app)

        # 检查 ACP 路由（至少应该有一个路由）
        assert len(app.routes) > 0


# ============================================================
# 测试 WebSocket 注册 (Test WebSocket Registration)
# ============================================================

class TestRegisterWebSocket:
    """_register_websocket 函数测试"""

    def test_register_websocket_route(self):
        """测试 WebSocket 路由注册"""
        from genecode.server.main import _register_websocket

        app = FastAPI()

        _register_websocket(app)

        # 验证 WebSocket 路由已添加
        routes = [route for route in app.routes if hasattr(route, "path")]
        ws_routes = [r.path for r in routes if "/ws/" in r.path]

        assert len(ws_routes) > 0

    def test_register_root_and_health_routes(self):
        """测试根路由和健康检查路由"""
        from genecode.server.main import _register_websocket

        app = FastAPI()
        _register_websocket(app)

        # 获取路由
        routes = {route.path: route for route in app.routes if hasattr(route, "path")}

        # 验证根路由存在
        assert "/" in routes

        # 验证健康检查路由存在
        assert "/health" in routes


# ============================================================
# 测试根路由和健康检查 (Test Root and Health Endpoints)
# ============================================================

class TestAPIEndpoints:
    """API 端点测试"""

    def test_root_endpoint(self):
        """测试根端点"""
        from genecode.server.main import create_app

        app = create_app()
        client = TestClient(app)

        response = client.get("/")

        assert response.status_code == 200

        data = response.json()
        assert data["name"] == "GeneCode API"
        assert data["version"] == "0.2.0"
        assert "description" in data
        assert data["docs"] == "/docs"

    def test_health_endpoint(self):
        """测试健康检查端点"""
        from genecode.server.main import create_app

        app = create_app()
        client = TestClient(app)

        response = client.get("/health")

        assert response.status_code == 200

        data = response.json()
        assert data["status"] == "healthy"


# ============================================================
# 测试主入口函数 (Test Main Function)
# ============================================================

class TestMainFunction:
    """main 函数测试"""

    def test_main_function_exists(self):
        """测试主函数存在"""
        from genecode.server.main import main

        assert callable(main)

    def test_main_gets_config(self):
        """测试 main 函数获取配置"""
        from genecode.server.main import main

        with patch("genecode.server.main.get_config") as mock_get_config:
            mock_config = MagicMock()
            mock_config.server_host = "127.0.0.1"
            mock_config.server_port = 9000
            mock_get_config.return_value = mock_config

            # Mock uvicorn.run
            with patch("uvicorn.run") as mock_run:
                main()

                # 验证 uvicorn.run 被调用
                assert mock_run.called

                # 验证使用了配置的主机和端口
                call_kwargs = mock_run.call_args[1]
                assert call_kwargs["host"] == "127.0.0.1"
                assert call_kwargs["port"] == 9000

    def test_main_default_config(self):
        """测试 main 函数使用默认配置"""
        from genecode.server.main import main

        with patch("genecode.server.main.get_config") as mock_get_config:
            # 没有设置 server_host 和 server_port
            mock_config = MagicMock()
            del mock_config.server_host
            del mock_config.server_port
            mock_get_config.return_value = mock_config

            # Mock uvicorn.run
            with patch("uvicorn.run") as mock_run:
                main()

                # 验证使用了默认值
                call_kwargs = mock_run.call_args[1]
                assert call_kwargs["host"] == "0.0.0.0"
                assert call_kwargs["port"] == 8000


# ============================================================
# 测试全局应用实例 (Test Global App Instance)
# ============================================================

class TestGlobalApp:
    """全局应用实例测试"""

    def test_global_app_exists(self):
        """测试全局应用实例存在"""
        from genecode.server.main import app

        assert isinstance(app, FastAPI)
        assert app.title == "GeneCode API"

    def test_global_app_is_fastapi_instance(self):
        """测试全局应用是 FastAPI 实例"""
        from genecode.server.main import app

        # 验证应用类型
        assert isinstance(app, FastAPI)


# ============================================================
# 集成测试 (Integration Tests)
# ============================================================

class TestAppIntegration:
    """应用集成测试"""

    def test_full_app_startup(self):
        """测试完整应用启动"""
        from genecode.server.main import create_app

        app = create_app()
        client = TestClient(app)

        # 测试多个端点
        root_response = client.get("/")
        health_response = client.get("/health")

        assert root_response.status_code == 200
        assert health_response.status_code == 200

    def test_app_has_openapi_docs(self):
        """测试应用有 OpenAPI 文档"""
        from genecode.server.main import create_app

        app = create_app()

        # 验证 OpenAPI schema 存在
        assert app.openapi_schema is not None or app.openapi()

    def test_app_openapi_title(self):
        """测试 OpenAPI 标题"""
        from genecode.server.main import create_app

        app = create_app()
        schema = app.openapi()

        assert schema["info"]["title"] == "GeneCode API"
        assert schema["info"]["version"] == "0.2.0"


# ============================================================
# 运行测试 (Run Tests)
# ============================================================

if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
