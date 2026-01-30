"""
Molt-Py 核心类型定义

参考 OpenClaw 架构设计
"""

from typing import Any, Dict, List, Optional, Union
from pydantic import BaseModel, Field
from enum import Enum
import uuid
import time


# ============ 消息类型 ============

class MessageRole(str, Enum):
    USER = "user"
    ASSISTANT = "assistant"
    TOOL = "tool"
    SYSTEM = "system"


class Message(BaseModel):
    """消息模型"""
    role: MessageRole
    content: str
    tool_calls: Optional[List["ToolCall"]] = None
    tool_call_id: Optional[str] = None
    timestamp: float = Field(default_factory=time.time)
    
    model_config = {
        "populate_by_name": True,
    }


class ToolCall(BaseModel):
    """工具调用"""
    id: str = Field(default_factory=lambda: f"call_{uuid.uuid4().hex[:8]}")
    type: str = "function"
    function: "FunctionCall"


class FunctionCall(BaseModel):
    """函数调用"""
    name: str
    arguments: str  # JSON 字符串


# ============ 会话类型 ============

class SessionKind(str, Enum):
    MAIN = "main"
    SUBAGENT = "subagent"


class SessionStatus(str, Enum):
    ACTIVE = "active"
    IDLE = "idle"
    COMPLETED = "completed"


class SessionInfo(BaseModel):
    """会话信息"""
    key: str
    kind: SessionKind
    label: Optional[str] = None
    model: str
    status: SessionStatus
    created_at: float = Field(default_factory=time.time)
    last_active: float = Field(default_factory=time.time)
    workspace: Optional[str] = None
    agent_id: Optional[str] = None
    
    model_config = {
        "populate_by_name": True,
    }


# ============ 工具类型 ============

class ToolResult(BaseModel):
    """工具调用结果"""
    tool_call_id: str
    tool_name: str
    success: bool
    content: str
    error: Optional[str] = None
    
    model_config = {
        "populate_by_name": True,
    }


class ToolCallRequest(BaseModel):
    """工具调用请求"""
    session_key: str
    tool_name: str
    arguments: Dict[str, Any]


# ============ 工具定义 ============

class ToolParameter(BaseModel):
    """工具参数定义"""
    type: str = "string"
    description: Optional[str] = None
    enum_values: Optional[List[str]] = None
    required: bool = False


class ToolDefinition(BaseModel):
    """工具定义"""
    name: str
    description: str
    parameters: Dict[str, ToolParameter]
    
    model_config = {
        "populate_by_name": True,
    }


# ============ 消息通道 ============

class ChannelType(str, Enum):
    WHATSAPP = "whatsapp"
    TELEGRAM = "telegram"
    SLACK = "slack"
    DISCORD = "discord"
    WEBCHAT = "webchat"
    SIGNAL = "signal"
    IMESSAGE = "imessage"


class InboundMessage(BaseModel):
    """入站消息"""
    channel: ChannelType
    from_id: str
    to_id: str
    content: str
    timestamp: float = Field(default_factory=time.time)
    thread_id: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None
    
    model_config = {
        "populate_by_name": True,
    }


class OutboundMessage(BaseModel):
    """出站消息"""
    channel: ChannelType
    to_id: str
    content: str
    reply_to: Optional[str] = None
    thread_id: Optional[str] = None
    
    model_config = {
        "populate_by_name": True,
    }


# ============ Gateway 配置 ============

class GatewayConfig(BaseModel):
    """Gateway 配置"""
    host: str = "127.0.0.1"
    port: int = 18789
    verbose: bool = False
    
    model_config = {
        "populate_by_name": True,
    }


# ============ Agent 配置 ============

class AgentConfig(BaseModel):
    """Agent 配置"""
    model: str = "anthropic/claude-opus-4-5"
    workspace: str = "./workspace"
    sandboxed: bool = False
    thinking_level: str = "medium"
    
    model_config = {
        "populate_by_name": True,
    }


# ============ 会话生成配置 ============

class SpawnConfig(BaseModel):
    """子会话生成配置"""
    task: str
    agent_id: Optional[str] = None
    model: Optional[str] = None
    cleanup: str = "delete"  # "delete" | "keep"
    timeout_seconds: Optional[int] = None
    thinking: str = "medium"
    
    model_config = {
        "populate_by_name": True,
    }


# ============ 工具策略 ============

class ToolPolicy(BaseModel):
    """工具策略"""
    allowlist: List[str] = []
    denylist: List[str] = []
    sandboxed_tools: List[str] = []
    
    model_config = {
        "populate_by_name": True,
    }


# 更新 forward reference
Message.model_rebuild()
ToolCall.model_rebuild()
