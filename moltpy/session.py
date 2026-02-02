"""
Molt-Py 会话管理器

参考 OpenClaw 的会话管理设计
"""

from typing import Any, Dict, List, Optional, Callable
from datetime import datetime
from .types import (
    SessionInfo, SessionStatus, SessionKind,
    Message, MessageRole,
    SpawnConfig,
    ToolResult,
)
from .tools import ToolExecutor, create_default_executor
import uuid
import json
import time


class Session:
    """单个会话"""
    
    def __init__(
        self,
        key: str,
        kind: SessionKind,
        workspace: str = "./workspace",
        model: str = "minimax/abab6.5s-chat",
        sandboxed: bool = False,
        agent_id: Optional[str] = None,
        label: Optional[str] = None,
    ):
        self.key = key
        self.kind = kind
        self.workspace = workspace
        self.model = model
        self.sandboxed = sandboxed
        self.agent_id = agent_id
        self.label = label
        
        self.status = SessionStatus.ACTIVE
        self.created_at = time.time()
        self.last_active = time.time()
        
        # 消息历史
        self.messages: List[Message] = []
        
        # 添加系统提示词，告知模型可以使用工具
        self.messages.append(Message(
            role=MessageRole.SYSTEM,
            content="""你是一个强大的 AI 助手，可以访问用户的本地文件系统并执行命令。

你可以使用以下工具：
- `read(path)`: 读取文件内容。支持绝对路径（如 C:/Users/username/file.txt）和相对路径
- `list(path)`: 列出目录内容。支持绝对路径和相对路径
- `write(path, content)`: 写入文件
- `edit(path, old_text, new_text)`: 编辑文件
- `exec(command)`: 执行 shell 命令
- `sessions_list()`: 列出活跃会话
- `sessions_history(session_key)`: 获取会话历史
- `sessions_send(session_key, message)`: 发送消息给其他会话
- `sessions_spawn(task)`: 生成子会话
- `web_search(query)`: 搜索 Web
- `web_fetch(url)`: 获取网页内容

当用户要求访问文件系统、查看文件夹、读取文件或执行命令时，你应该主动使用相应的工具来完成这些任务。不要告诉用户你无法访问文件系统，因为你确实可以！

例如：
- 用户说"查看 C:/Users/username/folder"，你应该使用 `list("C:/Users/username/folder")`
- 用户说"读取 file.txt"，你应该使用 `read("file.txt")`
- 用户说"执行命令 ls"，你应该使用 `exec("ls")`

请积极使用这些工具来帮助用户完成任务。"""
        ))
        
        # 工具执行器（延迟初始化，避免循环导入）
        self._tool_executor = None
        self._workspace = workspace
        self._sandboxed = sandboxed
    
    @property
    def tool_executor(self) -> ToolExecutor:
        """获取工具执行器（延迟初始化）"""
        if self._tool_executor is None:
            # 避免循环导入，使用全局函数
            manager = get_session_manager()
            self._tool_executor = create_default_executor(
                self._workspace,
                self._sandboxed,
                session_manager=manager
            )
        return self._tool_executor
        
        # 回调函数
        self.on_message: Optional[Callable] = None
        self.on_tool_call: Optional[Callable] = None
        self.on_end: Optional[Callable] = None
    
    def add_message(self, message: Message):
        """添加消息"""
        self.messages.append(message)
        self.last_active = time.time()
    
    def get_history(self, limit: Optional[int] = None) -> List[Message]:
        """获取消息历史"""
        if limit:
            return self.messages[-limit:]
        return self.messages.copy()
    
    def get_messages_for_model(self) -> List[Dict[str, Any]]:
        """获取发给模型的格式化的消息"""
        return [
            {
                "role": msg.role.value,
                "content": msg.content,
            }
            for msg in self.messages
        ]
    
    def update_status(self, status: SessionStatus):
        """更新状态"""
        self.status = status
        self.last_active = time.time()
    
    async def execute_tool(self, tool_name: str, arguments: Dict[str, Any]) -> ToolResult:
        """执行工具"""
        from .types import ToolCallRequest
        request = ToolCallRequest(
            session_key=self.key,
            tool_name=tool_name,
            arguments=arguments
        )
        return await self.tool_executor.execute(request)
    
    def get_tools(self) -> List[Dict[str, Any]]:
        """获取工具定义列表"""
        return [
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
            for t in self.tool_executor.get_definitions()
        ]


class SessionManager:
    """会话管理器（全局单例）"""
    
    _instance: Optional["SessionManager"] = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance
    
    def __init__(self):
        if self._initialized:
            return
        
        self._sessions: Dict[str, Session] = {}
        self._main_session: Optional[Session] = None
        self._default_workspace = "./workspace"
        self._default_model = "minimax/abab6.5s-chat"
        self._initialized = True
    
    # ============ 会话操作 ============
    
    def create_session(
        self,
        kind: SessionKind,
        workspace: Optional[str] = None,
        model: Optional[str] = None,
        sandboxed: Optional[bool] = None,
        agent_id: Optional[str] = None,
        label: Optional[str] = None,
    ) -> Session:
        """创建新会话"""
        key = f"session_{uuid.uuid4().hex[:12]}"
        
        workspace = workspace or self._default_workspace
        model = model or self._default_model
        
        # 主会话默认不沙箱，子会话默认沙箱
        if sandboxed is None:
            sandboxed = (kind == SessionKind.SUBAGENT)
        
        session = Session(
            key=key,
            kind=kind,
            workspace=workspace,
            model=model,
            sandboxed=sandboxed,
            agent_id=agent_id,
            label=label,
        )
        
        self._sessions[key] = session
        
        if kind == SessionKind.MAIN:
            self._main_session = session
        
        return session
    
    def get_session(self, key: str) -> Optional[Session]:
        """获取会话"""
        return self._sessions.get(key)
    
    def delete_session(self, key: str) -> bool:
        """删除会话"""
        if key in self._sessions:
            del self._sessions[key]
            return True
        return False
    
    def list_sessions(
        self,
        kinds: Optional[List[SessionKind]] = None,
        active_minutes: Optional[int] = None,
    ) -> List[SessionInfo]:
        """列出会话"""
        now = time.time()
        results = []
        
        for session in self._sessions.values():
            # 过滤类型
            if kinds and session.kind not in kinds:
                continue
            
            # 过滤活跃时间
            if active_minutes:
                inactive_seconds = now - session.last_active
                if inactive_seconds > active_minutes * 60:
                    continue
            
            results.append(SessionInfo(
                key=session.key,
                kind=session.kind,
                label=session.label,
                model=session.model,
                status=session.status,
                created_at=session.created_at,
                last_active=session.last_active,
                workspace=session.workspace,
                agent_id=session.agent_id,
            ))
        
        return results
    
    # ============ 子会话生成 ============
    
    def spawn_subagent(
        self,
        task: str,
        model: Optional[str] = None,
        agent_id: Optional[str] = None,
        cleanup: str = "delete",
        timeout_seconds: Optional[int] = None,
    ) -> Session:
        """生成子会话"""
        subagent = self.create_session(
            kind=SessionKind.SUBAGENT,
            model=model,
            sandboxed=True,  # 子会话默认沙箱
            agent_id=agent_id,
            label=f"subagent: {task[:30]}...",
        )
        
        # 添加系统提示词
        subagent.add_message(Message(
            role=MessageRole.SYSTEM,
            content=f"You are a sub-agent. Your task: {task}"
        ))
        
        # 添加用户消息（任务描述）
        subagent.add_message(Message(
            role=MessageRole.USER,
            content=task
        ))
        
        return subagent
    
    # ============ 消息操作 ============
    
    def send_to_session(
        self,
        session_key: str,
        message: str,
        role: MessageRole = MessageRole.USER,
    ) -> bool:
        """发送消息给会话"""
        session = self.get_session(session_key)
        if not session:
            return False
        
        session.add_message(Message(
            role=role,
            content=message,
        ))
        return True
    
    def get_session_history(
        self,
        session_key: str,
        limit: Optional[int] = None,
    ) -> List[Message]:
        """获取会话历史"""
        session = self.get_session(session_key)
        if not session:
            return []
        return session.get_history(limit)
    
    # ============ 配置 ============
    
    def set_default_workspace(self, workspace: str):
        """设置默认工作空间"""
        self._default_workspace = workspace
    
    def set_default_model(self, model: str):
        """设置默认模型"""
        self._default_model = model
    
    # ============ 单例访问 ============
    
    @classmethod
    def get_instance(cls) -> "SessionManager":
        """获取单例"""
        if cls._instance is None:
            cls._instance = SessionManager()
        return cls._instance


# 全局访问点
def get_session_manager() -> SessionManager:
    """获取会话管理器单例"""
    return SessionManager.get_instance()
