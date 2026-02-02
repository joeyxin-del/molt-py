"""
Molt-Py LLM API 集成

支持 Anthropic Claude 和 OpenAI GPT 模型
"""

import os
import json
import logging
from typing import Any, Dict, List, Optional

try:
    from dotenv import load_dotenv
    # 尝试加载 .env 文件，如果失败则忽略
    try:
        load_dotenv()
    except Exception as e:
        logging.warning(f"Failed to load .env file: {e}. Using environment variables only.")
except ImportError:
    pass

logger = logging.getLogger(__name__)


class LLMProvider:
    """LLM 提供者基类"""
    
    async def chat(
        self,
        messages: List[Dict[str, Any]],
        tools: Optional[List[Dict[str, Any]]] = None,
        model: str = "anthropic/claude-opus-4-5",
        temperature: float = 0.7,
    ) -> Dict[str, Any]:
        """
        调用 LLM API
        
        Returns:
            {
                "content": str,
                "tool_calls": List[Dict] (可选)
            }
        """
        raise NotImplementedError


class AnthropicProvider(LLMProvider):
    """Anthropic Claude API 提供者"""
    
    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or os.getenv("ANTHROPIC_API_KEY")
        if not self.api_key:
            logger.warning("ANTHROPIC_API_KEY not set, using simulator")
    
    async def chat(
        self,
        messages: List[Dict[str, Any]],
        tools: Optional[List[Dict[str, Any]]] = None,
        model: str = "claude-3-5-sonnet-20241022",
        temperature: float = 0.7,
    ) -> Dict[str, Any]:
        """调用 Anthropic API"""
        if not self.api_key:
            # 回退到模拟器
            return await self._simulate(messages, tools, model)
        
        try:
            import httpx
            
            # 提取模型名称（去除前缀）
            model_name = model.replace("anthropic/", "").replace("claude-", "claude-")
            
            # 准备消息格式
            system_message = None
            conversation_messages = []
            
            for msg in messages:
                if msg.get("role") == "system":
                    system_message = msg.get("content", "")
                else:
                    conversation_messages.append({
                        "role": msg.get("role", "user"),
                        "content": msg.get("content", ""),
                    })
            
            # 准备请求
            url = "https://api.anthropic.com/v1/messages"
            headers = {
                "x-api-key": self.api_key,
                "anthropic-version": "2023-06-01",
                "content-type": "application/json",
            }
            
            payload = {
                "model": model_name,
                "max_tokens": 4096,
                "temperature": temperature,
                "messages": conversation_messages,
            }
            
            if system_message:
                payload["system"] = system_message
            
            if tools:
                # 转换工具格式
                payload["tools"] = [
                    {
                        "name": tool["name"],
                        "description": tool.get("description", ""),
                        "input_schema": {
                            "type": "object",
                            "properties": {
                                name: {
                                    "type": param.get("type", "string"),
                                    "description": param.get("description", ""),
                                }
                                for name, param in tool.get("parameters", {}).items()
                            },
                            "required": [
                                name
                                for name, param in tool.get("parameters", {}).items()
                                if param.get("required", False)
                            ],
                        },
                    }
                    for tool in tools
                ]
            
            # 发送请求
            async with httpx.AsyncClient(timeout=60.0) as client:
                response = await client.post(url, headers=headers, json=payload)
                response.raise_for_status()
                data = response.json()
            
            # 解析响应
            content = ""
            tool_calls = []
            
            for block in data.get("content", []):
                if block.get("type") == "text":
                    content += block.get("text", "")
                elif block.get("type") == "tool_use":
                    tool_calls.append({
                        "id": block.get("id", ""),
                        "name": block.get("name", ""),
                        "arguments": json.dumps(block.get("input", {})),
                    })
            
            return {
                "content": content,
                "tool_calls": tool_calls if tool_calls else None,
            }
            
        except Exception as e:
            logger.error(f"Anthropic API error: {e}")
            # 回退到模拟器
            return await self._simulate(messages, tools, model)
    
    async def _simulate(
        self,
        messages: List[Dict[str, Any]],
        tools: Optional[List[Dict[str, Any]]],
        model: str,
    ) -> Dict[str, Any]:
        """模拟响应"""
        last_message = messages[-1] if messages else {}
        user_content = last_message.get("content", "")
        
        content = f"[模拟模式] 收到消息: {user_content}"
        return {"content": content, "tool_calls": None}


class OpenAIProvider(LLMProvider):
    """OpenAI GPT API 提供者"""
    
    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or os.getenv("OPENAI_API_KEY")
        if not self.api_key:
            logger.warning("OPENAI_API_KEY not set, using simulator")
    
    async def chat(
        self,
        messages: List[Dict[str, Any]],
        tools: Optional[List[Dict[str, Any]]] = None,
        model: str = "gpt-4-turbo-preview",
        temperature: float = 0.7,
    ) -> Dict[str, Any]:
        """调用 OpenAI API"""
        if not self.api_key:
            return await self._simulate(messages, tools, model)
        
        try:
            import httpx
            
            # 提取模型名称
            model_name = model.replace("openai/", "")
            
            # 准备请求
            url = "https://api.openai.com/v1/chat/completions"
            headers = {
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            }
            
            payload = {
                "model": model_name,
                "messages": messages,
                "temperature": temperature,
            }
            
            if tools:
                payload["tools"] = [
                    {
                        "type": "function",
                        "function": {
                            "name": tool["name"],
                            "description": tool.get("description", ""),
                            "parameters": {
                                "type": "object",
                                "properties": {
                                    name: {
                                        "type": param.get("type", "string"),
                                        "description": param.get("description", ""),
                                    }
                                    for name, param in tool.get("parameters", {}).items()
                                },
                                "required": [
                                    name
                                    for name, param in tool.get("parameters", {}).items()
                                    if param.get("required", False)
                                ],
                            },
                        },
                    }
                    for tool in tools
                ]
                payload["tool_choice"] = "auto"
            
            # 发送请求
            async with httpx.AsyncClient(timeout=60.0) as client:
                response = await client.post(url, headers=headers, json=payload)
                response.raise_for_status()
                data = response.json()
            
            # 解析响应
            choice = data.get("choices", [{}])[0]
            message = choice.get("message", {})
            
            content = message.get("content", "")
            tool_calls = None
            
            if message.get("tool_calls"):
                tool_calls = [
                    {
                        "id": tc.get("id", ""),
                        "name": tc.get("function", {}).get("name", ""),
                        "arguments": tc.get("function", {}).get("arguments", "{}"),
                    }
                    for tc in message.get("tool_calls", [])
                ]
            
            return {
                "content": content or "",
                "tool_calls": tool_calls,
            }
            
        except Exception as e:
            logger.error(f"OpenAI API error: {e}")
            return await self._simulate(messages, tools, model)
    
    async def _simulate(
        self,
        messages: List[Dict[str, Any]],
        tools: Optional[List[Dict[str, Any]]],
        model: str,
    ) -> Dict[str, Any]:
        """模拟响应"""
        last_message = messages[-1] if messages else {}
        user_content = last_message.get("content", "")
        
        content = f"[模拟模式] 收到消息: {user_content}"
        return {"content": content, "tool_calls": None}


class MinimaxProvider(LLMProvider):
    """Minimax API 提供者"""
    
    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or os.getenv("MINIMAX_API_KEY")
        if not self.api_key:
            logger.warning("MINIMAX_API_KEY not set, using simulator")
    
    async def chat(
        self,
        messages: List[Dict[str, Any]],
        tools: Optional[List[Dict[str, Any]]] = None,
        model: str = "abab6.5s-chat",
        temperature: float = 0.7,
    ) -> Dict[str, Any]:
        """调用 Minimax API"""
        if not self.api_key:
            return await self._simulate(messages, tools, model)
        
        try:
            import httpx
            
            # 提取模型名称
            model_name = model.replace("minimax/", "")
            
            # 准备消息格式 - Minimax API v2 使用 OpenAI/Anthropic 兼容格式
            # 根据 Minimax API v2 文档，消息格式应该是：
            # [{"role": "user", "content": "..."}, {"role": "assistant", "content": "..."}]
            # 注意：v2 API 使用小写的 role 值（user, assistant, system）
            messages_list = []
            for i, msg in enumerate(messages):
                # 获取角色，可能是字符串或枚举值
                role = msg.get("role")
                
                # 调试日志
                if role is None or role == "":
                    logger.warning(f"Message {i} has empty or None role: {msg}")
                    continue
                
                # 处理枚举值
                if hasattr(role, "value"):
                    role = role.value
                
                # 转换为字符串并小写（v2 API 使用小写）
                role = str(role).strip().lower()
                
                # 再次检查是否为空
                if not role:
                    logger.warning(f"Message {i} has empty role after conversion: {msg}")
                    continue
                
                content = msg.get("content", "")
                if content is None:
                    content = ""
                content = str(content).strip()
                
                # 跳过空内容的消息
                if not content:
                    logger.debug(f"Message {i} has empty content, skipping")
                    continue
                
                # Minimax API v2 角色映射（使用小写：user, assistant, system）
                # v2 API 兼容 OpenAI 格式，直接使用 role 和 content
                if role == "system":
                    # system 消息保留
                    messages_list.append({
                        "role": "system",
                        "content": content
                    })
                elif role == "user":
                    messages_list.append({
                        "role": "user",
                        "content": content
                    })
                elif role == "assistant":
                    messages_list.append({
                        "role": "assistant",
                        "content": content
                    })
                elif role == "tool":
                    # tool 消息通常不需要发送，跳过
                    logger.debug(f"Message {i} is tool message, skipping")
                    continue
                else:
                    # 未知角色，记录警告并跳过
                    logger.warning(f"Message {i}: Unknown role '{role}' (type: {type(msg.get('role'))}), skipping. Full message: {msg}")
                    continue
                
                logger.debug(f"Added message {i}: role={role}, content_length={len(content)}")
            
            # 确保至少有一条消息
            if not messages_list:
                logger.error(f"No valid messages to send to Minimax API. Original messages: {messages}")
                return await self._simulate(messages, tools, model)
            
            # 处理 system 消息：如果第一条是 system，将其内容合并到第一条 user 消息中
            # 因为 Minimax API 要求第一条消息必须是 user
            system_content = None
            if messages_list[0].get("role") == "system":
                system_content = messages_list[0].get("content", "")
                messages_list = messages_list[1:]  # 移除 system 消息
            
            # 确保第一条消息是 user 类型（Minimax v2 API 要求）
            if not messages_list or messages_list[0].get("role") != "user":
                user_msg = {
                    "role": "user",
                    "content": "你好"
                }
                # 如果有 system 内容，合并到 user 消息中
                if system_content:
                    user_msg["content"] = system_content + "\n\n" + user_msg["content"]
                messages_list.insert(0, user_msg)
            elif system_content:
                # 如果有 system 内容且第一条是 user，合并到第一条 user 消息中
                messages_list[0]["content"] = system_content + "\n\n" + messages_list[0]["content"]
            
            # 最终验证：确保所有消息都有有效的 role 和 content
            validated_messages = []
            for i, msg in enumerate(messages_list):
                role = msg.get("role")
                content = msg.get("content")
                
                # 严格验证 role
                if not role:
                    logger.error(f"Message {i} missing role: {msg}")
                    continue
                
                role = str(role).strip().lower()
                if role not in ["user", "assistant", "system"]:
                    logger.error(f"Message {i} has invalid role '{role}': {msg}")
                    continue
                
                # 严格验证 content
                if not content:
                    logger.warning(f"Message {i} has empty content, skipping: {msg}")
                    continue
                
                content = str(content).strip()
                if not content:
                    logger.warning(f"Message {i} has empty content after strip, skipping: {msg}")
                    continue
                
                validated_messages.append({
                    "role": role,  # 小写：user, assistant, system
                    "content": content
                })
            
            if not validated_messages:
                logger.error(f"No valid messages after validation. Original messages_list: {messages_list}")
                return await self._simulate(messages, tools, model)
            
            # 再次确保第一条消息是 user
            if validated_messages[0]["role"] != "user":
                logger.warning("First message is not user, prepending user message")
                validated_messages.insert(0, {
                    "role": "user",
                    "content": "你好"
                })
            
            # 最终检查：确保所有消息格式正确
            for i, msg in enumerate(validated_messages):
                if "role" not in msg or not msg["role"]:
                    raise ValueError(f"Message {i} missing role: {msg}")
                if msg["role"] not in ["user", "assistant", "system"]:
                    raise ValueError(f"Message {i} has invalid role '{msg['role']}': {msg}")
                if "content" not in msg or not msg["content"]:
                    raise ValueError(f"Message {i} missing or empty content: {msg}")
            
            # 准备请求 - Minimax API v2 格式（使用 OpenAI 兼容格式）
            url = "https://api.minimax.chat/v1/text/chatcompletion_v2"
            headers = {
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            }
            
            # Minimax API 可能需要 bot_setting 参数
            # 根据 Minimax API 文档，某些版本需要这个参数
            payload = {
                "model": model_name,
                "messages": validated_messages,
                "temperature": temperature,
                "stream": False,
            }
            
            # 尝试添加 bot_setting（某些 Minimax API 版本需要）
            # 如果不需要，API 会忽略它
            # payload["bot_setting"] = [{"bot_name": "AI助手", "content": "你是一个有用的AI助手"}]
            
            # 记录最终 payload 用于调试
            logger.info(f"Sending to Minimax API: model={model_name}, messages_count={len(validated_messages)}")
            
            # 发送前最后验证：确保所有消息都有有效的 role 和 content
            for i, msg in enumerate(validated_messages):
                role = msg.get("role", "")
                content = msg.get("content", "")
                if not role or role not in ["user", "assistant", "system"]:
                    logger.error(f"CRITICAL: Message {i} has invalid role '{role}': {msg}")
                    raise ValueError(f"Invalid role in message {i}: '{role}'")
                if not content:
                    logger.error(f"CRITICAL: Message {i} has empty content: {msg}")
                    raise ValueError(f"Empty content in message {i}")
                logger.info(f"Message {i}: role='{role}', content_len={len(content)}, content_preview='{content[:50]}...'")
            
            # 记录完整的 payload（用于调试）
            import json as json_module
            payload_str = json_module.dumps(payload, ensure_ascii=False, indent=2)
            logger.info(f"Full payload being sent:\n{payload_str}")
            
            # 发送请求
            async with httpx.AsyncClient(timeout=60.0) as client:
                response = await client.post(url, headers=headers, json=payload)
                
                # 检查响应状态码
                if response.status_code != 200:
                    error_text = response.text
                    logger.error(f"Minimax API HTTP error {response.status_code}: {error_text}")
                    raise Exception(f"API returned {response.status_code}: {error_text}")
                
                # 解析 JSON 响应
                try:
                    data = response.json()
                except Exception as e:
                    logger.error(f"Minimax API JSON parse error: {e}, response text: {response.text[:500]}")
                    raise Exception(f"Failed to parse API response: {e}")
                
                # 记录完整响应用于调试
                logger.debug(f"Minimax API response: {json.dumps(data, ensure_ascii=False, indent=2)}")
                
                # 检查 Minimax 特定的错误响应
                if "base_resp" in data:
                    base_resp = data["base_resp"]
                    if "status_code" in base_resp and base_resp["status_code"] != 0:
                        error_msg = base_resp.get("status_msg", "未知错误")
                        status_code = base_resp.get("status_code", "unknown")
                        logger.error(f"Minimax API error (status_code={status_code}): {error_msg}")
                        logger.error(f"Full response: {json.dumps(data, ensure_ascii=False, indent=2)}")
                        logger.error(f"Payload that caused error:\n{json.dumps(payload, ensure_ascii=False, indent=2)}")
                        # 检查错误消息中是否包含更多信息
                        if "invalid role" in error_msg.lower():
                            logger.error("可能是消息格式问题，尝试检查每个消息的 sender_type 字段")
                            for i, msg in enumerate(validated_messages):
                                logger.error(f"Message {i}: {json.dumps(msg, ensure_ascii=False)}")
                        # 不抛出异常，让后续代码处理错误消息
            
            # 解析响应 - Minimax 响应格式
            content = ""
            tool_calls = None
            
            # Minimax 响应格式: {"choices": [{"message": {"content": "..."}}]}
            # 或者: {"reply": "..."}
            if "choices" in data and data["choices"] is not None and len(data["choices"]) > 0:
                choice = data["choices"][0]
                if "message" in choice:
                    message = choice["message"]
                    if "content" in message:
                        content = message["content"]
                    elif "text" in message:
                        content = message["text"]
                elif "text" in choice:
                    content = choice["text"]
                elif "delta" in choice and "content" in choice["delta"]:
                    content = choice["delta"]["content"]
            
            # 如果没有找到内容，尝试其他字段
            if not content:
                if "reply" in data:
                    content = data["reply"]
                elif "base_resp" in data and "status_msg" in data["base_resp"]:
                    # Minimax 错误响应格式
                    error_msg = data["base_resp"]["status_msg"]
                    logger.error(f"Minimax API error: {error_msg}")
                    content = f"[错误] {error_msg}"
                elif "base_resp" in data:
                    # 检查是否有其他响应字段
                    base_resp = data["base_resp"]
                    if "status_code" in base_resp and base_resp["status_code"] != 0:
                        error_msg = base_resp.get("status_msg", "未知错误")
                        logger.error(f"Minimax API error: {error_msg}")
                        content = f"[错误] {error_msg}"
            
            # 如果仍然没有内容，记录原始响应用于调试
            if not content:
                logger.warning(f"Minimax API response format unexpected: {data}")
                content = "[错误] 无法解析 API 响应"
            
            return {
                "content": content or "",
                "tool_calls": tool_calls,
            }
            
        except Exception as e:
            # 详细记录错误信息
            error_msg = str(e) if e else "Unknown error"
            error_type = type(e).__name__
            logger.error(f"Minimax API error ({error_type}): {error_msg}")
            logger.exception("Minimax API exception details:")  # 这会记录完整的堆栈跟踪
            return await self._simulate(messages, tools, model)
    
    async def _simulate(
        self,
        messages: List[Dict[str, Any]],
        tools: Optional[List[Dict[str, Any]]],
        model: str,
    ) -> Dict[str, Any]:
        """模拟响应"""
        last_message = messages[-1] if messages else {}
        user_content = last_message.get("content", "")
        
        content = f"[模拟模式] 收到消息: {user_content}"
        return {"content": content, "tool_calls": None}


class LLMClient:
    """统一的 LLM 客户端"""
    
    def __init__(self):
        self.anthropic = AnthropicProvider()
        self.openai = OpenAIProvider()
        self.minimax = MinimaxProvider()
    
    async def chat(
        self,
        messages: List[Dict[str, Any]],
        tools: Optional[List[Dict[str, Any]]] = None,
        model: str = "anthropic/claude-opus-4-5",
        temperature: float = 0.7,
    ) -> Dict[str, Any]:
        """调用 LLM"""
        # 根据模型选择提供者
        if model.startswith("anthropic/") or model.startswith("claude-"):
            return await self.anthropic.chat(messages, tools, model, temperature)
        elif model.startswith("openai/") or model.startswith("gpt-"):
            return await self.openai.chat(messages, tools, model, temperature)
        elif model.startswith("minimax/") or model.startswith("abab"):
            return await self.minimax.chat(messages, tools, model, temperature)
        else:
            # 默认使用 Anthropic
            return await self.anthropic.chat(messages, tools, model, temperature)


# 全局客户端实例
_llm_client: Optional[LLMClient] = None


def get_llm_client() -> LLMClient:
    """获取 LLM 客户端单例"""
    global _llm_client
    if _llm_client is None:
        _llm_client = LLMClient()
    return _llm_client

