"""
Molt-Py Web UI 服务器

提供基于 Web 的用户界面
"""

import asyncio
import json
import logging
from typing import Optional
from aiohttp import web, WSMsgType
from .gateway import Gateway, GatewayConfig
from .session import get_session_manager

logger = logging.getLogger(__name__)


class WebServer:
    """Web 服务器，提供 UI 和 WebSocket 代理"""
    
    def __init__(self, gateway: Gateway, host: str = "127.0.0.1", port: int = 8080):
        self.gateway = gateway
        self.host = host
        self.port = port
        self.app = web.Application()
        self._setup_routes()
    
    def _setup_routes(self):
        """设置路由"""
        # 静态文件（HTML/CSS/JS）
        self.app.router.add_get('/', self._index_handler)
        self.app.router.add_get('/index.html', self._index_handler)
        
        # WebSocket 代理
        self.app.router.add_get('/ws', self._websocket_handler)
        
        # API 端点
        self.app.router.add_get('/api/sessions', self._api_sessions)
        self.app.router.add_get('/api/tools', self._api_tools)
        self.app.router.add_get('/api/status', self._api_status)
    
    async def _index_handler(self, request):
        """返回 HTML 页面"""
        html = """
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Molt-Py - AI Assistant</title>
    <style>
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }
        
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
            display: flex;
            justify-content: center;
            align-items: center;
            padding: 20px;
        }
        
        .container {
            background: white;
            border-radius: 20px;
            box-shadow: 0 20px 60px rgba(0, 0, 0, 0.3);
            width: 100%;
            max-width: 900px;
            height: 80vh;
            display: flex;
            flex-direction: column;
            overflow: hidden;
        }
        
        .header {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 20px 30px;
            display: flex;
            justify-content: space-between;
            align-items: center;
        }
        
        .header h1 {
            font-size: 24px;
            font-weight: 600;
        }
        
        .status {
            display: flex;
            align-items: center;
            gap: 10px;
        }
        
        .status-dot {
            width: 10px;
            height: 10px;
            border-radius: 50%;
            background: #4ade80;
            animation: pulse 2s infinite;
        }
        
        @keyframes pulse {
            0%, 100% { opacity: 1; }
            50% { opacity: 0.5; }
        }
        
        .status.disconnected .status-dot {
            background: #ef4444;
            animation: none;
        }
        
        .chat-container {
            flex: 1;
            display: flex;
            flex-direction: column;
            overflow: hidden;
        }
        
        .messages {
            flex: 1;
            overflow-y: auto;
            padding: 20px;
            background: #f8fafc;
        }
        
        .message {
            margin-bottom: 20px;
            display: flex;
            gap: 12px;
            animation: fadeIn 0.3s;
        }
        
        @keyframes fadeIn {
            from { opacity: 0; transform: translateY(10px); }
            to { opacity: 1; transform: translateY(0); }
        }
        
        .message.user {
            flex-direction: row-reverse;
        }
        
        .message-avatar {
            width: 40px;
            height: 40px;
            border-radius: 50%;
            display: flex;
            align-items: center;
            justify-content: center;
            font-weight: 600;
            color: white;
            flex-shrink: 0;
        }
        
        .message.user .message-avatar {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        }
        
        .message.assistant .message-avatar {
            background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);
        }
        
        .message-content {
            max-width: 70%;
            padding: 12px 16px;
            border-radius: 18px;
            line-height: 1.5;
            word-wrap: break-word;
        }
        
        .message.user .message-content {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            border-bottom-right-radius: 4px;
        }
        
        .message.assistant .message-content {
            background: white;
            color: #1f2937;
            border: 1px solid #e5e7eb;
            border-bottom-left-radius: 4px;
        }
        
        .input-area {
            padding: 20px;
            background: white;
            border-top: 1px solid #e5e7eb;
            display: flex;
            gap: 12px;
        }
        
        .input-box {
            flex: 1;
            padding: 12px 16px;
            border: 2px solid #e5e7eb;
            border-radius: 24px;
            font-size: 14px;
            outline: none;
            transition: border-color 0.2s;
        }
        
        .input-box:focus {
            border-color: #667eea;
        }
        
        .send-button {
            padding: 12px 24px;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            border: none;
            border-radius: 24px;
            font-weight: 600;
            cursor: pointer;
            transition: transform 0.2s, box-shadow 0.2s;
        }
        
        .send-button:hover:not(:disabled) {
            transform: translateY(-2px);
            box-shadow: 0 4px 12px rgba(102, 126, 234, 0.4);
        }
        
        .send-button:disabled {
            opacity: 0.5;
            cursor: not-allowed;
        }
        
        .loading {
            display: inline-block;
            width: 20px;
            height: 20px;
            border: 3px solid #f3f3f3;
            border-top: 3px solid #667eea;
            border-radius: 50%;
            animation: spin 1s linear infinite;
        }
        
        @keyframes spin {
            0% { transform: rotate(0deg); }
            100% { transform: rotate(360deg); }
        }
        
        .error {
            background: #fee2e2;
            color: #991b1b;
            padding: 12px;
            border-radius: 8px;
            margin-bottom: 20px;
        }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>🤖 Molt-Py AI Assistant</h1>
            <div class="status" id="status">
                <div class="status-dot"></div>
                <span id="status-text">连接中...</span>
            </div>
        </div>
        
        <div class="chat-container">
            <div class="messages" id="messages">
                <div class="message assistant">
                    <div class="message-avatar">AI</div>
                    <div class="message-content">
                        你好！我是 Molt-Py AI 助手。我可以帮助你完成各种任务，包括文件操作、代码分析、Web 搜索等。有什么我可以帮助你的吗？
                    </div>
                </div>
            </div>
            
            <div class="input-area">
                <input 
                    type="text" 
                    class="input-box" 
                    id="messageInput" 
                    placeholder="输入你的消息..."
                    autocomplete="off"
                />
                <button class="send-button" id="sendButton">发送</button>
            </div>
        </div>
    </div>
    
    <script>
        const messagesDiv = document.getElementById('messages');
        const messageInput = document.getElementById('messageInput');
        const sendButton = document.getElementById('sendButton');
        const statusDiv = document.getElementById('status');
        const statusText = document.getElementById('status-text');
        
        let ws = null;
        let messageId = 1;
        let sessionKey = null;
        
        function connect() {
            const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
            const wsUrl = `${protocol}//${window.location.host}/ws`;
            
            ws = new WebSocket(wsUrl);
            
            ws.onopen = () => {
                statusDiv.classList.remove('disconnected');
                statusText.textContent = '已连接';
                sendButton.disabled = false;
                sendButton.textContent = '发送';
                console.log('WebSocket connected');
            };
            
            ws.onclose = () => {
                statusDiv.classList.add('disconnected');
                statusText.textContent = '已断开';
                console.log('WebSocket disconnected');
                // 5秒后重连
                setTimeout(connect, 5000);
            };
            
            ws.onerror = (error) => {
                console.error('WebSocket error:', error);
                statusDiv.classList.add('disconnected');
                statusText.textContent = '连接错误';
                sendButton.disabled = false;
                sendButton.textContent = '发送';
            };
            
            ws.onmessage = (event) => {
                const data = JSON.parse(event.data);
                handleMessage(data);
            };
        }
        
        function handleMessage(data) {
            // 恢复按钮状态
            sendButton.disabled = false;
            sendButton.textContent = '发送';
            
            if (data.error) {
                addMessage('assistant', `错误: ${data.error.message || '未知错误'}`);
                return;
            }
            
            if (data.result) {
                if (data.result.content) {
                    addMessage('assistant', data.result.content);
                    if (data.result.sessionKey) {
                        sessionKey = data.result.sessionKey;
                    }
                }
            }
        }
        
        function addMessage(role, content) {
            const messageDiv = document.createElement('div');
            messageDiv.className = `message ${role}`;
            
            const avatar = document.createElement('div');
            avatar.className = 'message-avatar';
            avatar.textContent = role === 'user' ? '你' : 'AI';
            
            const contentDiv = document.createElement('div');
            contentDiv.className = 'message-content';
            contentDiv.textContent = content;
            
            messageDiv.appendChild(avatar);
            messageDiv.appendChild(contentDiv);
            
            messagesDiv.appendChild(messageDiv);
            messagesDiv.scrollTop = messagesDiv.scrollHeight;
        }
        
        function sendMessage() {
            const message = messageInput.value.trim();
            if (!message) {
                return;
            }
            
            // 检查 WebSocket 连接状态
            if (!ws || ws.readyState !== WebSocket.OPEN) {
                addMessage('assistant', '错误: WebSocket 未连接，请等待连接建立...');
                statusText.textContent = '连接中...';
                // 尝试重新连接
                if (!ws || ws.readyState === WebSocket.CLOSED) {
                    connect();
                }
                return;
            }
            
            addMessage('user', message);
            messageInput.value = '';
            sendButton.disabled = true;
            sendButton.innerHTML = '<div class="loading"></div>';
            
            const request = {
                id: String(messageId++),
                method: 'agent.run',
                params: {
                    sessionKey: sessionKey || 'main',
                    message: message
                }
            };
            
            try {
                ws.send(JSON.stringify(request));
            } catch (error) {
                console.error('Send error:', error);
                sendButton.disabled = false;
                sendButton.textContent = '发送';
                addMessage('assistant', `错误: 发送消息失败 - ${error.message}`);
            }
        }
        
        sendButton.addEventListener('click', sendMessage);
        
        messageInput.addEventListener('keypress', (e) => {
            if (e.key === 'Enter' && !e.shiftKey) {
                e.preventDefault();
                sendMessage();
            }
        });
        
        // 连接 WebSocket
        connect();
        
        // 初始化时确保按钮可用
        sendButton.disabled = false;
    </script>
</body>
</html>
        """
        return web.Response(text=html, content_type='text/html')
    
    async def _websocket_handler(self, request):
        """处理 WebSocket 连接，代理到 Gateway"""
        ws = web.WebSocketResponse()
        await ws.prepare(request)
        
        # 连接到 Gateway 的 WebSocket
        import websockets
        gateway_ws = None
        
        try:
            gateway_url = f"ws://{self.gateway.host}:{self.gateway.port}"
            gateway_ws = await websockets.connect(gateway_url)
            
            # 双向转发消息
            async def forward_to_gateway():
                try:
                    async for message in ws:
                        if message.type == WSMsgType.TEXT:
                            await gateway_ws.send(message.data)
                        elif message.type == WSMsgType.ERROR:
                            logger.error(f'WebSocket error: {ws.exception()}')
                except Exception as e:
                    logger.error(f"Error forwarding to gateway: {e}")
            
            async def forward_to_client():
                try:
                    async for message in gateway_ws:
                        await ws.send_str(message)
                except Exception as e:
                    logger.error(f"Error forwarding to client: {e}")
            
            # 同时运行两个转发任务
            await asyncio.gather(
                forward_to_gateway(),
                forward_to_client(),
            )
            
        except Exception as e:
            logger.error(f"WebSocket proxy error: {e}")
            await ws.close()
        finally:
            if gateway_ws:
                await gateway_ws.close()
        
        return ws
    
    async def _api_sessions(self, request):
        """API: 获取会话列表"""
        manager = get_session_manager()
        sessions = manager.list_sessions()
        
        data = [
            {
                "key": s.key,
                "kind": s.kind.value,
                "label": s.label,
                "status": s.status.value,
            }
            for s in sessions
        ]
        
        return web.json_response({"sessions": data})
    
    async def _api_tools(self, request):
        """API: 获取工具列表"""
        executor = self.gateway.session_manager._sessions.get('main')
        if executor:
            tools = executor.get_tools()
        else:
            from .tools import create_default_executor
            executor = create_default_executor()
            tools = [
                {
                    "name": t.name,
                    "description": t.description,
                }
                for t in executor.get_definitions()
            ]
        
        return web.json_response({"tools": tools})
    
    async def _api_status(self, request):
        """API: 获取状态"""
        return web.json_response({
            "sessions": len(self.gateway.session_manager._sessions),
            "clients": len(self.gateway._clients),
        })
    
    async def start(self):
        """启动 Web 服务器"""
        logger.info(f"Starting Web UI server on http://{self.host}:{self.port}")
        runner = web.AppRunner(self.app)
        await runner.setup()
        site = web.TCPSite(runner, self.host, self.port)
        await site.start()
        logger.info(f"Web UI available at http://{self.host}:{self.port}")


async def run_web_server(gateway: Gateway, host: str = "127.0.0.1", port: int = 8080):
    """运行 Web 服务器"""
    web_server = WebServer(gateway, host, port)
    await web_server.start()
    # 保持运行
    await asyncio.Future()

