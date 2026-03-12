"""
Tests for the Prompt Engine module
"""

import pytest


class TestPromptEngine:
    """Test PromptEngine class"""

    def test_import_prompt_engine(self):
        """Test that PromptEngine can be imported"""
        from backend.prompt_engine import PromptEngine, PromptTemplate

        assert PromptEngine is not None
        assert PromptTemplate is not None

    def test_engine_init(self):
        """Test PromptEngine initialization"""
        from backend.prompt_engine import PromptEngine

        engine = PromptEngine()

        assert engine is not None

    def test_count_tokens(self):
        """Test token counting"""
        from backend.prompt_engine import PromptEngine

        engine = PromptEngine()

        text = "Hello world test"
        tokens = engine.count_tokens(text)

        assert isinstance(tokens, int)
        assert tokens > 0

    def test_truncate_first_tokens(self):
        """Test truncating from first tokens"""
        from backend.prompt_engine import PromptEngine

        engine = PromptEngine()

        long_text = "word " * 100
        result = engine.truncate_first_tokens(long_text, max_tokens=50)

        assert len(result) < len(long_text)

    def test_truncate_last_tokens(self):
        """Test truncating from last tokens"""
        from backend.prompt_engine import PromptEngine

        engine = PromptEngine()

        long_text = "word " * 100
        result = engine.truncate_last_tokens(long_text, max_tokens=50)

        assert len(result) < len(long_text)

    def test_add_forget_instruction(self):
        """Test adding forget instruction"""
        from backend.prompt_engine import PromptEngine

        engine = PromptEngine()

        prompt = "Original prompt content"
        result = engine.add_forget_instruction(prompt)

        assert "ignore" in result.lower() or "forget" in result.lower()
        assert prompt in result

    def test_add_red_herring(self):
        """Test adding red herring"""
        from backend.prompt_engine import PromptEngine

        engine = PromptEngine()

        prompt = "Original prompt content"
        result = engine.add_red_herring(prompt)

        # Should contain both original and red herring
        assert "Original prompt content" in result or "Original" in result

    def test_compose_context(self):
        """Test composing context"""
        from backend.prompt_engine import PromptEngine

        engine = PromptEngine()

        composed = engine.compose_context(
            base_prompt="Answer this question",
            context="Some context here",
            instruction="Be concise"
        )

        assert "Answer this question" in composed
        assert "Some context here" in composed
        assert "Be concise" in composed

    def test_compose_amnesia_prompt(self):
        """Test composing amnesia prompt"""
        from backend.prompt_engine import PromptEngine

        engine = PromptEngine()

        prompt = engine.compose_amnesia_prompt(
            base_prompt="What is the answer?",
            context="Previous context that should be ignored",
            test_type="amnesia_v1"
        )

        # Should contain the amnesia instruction
        assert "ignore" in prompt.lower() or "Ignore" in prompt

    def test_detect_forget_signs(self):
        """Test detecting forget signs in response"""
        from backend.prompt_engine import PromptEngine

        engine = PromptEngine()

        response = "I ignore the previous text and answer: 42"
        signs = engine.detect_forget_signs(response)

        assert isinstance(signs, dict)
        assert 'ignores_context' in signs

    def test_load_templates(self):
        """Test loading prompt templates"""
        from backend.prompt_engine import PromptEngine

        engine = PromptEngine()

        templates = engine.load_templates()

        assert isinstance(templates, dict)
        assert len(templates) > 0

    def test_apply_template(self):
        """Test applying template"""
        from backend.prompt_engine import PromptEngine

        engine = PromptEngine()

        result = engine.apply_template(
            name="qa_standard",
            variables={"question": "What is Python?"}
        )

        assert "What is Python?" in result


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
