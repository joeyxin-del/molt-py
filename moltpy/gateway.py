"""
Molt-Py Gateway WebSocket 服务器

参考 OpenClaw 的 Gateway 设计
"""

import asyncio
import json
import logging
import time
from typing import Any, Dict, List, Optional, Set
from datetime import datetime

from .session import get_session_manager, SessionManager, Session
from .types import (
    Message, MessageRole, SessionKind, SessionStatus,
    InboundMessage, OutboundMessage,
    GatewayConfig, AgentConfig,
    ToolResult,
)
from .tools import ToolExecutor
from .llm import get_llm_client

logger = logging.getLogger(__name__)


class Gateway:
    """
    Gateway WebSocket 服务器
    
    提供统一的控制平面，管理会话、工具、消息通道
    """
    
    def __init__(self, config: Optional[GatewayConfig] = None):
        self.config = config or GatewayConfig()
        self.host = self.config.host
        self.port = self.config.port
        self.verbose = self.config.verbose
        
        self._clients: Set[Any] = set()
        self._running = False
        
        # 会话管理器
        self.session_manager = get_session_manager()
        
        # LLM 客户端
        self.llm_client = get_llm_client()
    
    async def start(self):
        """启动 Gateway"""
        import websockets
        
        self._running = True
        logger.info(f"Starting Gateway on {self.host}:{self.port}")
        
        # 包装 handler 以兼容不同版本的 websockets
        async def handler(websocket, path=None):
            await self._handle_client(websocket, path or "")
        
        # 配置 WebSocket 服务器，允许所有来源
        async with websockets.serve(
            handler,
            self.host,
            self.port,
            ping_interval=20,
            ping_timeout=10,
        ):
            await asyncio.Future()  # 运行直到取消
    
    async def _handle_client(self, websocket, path: str = ""):
        """处理客户端连接"""
        import websockets
        
        client_id = str(id(websocket))
        self._clients.add(websocket)
        logger.info(f"Client connected: {client_id} from {path}")
        
        try:
            async for message in websocket:
                await self._process_message(websocket, message)
        except websockets.exceptions.ConnectionClosed:
            logger.info(f"Client disconnected: {client_id}")
        except Exception as e:
            logger.error(f"Client error: {e}")
        finally:
            self._clients.discard(websocket)
            logger.info(f"Client removed: {client_id}")
    
    async def _process_message(self, websocket, raw_message: str):
        """处理收到的消息"""
        try:
            data = json.loads(raw_message)
            method = data.get("method")
            params = data.get("params", {})
            message_id = data.get("id")
            
            # 路由到处理函数
            handler = self._get_handler(method)
            if handler:
                result = await handler(websocket, params)
                response = {
                    "id": message_id,
                    "result": result,
                }
            else:
                response = {
                    "id": message_id,
                    "error": {"code": -32601, "message": f"Method not found: {method}"},
                }
            
            await websocket.send(json.dumps(response))
            
        except json.JSONDecodeError:
            await websocket.send(json.dumps({
                "error": {"code": -32700, "message": "Parse error"}
            }))
        except Exception as e:
            logger.error(f"Message processing error: {e}")
            await websocket.send(json.dumps({
                "error": {"code": -32600, "message": str(e)}
            }))
    
    def _get_handler(self, method: str):
        """获取方法处理器"""
        handlers = {
            # 会话管理
            "sessions.list": self._handle_sessions_list,
            "sessions.get": self._handle_sessions_get,
            "sessions.history": self._handle_sessions_history,
            "sessions.send": self._handle_sessions_send,
            "sessions.spawn": self._handle_sessions_spawn,
            "sessions.delete": self._handle_sessions_delete,
            
            # Agent 运行
            "agent.run": self._handle_agent_run,
            "agent.send": self._handle_agent_send,
            "agent.reset": self._handle_agent_reset,
            
            # 工具
            "tools.list": self._handle_tools_list,
            "tools.call": self._handle_tools_call,
            
            # 消息通道
            "channels.send": self._handle_channels_send,
            "channels.status": self._handle_channels_status,
            
            # 系统
            "status": self._handle_status,
        }
        return handlers.get(method)
    
    # ============ 会话处理 ============
    
    async def _handle_sessions_list(self, client, params: Dict) -> Dict:
        """处理 sessions.list"""
        kinds = params.get("kinds")
        active_minutes = params.get("activeMinutes")
        
        # 转换 kinds 字符串到枚举
        kind_enums = None
        if kinds:
            kind_enums = [SessionKind(k) for k in kinds]
        
        sessions = self.session_manager.list_sessions(
            kinds=kind_enums,
            active_minutes=active_minutes,
        )
        
        return {
            "sessions": [
                {
                    "key": s.key,
                    "kind": s.kind.value,
                    "label": s.label,
                    "model": s.model,
                    "status": s.status.value,
                    "createdAt": s.created_at,
                    "lastActive": s.last_active,
                    "workspace": s.workspace,
                    "agentId": s.agent_id,
                }
                for s in sessions
            ]
        }
    
    async def _handle_sessions_get(self, client, params: Dict) -> Dict:
        """处理 sessions.get"""
        session = self.session_manager.get_session(params.get("sessionKey"))
        if not session:
            raise ValueError(f"Session not found: {params.get('sessionKey')}")
        
        return {
            "key": session.key,
            "kind": session.kind.value,
            "model": session.model,
            "status": session.status.value,
            "messagesCount": len(session.messages),
        }
    
    async def _handle_sessions_history(self, client, params: Dict) -> Dict:
        """处理 sessions.history"""
        session_key = params.get("sessionKey")
        limit = params.get("limit")
        
        messages = self.session_manager.get_session_history(session_key, limit)
        
        return {
            "messages": [
                {
                    "role": m.role.value,
                    "content": m.content,
                    "timestamp": m.timestamp,
                }
                for m in messages
            ]
        }
    
    async def _handle_sessions_send(self, client, params: Dict) -> Dict:
        """处理 sessions.send"""
        session_key = params.get("sessionKey")
        message = params.get("message")
        
        success = self.session_manager.send_to_session(session_key, message)
        
        if not success:
            raise ValueError(f"Failed to send to session: {session_key}")
        
        return {"status": "sent"}
    
    async def _handle_sessions_spawn(self, client, params: Dict) -> Dict:
        """处理 sessions.spawn"""
        task = params.get("task")
        model = params.get("model")
        agent_id = params.get("agentId")
        cleanup = params.get("cleanup", "delete")
        
        session = self.session_manager.spawn_subagent(
            task=task,
            model=model,
            agent_id=agent_id,
            cleanup=cleanup,
        )
        
        return {
            "sessionKey": session.key,
            "cleanup": cleanup,
        }
    
    async def _handle_sessions_delete(self, client, params: Dict) -> Dict:
        """处理 sessions.delete"""
        session_key = params.get("sessionKey")
        success = self.session_manager.delete_session(session_key)
        return {"deleted": success}
    
    # ============ Agent 处理 ============
    
    async def _handle_agent_run(self, client, params: Dict) -> Dict:
        """处理 agent.run - 运行单个消息并返回响应"""
        session_key = params.get("sessionKey", "main")
        message = params.get("message")
        model_override = params.get("model")
        
        # 获取会话
        session = self.session_manager.get_session(session_key)
        if not session:
            # 创建主会话
            session = self.session_manager.create_session(SessionKind.MAIN)
        
        # 添加用户消息
        session.add_message(Message(
            role=MessageRole.USER,
            content=message,
        ))
        
        # 循环处理工具调用，直到模型返回最终文本回复
        max_iterations = 10  # 防止无限循环
        iteration = 0
        final_response = None
        
        while iteration < max_iterations:
            iteration += 1
            logger.info(f"LLM iteration {iteration}")
            
            # 调用模型
            response = await self.llm_client.chat(
                messages=session.get_messages_for_model(),
                tools=session.get_tools(),
                model=model_override or session.model,
            )
            
            # 添加助手消息
            assistant_message = Message(
                role=MessageRole.ASSISTANT,
                content=response.get("content", ""),
            )
            
            # 检查是否有工具调用
            if "tool_calls" in response and response["tool_calls"]:
                logger.info(f"Processing {len(response['tool_calls'])} tool calls")
                assistant_message.tool_calls = response["tool_calls"]
                session.add_message(assistant_message)
                
                # 执行所有工具调用
                for tool_call in response["tool_calls"]:
                    tool_name = tool_call.get("name", "unknown")
                    logger.info(f"Executing tool: {tool_name}")
                    try:
                        # 解析工具参数
                        tool_args = json.loads(tool_call["arguments"])
                        logger.info(f"Tool arguments: {tool_args}")
                        # 执行工具
                        result = await session.execute_tool(
                            tool_name,
                            tool_args,
                        )
                        logger.info(f"Tool {tool_name} executed: success={result.success}")
                    except json.JSONDecodeError as e:
                        logger.error(f"Failed to parse tool arguments: {tool_call.get('arguments', '')}")
                        logger.error(f"JSON decode error: {e}")
                        # 创建一个错误结果
                        result = ToolResult(
                            tool_call_id=tool_call.get("id", ""),
                            tool_name=tool_call.get("name", ""),
                            success=False,
                            content="",
                            error=f"Failed to parse tool arguments: {str(e)}"
                        )
                    except Exception as e:
                        logger.error(f"Error executing tool {tool_call.get('name', 'unknown')}: {e}")
                        result = ToolResult(
                            tool_call_id=tool_call.get("id", ""),
                            tool_name=tool_call.get("name", ""),
                            success=False,
                            content="",
                            error=str(e)
                        )
                    
                    # 添加工具结果消息
                    session.add_message(Message(
                        role=MessageRole.TOOL,
                        content=result.content,
                        tool_call_id=tool_call["id"],
                    ))
                
                # 继续循环，让模型基于工具结果生成回复
                continue
            else:
                # 没有工具调用，这是最终回复
                logger.info("No tool calls, this is the final response")
                session.add_message(assistant_message)
                final_response = response
                break
        
        if iteration >= max_iterations:
            logger.warning(f"Reached max iterations ({max_iterations}), returning last response")
            if final_response is None:
                final_response = response
        
        # 确保有最终回复
        if final_response is None:
            final_response = {"content": ""}
        
        return {
            "content": final_response.get("content", ""),
            "sessionKey": session.key,
        }
    
    async def _handle_agent_send(self, client, params: Dict) -> Dict:
        """处理 agent.send - 发送消息（不等待响应）"""
        session_key = params.get("sessionKey", "main")
        message = params.get("message")
        
        session = self.session_manager.get_session(session_key)
        if not session:
            session = self.session_manager.create_session(SessionKind.MAIN)
        
        session.add_message(Message(
            role=MessageRole.USER,
            content=message,
        ))
        
        return {"status": "queued", "sessionKey": session.key}
    
    async def _handle_agent_reset(self, client, params: Dict) -> Dict:
        """处理 agent.reset - 重置会话"""
        session_key = params.get("sessionKey")
        
        if session_key:
            session = self.session_manager.get_session(session_key)
            if session:
                self.session_manager.delete_session(session_key)
        else:
            # 重置所有会话
            for key in list(self.session_manager._sessions.keys()):
                self.session_manager.delete_session(key)
        
        return {"status": "reset"}
    
    # ============ 工具处理 ============
    
    async def _handle_tools_list(self, client, params: Dict) -> Dict:
        """处理 tools.list"""
        session_key = params.get("sessionKey", "main")
        session = self.session_manager.get_session(session_key)
        
        if session:
            tools = session.get_tools()
        else:
            executor = create_default_executor()
            tools = [
                {
                    "name": t.name,
                    "description": t.description,
                    "parameters": {
                        name: {
                            "type": param.type,
                            "description": param.description,
                        }
                        for name, param in t.parameters.items()
                    }
                }
                for t in executor.get_definitions()
            ]
        
        return {"tools": tools}
    
    async def _handle_tools_call(self, client, params: Dict) -> Dict:
        """处理 tools.call"""
        session_key = params.get("sessionKey")
        tool_name = params.get("tool")
        arguments = params.get("arguments", {})
        
        session = self.session_manager.get_session(session_key)
        if not session:
            raise ValueError(f"Session not found: {session_key}")
        
        result = await session.execute_tool(tool_name, arguments)
        
        return {
            "success": result.success,
            "content": result.content,
            "error": result.error,
        }
    
    # ============ 通道处理 ============
    
    async def _handle_channels_send(self, client, params: Dict) -> Dict:
        """处理 channels.send"""
        # 简化实现：返回成功
        return {"status": "sent", "channel": params.get("channel")}
    
    async def _handle_channels_status(self, client, params: Dict) -> Dict:
        """处理 channels.status"""
        return {
            "channels": [
                {"name": "webchat", "status": "connected"},
            ]
        }
    
    # ============ 系统处理 ============
    
    async def _handle_status(self, client, params: Dict) -> Dict:
        """处理 status"""
        return {
            "sessions": len(self.session_manager._sessions),
            "clients": len(self._clients),
            "uptime": time.time(),
        }




# ============ 便捷函数 ============

async def run_gateway(host: str = "127.0.0.1", port: int = 18789, verbose: bool = False):
    """运行 Gateway"""
    config = GatewayConfig(host=host, port=port, verbose=verbose)
    gateway = Gateway(config)
    await gateway.start()


# 在模块级别初始化日志（如果尚未初始化）
def _init_logging_if_needed():
    """如果日志尚未配置，则初始化日志"""
    root_logger = logging.getLogger()
    if not root_logger.handlers:
        try:
            import sys
            from pathlib import Path
            # 添加项目根目录到路径
            project_root = Path(__file__).parent.parent
            if str(project_root) not in sys.path:
                sys.path.insert(0, str(project_root))
            from util.logging_config import setup_default_logging
            setup_default_logging()
        except ImportError:
            # 如果 util 模块不可用，使用基本配置
            logging.basicConfig(
                level=logging.INFO,
                format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
            )

_init_logging_if_needed()

if __name__ == "__main__":
    import sys
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 18789
    asyncio.run(run_gateway(port=port))
