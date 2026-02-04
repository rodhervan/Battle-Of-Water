"""
Tests for robustness modules: robustness_module.py, metrics.py
"""

import pytest
import numpy as np


class TestRobustnessMetrics:
    """Test suite for robustness metrics."""
    
    def test_import(self):
        """Test that metrics module can be imported."""
        from robustness.metrics import calculate_robustness_metrics
        assert calculate_robustness_metrics is not None
    
    def test_calculate_robustness_metrics_basic(self):
        """Test basic robustness metrics calculation."""
        from robustness.metrics import calculate_robustness_metrics
        
        # Create sample fitness matrix (n_scenarios x 4 objectives)
        fitness_matrix = np.array([
            [1e8, 50000, 0.95, 0.04],
            [1.1e8, 52000, 0.93, 0.045],
            [0.9e8, 48000, 0.97, 0.035],
            [1.2e8, 55000, 0.92, 0.05],
            [0.95e8, 49000, 0.96, 0.038],
        ])
        
        metrics = calculate_robustness_metrics(fitness_matrix)
        
        assert "mean" in metrics
        assert "std" in metrics
        assert "cv" in metrics
        assert len(metrics["mean"]) == 4
    
    def test_calculate_robustness_with_thresholds(self):
        """Test robustness metrics with custom thresholds."""
        from robustness.metrics import calculate_robustness_metrics
        
        fitness_matrix = np.array([
            [1e8, 50000, 0.95, 0.04],
            [6e8, 120000, 0.90, 0.07],  # Fails multiple thresholds
        ])
        
        thresholds = {
            "debt": 5e8,
            "ghg": 1e5,
            "reliability": 0.93,
            "affordability": 0.06,
        }
        
        metrics = calculate_robustness_metrics(fitness_matrix, thresholds)
        
        assert metrics is not None
        # Check prob_failure key (not failure_prob)
        assert "prob_failure" in metrics
        assert len(metrics["prob_failure"]) == 4
    
    def test_metrics_keys(self):
        """Test that all expected keys are present in metrics."""
        from robustness.metrics import calculate_robustness_metrics
        
        fitness_matrix = np.random.random((10, 4))
        fitness_matrix[:, 2] = 0.9 + 0.1 * np.random.random(10)  # reliability
        
        metrics = calculate_robustness_metrics(fitness_matrix)
        
        expected_keys = ["mean", "std", "cv", "p5", "p25", "p50", "p75", "p95",
                        "prob_failure", "snr", "iqr"]
        
        for key in expected_keys:
            assert key in metrics, f"Missing key: {key}"


class TestRobustnessModule:
    """Test suite for RobustnessModule."""
    
    def test_import(self):
        """Test that robustness_module can be imported."""
        from robustness.robustness_module import RobustnessModule
        assert RobustnessModule is not None
    
    def test_module_creation(self, sample_config):
        """Test creating a robustness module."""
        from robustness.robustness_module import RobustnessModule
        
        class MockEvaluator:
            def evaluate(self, solution, scenario):
                return np.random.random(4)
        
        module = RobustnessModule(
            evaluator=MockEvaluator(),
            config=sample_config.get("robustness", {})
        )
        
        assert module is not None
    
    def test_module_thresholds(self, sample_config):
        """Test that module reads thresholds from config."""
        from robustness.robustness_module import RobustnessModule
        
        class MockEvaluator:
            def evaluate(self, solution, scenario):
                return np.random.random(4)
        
        config = {
            "cv_threshold": 0.25,
            "failure_thresholds": {
                "debt": 1e9,
                "ghg": 200000,
            }
        }
        
        module = RobustnessModule(
            evaluator=MockEvaluator(),
            config=config
        )
        
        assert module.cv_threshold == 0.25
