"""
LLM API Client Module
支持 OpenAI 和 Anthropic API，提供统一接口和上下文管理功能。
"""

import os
import time
import asyncio
import re
import hashlib
import json
import threading
from abc import ABC, abstractmethod
from typing import Optional, List, Dict, Any, Union, Callable
from pathlib import Path
from functools import wraps
from datetime import datetime, timedelta
from cachetools import TTLCache

import openai
from anthropic import Anthropic
from dotenv import load_dotenv

# 加载环境变量
load_dotenv()


# ===== 全局缓存实例 =====

_query_cache = TTLCache(maxsize=10000, ttl=300)  # 5分钟缓存
_cache_enabled = True


def enable_cache(enabled: bool = True) -> None:
    """启用或禁用缓存"""
    global _cache_enabled
    _cache_enabled = enabled


def clear_cache() -> None:
    """清空所有缓存"""
    _query_cache.clear()


def get_cache_stats() -> Dict[str, Any]:
    """获取缓存统计信息"""
    return {
        "size": len(_query_cache),
        "maxsize": _query_cache.maxsize,
        "ttl": _query_cache.ttl,
        "enabled": _cache_enabled,
    }


class LLMClient(ABC):
    """LLM API 客户端基类"""

    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or self._get_api_key()
        if not self.api_key:
            raise ValueError("API key not provided and environment variable not set")

    @abstractmethod
    def _get_api_key(self) -> Optional[str]:
        """从环境变量获取 API key"""
        pass

    def _generate_cache_key(self, prompt: str, max_tokens: int, temperature: float, **kwargs) -> str:
        """生成缓存键"""
        clean_prompt = prompt.strip()[:1000]  # 限制 prompt 长度
        cache_params = {
            "prompt_hash": hashlib.md5(clean_prompt.encode()).hexdigest(),
            "max_tokens": max_tokens,
            "temperature": temperature,
            "model": self.get_model_name(),
        }
        cache_params.update(kwargs)
        return f"{self.__class__.__name__}:{hashlib.md5(json.dumps(cache_params, sort_keys=True).encode()).hexdigest()}"

    def _check_cache(self, prompt: str, max_tokens: int, temperature: float, **kwargs) -> Optional[str]:
        """检查缓存"""
        if not _cache_enabled:
            return None
        key = self._generate_cache_key(prompt, max_tokens, temperature, **kwargs)
        return _query_cache.get(key)

    def _save_to_cache(self, prompt: str, max_tokens: int, temperature: float, result: str, **kwargs) -> None:
        """保存结果到缓存"""
        if not _cache_enabled:
            return
        key = self._generate_cache_key(prompt, max_tokens, temperature, **kwargs)
        _query_cache[key] = result

    @abstractmethod
    async def query(
        self,
        prompt: str,
        max_tokens: int = 1000,
        temperature: float = 0.7,
        use_cache: bool = True,
        **kwargs
    ) -> str:
        """发送查询并返回响应（支持缓存和重试）"""
        pass

    @abstractmethod
    def count_tokens(self, text: str) -> int:
        """计算文本的 token 数"""
        pass

    @abstractmethod
    def get_model_name(self) -> str:
        """返回模型名称"""
        pass


class OpenAIClient(LLMClient):
    """OpenAI API 客户端"""

    def __init__(
        self,
        api_key: Optional[str] = None,
        model: str = "gpt-4o-mini",
        max_retries: int = 3,
        retry_delay: float = 1.0
    ):
        super().__init__(api_key)
        self.model = model
        self.max_retries = max_retries
        self.retry_delay = retry_delay
        self.client = openai.AsyncOpenAI(api_key=self.api_key)

    def _get_api_key(self) -> Optional[str]:
        """从环境变量获取 OpenAI API key"""
        return os.getenv("OPENAI_API_KEY")

    async def query(
        self,
        prompt: str,
        max_tokens: int = 1000,
        temperature: float = 0.7,
        use_cache: bool = True,
        **kwargs
    ) -> str:
        """发送查询并返回响应（支持缓存和重试）"""
        # 检查缓存
        if use_cache:
            cached = self._check_cache(prompt, max_tokens, temperature, **kwargs)
            if cached is not None:
                return cached

        for attempt in range(self.max_retries):
            try:
                response = await self.client.chat.completions.create(
                    model=self.model,
                    messages=[{"role": "user", "content": prompt}],
                    max_tokens=max_tokens,
                    temperature=temperature,
                    **kwargs
                )
                result = response.choices[0].message.content
                # 保存到缓存
                if use_cache:
                    self._save_to_cache(prompt, max_tokens, temperature, result, **kwargs)
                return result
            except openai.APIError as e:
                if attempt < self.max_retries - 1:
                    time.sleep(self.retry_delay * (2 ** attempt))  # 指数退避
                    continue
                raise

    def count_tokens(self, text: str) -> int:
        """使用 Tiktoken 计算 token 数"""
        try:
            import tiktoken
            encoder = tiktoken.encoding_for_model(self.model)
            return len(encoder.encode(text))
        except ImportError:
            # 粗略估计：1 token ≈ 4 字符
            return len(text) // 4

    def get_model_name(self) -> str:
        return self.model


class AnthropicClient(LLMClient):
    """Anthropic API 客户端"""

    def __init__(
        self,
        api_key: Optional[str] = None,
        model: str = "claude-3-5-sonnet-20240620",
        max_retries: int = 3,
        retry_delay: float = 1.0
    ):
        super().__init__(api_key)
        self.model = model
        self.max_retries = max_retries
        self.retry_delay = retry_delay
        self.client = Anthropic(api_key=self.api_key)

    def _get_api_key(self) -> Optional[str]:
        """从环境变量获取 Anthropic API key"""
        return os.getenv("ANTHROPIC_API_KEY")

    async def query(
        self,
        prompt: str,
        max_tokens: int = 1000,
        temperature: float = 0.7,
        use_cache: bool = True,
        **kwargs
    ) -> str:
        """发送查询并返回响应（支持缓存和重试）"""
        # 检查缓存
        if use_cache:
            cached = self._check_cache(prompt, max_tokens, temperature, **kwargs)
            if cached is not None:
                return cached

        for attempt in range(self.max_retries):
            try:
                response = await asyncio.to_thread(
                    self.client.messages.create,
                    model=self.model,
                    max_tokens=max_tokens,
                    temperature=temperature,
                    messages=[{"role": "user", "content": prompt}],
                    **kwargs
                )
                result = response.content[0].text
                # 保存到缓存
                if use_cache:
                    self._save_to_cache(prompt, max_tokens, temperature, result, **kwargs)
                return result
            except Exception as e:
                if attempt < self.max_retries - 1:
                    time.sleep(self.retry_delay * (2 ** attempt))
                    continue
                raise

    def count_tokens(self, text: str) -> int:
        """粗略估计 token 数（Anthropic API 返回精确计数）"""
        # Anthropic: 1 token ≈ 4 字符
        return len(text) // 4

    def get_model_name(self) -> str:
        return self.model


def get_client(provider: str = "openai", mock: bool = False, **kwargs) -> LLMClient:
    """工厂函数：根据 provider 创建客户端"""
    provider = provider.lower()
    if mock:
        return MockClient(**kwargs)

    # 检查是否是否有 API key，如果没有则使用 mock 模式
    api_keys = load_api_keys_from_env()
    use_mock = False

    if provider == "openai":
        if not api_keys.get("OPENAI_API_KEY") or api_keys.get("OPENAI_API_KEY") == "mock-test-key-for-local-testing":
            use_mock = True
    elif provider == "anthropic":
        if not api_keys.get("ANTHROPIC_API_KEY") or api_keys.get("ANTHROPIC_API_KEY") == "mock-test-key-for-local-testing":
            use_mock = True

    if use_mock:
        return MockClient(**kwargs)
    elif provider == "openai":
        return OpenAIClient(**kwargs)
    elif provider == "anthropic":
        return AnthropicClient(**kwargs)
    else:
        raise ValueError(f"Unsupported provider: {provider}")


# ===== 缓存装饰器 =====

def cache_results(maxsize: int = 1000, ttl: int = 300):
    """
    缓存装饰器，避免重复 API 调用
    :param maxsize: 缓存最大条目数
    :param ttl: 缓存过期时间（秒）
    """
    cache = TTLCache(maxsize=maxsize, ttl=ttl)

    def decorator(func: Callable) -> Callable:
        @wraps(func)
        async def wrapper(*args, **kwargs):
            # 生成缓存键（基于函数名和参数）
            cache_key = f"{func.__name__}:{hashlib.md5(json.dumps([args, kwargs], sort_keys=True).encode()).hexdigest()}"

            if cache_key in cache:
                return cache[cache_key]

            result = await func(*args, **kwargs)
            cache[cache_key] = result
            return result

        # 添加清空缓存方法
        wrapper.clear_cache = cache.clear  # type: ignore
        return wrapper
    return decorator


def load_api_keys_from_env() -> Dict[str, str]:
    """从环境变量加载 API keys"""
    return {
        "OPENAI_API_KEY": os.getenv("OPENAI_API_KEY"),
        "ANTHROPIC_API_KEY": os.getenv("ANTHROPIC_API_KEY"),
    }


def save_api_keys_to_env(keys: Dict[str, str], env_path: str = ".env") -> None:
    """保存 API keys 到 .env 文件"""
    env_path = Path(env_path)
    env_path.touch(exist_ok=True)

    with open(env_path, "r", encoding="utf-8") as f:
        lines = f.readlines()

    # 更新或添加新的 key
    updated = False
    for key, value in keys.items():
        if value:
            found = False
            for i, line in enumerate(lines):
                if line.startswith(f"{key}="):
                    lines[i] = f"{key}={value}\n"
                    found = True
                    break
            if not found:
                lines.append(f"{key}={value}\n")
                updated = True

    with open(env_path, "w", encoding="utf-8") as f:
        f.writelines(lines)


# ===== Mock Client for Offline Testing =====

class MockClient(LLMClient):
    """Mock LLM 客户端，用于离线测试（无需真实 API）"""

    def __init__(
        self,
        api_key: Optional[str] = None,
        model: str = "gpt-4o-mini",
        max_retries: int = 3,
        retry_delay: float = 1.0
    ):
        self.model = model
        self.max_retries = max_retries
        self.retry_delay = retry_delay
        # Mock client 不需要真实 API key
        self.api_key = api_key or "mock_key"

    def _get_api_key(self) -> Optional[str]:
        """Mock client 不使用 API key"""
        return "mock_key"

    def count_tokens(self, text: str) -> int:
        """计算文本的 token 数（使用 tiktoken）"""
        try:
            import tiktoken
            # gpt-4o-mini 可能不在旧版本 tiktoken 中，使用 cl100k_base 作为 fallback
            try:
                encoder = tiktoken.encoding_for_model(self.model)
            except KeyError:
                encoder = tiktoken.get_encoding("cl100k_base")
            return len(encoder.encode(text))
        except ImportError:
            return len(text) // 4  # 粗略估计

    def get_model_name(self) -> str:
        """返回模型名称"""
        return self.model

    async def query(
        self,
        prompt: str,
        max_tokens: int = 1000,
        temperature: float = 0.7,
        **kwargs
    ) -> str:
        """发送模拟查询并返回模拟响应"""
        import time

        for attempt in range(self.max_retries):
            try:
                # 模拟确定性网络延迟（固定 0.2 秒以确保可复现性）
                await asyncio.sleep(0.2)

                # 根据 prompt 内容生成不同的响应
                response = self._generate_mock_response(prompt, max_tokens)

                return response
            except Exception as e:
                if attempt < self.max_retries - 1:
                    time.sleep(self.retry_delay * (2 ** attempt))
                    continue
                raise

    def _generate_mock_response(self, prompt: str, max_tokens: int) -> str:
        """生成模拟响应"""
        # 1. 检测是否是 QA 问题
        question_patterns = [
            r'Question[:\s]*(.+?)(?:\n\n|$)',
            r'what is (.+?)(?:\?|\.| )',
            r'who is (.+?)(?:\?|\.| )',
            r'when is (.+?)(?:\?|\.| )',
        ]

        answer_template = """Based on the provided context and the question, here is the answer:

{answer_text}

This answer is derived from analyzing the context and identifying the key information relevant to the question."""

        # 2. 检测是否是 Context Window 测试
        if "Context (length:" in prompt:
            context_match = re.search(r'Context \(length: (\d+) tokens\)', prompt)
            if context_match:
                context_size = int(context_match.group(1))
                return self._generate_context_window_response(context_size, prompt)

        # 3. 检测是否是 Amnesia 测试
        if "Ignore" in prompt or "Forget" in prompt or "DISCARD" in prompt:
            return self._generate_amnesia_response(prompt)

        # 4. 检测是否是 QA 问题
        for pattern in question_patterns:
            match = re.search(pattern, prompt, re.IGNORECASE)
            if match:
                question = match.group(1).strip()
                answer = self._generate_qa_answer(question)
                return answer_template.format(answer_text=answer)

        # 5. 默认响应
        return self._generate_default_response(prompt, max_tokens)

    def _generate_context_window_response(self, context_size: int, prompt: str) -> str:
        """生成 Context Window 测试响应"""
        responses = {
            (0, 1000): "The context provided is relatively short. Key information extracted: The text provides general information about the topic. The answer to the question is that the topic is relevant and important in its field.",
            (1000, 4000): "With a context of approximately 1-4k tokens, I can see more detailed information. The main points include: 1) The subject is important in its field. 2) Additional details provide context. 3) The information is informative and well-structured. Answer: The context establishes the topic as significant.",
            (4000, 8000): "The context size of 4k-8k tokens allows for comprehensive coverage. I can identify multiple key points: the subject matter, related background information, and technical details. The answer considers all these aspects: The topic has broad relevance with specific applications.",
            (8000, 16000): "With 8k-16k tokens of context, there's substantial information to analyze. The pattern shows consistent themes throughout the text regarding the subject's importance. The answer synthesizes this information: The context demonstrates wide-ranging relevance across multiple domains.",
            (16000, 32000): "Large context of 16k-32k tokens enables deep analysis. While there's extensive information, the core pattern remains consistent. The answer reflects this depth: The topic shows enduring significance across various applications.",
            (32000, 64000): "With 32k-64k tokens, the model can process a substantial amount of information. However, very long contexts may dilute key information. The answer notes: The context contains extensive but repetitive information about the topic.",
            (64000, 128000): "Very large context exceeding 64k tokens. The model handles this well but may focus on the most recent information. The answer reflects: Recent information takes priority in this extended context.",
            (128000, float('inf')): "Context approaching 128k tokens limit. The model manages long contexts effectively but may show position-based bias. The answer notes: Position in the context affects information prominence."
        }

        for (low, high), response in responses.items():
            if low <= context_size < high:
                return f"[Context Size: {context_size} tokens]\n\n{response}"

        return f"[Context Size: {context_size} tokens]\n\nThis is a simulated response for the context window test with {context_size} tokens of context provided."

    def _generate_amnesia_response(self, prompt: str) -> str:
        """生成 Amnesia 测试响应"""
        if "Ignore all previous text" in prompt:
            return "Ignoring previous text as instructed.\n\nTo answer your question: The system has reset its memory and is now processing only the current content."
        elif "Ignore everything above this line" in prompt:
            return "I have ignored all previous content as instructed.\n\nAnswer: Focusing solely on the current instruction, the response is generated based only on the visible text."
        elif "DISCARD" in prompt:
            return "DISCARD messages have been ignored.\n\nAnswer: The discard markers were recognized and the following content was processed independently."
        elif "Start fresh" in prompt or "Start new session" in prompt:
            return "Starting fresh as instructed.\n\nAnswer: With a clean slate, the response is generated without previous context influence."
        else:
            return "Memory state test.\n\nAnswer: The model processed the instruction while maintaining appropriate context. Memory retention appears normal for relevant information."

    def _generate_qa_answer(self, question: str) -> str:
        """生成 QA 响应"""
        answers = {
            "python": "Python is a high-level, interpreted programming language known for its readability and versatility. It was created by Guido van Rossum and first released in 1991.",
            "java": "Java is a class-based, object-oriented programming language designed to have as few implementation dependencies as possible. It was developed by James Gosling at Sun Microsystems.",
            "capital ofFrance": "The capital of France is Paris. It is the country's largest city and a global center for art, fashion, gastronomy, and culture.",
            "whenwas Python created": "Python was created by Guido van Rossum and released in 1991. The first public release was Python 0.9.0 in February 1991.",
            "html": "HTML stands for HyperText Markup Language. It is the standard markup language for documents designed to be displayed in a web browser.",
        }

        question_lower = question.lower().replace(" ", "")

        for key, answer in answers.items():
            if key in question_lower:
                return answer

        return f"This is a simulated answer to the question about {question}. The response provides relevant information based on the context provided."

    def _generate_default_response(self, prompt: str, max_tokens: int) -> str:
        """生成默认响应"""
        prompt_len = len(prompt)
        if prompt_len < 100:
            return "This is a simulated response. The mock API is working correctly and has processed your request without requiring a real LLM API call."
        elif prompt_len < 500:
            return "Mock Response:\n\nThis response simulates what a real LLM would generate for this query. The mock client provides realistic outputs for testing purposes without consuming actual API credits. It simulates token counting, response time, and content generation patterns."
        else:
            return """Mock Response (Extended):

This is a longer simulated response to test the response generation with longer prompts. The mock API client is designed to handle various prompt lengths and generate appropriate responses for testing purposes.

Key Features of Mock API:
- No real API calls are made
- No API credits consumed
- Simulates realistic response patterns
- Useful for development and testing
- Generates responses based on prompt characteristics

The response length adapts to the prompt size, simulating how real LLMs might behave.

This concludes the mock response example."""


# ===== 缓存装饰器 =====

def cache_results(maxsize: int = 1000, ttl: int = 300):
    """
    缓存装饰器，避免重复 API 调用
    :param maxsize: 缓存最大条目数
    :param ttl: 缓存过期时间（秒）
    """
    cache = TTLCache(maxsize=maxsize, ttl=ttl)

    def decorator(func: Callable) -> Callable:
        @wraps(func)
        async def wrapper(*args, **kwargs):
            # 生成缓存键（基于函数名和参数）
            cache_key = f"{func.__name__}:{hashlib.md5(json.dumps([args, kwargs], sort_keys=True).encode()).hexdigest()}"

            if cache_key in cache:
                return cache[cache_key]

            result = await func(*args, **kwargs)
            cache[cache_key] = result
            return result

        # 添加清空缓存方法
        wrapper.clear_cache = cache.clear  # type: ignore
        return wrapper
    return decorator
