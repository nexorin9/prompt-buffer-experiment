"""
Tests for the Context Manager module
"""

import pytest


class TestContextManager:
    """Test ContextManager class"""

    def test_import_context_manager(self):
        """Test that ContextManager can be imported"""
        from backend.context_manager import ContextManager, ContextWindowTestRunner, create_log_file

        assert ContextManager is not None
        assert ContextWindowTestRunner is not None
        assert create_log_file is not None

    def test_count_tokens(self):
        """Test token counting functionality"""
        from backend.context_manager import ContextManager
        from backend.api_client import MockClient

        client = MockClient()
        cm = ContextManager(client=client)

        text = "Hello world, this is a test"
        tokens = cm.count_tokens(text)

        assert isinstance(tokens, int)
        assert tokens > 0

    def test_truncate_context_tail(self):
        """Test truncating context from tail"""
        from backend.context_manager import ContextManager

        cm = ContextManager()

        # Short text should not be truncated
        short_text = "Hello world"
        result = cm.truncate_context(short_text, max_tokens=100)

        assert result == short_text

    def test_truncate_context_cutoff(self):
        """Test truncating long text"""
        from backend.context_manager import ContextManager
        from backend.api_client import MockClient

        client = MockClient()
        cm = ContextManager(client=client)

        # Long text
        long_text = "word " * 1000
        result = cm.truncate_context(long_text, max_tokens=50)

        assert len(result) < len(long_text)

    def test_truncate_context_cutoff_no_client(self):
        """Test truncating with no client (uses tiktoken directly)"""
        from backend.context_manager import ContextManager

        cm = ContextManager()  # No client, should use tiktoken directly

        # Long text
        long_text = "word " * 1000
        result = cm.truncate_context(long_text, max_tokens=50)

        assert len(result) < len(long_text)

    def test_create_log_file(self):
        """Test log file creation"""
        from backend.context_manager import create_log_file
        import os

        log_file = create_log_file('logs/test.log')

        assert log_file is not None

        # Cleanup - use logging shutdown to release file handles on Windows
        import logging
        logger = logging.getLogger("context_test")
        for handler in logger.handlers[:]:
            logger.removeHandler(handler)
            handler.close()

        if os.path.exists('logs/test.log'):
            os.remove('logs/test.log')


class TestContextWindowTestRunner:
    """Test ContextWindowTestRunner class"""

    def test_import_runner(self):
        """Test that ContextWindowTestRunner can be imported"""
        from backend.context_manager import ContextWindowTestRunner

        assert ContextWindowTestRunner is not None

    def test_runner_init(self):
        """Test runner initialization"""
        from backend.context_manager import ContextManager, ContextWindowTestRunner
        from backend.api_client import MockClient

        client = MockClient()
        cm = ContextManager(client=client)
        runner = ContextWindowTestRunner(client, cm)

        assert runner.client == client
        assert runner.context_manager == cm
        assert len(runner.test_cases) == 0

    def test_add_test_case(self):
        """Test adding test cases"""
        from backend.context_manager import ContextManager, ContextWindowTestRunner
        from backend.api_client import MockClient

        client = MockClient()
        cm = ContextManager(client=client)
        runner = ContextWindowTestRunner(client, cm)

        runner.add_test_case(
            name="test_1",
            context_size=1000,
            prompt_template="Test prompt"
        )

        assert len(runner.test_cases) == 1
        assert runner.test_cases[0]['name'] == 'test_1'


class TestContextManagerNoClient:
    """Test ContextManager without client (uses tiktoken directly)"""

    def test_truncate_context_with_model(self):
        """Test truncation with explicit model"""
        from backend.context_manager import ContextManager

        cm = ContextManager()
        long_text = "word " * 500
        result = cm.truncate_context(long_text, max_tokens=50, model="gpt-4o-mini")
        assert len(result) < len(long_text)


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
