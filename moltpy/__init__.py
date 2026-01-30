"""
Molt-Py

A personal AI assistant framework (Python implementation inspired by OpenClaw)

参考:
- https://github.com/openclaw/openclaw
- https://docs.openclaw.ai
"""

__version__ = "0.1.0"

from .types import (
    Message, MessageRole,
    SessionInfo, SessionStatus, SessionKind,
    ToolDefinition, ToolResult, ToolCallRequest,
    GatewayConfig, AgentConfig,
    SpawnConfig,
    InboundMessage, OutboundMessage,
)

from .session import Session, SessionManager, get_session_manager
from .tools import ToolExecutor, create_default_executor
from .gateway import Gateway, run_gateway
from .llm import get_llm_client, LLMClient
from .web import WebServer, run_web_server
from .cli import main

__all__ = [
    # 版本
    "__version__",
    
    # 类型
    "Message", "MessageRole",
    "SessionInfo", "SessionStatus", "SessionKind",
    "ToolDefinition", "ToolResult", "ToolCallRequest",
    "GatewayConfig", "AgentConfig",
    "SpawnConfig",
    "InboundMessage", "OutboundMessage",
    
    # 核心
    "Session", "SessionManager", "get_session_manager",
    "ToolExecutor", "create_default_executor",
    "Gateway", "run_gateway",
    "LLMClient", "get_llm_client",
    "WebServer", "run_web_server",
    
    # CLI
    "main",
]
