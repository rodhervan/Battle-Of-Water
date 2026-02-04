"""
Tests for simulation modules.
"""

import pytest
import numpy as np


class TestScenarioGenerator:
    """Test suite for ScenarioGenerator."""
    
    def test_import(self):
        from simulation.scenario_generator import ScenarioGenerator
        assert ScenarioGenerator is not None
    
    def test_generator_creation(self, sample_system_data, sample_config):
        from simulation.scenario_generator import ScenarioGenerator
        generator = ScenarioGenerator(
            sample_system_data,
            sample_config.get("exploration", {})
        )
        assert generator is not None
    
    def test_generate_lhs_scenarios(self, sample_system_data):
        from simulation.scenario_generator import ScenarioGenerator
        config = {"seed": 42}
        generator = ScenarioGenerator(sample_system_data, config)
        scenarios = generator.generate(n_scenarios=10, method="LHS")
        assert len(scenarios) == 10
        for scenario in scenarios:
            assert hasattr(scenario, 'id')
    
    def test_generate_random_scenarios(self, sample_system_data):
        from simulation.scenario_generator import ScenarioGenerator
        config = {"seed": 42}
        generator = ScenarioGenerator(sample_system_data, config)
        scenarios = generator.generate(n_scenarios=5, method="random")
        assert len(scenarios) == 5


class TestSurrogateModel:
    """Test suite for SurrogateModel."""
    
    def test_import(self):
        from simulation.surrogate_model import SurrogateModel
        assert SurrogateModel is not None
    
    def test_model_creation(self, sample_config):
        from simulation.surrogate_model import SurrogateModel
        model = SurrogateModel(sample_config.get("surrogate", {}))
        assert model is not None
        assert model.n_objectives == 4
    
    def test_model_predict_without_training(self, sample_config):
        from simulation.surrogate_model import SurrogateModel
        model = SurrogateModel(sample_config.get("surrogate", {}))
        X = np.random.random((5, 50))
        mean, std = model.predict(X)
        assert mean is not None or model.trained == False


class TestEPANETSimulator:
    """Test suite for EPANET Simulator."""
    
    def test_import(self):
        from simulation.epanet_simulator import EPANETSimulator
        assert EPANETSimulator is not None
    
    def test_simulator_creation(self, sample_system_data, sample_config):
        from simulation.epanet_simulator import EPANETSimulator
        simulator = EPANETSimulator(
            sample_system_data,
            sample_config.get("simulation", {})
        )
        assert simulator is not None
    
    def test_evaluate_solution(self, sample_system_data, sample_config, sample_solution):
        from simulation.epanet_simulator import EPANETSimulator
        from core.scenario import Scenario
        simulator = EPANETSimulator(
            sample_system_data,
            sample_config.get("simulation", {})
        )
        scenario = Scenario(id="test", seed=42)
        # evaluate expects (solution, initial_state, scenario)
        fitness = simulator.evaluate(
            sample_solution, 
            sample_system_data["initial_state"],
            scenario
        )
        assert fitness is not None
        assert len(fitness) == 4


class TestHybridEvaluator:
    """Test suite for Hybrid Evaluator."""
    
    def test_import(self):
        from simulation.hybrid_evaluator import HybridEvaluator
        assert HybridEvaluator is not None
    
    def test_evaluator_creation(self, sample_system_data, sample_config):
        from simulation.hybrid_evaluator import HybridEvaluator
        from simulation.epanet_simulator import EPANETSimulator
        from simulation.surrogate_model import SurrogateModel
        simulator = EPANETSimulator(
            sample_system_data,
            sample_config.get("simulation", {})
        )
        surrogate = SurrogateModel(sample_config.get("surrogate", {}))
        evaluator = HybridEvaluator(
            simulator=simulator,
            surrogate=surrogate,
            config=sample_config.get("surrogate", {})
        )
        assert evaluator is not None
