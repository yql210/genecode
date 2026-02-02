# Phase 3: ACP 协议实现设计

**日期**: 2025-02-01
**状态**: 设计已完成，待实现
**目标**: 实现标准化的客户端-代理通信协议

---

## 设计概述

基于"完整实现"和"功能对等"策略，Phase 3 将实现完整的 ACP 协议支持，使 GeneCode 与 OpenCode 在功能上对等，但格式可以根据自身特点调整。

---

## 目录结构

```
genecode/genecode/acp/
├── __init__.py          # ACP 模块导出
├── types.py             # ACP 类型定义（请求/响应模型）
├── session.py           # ACP 会话状态管理
├── agent.py             # ACP Agent 接口实现
├── events.py            # 事件映射和处理器
└── adapter.py           # 工具适配器（类型转换）
```

---

## 架构分层

```
┌─────────────────────────────────────────────────────────────────┐
│                        ACP 协议层                               │
│  ┌─────────────────┬─────────────────┬─────────────────────┐   │
│  │   REST API      │   WebSocket     │   Agent 接口        │   │
│  │   /acp/*        │   事件          │   ACPAgent          │   │
│  └─────────────────┴─────────────────┴─────────────────────┘   │
└─────────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────────┐
│                        ACP 核心层                               │
│  ┌─────────────────┬─────────────────┬─────────────────────┐   │
│  │   会话管理      │   事件映射      │   工具适配器        │   │
│  │   ACPSessionMgr │   EventHandler  │   ToolAdapter       │   │
│  └─────────────────┴─────────────────┴─────────────────────┘   │
└─────────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────────┐
│                      GeneCode 核心层                            │
│  SessionManager │ Agent │ EventBus │ ToolRegistry │ Storage    │
└─────────────────────────────────────────────────────────────────┘
```

---

## Sprint 计划

### Sprint 1: 类型定义 (acp/types.py)
- [ ] ACP 请求/响应模型
- [ ] 会话状态类型
- [ ] 工具类型映射
- [ ] 事件类型枚举

### Sprint 2: 会话管理 (acp/session.py)
- [ ] ACPSession 装饰器
- [ ] ACPSessionManager
- [ ] 会话创建/加载
- [ ] 模型/模式设置

### Sprint 3: Agent 实现 (acp/agent.py)
- [ ] ACPAgent 抽象接口
- [ ] GeneCodeACPAgent 实现
- [ ] 能力查询方法
- [ ] 流式 prompt 处理

### Sprint 4: 事件映射 (acp/events.py)
- [ ] 事件映射表
- [ ] ACPEventHandler
- [ ] ACPEventPublisher
- [ ] WebSocket 集成

### Sprint 5: 工具适配器 (acp/adapter.py)
- [ ] ACPToolAdapter
- [ ] 工具格式转换
- [ ] get_acp_tools()

### Sprint 6: REST API (server/routes/acp.py)
- [ ] /acp/initialize 端点
- [ ] /acp/sessions 端点
- [ ] /acp/sessions/{id}/prompt 端点
- [ ] /acp/tools 端点
- [ ] 集成到主应用

---

## API 端点

| 方法 | 路径 | 用途 |
|------|------|------|
| POST | `/acp/initialize` | 初始化 ACP 连接 |
| POST | `/acp/sessions` | 创建新会话 |
| GET | `/acp/sessions/{id}` | 获取会话状态 |
| PUT | `/acp/sessions/{id}/model` | 设置会话模型 |
| PUT | `/acp/sessions/{id}/mode` | 设置会话模式 |
| POST | `/acp/sessions/{id}/prompt` | 发送提示 |
| POST | `/acp/sessions/{id}/cancel` | 取消操作 |
| GET | `/acp/tools` | 获取工具列表 |

---

## 验收标准

- [ ] ACP Agent 接口完整实现
- [ ] 会话管理正常工作
- [ ] 事件正确映射和转换
- [ ] REST API 符合 ACP 规范
- [ ] 与 OpenCode 客户端功能对等
- [ ] 所有代码符合教培标准

---

## 依赖

- Phase 2 服务器与多代理已完成
- FastAPI 服务器已就绪
- WebSocket 连接管理已实现
- 事件总线已就绪

---

**下一步**: 准备实施计划
