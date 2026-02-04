"""
Integration tests for main.py - BWFFramework

Tests the complete pipeline and all framework components working together.
"""

import pytest
import numpy as np
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock
import tempfile
import yaml


class TestBWFFrameworkCreation:
    """Test BWFFramework instantiation and configuration."""
    
    def test_import(self):
        """Test that main module can be imported."""
        from main import BWFFramework
        assert BWFFramework is not None
    
    def test_framework_creation_with_config(self, sample_config):
        """Test creating framework with configuration dict."""
        from main import BWFFramework
        
        framework = BWFFramework(sample_config)
        
        assert framework is not None
        assert framework.config == sample_config
        assert framework.seed == sample_config.get("framework", {}).get("seed", 42)
    
    def test_framework_lazy_loading(self, sample_config):
        """Test that components are lazily initialized."""
        from main import BWFFramework
        
        framework = BWFFramework(sample_config)
        
        # Components should be None before use
        assert framework._coordinator is None
        assert framework._moea_engine is None
        assert framework._simulator is None
        assert framework._surrogate is None
    
    def test_framework_from_config_file(self):
        """Test creating framework from config file."""
        from main import BWFFramework
        
        # Create temporary config file
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            config = {
                "framework": {"seed": 123, "verbose": False},
                "optimization": {"population_size": 20},
            }
            yaml.dump(config, f)
            config_path = f.name
        
        try:
            framework = BWFFramework.from_config(config_path)
            assert framework is not None
            assert framework.seed == 123
        finally:
            Path(config_path).unlink()


class TestBWFFrameworkDataLoading:
    """Test data loading functionality."""
    
    def test_load_system_data(self, sample_config, data_path):
        """Test loading system data from BWF directory."""
        if data_path is None:
            pytest.skip("BWF data not available")
        
        from main import BWFFramework
        
        framework = BWFFramework(sample_config)
        framework.load_system_data(data_path)
        
        assert framework.system_data is not None
        assert "sources" in framework.system_data
        assert "connections" in framework.system_data
        assert framework._simulator is not None
    
    def test_load_system_data_initializes_simulator(self, sample_config, data_path):
        """Test that loading data initializes the EPANET simulator."""
        if data_path is None:
            pytest.skip("BWF data not available")
        
        from main import BWFFramework
        from simulation.epanet_simulator import EPANETSimulator
        
        framework = BWFFramework(sample_config)
        
        # Before loading
        assert framework._simulator is None
        
        # After loading
        framework.load_system_data(data_path)
        assert framework._simulator is not None
        assert isinstance(framework._simulator, EPANETSimulator)


class TestBWFFrameworkPhases:
    """Test individual pipeline phases."""
    
    def test_define_base_actions(self, sample_config):
        """Test base action definition."""
        from main import BWFFramework
        
        framework = BWFFramework(sample_config)
        actions = framework._define_base_actions()
        
        assert len(actions) > 0
        assert all("id" in a for a in actions)
        assert all("type" in a for a in actions)
    
    def test_identify_vulnerabilities(self, sample_config):
        """Test vulnerability identification."""
        from main import BWFFramework
        
        framework = BWFFramework(sample_config)
        
        # Mock results
        results = {
            "fitness": [np.random.random(4) for _ in range(10)],
            "scenarios": [Mock() for _ in range(10)]
        }
        
        vulns = framework._identify_vulnerabilities(results)
        
        assert isinstance(vulns, dict)
        assert "regions" in vulns
    
    def test_identify_atps(self, sample_config):
        """Test ATP identification."""
        from main import BWFFramework
        
        framework = BWFFramework(sample_config)
        
        vulnerabilities = {"ACT-01": {"regions": []}}
        atps = framework._identify_atps(vulnerabilities)
        
        assert isinstance(atps, list)
    
    def test_apply_topsis(self, sample_config, sample_solution):
        """Test TOPSIS final selection."""
        from main import BWFFramework
        from core.solution import Solution
        
        framework = BWFFramework(sample_config)
        
        # Create mock solutions
        solutions = [sample_solution]
        weights = [0.25, 0.25, 0.25, 0.25]
        
        best = framework._apply_topsis(solutions, weights)
        
        assert best is not None
    
    def test_generate_masterplan_structure(self, sample_config, sample_solution):
        """Test masterplan generation structure."""
        from main import BWFFramework
        
        framework = BWFFramework(sample_config)
        
        # Mock policy
        mock_policy = None
        
        # Need to mock solution.to_yaml_stage
        sample_solution.to_yaml_stage = Mock(return_value={"year": 2026, "actions": []})
        
        masterplan = framework._generate_masterplan(sample_solution, mock_policy)
        
        assert "metadata" in masterplan
        assert "stage_1" in masterplan
        assert "framework_version" in masterplan["metadata"]


class TestBWFFrameworkIntegration:
    """Full integration tests with mocked components."""
    
    def test_exploration_phase_with_mock(self, sample_config, sample_system_data):
        """Test exploration phase with mocked simulator."""
        from main import BWFFramework
        
        framework = BWFFramework(sample_config)
        framework.system_data = sample_system_data
        
        # Mock simulator
        framework._simulator = Mock()
        framework._simulator.evaluate_action = Mock(return_value=np.random.random(4))
        
        # Run exploration
        framework._run_exploration()
        
        # Should have created scenario generator and ATPs
        assert framework._scenario_generator is not None
        assert hasattr(framework, 'atps')
    
    def test_pathway_design_phase_with_mock(self, sample_config, sample_system_data):
        """Test pathway design phase."""
        from main import BWFFramework
        
        framework = BWFFramework(sample_config)
        framework.system_data = sample_system_data
        framework.atps = []  # From exploration
        
        # Run pathway design
        framework._run_pathway_design()
        
        assert framework._coordinator is not None
        assert framework.pathways is not None
    
    def test_optimization_phase_with_mock(self, sample_config, sample_system_data, sample_pathway):
        """Test optimization phase components initialization."""
        from main import BWFFramework
        from optimization.moea_engine import MOEAEngine
        from simulation.hybrid_evaluator import HybridEvaluator
        
        # Test that optimization components can be created
        framework = BWFFramework(sample_config)
        framework.system_data = sample_system_data
        framework.pathways = [sample_pathway]
        
        # Mock simulator and surrogate
        mock_evaluator = Mock()
        mock_evaluator.evaluate = Mock(return_value=np.random.random(4))
        
        # Create MOEA engine directly with mock
        engine = MOEAEngine(evaluator=mock_evaluator, config=sample_config.get("optimization", {}))
        
        assert engine is not None
        assert engine.evaluator is not None
    
    def test_robustness_phase_with_mock(self, sample_config, sample_system_data, sample_solution):
        """Test robustness module creation."""
        from main import BWFFramework
        from robustness.robustness_module import RobustnessModule
        
        # Test robustness module can be created
        mock_evaluator = Mock()
        mock_evaluator.evaluate = Mock(return_value=np.random.random(4))
        
        module = RobustnessModule(
            evaluator=mock_evaluator,
            config=sample_config.get("robustness", {})
        )
        
        assert module is not None
        assert hasattr(module, 'analyze')
    
    def test_rl_phase_with_mock(self, sample_config, sample_system_data, sample_solution):
        """Test RL agent creation and pretraining."""
        from main import BWFFramework
        from learning.rl_agent import RLAgent
        
        # Test RL agent can be created
        agent = RLAgent(
            system_data=sample_system_data,
            config=sample_config.get("rl", {})
        )
        
        assert agent is not None
        assert hasattr(agent, 'pretrain_from_solutions')
        
        # Test pretraining doesn't crash
        agent.pretrain_from_solutions([sample_solution])
        assert True  # No crash = success
    
    def test_final_selection_phase(self, sample_config, sample_solution):
        """Test final selection phase."""
        from main import BWFFramework
        
        framework = BWFFramework(sample_config)
        framework.robust_solutions = [sample_solution]
        framework.trained_policy = None
        
        # Mock solution method
        sample_solution.to_yaml_stage = Mock(return_value={"year": 2026})
        
        # Run selection
        framework._run_final_selection()
        
        assert framework.final_masterplan is not None


class TestBWFFrameworkEndToEnd:
    """End-to-end tests with real data (if available)."""
    
    def test_mini_pipeline_with_real_data(self, sample_config, data_path):
        """Test a minimal pipeline with real BWF data."""
        if data_path is None:
            pytest.skip("BWF data not available")
        
        from main import BWFFramework
        
        # Use minimal config for speed
        mini_config = sample_config.copy()
        mini_config["exploration"] = {"n_scenarios": 5, "seed": 42}
        mini_config["optimization"] = {"population_size": 5, "n_generations": 2}
        mini_config["robustness"] = {"n_scenarios": 3}
        mini_config["rl"] = {"n_episodes": 10}
        mini_config["surrogate"] = {"enabled": False}
        
        framework = BWFFramework(mini_config)
        framework.load_system_data(data_path)
        
        # Test that data was loaded correctly
        assert len(framework.system_data["sources"]) > 0
        assert len(framework.system_data["connections"]) > 0
        
        # Test exploration phase only (fastest)
        framework._run_exploration()
        assert framework._scenario_generator is not None
    
    def test_save_masterplan(self, sample_config, sample_solution):
        """Test saving masterplan to file."""
        from main import BWFFramework
        
        framework = BWFFramework(sample_config)
        
        # Create mock masterplan
        framework.final_masterplan = {
            "metadata": {"version": "0.1.0"},
            "stage_1": {"actions": []},
        }
        
        with tempfile.TemporaryDirectory() as tmpdir:
            output_path = Path(tmpdir) / "test_masterplan.yaml"
            framework.save_masterplan(str(output_path))
            
            assert output_path.exists()
            
            # Verify content
            with open(output_path) as f:
                loaded = yaml.safe_load(f)
            assert "metadata" in loaded


class TestCLIMain:
    """Test CLI entry point."""
    
    def test_main_import(self):
        """Test that main function can be imported."""
        from main import main
        assert main is not None
    
    def test_main_help(self):
        """Test --help doesn't crash."""
        from click.testing import CliRunner
        from main import main
        
        runner = CliRunner()
        result = runner.invoke(main, ['--help'])
        
        assert result.exit_code == 0
        assert 'BWF Framework' in result.output
    
    def test_main_missing_config(self):
        """Test error handling for missing config."""
        from click.testing import CliRunner
        from main import main
        
        runner = CliRunner()
        result = runner.invoke(main, ['--config', 'nonexistent.yaml'])
        
        # Should fail gracefully
        assert result.exit_code != 0


class TestFrameworkStateManagement:
    """Test framework state management."""
    
    def test_initial_state(self, sample_config):
        """Test initial framework state."""
        from main import BWFFramework
        
        framework = BWFFramework(sample_config)
        
        # All state should be None initially
        assert framework.system_data is None
        assert framework.pathways is None
        assert framework.pareto_front is None
        assert framework.robust_solutions is None
        assert framework.trained_policy is None
        assert framework.final_masterplan is None
    
    def test_state_after_data_loading(self, sample_config, data_path):
        """Test state after loading data."""
        if data_path is None:
            pytest.skip("BWF data not available")
        
        from main import BWFFramework
        
        framework = BWFFramework(sample_config)
        framework.load_system_data(data_path)
        
        # Only system_data and simulator should be set
        assert framework.system_data is not None
        assert framework._simulator is not None
        
        # Rest should still be None
        assert framework.pathways is None
        assert framework.pareto_front is None
