"""
Molt-Py 工具系统

参考 OpenClaw 的工具设计模式
"""

from typing import Any, Callable, Dict, List, Optional
from .types import ToolDefinition, ToolParameter, ToolResult, ToolCallRequest
import json
import uuid
import aiofiles
import os


class ToolExecutor:
    """工具执行器"""
    
    def __init__(self, sandboxed: bool = False, workspace: str = "./workspace"):
        self.sandboxed = sandboxed
        self.workspace = workspace
        self._tools: Dict[str, Callable] = {}
        self._definitions: Dict[str, ToolDefinition] = {}
        
    def register(self, name: str, func: Callable, definition: ToolDefinition):
        """注册工具"""
        self._tools[name] = func
        self._definitions[name] = definition
        
    async def execute(self, request: ToolCallRequest) -> ToolResult:
        """执行工具调用"""
        tool_name = request.tool_name
        args = request.arguments
        
        if tool_name not in self._tools:
            return ToolResult(
                tool_call_id="",
                tool_name=tool_name,
                success=False,
                content="",
                error=f"Tool not found: {tool_name}"
            )
        
        try:
            result = await self._tools[tool_name](**args)
            return ToolResult(
                tool_call_id="",
                tool_name=tool_name,
                success=True,
                content=str(result)
            )
        except Exception as e:
            return ToolResult(
                tool_call_id="",
                tool_name=tool_name,
                success=False,
                content="",
                error=str(e)
            )
    
    def get_definitions(self) -> List[ToolDefinition]:
        """获取所有工具定义"""
        return list(self._definitions.values())


# ============ 内置工具 ============

def create_file_tools(executor: ToolExecutor, workspace: str = "./workspace"):
    """创建文件操作工具"""
    
    # 确保工作空间目录存在
    os.makedirs(workspace, exist_ok=True)
    
    def _resolve_path(path: str, allow_absolute: bool = True) -> str:
        """解析文件路径，支持绝对路径和相对路径"""
        # 如果是绝对路径，直接使用
        if os.path.isabs(path):
            if not allow_absolute:
                raise ValueError(f"Absolute paths not allowed: {path}")
            return os.path.normpath(path)
        
        # 相对路径：相对于工作空间
        safe_path = os.path.normpath(path).lstrip('/').lstrip('\\')
        # 防止路径遍历攻击
        if '..' in safe_path or safe_path.startswith('/'):
            raise ValueError(f"Invalid path: {path}")
        
        # 如果路径已经以 workspace 开头，不要再加 workspace 前缀
        # 例如：workspace/file.txt -> workspace/file.txt（不再变成 workspace/workspace/file.txt）
        workspace_normalized = os.path.normpath(workspace)
        if safe_path.lower().startswith(workspace_normalized.lower()):
            return os.path.normpath(safe_path)
        
        return os.path.join(workspace, safe_path)
    
    async def read_file(path: str) -> str:
        """读取文件内容。支持绝对路径和相对路径（相对于工作空间）"""
        try:
            full_path = _resolve_path(path, allow_absolute=True)
            if not os.path.exists(full_path):
                return f"Error: File not found: {path}"
            if not os.path.isfile(full_path):
                return f"Error: Path is not a file: {path}"
            
            # 尝试检测编码
            try:
                async with aiofiles.open(full_path, 'r', encoding='utf-8') as f:
                    return await f.read()
            except UnicodeDecodeError:
                # 如果 UTF-8 失败，尝试其他编码
                async with aiofiles.open(full_path, 'r', encoding='gbk', errors='ignore') as f:
                    return await f.read()
        except Exception as e:
            return f"Error reading file {path}: {str(e)}"
    
    async def list_directory(path: str = ".") -> str:
        """列出目录内容。支持绝对路径和相对路径"""
        try:
            if path == "." or path == "":
                full_path = workspace
                # 确保工作空间目录存在
                os.makedirs(workspace, exist_ok=True)
            else:
                full_path = _resolve_path(path, allow_absolute=True)
            
            if not os.path.exists(full_path):
                return f"Error: Directory not found: {path}"
            if not os.path.isdir(full_path):
                return f"Error: Path is not a directory: {path}"
            
            items = []
            try:
                entries = os.listdir(full_path)
                for entry in sorted(entries):
                    entry_path = os.path.join(full_path, entry)
                    if os.path.isdir(entry_path):
                        items.append(f"📁 {entry}/")
                    else:
                        size = os.path.getsize(entry_path)
                        items.append(f"📄 {entry} ({size} bytes)")
            except PermissionError:
                return f"Error: Permission denied: {path}"
            
            if not items:
                return f"Directory {path} is empty"
            
            return f"Contents of {path}:\n" + "\n".join(items)
        except Exception as e:
            return f"Error listing directory {path}: {str(e)}"
    
    async def write_file(path: str, content: str) -> str:
        """写入文件。如果路径是绝对路径，直接写入；否则写入到工作空间"""
        try:
            full_path = _resolve_path(path, allow_absolute=True)
            
            # 确保目录存在
            os.makedirs(os.path.dirname(full_path), exist_ok=True)
            
            async with aiofiles.open(full_path, 'w', encoding='utf-8') as f:
                await f.write(content)
            return f"File written successfully: {path}"
        except Exception as e:
            return f"Error writing file {path}: {str(e)}"
    
    async def edit_file(path: str, old_text: str, new_text: str) -> str:
        """编辑文件：查找并替换文本"""
        try:
            full_path = _resolve_path(path, allow_absolute=True)
            if not os.path.exists(full_path):
                return f"Error: File not found: {path}"
            
            # 读取文件
            async with aiofiles.open(full_path, 'r', encoding='utf-8') as f:
                content = await f.read()
            
            # 替换文本
            if old_text not in content:
                return f"Error: Text not found in file: {old_text[:50]}..."
            new_content = content.replace(old_text, new_text)
            
            # 写回文件
            async with aiofiles.open(full_path, 'w', encoding='utf-8') as f:
                await f.write(new_content)
            return f"File edited successfully: {path}"
        except Exception as e:
            return f"Error editing file {path}: {str(e)}"
    
    # 注册工具
    executor.register(
        "read",
        read_file,
        ToolDefinition(
            name="read",
            description="Read the complete contents of a file. Supports both absolute paths (e.g., C:/Users/username/Documents/file.txt) and relative paths (relative to workspace directory, e.g., file.txt). Use this tool when the user asks you to read, open, or view a file.",
            parameters={
                "path": ToolParameter(type="string", description="Path to the file to read. Can be absolute or relative to workspace", required=True)
            }
        )
    )
    
    executor.register(
        "list",
        list_directory,
        ToolDefinition(
            name="list",
            description="List directory contents. Supports absolute paths and relative paths. Example: list('C:/Users/username/Documents') or list('.')",
            parameters={
                "path": ToolParameter(type="string", description="Directory path to list (default: current workspace)", required=False)
            }
        )
    )
    
    executor.register(
        "write",
        write_file,
        ToolDefinition(
            name="write",
            description="Create or overwrite a file with the given content. The file will be created if it doesn't exist, or overwritten if it exists. Supports both absolute paths (e.g., C:/Users/username/file.txt) and relative paths (relative to workspace directory). Use this tool when the user asks you to create, write, or save a file.",
            parameters={
                "path": ToolParameter(type="string", description="Path to the file to write. Can be absolute (C:/Users/username/file.txt) or relative (file.txt will be saved in workspace directory)", required=True),
                "content": ToolParameter(type="string", description="The complete content to write to the file", required=True)
            }
        )
    )
    
    executor.register(
        "edit",
        edit_file,
        ToolDefinition(
            name="edit",
            description="Edit a file by replacing exact text. Supports absolute paths.",
            parameters={
                "path": ToolParameter(type="string", description="Path to the file (absolute or relative)", required=True),
                "old_text": ToolParameter(type="string", description="Text to find and replace", required=True),
                "new_text": ToolParameter(type="string", description="New text to replace with", required=True)
            }
        )
    )


def create_exec_tool(executor: ToolExecutor, sandboxed: bool = False):
    """创建执行命令工具"""
    
    async def exec_command(command: str, timeout: int = 60) -> str:
        """执行 shell 命令"""
        import subprocess
        
        try:
            result = subprocess.run(
                command,
                shell=True,
                capture_output=True,
                text=True,
                timeout=timeout
            )
            
            output = []
            if result.stdout:
                output.append(f"STDOUT:\n{result.stdout}")
            if result.stderr:
                output.append(f"STDERR:\n{result.stderr}")
            output.append(f"Return code: {result.returncode}")
            
            return "\n".join(output)
        except subprocess.TimeoutExpired:
            return "Command timed out"
        except Exception as e:
            return f"Error: {str(e)}"
    
    # 注册工具
    executor.register(
        "exec",
        exec_command,
        ToolDefinition(
            name="exec",
            description="Execute a shell command",
            parameters={
                "command": ToolParameter(type="string", description="Command to execute", required=True),
                "timeout": ToolParameter(type="integer", description="Timeout in seconds", required=False)
            }
        )
    )


def create_session_tools(executor: ToolExecutor, session_manager=None):
    """创建会话管理工具（用于多 Agent 通信）"""
    from .session import get_session_manager
    from .types import SessionKind
    
    if session_manager is None:
        session_manager = get_session_manager()
    
    async def sessions_list(kinds: Optional[List[str]] = None) -> str:
        """列出活跃会话"""
        kind_enums = None
        if kinds:
            kind_enums = [SessionKind(k) for k in kinds]
        
        sessions = session_manager.list_sessions(kinds=kind_enums)
        
        if not sessions:
            return "No active sessions"
        
        result = []
        for s in sessions:
            result.append(f"- {s.key} ({s.kind.value}): {s.label or 'No label'}")
        
        return "\n".join(result)
    
    async def sessions_history(session_key: str, limit: Optional[int] = None) -> str:
        """获取会话历史"""
        messages = session_manager.get_session_history(session_key, limit)
        
        if not messages:
            return f"No history for session {session_key}"
        
        result = []
        for msg in messages:
            result.append(f"[{msg.role.value}]: {msg.content[:100]}")
        
        return "\n".join(result)
    
    async def sessions_send(session_key: str, message: str) -> str:
        """发送消息给其他会话"""
        success = session_manager.send_to_session(session_key, message)
        if success:
            return f"Message sent to session {session_key}"
        else:
            return f"Failed to send message to session {session_key}"
    
    async def sessions_spawn(task: str, cleanup: str = "delete") -> str:
        """生成子会话"""
        session = session_manager.spawn_subagent(task=task, cleanup=cleanup)
        return f"Subagent spawned: {session.key} (task: {task})"
    
    # 注册工具
    executor.register(
        "sessions_list",
        sessions_list,
        ToolDefinition(
            name="sessions_list",
            description="List active sessions",
            parameters={
                "kinds": ToolParameter(type="array", description="Filter by session kinds", required=False)
            }
        )
    )
    
    executor.register(
        "sessions_history",
        sessions_history,
        ToolDefinition(
            name="sessions_history",
            description="Fetch message history for a session",
            parameters={
                "session_key": ToolParameter(type="string", description="Session key", required=True),
                "limit": ToolParameter(type="integer", description="Limit number of entries", required=False)
            }
        )
    )
    
    executor.register(
        "sessions_send",
        sessions_send,
        ToolDefinition(
            name="sessions_send",
            description="Send a message into another session",
            parameters={
                "session_key": ToolParameter(type="string", description="Target session key", required=True),
                "message": ToolParameter(type="string", description="Message to send", required=True)
            }
        )
    )
    
    executor.register(
        "sessions_spawn",
        sessions_spawn,
        ToolDefinition(
            name="sessions_spawn",
            description="Spawn a background sub-agent session",
            parameters={
                "task": ToolParameter(type="string", description="Task description", required=True),
                "cleanup": ToolParameter(type="string", description="Cleanup policy after completion", required=False)
            }
        )
    )


def create_web_tools(executor: ToolExecutor, sandboxed: bool = False):
    """创建 Web 工具"""
    
    async def web_search(query: str, count: int = 10) -> str:
        """搜索 Web"""
        # 简化实现：返回模拟结果
        return f"Web search results for: {query} (count: {count})"
    
    async def web_fetch(url: str, max_chars: int = 50000) -> str:
        """获取网页内容"""
        import aiohttp
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(url) as response:
                    text = await response.text()
                    return text[:max_chars]
        except Exception as e:
            return f"Error fetching {url}: {str(e)}"
    
    # 注册工具
    executor.register(
        "web_search",
        web_search,
        ToolDefinition(
            name="web_search",
            description="Search the web",
            parameters={
                "query": ToolParameter(type="string", description="Search query", required=True),
                "count": ToolParameter(type="integer", description="Number of results", required=False)
            }
        )
    )
    
    executor.register(
        "web_fetch",
        web_fetch,
        ToolDefinition(
            name="web_fetch",
            description="Fetch and extract readable content from a URL",
            parameters={
                "url": ToolParameter(type="string", description="URL to fetch", required=True),
                "max_chars": ToolParameter(type="integer", description="Maximum characters to return", required=False)
            }
        )
    )


def create_default_executor(workspace: str = "./workspace", sandboxed: bool = False, session_manager=None) -> ToolExecutor:
    """创建默认工具执行器"""
    executor = ToolExecutor(sandboxed=sandboxed, workspace=workspace)
    
    # 注册内置工具
    create_file_tools(executor, workspace)
    create_exec_tool(executor, sandboxed)
    create_session_tools(executor, session_manager)
    create_web_tools(executor, sandboxed)
    
    return executor
