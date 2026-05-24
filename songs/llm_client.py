import json
import logging
import os
from abc import ABC, abstractmethod

import httpx
from openai import OpenAI

logger = logging.getLogger(__name__)


class ToolCall:
    def __init__(self, id, name, arguments):
        self.id = id
        self.name = name
        self.arguments = arguments


class ChatResponse:
    def __init__(self, content, tool_calls=None):
        self.content = content or ""
        self.tool_calls = tool_calls or []


class LLMProvider(ABC):
    @abstractmethod
    def chat(self, messages, tools=None):
        pass


class OpenAICompatProvider(LLMProvider):
    def __init__(self, api_key, base_url, model):
        timeout = httpx.Timeout(60.0, connect=15.0)
        proxy_url = os.environ.get("LLM_PROXY", "")
        http_client = httpx.Client(proxy=proxy_url) if proxy_url else None
        self.client = OpenAI(
            api_key=api_key,
            base_url=base_url,
            timeout=timeout,
            max_retries=2,
            http_client=http_client,
        )
        self.model = model

    def chat(self, messages, tools=None):
        kwargs = dict(
            model=self.model,
            messages=messages,
            temperature=0.7,
            max_tokens=1024,
        )
        if tools:
            kwargs["tools"] = tools
            kwargs["tool_choice"] = "auto"

        resp = self.client.chat.completions.create(**kwargs)
        msg = resp.choices[0].message

        tool_calls = []
        if msg.tool_calls:
            for tc in msg.tool_calls:
                try:
                    args = json.loads(tc.function.arguments)
                except json.JSONDecodeError:
                    logger.warning("Failed to parse tool call arguments: %s",
                                   tc.function.arguments[:200])
                    args = {}
                tool_calls.append(ToolCall(
                    id=tc.id,
                    name=tc.function.name,
                    arguments=args,
                ))

        return ChatResponse(content=msg.content, tool_calls=tool_calls)


class DeepSeekProvider(OpenAICompatProvider):
    def __init__(self, api_key):
        super().__init__(
            api_key=api_key,
            base_url="https://api.deepseek.com/v1",
            model=os.environ.get("LLM_MODEL", "deepseek-chat"),
        )


class QwenProvider(OpenAICompatProvider):
    def __init__(self, api_key):
        super().__init__(
            api_key=api_key,
            base_url=os.environ.get("LLM_BASE_URL", "https://dashscope.aliyuncs.com/compatible-mode/v1"),
            model=os.environ.get("LLM_MODEL", "qwen-turbo"),
        )


class GeminiProvider(OpenAICompatProvider):
    def __init__(self, api_key):
        super().__init__(
            api_key=api_key,
            base_url="https://generativelanguage.googleapis.com/v1beta/openai/",
            model=os.environ.get("LLM_MODEL", "gemini-2.0-flash"),
        )
