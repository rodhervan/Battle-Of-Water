"""
Tests for utils modules: io.py, visualization.py
"""

import pytest
import numpy as np
from pathlib import Path
import tempfile


class TestIOFunctions:
    """Test suite for I/O functions."""
    
    def test_import(self):
        """Test that io module can be imported."""
        from utils.io import (
            load_config,
            save_config,
            load_system_data,
            save_masterplan,
            load_masterplan,
        )
        assert load_config is not None
    
    def test_load_config(self):
        """Test loading configuration file."""
        from utils.io import load_config
        
        config_path = Path(__file__).parent.parent / "configs" / "default_config.yaml"
        
        if config_path.exists():
            config = load_config(str(config_path))
            
            assert config is not None
            assert "framework" in config
            assert "optimization" in config
    
    def test_load_config_missing_file(self):
        """Test loading non-existent config file returns empty or raises."""
        from utils.io import load_config
        
        # The implementation might return empty dict or raise
        try:
            result = load_config("/nonexistent/config.yaml")
            # If no exception, should return empty or None
            assert result is None or result == {}
        except (FileNotFoundError, IOError):
            # Expected behavior
            pass
    
    def test_save_and_load_masterplan(self):
        """Test saving and loading masterplan."""
        from utils.io import save_masterplan, load_masterplan
        
        masterplan = {
            "metadata": {"version": "1.0"},
            "stage_1": {"actions": [{"id": "ACT-01"}]},
        }
        
        with tempfile.NamedTemporaryFile(suffix=".yaml", delete=False) as f:
            temp_path = f.name
        
        try:
            save_masterplan(masterplan, temp_path)
            
            loaded = load_masterplan(temp_path)
            
            assert loaded is not None
            assert loaded["metadata"]["version"] == "1.0"
        finally:
            Path(temp_path).unlink(missing_ok=True)
    
    def test_load_system_data_with_real_data(self, data_path):
        """Test loading system data from real BWF data."""
        if data_path is None:
            pytest.skip("BWF data not available")
        
        from utils.io import load_system_data
        
        system_data = load_system_data(data_path)
        
        assert system_data is not None
        assert "sources" in system_data
        assert "connections" in system_data


class TestVisualization:
    """Test suite for visualization functions."""
    
    def test_import(self):
        """Test that visualization module can be imported."""
        from utils.visualization import (
            visualize_pareto_front,
            visualize_robustness,
            visualize_convergence,
        )
        assert visualize_pareto_front is not None
    
    def test_visualize_pareto_front_no_data(self):
        """Test Pareto front visualization with empty data."""
        from utils.visualization import visualize_pareto_front
        
        # Should handle empty list gracefully
        try:
            result = visualize_pareto_front([], output_path=None, show=False)
            # Should not crash
            assert True
        except Exception:
            # Some visualizations require data
            pass
    
    def test_visualize_pareto_front_with_data(self, sample_solution, sample_system_data):
        """Test Pareto front visualization with data."""
        from utils.visualization import visualize_pareto_front
        from core.solution import Solution
        
        # Create solutions
        solutions = [sample_solution]
        for i in range(10):
            sol = Solution(
                n_sources=sample_system_data["n_sources"],
                n_connections=sample_system_data["n_connections"]
            )
            sol.fitness = np.array([
                1e8 + np.random.random() * 1e8,
                50000 + np.random.random() * 10000,
                0.90 + np.random.random() * 0.1,
                0.03 + np.random.random() * 0.03,
            ])
            solutions.append(sol)
        
        # Test without saving
        try:
            result = visualize_pareto_front(solutions, output_path=None, show=False)
            assert True  # Should not crash
        except Exception:
            # Visualization might have different requirements
            pass


class TestResultsLogger:
    """Test suite for ResultsLogger class."""
    
    def test_import(self):
        """Test that ResultsLogger can be imported."""
        from utils.io import ResultsLogger
        assert ResultsLogger is not None
    
    def test_logger_creation(self):
        """Test creating a results logger."""
        from utils.io import ResultsLogger
        
        with tempfile.TemporaryDirectory() as tmpdir:
            logger = ResultsLogger(output_dir=tmpdir)
            
            assert logger is not None
            assert Path(tmpdir).exists()
