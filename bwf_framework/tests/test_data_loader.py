"""
Tests for utils/data_loader.py

Tests the BWFDataLoader class that reads competition data.
"""

import pytest
from pathlib import Path


class TestBWFDataLoader:
    """Test suite for BWFDataLoader."""
    
    def test_import(self):
        """Test that data_loader module can be imported."""
        from utils.data_loader import BWFDataLoader, load_bwf_data
        assert BWFDataLoader is not None
        assert load_bwf_data is not None
    
    def test_loader_init_missing_path(self):
        """Test that loader raises error for missing path."""
        from utils.data_loader import BWFDataLoader
        
        with pytest.raises(FileNotFoundError):
            BWFDataLoader("/nonexistent/path")
    
    def test_loader_init_valid_path(self, data_path):
        """Test loader initialization with valid path."""
        if data_path is None:
            pytest.skip("BWF data not available")
        
        from utils.data_loader import BWFDataLoader
        
        loader = BWFDataLoader(data_path)
        assert loader.data_path.exists()
    
    def test_load_all(self, data_path):
        """Test loading all data."""
        if data_path is None:
            pytest.skip("BWF data not available")
        
        from utils.data_loader import BWFDataLoader
        
        loader = BWFDataLoader(data_path)
        data = loader.load_all()
        
        # Check required keys exist
        assert "sources" in data
        assert "connections" in data
        assert "provinces" in data
        assert "n_sources" in data
        assert "n_connections" in data
        assert "start_year" in data
        assert "end_year" in data
        assert "national_budget" in data
        assert "network_files" in data
    
    def test_sources_loaded(self, data_path):
        """Test that sources are loaded correctly."""
        if data_path is None:
            pytest.skip("BWF data not available")
        
        from utils.data_loader import BWFDataLoader
        
        loader = BWFDataLoader(data_path)
        data = loader.load_all()
        
        assert data["n_sources"] > 0
        
        # Check source structure
        for source_id, source in data["sources"].items():
            assert "id" in source
            assert "type" in source
            assert "province" in source
    
    def test_connections_loaded(self, data_path):
        """Test that connections are loaded correctly."""
        if data_path is None:
            pytest.skip("BWF data not available")
        
        from utils.data_loader import BWFDataLoader
        
        loader = BWFDataLoader(data_path)
        data = loader.load_all()
        
        assert data["n_connections"] > 0
        
        # Check connection structure
        for conn_id, conn in list(data["connections"].items())[:5]:
            assert "id" in conn
            assert "from" in conn
            assert "to" in conn
            assert "length" in conn
    
    def test_network_files_found(self, data_path):
        """Test that EPANET network files are found."""
        if data_path is None:
            pytest.skip("BWF data not available")
        
        from utils.data_loader import BWFDataLoader
        
        loader = BWFDataLoader(data_path)
        data = loader.load_all()
        
        assert len(data["network_files"]) > 0
        
        # Verify files exist
        for name, path in data["network_files"].items():
            assert Path(path).exists(), f"Network file {path} not found"
    
    def test_convenience_function(self, data_path):
        """Test load_bwf_data convenience function."""
        if data_path is None:
            pytest.skip("BWF data not available")
        
        from utils.data_loader import load_bwf_data
        
        data = load_bwf_data(data_path)
        
        assert data is not None
        assert "sources" in data
        assert "connections" in data
