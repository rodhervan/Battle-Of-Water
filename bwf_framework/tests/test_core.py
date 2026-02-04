"""
Tests for core modules: solution.py, scenario.py, pathway.py, coordinator.py
"""

import pytest
import numpy as np


class TestSolution:
    """Test suite for Solution class."""
    
    def test_import(self):
        """Test that Solution can be imported."""
        from core.solution import Solution
        assert Solution is not None
    
    def test_solution_creation(self, sample_system_data):
        """Test creating a Solution."""
        from core.solution import Solution
        
        solution = Solution(
            n_sources=sample_system_data["n_sources"],
            n_connections=sample_system_data["n_connections"],
            n_years=75,
            n_provinces=12
        )
        
        assert solution is not None
        assert solution.n_sources == sample_system_data["n_sources"]
    
    def test_solution_fitness(self, sample_solution):
        """Test setting and getting fitness."""
        sample_solution.fitness = np.array([1e8, 50000, 0.95, 0.04])
        
        assert len(sample_solution.fitness) == 4
        assert sample_solution.fitness[2] == 0.95
    
    def test_solution_to_vector(self, sample_solution):
        """Test converting solution to vector."""
        vector = sample_solution.to_vector()
        
        assert vector is not None
        assert len(vector) > 0
    
    def test_solution_from_vector(self, sample_system_data):
        """Test creating solution from vector."""
        from core.solution import Solution
        
        # Create solution and get vector
        original = Solution(
            n_sources=sample_system_data["n_sources"],
            n_connections=sample_system_data["n_connections"],
            n_years=10,  # Shorter for test
            n_provinces=12
        )
        vector = original.to_vector()
        
        # Recreate from vector
        recreated = Solution.from_vector(
            vector,
            n_sources=sample_system_data["n_sources"],
            n_connections=sample_system_data["n_connections"],
            n_years=10,
            n_provinces=12
        )
        
        assert recreated is not None
        np.testing.assert_array_almost_equal(
            original.policies.budget_allocation,
            recreated.policies.budget_allocation
        )
    
    def test_solution_dominates(self, sample_system_data):
        """Test dominance comparison."""
        from core.solution import Solution
        
        # Solution A dominates B (better in all objectives)
        sol_a = Solution(
            n_sources=sample_system_data["n_sources"],
            n_connections=sample_system_data["n_connections"]
        )
        sol_a.fitness = np.array([1e7, 40000, 0.98, 0.03])  # Better
        
        sol_b = Solution(
            n_sources=sample_system_data["n_sources"],
            n_connections=sample_system_data["n_connections"]
        )
        sol_b.fitness = np.array([1e8, 50000, 0.95, 0.04])  # Worse
        
        assert sol_a.dominates(sol_b)
        assert not sol_b.dominates(sol_a)


class TestScenario:
    """Test suite for Scenario class."""
    
    def test_import(self):
        """Test that Scenario can be imported."""
        from core.scenario import Scenario
        assert Scenario is not None
    
    def test_scenario_creation(self):
        """Test creating a Scenario."""
        from core.scenario import Scenario
        
        scenario = Scenario(id="test_scenario", seed=42)
        
        assert scenario.id == "test_scenario"
    
    def test_scenario_get_population(self):
        """Test population projection."""
        from core.scenario import Scenario, UncertaintyFactors
        
        factors = UncertaintyFactors(
            population_growth={"NH": 0.02}
        )
        scenario = Scenario(id="test", seed=42, factors=factors)
        
        # Population should grow
        pop_2030 = scenario.get_population("NH", 2030)
        pop_2025 = scenario.get_population("NH", 2025)
        
        assert pop_2030 > pop_2025
    
    def test_scenario_get_energy_price(self):
        """Test energy price projection."""
        from core.scenario import Scenario, UncertaintyFactors
        
        factors = UncertaintyFactors(energy_price_growth=0.05)
        scenario = Scenario(id="test", seed=42, factors=factors)
        
        price_2050 = scenario.get_energy_price(2050)
        price_2025 = scenario.get_energy_price(2025)
        
        assert price_2050 > price_2025
    
    def test_scenario_to_dict(self):
        """Test converting scenario to dictionary."""
        from core.scenario import Scenario
        
        scenario = Scenario(id="test", seed=42)
        data = scenario.to_dict()
        
        assert "id" in data
        assert data["id"] == "test"


class TestPathway:
    """Test suite for Pathway class."""
    
    def test_import(self):
        """Test that Pathway can be imported."""
        from core.pathway import Pathway
        assert Pathway is not None
    
    def test_pathway_creation(self):
        """Test creating a Pathway."""
        from core.pathway import Pathway
        
        pathway = Pathway(
            id="pathway_1",
            name="Test Pathway"
        )
        
        assert pathway.id == "pathway_1"
        assert pathway.name == "Test Pathway"
    
    def test_pathway_add_action(self, sample_pathway):
        """Test adding actions to pathway."""
        from core.pathway import Action
        
        initial_count = len(sample_pathway.actions)
        
        sample_pathway.add_action(Action(
            id="ACT-02",
            type="INSTALL_SOLAR",
            name="Install Solar"
        ))
        
        assert len(sample_pathway.actions) == initial_count + 1
    
    def test_pathway_to_dict(self, sample_pathway):
        """Test converting pathway to dictionary."""
        data = sample_pathway.to_dict()
        
        assert "id" in data
        assert "name" in data
        assert "actions" in data


class TestDAPPCoordinator:
    """Test suite for DAPPCoordinator."""
    
    def test_import(self):
        """Test that DAPPCoordinator can be imported."""
        from core.coordinator import DAPPCoordinator
        assert DAPPCoordinator is not None
    
    def test_coordinator_creation(self, sample_system_data, sample_config):
        """Test creating a coordinator."""
        from core.coordinator import DAPPCoordinator
        
        coordinator = DAPPCoordinator(
            sample_system_data,
            sample_config.get("dapp", {})
        )
        
        assert coordinator is not None
    
    def test_evaluate_condition(self, sample_system_data, sample_config):
        """Test condition evaluation."""
        from core.coordinator import DAPPCoordinator
        
        coordinator = DAPPCoordinator(
            sample_system_data,
            sample_config.get("dapp", {})
        )
        
        # Test simple condition
        observations = {"debt": 600000000, "reliability": 0.90}
        
        result = coordinator._evaluate_condition("debt > 500000000", observations)
        assert result == True
        
        result = coordinator._evaluate_condition("reliability < 0.93", observations)
        assert result == True
        
        result = coordinator._evaluate_condition("debt < 100000000", observations)
        assert result == False
