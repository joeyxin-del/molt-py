"""
Molt-Py LLM API 集成

支持 Anthropic Claude 和 OpenAI GPT 模型
"""

import os
import json
import logging
from typing import Any, Dict, List, Optional
from dotenv import load_dotenv

load_dotenv()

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


class LLMClient:
    """统一的 LLM 客户端"""
    
    def __init__(self):
        self.anthropic = AnthropicProvider()
        self.openai = OpenAIProvider()
    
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

