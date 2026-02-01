"""
============================================================
GeneCode - FastAPI 服务器模块
============================================================

本模块提供 Web 服务和 WebSocket 通信功能。

【模块职责】
    1. FastAPI 应用和路由
    2. WebSocket 连接管理
    3. REST API 端点
    4. 会话管理接口

【设计模式】
    - MVC 模式: 路由作为控制器，模型作为数据层
    - 依赖注入: 通过 FastAPI 的 Depends 系统

【相关文件】
    - 主应用: genecode/server/main.py
    - WebSocket: genecode/server/websocket.py
    - 路由: genecode/server/routes/
"""
