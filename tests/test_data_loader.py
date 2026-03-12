"""
Tests for the Data Loader module
"""

import pytest
import json


class TestDataLoader:
    """Test DataLoader class"""

    def test_import_data_loader(self):
        """Test that DataLoader can be imported"""
        from backend.data_loader import DataLoader, QAExample

        assert DataLoader is not None
        assert QAExample is not None

    def test_dataloader_init(self):
        """Test DataLoader initialization"""
        from backend.data_loader import DataLoader

        loader = DataLoader()

        assert loader is not None

    def test_create_sample_squad(self):
        """Test creating sample SQuAD data"""
        from backend.data_loader import DataLoader

        loader = DataLoader()

        # Create samples
        loader.create_sample_squad(20)

        # Check file was created
        import os
        assert os.path.exists('data/sample_squad.json')

        # Cleanup
        os.remove('data/sample_squad.json')

    def test_load_squad_sample(self):
        """Test loading SQuAD sample"""
        from backend.data_loader import DataLoader

        loader = DataLoader()

        samples = loader.load_squad_sample(n=5, seed=42)

        assert len(samples) == 5

        # Check sample structure
        for sample in samples:
            assert hasattr(sample, 'id')
            assert hasattr(sample, 'question')
            assert hasattr(sample, 'answer')
            assert hasattr(sample, 'context')

    def test_generate_test_pairs(self):
        """Test generating test pairs"""
        from backend.data_loader import DataLoader

        loader = DataLoader()

        pairs = loader.generate_test_pairs(
            question="What is Python?",
            answer="Python is a programming language",
            context_lengths=[100, 500, 1000]
        )

        assert len(pairs) == 3
        assert pairs[0]['context_tokens'] > 0


class TestQAExample:
    """Test QAExample dataclass"""

    def test_example_creation(self):
        """Test creating QAExample"""
        from backend.data_loader import QAExample

        example = QAExample(
            id="test_001",
            question="What is Python?",
            answer="Python is a programming language",
            context="Python is a high-level programming language...",
            is_impossible=False
        )

        assert example.id == "test_001"
        assert example.question == "What is Python?"
        assert example.answer == "Python is a programming language"
        assert example.is_impossible is False


class TestExternalFunctions:
    """Test external functions in data_loader module"""

    def test_load_qa_data(self):
        """Test load_qa_data function"""
        from backend.data_loader import load_qa_data

        samples = load_qa_data(dataset='squad', n=5)

        # Sample has 20 questions, expect 5 samples
        assert len(samples) == 5

    def test_load_qa_data_truthfulqa(self):
        """Test load_qa_data with truthfulqa"""
        from backend.data_loader import load_qa_data

        samples = load_qa_data(dataset='truthfulqa', n=3)

        assert len(samples) == 3


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
