"""
Tests for the Evaluator module
"""

import pytest


class TestResponseEvaluator:
    """Test ResponseEvaluator class"""

    def test_import_evaluator(self):
        """Test that ResponseEvaluator can be imported"""
        from backend.evaluator import ResponseEvaluator, EvaluationResult, ResponseMetrics

        assert ResponseEvaluator is not None
        assert EvaluationResult is not None
        assert ResponseMetrics is not None

    def test_evaluator_init(self):
        """Test evaluator initialization"""
        from backend.evaluator import ResponseEvaluator

        evaluator = ResponseEvaluator()

        assert evaluator is not None

    def test_count_tokens(self):
        """Test token counting"""
        from backend.evaluator import ResponseEvaluator

        evaluator = ResponseEvaluator()

        text = "Hello world test"
        tokens = evaluator.count_tokens(text)

        assert isinstance(tokens, int)
        assert tokens > 0

    def test_length_analysis(self):
        """Test length analysis"""
        from backend.evaluator import ResponseEvaluator

        evaluator = ResponseEvaluator()

        text = "Hello world. This is a test. Another sentence here."
        metrics = evaluator.length_analysis(text)

        assert metrics.length_chars > 0
        assert metrics.length_words > 0
        assert metrics.length_tokens > 0
        assert metrics.sentence_count == 3

    def test_coherence_score_without_llm(self):
        """Test coherence score when LLM is not available"""
        from backend.evaluator import ResponseEvaluator

        evaluator = ResponseEvaluator()

        text = "Hello world. This is coherent text with connections."
        result = evaluator.coherence_score(text)

        assert result is not None
        assert hasattr(result, 'score')
        assert 0 <= result.score <= 10

    def test_factual_accuracy_without_llm(self):
        """Test factual accuracy when LLM is not available"""
        from backend.evaluator import ResponseEvaluator

        evaluator = ResponseEvaluator()

        response = "The sky is blue"
        ground_truth = "The sky appears blue due to Rayleigh scattering"

        result = evaluator.factual_accuracy(response, ground_truth)

        assert result is not None
        assert hasattr(result, 'score')
        assert 0 <= result.score <= 10


class TestResponseMetrics:
    """Test ResponseMetrics dataclass"""

    def test_metrics_creation(self):
        """Test creating ResponseMetrics"""
        from backend.evaluator import ResponseMetrics

        metrics = ResponseMetrics(
            length_chars=100,
            length_words=20,
            length_tokens=25,
            sentence_count=3,
            avg_sentence_length=6.67,
            unique_word_ratio=0.8,
            stop_word_ratio=0.3
        )

        assert metrics.length_chars == 100
        assert metrics.length_words == 20
        assert metrics.length_tokens == 25


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
