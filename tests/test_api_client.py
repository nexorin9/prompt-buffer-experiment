"""
Tests for the API Client module
"""

import pytest
from unittest.mock import Mock, patch, AsyncMock
import os


class TestLLMClient:
    """Test LLMClient base class functionality"""

    def test_import_clients(self):
        """Test that client classes can be imported"""
        from backend.api_client import LLMClient, OpenAIClient, AnthropicClient, get_client

        assert LLMClient is not None
        assert OpenAIClient is not None
        assert AnthropicClient is not None
        assert get_client is not None

    def test_get_client_factory_openai(self):
        """Test get_client factory function with OpenAI"""
        from backend.api_client import get_client

        # 默认使用 mock 模式（无需真实 API key）
        client = get_client(provider='openai')
        assert client is not None
        assert client.get_model_name() is not None

    def test_get_client_factory_openai_with_real_key(self):
        """Test get_client with mocked real API key that doesn't exist"""
        from backend.api_client import get_client

        # 即使有 mock key，也会使用 mock client（不触发真实 API）
        env_backup = os.environ.copy()
        os.environ['OPENAI_API_KEY'] = 'sk-mock-test-key-for-local-testing'
        try:
            client = get_client(provider='openai')
            # 应该返回 mock client 而不是报错
            assert client is not None
        finally:
            os.environ.clear()
            os.environ.update(env_backup)

    def test_openai_client_init(self):
        """Test OpenAIClient initialization"""
        from backend.api_client import OpenAIClient

        # Mock environment variable
        with patch.dict(os.environ, {'OPENAI_API_KEY': 'test-key'}):
            client = OpenAIClient()

            assert client.api_key == 'test-key'
            assert client.model == 'gpt-4o-mini'
            assert client.max_retries == 3


class TestOpenAIClient:
    """Test OpenAIClient specific functionality"""

    @pytest.mark.asyncio
    async def test_openai_client_count_tokens(self):
        """Test OpenAIClient token counting"""
        from backend.api_client import OpenAIClient

        client = OpenAIClient(model='gpt-4o-mini')

        # Test token counting
        text = "Hello world"
        tokens = client.count_tokens(text)

        assert isinstance(tokens, int)
        assert tokens > 0


class TestAnthropicClient:
    """Test AnthropicClient specific functionality"""

    @pytest.mark.asyncio
    async def test_anthropic_client_init(self):
        """Test AnthropicClient initialization"""
        from backend.api_client import AnthropicClient

        with patch.dict(os.environ, {'ANTHROPIC_API_KEY': 'test-key'}):
            client = AnthropicClient()

            assert client.api_key == 'test-key'
            assert client.model == 'claude-3-5-sonnet-20240620'
            assert client.max_retries == 3

    @pytest.mark.asyncio
    async def test_anthropic_client_count_tokens(self):
        """Test AnthropicClient token counting"""
        from backend.api_client import AnthropicClient

        with patch.dict(os.environ, {'ANTHROPIC_API_KEY': 'test-key'}):
            client = AnthropicClient()

            text = "Hello world"
            tokens = client.count_tokens(text)

            assert isinstance(tokens, int)


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
