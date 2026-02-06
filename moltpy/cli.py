"""
Molt-Py CLI 界面

参考 OpenClaw 的 CLI 设计
"""

import argparse
import asyncio
import sys
import json
from typing import Optional
from .gateway import Gateway, GatewayConfig
from .session import get_session_manager, SessionKind

# 导入日志配置（延迟导入，避免循环依赖）
def _setup_logging():
    """延迟导入并设置日志"""
    try:
        import sys
        from pathlib import Path
        # 添加项目根目录到路径
        project_root = Path(__file__).parent.parent
        if str(project_root) not in sys.path:
            sys.path.insert(0, str(project_root))
        from util.logging_config import setup_default_logging
        setup_default_logging()
    except ImportError as e:
        # 如果 util 模块不可用，使用基本配置
        import logging
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        logging.warning(f"无法加载 util.logging_config，使用基本日志配置: {e}")


def create_parser() -> argparse.ArgumentParser:
    """创建 CLI 参数解析器"""
    parser = argparse.ArgumentParser(
        description="Molt-Py: Personal AI Assistant Framework",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    
    subparsers = parser.add_subparsers(dest="command", help="Available commands")
    
    # Gateway 命令
    gateway_parser = subparsers.add_parser("gateway", help="Run the Gateway server")
    gateway_parser.add_argument("--host", default="127.0.0.1", help="Host to bind")
    gateway_parser.add_argument("--port", type=int, default=18789, help="Port to bind")
    gateway_parser.add_argument("--verbose", action="store_true", help="Verbose output")
    gateway_parser.add_argument("--web", action="store_true", help="Enable Web UI")
    gateway_parser.add_argument("--web-port", type=int, default=8080, help="Web UI port")
    
    # Agent 命令
    agent_parser = subparsers.add_parser("agent", help="Send a message to the agent")
    agent_parser.add_argument("--message", "-m", help="Message to send")
    agent_parser.add_argument("--session", "-s", help="Session key")
    agent_parser.add_argument("--model", help="Model override")
    agent_parser.add_argument("--interactive", "-i", action="store_true", help="Interactive mode")
    
    # Message 命令
    msg_parser = subparsers.add_parser("message", help="Send a message")
    msg_parser.add_argument("--to", required=True, help="Recipient")
    msg_parser.add_argument("--message", "-m", required=True, help="Message content")
    
    # Sessions 命令
    sessions_parser = subparsers.add_parser("sessions", help="Manage sessions")
    sessions_parser.add_argument("action", choices=["list", "get", "delete", "spawn"], help="Action")
    sessions_parser.add_argument("--session", help="Session key")
    sessions_parser.add_argument("--task", help="Task for spawn")
    sessions_parser.add_argument("--model", help="Model for spawn")
    
    # Status 命令
    status_parser = subparsers.add_parser("status", help="Show status")
    
    # Tools 命令
    tools_parser = subparsers.add_parser("tools", help="List available tools")
    
    return parser


async def run_gateway_command(args):
    """运行 Gateway 命令"""
    config = GatewayConfig(
        host=args.host,
        port=args.port,
        verbose=args.verbose,
    )
    gateway = Gateway(config)
    
    if args.web:
        # 同时启动 Gateway 和 Web UI
        from .web import run_web_server
        print(f"Starting Gateway on {args.host}:{args.port}")
        print(f"Starting Web UI on http://{args.host}:{args.web_port}")
        
        await asyncio.gather(
            gateway.start(),
            run_web_server(gateway, args.host, args.web_port),
        )
    else:
        print(f"Starting Gateway on {args.host}:{args.port}")
        await gateway.start()


async def run_agent_command(args):
    """运行 Agent 命令"""
    import websockets
    import json
    
    config = GatewayConfig()
    gateway_url = f"ws://{config.host}:{config.port}"
    
    # 确保 Gateway 存在
    session_key = args.session
    
    if args.interactive:
        # 交互模式
        print("Molt-Py Agent (Interactive mode)")
        print("Type 'quit' to exit.")
        print("-" * 40)
        
        while True:
            try:
                message = input("You: ")
                if message.lower() in ["quit", "exit"]:
                    break
                
                # 连接到 Gateway 并发送消息
                try:
                    async with websockets.connect(gateway_url) as ws:
                        request = {
                            "id": "1",
                            "method": "agent.run",
                            "params": {
                                "sessionKey": session_key,
                                "message": message,
                            }
                        }
                        await ws.send(json.dumps(request))
                        response = await ws.recv()
                        data = json.loads(response)
                        
                        if "result" in data:
                            print(f"\nAgent: {data['result'].get('content', '')}\n")
                        else:
                            print(f"\nError: {data.get('error', 'Unknown error')}\n")
                        
                        session_key = data.get("result", {}).get("sessionKey", session_key)
                except websockets.exceptions.ConnectionRefused:
                    print(f"\n错误: 无法连接到 Gateway ({gateway_url})")
                    print("请先运行: uv run molt-py gateway\n")
                    break
                except Exception as e:
                    print(f"\n错误: {e}\n")
                    
            except KeyboardInterrupt:
                break
    else:
        # 单次消息
        if not args.message:
            print("Error: --message is required")
            return
        
        # 连接到 Gateway
        try:
            async with websockets.connect(gateway_url) as ws:
                request = {
                    "id": "1",
                    "method": "agent.run",
                    "params": {
                        "sessionKey": session_key,
                        "message": args.message,
                        "model": args.model,
                    }
                }
                await ws.send(json.dumps(request))
                response = await ws.recv()
                data = json.loads(response)
                
                if "result" in data:
                    print(data["result"].get("content", ""))
                else:
                    print(f"Error: {data.get('error', 'Unknown error')}")
        except websockets.exceptions.ConnectionRefused:
            print(f"错误: 无法连接到 Gateway ({gateway_url})")
            print("请先运行: uv run molt-py gateway")
        except Exception as e:
            print(f"错误: {e}")


async def run_message_command(args):
    """运行 Message 命令"""
    print(f"Sending message to {args.to}: {args.message}")


async def run_sessions_command(args):
    """运行 Sessions 命令"""
    import websockets
    import json
    
    config = GatewayConfig()
    gateway_url = f"ws://{config.host}:{config.port}"
    
    try:
        async with websockets.connect(gateway_url) as ws:
            if args.action == "list":
                request = {
                    "id": "1",
                    "method": "sessions.list",
                    "params": {},
                }
            elif args.action == "get":
                request = {
                    "id": "1",
                    "method": "sessions.get",
                    "params": {"sessionKey": args.session},
                }
            elif args.action == "delete":
                request = {
                    "id": "1",
                    "method": "sessions.delete",
                    "params": {"sessionKey": args.session},
                }
            elif args.action == "spawn":
                request = {
                    "id": "1",
                    "method": "sessions.spawn",
                    "params": {
                        "task": args.task,
                        "model": args.model,
                    },
                }
            
            await ws.send(json.dumps(request))
            response = await ws.recv()
            data = json.loads(response)
            
            if "result" in data:
                print(json.dumps(data["result"], indent=2))
            else:
                print(f"Error: {data.get('error')}")
    except websockets.exceptions.ConnectionRefused:
        print(f"错误: 无法连接到 Gateway ({gateway_url})")
        print("请先运行: uv run molt-py gateway")
    except Exception as e:
        print(f"错误: {e}")


async def run_status_command(args):
    """运行 Status 命令"""
    import websockets
    import json
    
    config = GatewayConfig()
    gateway_url = f"ws://{config.host}:{config.port}"
    
    try:
        async with websockets.connect(gateway_url) as ws:
            request = {
                "id": "1",
                "method": "status",
                "params": {},
            }
            await ws.send(json.dumps(request))
            response = await ws.recv()
            data = json.loads(response)
            
            if "result" in data:
                print(json.dumps(data["result"], indent=2))
            else:
                print(f"Error: {data.get('error')}")
    except websockets.exceptions.ConnectionRefused:
        print(f"错误: 无法连接到 Gateway ({gateway_url})")
        print("请先运行: uv run molt-py gateway")
    except Exception as e:
        print(f"错误: {e}")


async def run_tools_command(args):
    """运行 Tools 命令"""
    import websockets
    import json
    
    config = GatewayConfig()
    gateway_url = f"ws://{config.host}:{config.port}"
    
    try:
        async with websockets.connect(gateway_url) as ws:
            request = {
                "id": "1",
                "method": "tools.list",
                "params": {},
            }
            await ws.send(json.dumps(request))
            response = await ws.recv()
            data = json.loads(response)
            
            if "result" in data:
                tools = data["result"].get("tools", [])
                for tool in tools:
                    print(f"\n{tool['name']}:")
                    print(f"  {tool['description']}")
                    params = tool.get("parameters", {})
                    if params:
                        print("  Parameters:")
                        for name, info in params.items():
                            print(f"    - {name} ({info.get('type')}): {info.get('description', '')}")
    except websockets.exceptions.ConnectionRefused:
        print(f"错误: 无法连接到 Gateway ({gateway_url})")
        print("请先运行: uv run molt-py gateway")
    except Exception as e:
        print(f"错误: {e}")


def main():
    """主入口"""
    # 初始化日志系统
    _setup_logging()
    
    parser = create_parser()
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        return
    
    # 根据命令运行
    command_runs = {
        "gateway": run_gateway_command,
        "agent": run_agent_command,
        "message": run_message_command,
        "sessions": run_sessions_command,
        "status": run_status_command,
        "tools": run_tools_command,
    }
    
    run_func = command_runs.get(args.command)
    if run_func:
        asyncio.run(run_func(args))
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
