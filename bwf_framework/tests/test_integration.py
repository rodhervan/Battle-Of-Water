"""
Integration tests for the BWF Framework.
"""

import pytest
import numpy as np


class TestDataLoadingIntegration:
    """Integration tests for data loading pipeline."""
    
    def test_full_data_loading_pipeline(self, data_path):
        if data_path is None:
            pytest.skip("BWF data not available")
        from utils.data_loader import BWFDataLoader
        from simulation.epanet_simulator import EPANETSimulator
        loader = BWFDataLoader(data_path)
        system_data = loader.load_all()
        simulator = EPANETSimulator(system_data, {})
        assert simulator is not None


class TestOptimizationIntegration:
    """Integration tests for optimization pipeline."""
    
    def test_moea_engine_creation(self, sample_system_data, sample_config):
        from optimization.moea_engine import MOEAEngine
        
        class MockEvaluator:
            def evaluate(self, solution, scenario=None):
                return np.random.random(4)
        
        config = sample_config.get("optimization", {}).copy()
        config["population_size"] = 10
        config["n_generations"] = 2
        
        engine = MOEAEngine(evaluator=MockEvaluator(), config=config)
        assert engine is not None


class TestRobustnessIntegration:
    """Integration tests for robustness analysis."""
    
    def test_robustness_metrics_calculation(self):
        from robustness.metrics import calculate_robustness_metrics
        np.random.seed(42)
        fitness_matrix = np.column_stack([
            1e8 + np.random.randn(10) * 1e7,
            50000 + np.random.randn(10) * 5000,
            0.95 + np.random.randn(10) * 0.02,
            0.04 + np.random.randn(10) * 0.005,
        ])
        metrics = calculate_robustness_metrics(fitness_matrix)
        assert "mean" in metrics
        assert "cv" in metrics


class TestScenarioIntegration:
    """Integration tests for scenario generation."""
    
    def test_scenario_generation(self, sample_system_data):
        from simulation.scenario_generator import ScenarioGenerator
        generator = ScenarioGenerator(sample_system_data, {"seed": 42})
        scenarios = generator.generate(n_scenarios=5, method="random")
        assert len(scenarios) == 5


class TestEndToEndPipeline:
    """End-to-end pipeline tests."""
    
    def test_mini_pipeline(self, sample_system_data, sample_config):
        from core.coordinator import DAPPCoordinator
        from simulation.scenario_generator import ScenarioGenerator
        from core.solution import Solution
        
        coordinator = DAPPCoordinator(
            sample_system_data,
            sample_config.get("dapp", {})
        )
        generator = ScenarioGenerator(sample_system_data, {"seed": 42})
        scenarios = generator.generate(n_scenarios=5, method="random")
        solution = Solution(
            n_sources=sample_system_data["n_sources"],
            n_connections=sample_system_data["n_connections"]
        )
        solution.fitness = np.array([1e8, 50000, 0.95, 0.04])
        
        assert coordinator is not None
        assert len(scenarios) == 5
        assert solution.fitness is not None
    
    def test_solution_roundtrip(self, sample_system_data):
        from core.solution import Solution
        original = Solution(
            n_sources=sample_system_data["n_sources"],
            n_connections=sample_system_data["n_connections"],
            n_years=10,
            n_provinces=12
        )
        original.policies.budget_allocation = np.array([1/12] * 12)
        vector = original.to_vector()
        recreated = Solution.from_vector(
            vector, original.n_sources, original.n_connections,
            original.n_years, original.n_provinces
        )
        np.testing.assert_array_almost_equal(
            original.policies.budget_allocation,
            recreated.policies.budget_allocation
        )
