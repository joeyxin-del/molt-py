# Molt-Py

> A personal AI assistant framework (Python implementation inspired by OpenClaw)

<p align="center">
    <img src="https://img.shields.io/badge/python-3.11+-blue.svg" alt="Python">
    <img src="https://img.shields.io/badge/version-0.1.0-green.svg" alt="Version">
</p>

Molt-Py 是 [OpenClaw](https://github.com/openclaw/openclaw) 的 Python 简化实现，提供了多 Agent 协作、个人 AI 助手框架的核心功能。

## 特性

- 🏗️ **Gateway 控制平面** - WebSocket 统一管理会话、工具、消息
- 🤖 **多 Agent 支持** - 子 Agent 生成、会话隔离、消息传递
- 🔧 **工具系统** - 可扩展的工具注册与执行
- 💬 **消息通道** - 消息路由与交付
- 📦 **会话管理** - 历史记录、上下文管理
- 🔒 **沙箱隔离** - 子 Agent 默认沙箱模式

## 快速开始

### 安装

```bash
cd E:\002project\014moltbot\molt-py
uv sync
```

### 配置 API Keys

#### 方法 1: 使用 .env 文件（推荐）

1. **复制配置文件**：
```bash
# Windows PowerShell
Copy-Item .env.example .env

# Linux/Mac
cp .env.example .env
```

2. **编辑 .env 文件**，填入你的 API Key：

```bash
# 使用文本编辑器打开 .env 文件
notepad .env  # Windows
# 或
code .env     # VS Code
```

在 `.env` 文件中填入你的 API Key：

```env
# Anthropic Claude API Key
# 获取地址: https://console.anthropic.com/
ANTHROPIC_API_KEY=sk-ant-api03-xxxxxxxxxxxxx

# OpenAI GPT API Key
# 获取地址: https://platform.openai.com/api-keys
OPENAI_API_KEY=sk-xxxxxxxxxxxxx
```

**注意**：
- 至少需要配置一个 API Key（Anthropic 或 OpenAI）
- 如果不配置任何 API Key，将使用模拟模式（功能受限）
- `.env` 文件已添加到 `.gitignore`，不会被提交到版本控制

#### 方法 2: 使用环境变量

你也可以直接在系统环境变量中设置：

```bash
# Windows PowerShell
$env:ANTHROPIC_API_KEY="sk-ant-api03-xxxxxxxxxxxxx"
$env:OPENAI_API_KEY="sk-xxxxxxxxxxxxx"

# Linux/Mac
export ANTHROPIC_API_KEY="sk-ant-api03-xxxxxxxxxxxxx"
export OPENAI_API_KEY="sk-xxxxxxxxxxxxx"
```

#### 获取 API Key

- **Anthropic Claude**: 访问 https://console.anthropic.com/ 注册并获取 API Key
- **OpenAI GPT**: 访问 https://platform.openai.com/api-keys 注册并获取 API Key

### 运行 Gateway

在一个终端中启动 Gateway：

```bash
# 仅启动 Gateway（WebSocket 服务器）
uv run molt-py gateway --port 18789

# 启动 Gateway + Web UI（推荐）
uv run molt-py gateway --port 18789 --web --web-port 8080
```

启动 Web UI 后，在浏览器中访问 `http://127.0.0.1:8080` 即可使用图形界面。

### 交互模式

在另一个终端中运行交互模式：

```bash
uv run molt-py agent --interactive
```

### 发送单次消息

```bash
uv run molt-py agent --message "Hello, agent!"
```

### 查看会话

```bash
uv run molt-py sessions list
```

### 查看可用工具

```bash
uv run molt-py tools
```

## 架构设计

```
┌─────────────────────────────────────────┐
│              Molt-Py Gateway            │
│         WebSocket Control Plane         │
│            ws://127.0.0.1:18789         │
└──────────────────┬──────────────────────┘
                   │
    ┌──────────────┼──────────────┐
    ▼              ▼              ▼
┌────────┐   ┌──────────┐   ┌────────┐
│  CLI   │   │  Web UI  │   │  Apps  │
└────────┘   └──────────┘   └────────┘
```

### 核心组件

| 模块 | 文件 | 职责 |
|------|------|------|
| **Gateway** | `gateway.py` | WebSocket 服务器、消息路由 |
| **Session** | `session.py` | 会话管理、消息历史 |
| **Tools** | `tools.py` | 工具系统、工具执行器 |
| **Types** | `types.py` | 类型定义、数据模型 |
| **CLI** | `cli.py` | 命令行界面 |

## 工具

内置工具：

| 工具 | 描述 |
|------|------|
| `read` | 读取文件 |
| `write` | 写入文件 |
| `edit` | 编辑文件 |
| `exec` | 执行命令 |
| `sessions_list` | 列出会话 |
| `sessions_history` | 获取会话历史 |
| `sessions_send` | 发送消息给会话 |
| `sessions_spawn` | 生成子会话 |
| `web_search` | 搜索 Web |
| `web_fetch` | 获取网页内容 |

## 多 Agent 通信

```python
import asyncio
from moltpy import get_session_manager, SessionKind

async def multi_agent_demo():
    manager = get_session_manager()
    
    # 创建主会话
    main_session = manager.create_session(SessionKind.MAIN)
    
    # 生成子会话
    subagent = manager.spawn_subagent(
        task="分析代码库结构",
        model="claude-opus-4-5",
    )
    
    # 发送消息
    manager.send_to_session(subagent.key, "请分析这个项目")
    
    # 获取历史
    history = manager.get_session_history(subagent.key)
    print(history)
```

## 配置

```json
{
  "agents": {
    "defaults": {
      "model": "anthropic/claude-opus-4-5",
      "workspace": "./workspace",
      "sandboxed": false
    }
  }
}
```

## API 参考

### Gateway 方法

| 方法 | 描述 |
|------|------|
| `sessions.list` | 列出所有会话 |
| `sessions.spawn` | 生成子会话 |
| `sessions.send` | 发送消息给会话 |
| `sessions.history` | 获取会话历史 |
| `agent.run` | 运行消息并获取响应 |
| `tools.list` | 列出可用工具 |
| `tools.call` | 调用工具 |

### Session 属性

| 属性 | 描述 |
|------|------|
| `key` | 会话密钥 |
| `kind` | 会话类型 (main/subagent) |
| `model` | 使用的模型 |
| `workspace` | 工作目录 |
| `messages` | 消息历史 |

## 与 OpenClaw 的对比

| 特性 | OpenClaw | Molt-Py |
|------|----------|---------|
| 语言 | TypeScript | Python |
| 消息通道 | 15+ | 基础实现 |
| 节点支持 | macOS/iOS/Android | 简化 |
| Canvas | 完整实现 | 基础 |
| Voice Wake | 支持 | 暂未实现 |

## Roadmap

- [x] 集成真实 LLM API (Anthropic/OpenAI)
- [ ] 更多消息通道支持
- [ ] 节点设备支持
- [ ] Canvas 渲染
- [ ] 工具沙箱增强
- [ ] 测试用例
- [ ] 配置文件支持
- [ ] 更多内置工具

## 参考

- [OpenClaw](https://github.com/openclaw/openclaw)
- [OpenClaw Docs](https://docs.openclaw.ai)
- [DeepWiki](https://deepwiki.com/openclaw/openclaw)

## License

MIT
