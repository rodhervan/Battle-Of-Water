"""
Tests for Hierarchical Coordinator (Multi-Scale Benders Decomposition).

These tests verify the mathematical correctness and functionality of
the hierarchical coordination algorithm.
"""

import pytest
import numpy as np
from unittest.mock import Mock, MagicMock, patch


class TestHierarchicalCoordinatorImport:
    """Test imports and basic instantiation."""
    
    def test_import_classes(self):
        """Test that all classes can be imported."""
        from optimization.hierarchical_coordinator import (
            HierarchicalCoordinator,
            HierarchicalSolution,
            ProvincialResult,
            BendersCut,
            MasterProblemState,
            ConvergenceStatus,
        )
        assert HierarchicalCoordinator is not None
        assert HierarchicalSolution is not None
        assert ProvincialResult is not None
        assert BendersCut is not None
        assert MasterProblemState is not None
        assert ConvergenceStatus is not None
    
    def test_import_from_package(self):
        """Test import from optimization package."""
        from optimization import HierarchicalCoordinator, ConvergenceStatus
        assert HierarchicalCoordinator is not None
        assert ConvergenceStatus is not None


class TestProvincialResult:
    """Test ProvincialResult dataclass."""
    
    def test_creation(self):
        """Test creating a ProvincialResult."""
        from optimization.hierarchical_coordinator import ProvincialResult
        
        result = ProvincialResult(
            province_id="NH",
            budget_allocated=1e8,
            pareto_front=[],
            objectives=np.array([1e7, 5000, 0.95, 0.04]),
            is_feasible=True
        )
        
        assert result.province_id == "NH"
        assert result.budget_allocated == 1e8
        assert result.is_feasible
        assert result.objectives[2] == 0.95
    
    def test_default_values(self):
        """Test default values for ProvincialResult."""
        from optimization.hierarchical_coordinator import ProvincialResult
        
        result = ProvincialResult(
            province_id="ZH",
            budget_allocated=5e7,
            pareto_front=[]
        )
        
        assert result.is_feasible
        assert len(result.shadow_prices) == 0
        assert len(result.constraint_violations) == 0


class TestBendersCut:
    """Test BendersCut dataclass."""
    
    def test_creation(self):
        """Test creating a BendersCut."""
        from optimization.hierarchical_coordinator import BendersCut
        
        coefficients = np.ones(12) / 12
        cut = BendersCut(
            iteration=5,
            province_id="GE",
            cut_type="feasibility",
            coefficients=coefficients,
            rhs=0.1,
            is_active=True
        )
        
        assert cut.iteration == 5
        assert cut.cut_type == "feasibility"
        assert len(cut.coefficients) == 12
        assert cut.is_active


class TestConvergenceStatus:
    """Test ConvergenceStatus enum."""
    
    def test_status_values(self):
        """Test all status values exist."""
        from optimization.hierarchical_coordinator import ConvergenceStatus
        
        assert ConvergenceStatus.NOT_STARTED.value == "not_started"
        assert ConvergenceStatus.RUNNING.value == "running"
        assert ConvergenceStatus.CONVERGED.value == "converged"
        assert ConvergenceStatus.MAX_ITERATIONS.value == "max_iterations"
        assert ConvergenceStatus.INFEASIBLE.value == "infeasible"


class TestHierarchicalCoordinatorCreation:
    """Test HierarchicalCoordinator initialization."""
    
    @pytest.fixture
    def mock_factories(self):
        """Create mock factory functions."""
        moea_factory = Mock()
        evaluator_factory = Mock()
        return moea_factory, evaluator_factory
    
    @pytest.fixture
    def sample_system_data(self):
        """Sample system data for testing."""
        return {
            "national_budget": 1e9,
            "sources": {
                "SG001": {"id": "SG001", "province": "NH"},
                "SG002": {"id": "SG002", "province": "ZH"},
            },
            "municipalities": {
                "M001": {"id": "M001", "province": "NH", "population_2025": 100000},
                "M002": {"id": "M002", "province": "ZH", "population_2025": 200000},
            },
            "connections": {},
            "pipe_options": {},
            "pump_options": {},
            "source_costs": {},
            "pipe_costs": {},
            "pump_costs": {},
        }
    
    @pytest.fixture
    def sample_config(self):
        """Sample configuration."""
        return {
            "max_iterations": 5,
            "convergence_tolerance": 1e-3,
            "min_allocation": 0.02,
            "max_allocation": 0.30,
            "subproblem_generations": 10,
            "subproblem_population": 20,
            "use_parallel": False,
        }
    
    def test_coordinator_creation(self, sample_system_data, sample_config, mock_factories):
        """Test basic coordinator creation."""
        from optimization.hierarchical_coordinator import HierarchicalCoordinator
        
        moea_factory, evaluator_factory = mock_factories
        
        coordinator = HierarchicalCoordinator(
            system_data=sample_system_data,
            config=sample_config,
            moea_engine_factory=moea_factory,
            evaluator_factory=evaluator_factory
        )
        
        assert coordinator is not None
        assert coordinator.total_budget == 1e9
        assert coordinator.max_iterations == 5
        assert len(coordinator.PROVINCES) == 12
    
    def test_initial_allocation(self, sample_system_data, sample_config, mock_factories):
        """Test initial budget allocation sums to 1."""
        from optimization.hierarchical_coordinator import HierarchicalCoordinator
        
        moea_factory, evaluator_factory = mock_factories
        
        coordinator = HierarchicalCoordinator(
            system_data=sample_system_data,
            config=sample_config,
            moea_engine_factory=moea_factory,
            evaluator_factory=evaluator_factory
        )
        
        allocation = coordinator.current_allocation
        
        assert len(allocation) == 12
        assert np.isclose(allocation.sum(), 1.0)
        # Check bounds with small tolerance for numerical precision
        assert all(a >= sample_config["min_allocation"] - 1e-6 for a in allocation)
        assert all(a <= sample_config["max_allocation"] + 1e-6 for a in allocation)
    
    def test_population_weights(self, sample_system_data, sample_config, mock_factories):
        """Test population weights are correctly computed."""
        from optimization.hierarchical_coordinator import HierarchicalCoordinator
        
        moea_factory, evaluator_factory = mock_factories
        
        coordinator = HierarchicalCoordinator(
            system_data=sample_system_data,
            config=sample_config,
            moea_engine_factory=moea_factory,
            evaluator_factory=evaluator_factory
        )
        
        weights = coordinator.population_weights
        
        # Should have default weights since our mock data is incomplete
        assert len(weights) == 12
        assert np.isclose(sum(weights.values()), 1.0, atol=0.01)


class TestMasterProblem:
    """Test master problem functionality."""
    
    @pytest.fixture
    def coordinator(self):
        """Create a coordinator for testing."""
        from optimization.hierarchical_coordinator import HierarchicalCoordinator
        
        system_data = {
            "national_budget": 1e9,
            "sources": {},
            "municipalities": {},
            "connections": {},
            "pipe_options": {},
            "pump_options": {},
        }
        
        config = {
            "max_iterations": 3,
            "use_parallel": False,
        }
        
        return HierarchicalCoordinator(
            system_data=system_data,
            config=config,
            moea_engine_factory=Mock(),
            evaluator_factory=Mock()
        )
    
    def test_project_allocation(self, coordinator):
        """Test allocation projection onto feasible set."""
        # Start with infeasible allocation
        alpha = np.array([0.5, 0.5, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0])
        
        projected = coordinator._project_allocation(alpha)
        
        # Should sum to 1
        assert np.isclose(projected.sum(), 1.0)
        
        # Should respect bounds
        assert all(a >= coordinator.min_allocation for a in projected)
        assert all(a <= coordinator.max_allocation for a in projected)
    
    def test_project_allocation_preserves_valid(self, coordinator):
        """Test that valid allocation is preserved."""
        # Start with valid uniform allocation
        alpha = np.ones(12) / 12
        
        projected = coordinator._project_allocation(alpha)
        
        assert np.allclose(projected, alpha, atol=1e-6)
    
    def test_compute_upper_bound(self, coordinator):
        """Test upper bound computation."""
        aggregated = np.array([1e8, 50000, 0.95, 0.04])
        
        bound = coordinator._compute_upper_bound(aggregated)
        
        assert isinstance(bound, float)
        assert bound > 0


class TestSubproblemSolving:
    """Test subproblem solving functionality."""
    
    @pytest.fixture
    def coordinator(self):
        """Create a coordinator for testing."""
        from optimization.hierarchical_coordinator import HierarchicalCoordinator
        
        system_data = {
            "national_budget": 1e9,
            "sources": {
                "SG001": {"id": "SG001", "province": "NH", "capacity": 1e8},
            },
            "municipalities": {
                "M001": {"id": "M001", "province": "NH", "population_2025": 100000},
            },
            "connections": {},
            "pipe_options": {},
            "pump_options": {},
        }
        
        config = {
            "max_iterations": 3,
            "use_parallel": False,
            "subproblem_generations": 5,
            "subproblem_population": 10,
        }
        
        return HierarchicalCoordinator(
            system_data=system_data,
            config=config,
            moea_engine_factory=Mock(),
            evaluator_factory=Mock()
        )
    
    def test_simplified_provincial_optimization(self, coordinator):
        """Test simplified provincial optimization."""
        objectives, is_feasible = coordinator._simplified_provincial_optimization(
            province="NH",
            budget=1e8,
            prov_data={"sources": {}, "municipalities": {}}
        )
        
        assert len(objectives) == 4
        assert is_feasible in [True, False]  # Works with numpy.bool_ too
        assert objectives[0] > 0  # Debt positive
        assert objectives[1] > 0  # GHG positive
        assert 0 <= objectives[2] <= 1  # Reliability in [0,1]
        assert 0 <= objectives[3] <= 1  # Affordability reasonable
    
    def test_compute_shadow_prices(self, coordinator):
        """Test shadow price computation."""
        objectives = np.array([1e7, 5000, 0.95, 0.04])
        
        shadow_prices = coordinator._compute_shadow_prices(
            province="NH",
            budget=1e8,
            objectives=objectives,
            is_feasible=True
        )
        
        assert "budget" in shadow_prices
        assert isinstance(shadow_prices["budget"], float)
    
    def test_solve_single_subproblem(self, coordinator):
        """Test solving a single subproblem."""
        from optimization.hierarchical_coordinator import ProvincialResult
        
        result = coordinator._solve_single_subproblem(
            province="NH",
            budget=1e8,
            initial_state={"open_sources": []},
            iteration=0
        )
        
        assert isinstance(result, ProvincialResult)
        assert result.province_id == "NH"
        assert result.budget_allocated == 1e8
        assert len(result.objectives) == 4


class TestBendersDecomposition:
    """Test Benders decomposition components."""
    
    @pytest.fixture
    def coordinator(self):
        """Create a coordinator with mock results."""
        from optimization.hierarchical_coordinator import (
            HierarchicalCoordinator, ProvincialResult
        )
        
        system_data = {
            "national_budget": 1e9,
            "sources": {},
            "municipalities": {},
            "connections": {},
            "pipe_options": {},
            "pump_options": {},
        }
        
        config = {
            "max_iterations": 3,
            "use_parallel": False,
        }
        
        coord = HierarchicalCoordinator(
            system_data=system_data,
            config=config,
            moea_engine_factory=Mock(),
            evaluator_factory=Mock()
        )
        
        # Add mock provincial results
        for i, province in enumerate(coord.PROVINCES):
            coord.provincial_results[province] = ProvincialResult(
                province_id=province,
                budget_allocated=1e8,
                pareto_front=[],
                objectives=np.array([1e7, 5000, 0.95, 0.04]),
                shadow_prices={"budget": 0.5},
                is_feasible=True
            )
        
        return coord
    
    def test_aggregate_provincial_results(self, coordinator):
        """Test aggregation of provincial results."""
        aggregated = coordinator._aggregate_provincial_results()
        
        assert len(aggregated) == 4
        assert aggregated[0] == 12 * 1e7  # Sum of debts
        assert aggregated[1] == 12 * 5000  # Sum of GHG
        assert aggregated[2] == 0.95  # Min reliability
        assert aggregated[3] == 0.04  # Max affordability
    
    def test_check_global_feasibility_feasible(self, coordinator):
        """Test feasibility check when all provinces are feasible."""
        is_feasible, violations = coordinator._check_global_feasibility()
        
        assert is_feasible
        assert len(violations["infeasible"]) == 0
        assert len(violations["reliability"]) == 0
    
    def test_check_global_feasibility_infeasible(self, coordinator):
        """Test feasibility check with infeasible province."""
        from optimization.hierarchical_coordinator import ProvincialResult
        
        # Make one province infeasible
        coordinator.provincial_results["NH"] = ProvincialResult(
            province_id="NH",
            budget_allocated=1e7,
            pareto_front=[],
            objectives=np.array([1e7, 5000, 0.85, 0.08]),  # Low reliability, high affordability
            is_feasible=False
        )
        
        is_feasible, violations = coordinator._check_global_feasibility()
        
        assert not is_feasible
        assert "NH" in violations["infeasible"]
    
    def test_generate_feasibility_cuts(self, coordinator):
        """Test feasibility cut generation."""
        from optimization.hierarchical_coordinator import ProvincialResult
        
        # Make NH infeasible
        coordinator.provincial_results["NH"] = ProvincialResult(
            province_id="NH",
            budget_allocated=1e7,
            pareto_front=[],
            objectives=np.array([np.inf, np.inf, 0.0, np.inf]),
            is_feasible=False
        )
        
        violations = {"infeasible": ["NH"], "reliability": [], "affordability": []}
        cuts = coordinator._generate_feasibility_cuts(violations, iteration=0)
        
        assert len(cuts) >= 1
        assert cuts[0].province_id == "NH"
        assert cuts[0].cut_type == "feasibility"
    
    def test_generate_optimality_cuts(self, coordinator):
        """Test optimality cut generation."""
        cuts = coordinator._generate_optimality_cuts(iteration=0)
        
        assert len(cuts) >= 1
        assert cuts[0].cut_type == "optimality"
        assert len(cuts[0].coefficients) == 12


class TestCoordinationLoop:
    """Test the full coordination loop."""
    
    @pytest.fixture
    def coordinator(self):
        """Create a coordinator for testing."""
        from optimization.hierarchical_coordinator import HierarchicalCoordinator
        
        system_data = {
            "national_budget": 1e9,
            "sources": {},
            "municipalities": {},
            "connections": {},
            "pipe_options": {},
            "pump_options": {},
        }
        
        config = {
            "max_iterations": 3,
            "convergence_tolerance": 0.1,  # Loose tolerance for fast testing
            "use_parallel": False,
            "subproblem_generations": 2,
            "subproblem_population": 5,
        }
        
        return HierarchicalCoordinator(
            system_data=system_data,
            config=config,
            moea_engine_factory=Mock(),
            evaluator_factory=Mock()
        )
    
    def test_coordinate_runs(self, coordinator):
        """Test that coordinate() runs without errors."""
        from optimization.hierarchical_coordinator import HierarchicalSolution
        
        initial_state = {"open_sources": []}
        
        solution = coordinator.coordinate(initial_state)
        
        assert isinstance(solution, HierarchicalSolution)
        assert len(solution.national_allocation) == 12
        assert np.isclose(solution.national_allocation.sum(), 1.0)
        assert solution.iterations > 0
    
    def test_coordinate_convergence_history(self, coordinator):
        """Test that convergence history is recorded."""
        initial_state = {"open_sources": []}
        
        solution = coordinator.coordinate(initial_state)
        
        assert len(solution.convergence_history) > 0
        
        for record in solution.convergence_history:
            assert "iteration" in record
            assert "allocation_change" in record
            assert "feasible" in record
    
    def test_coordinate_aggregated_objectives(self, coordinator):
        """Test that aggregated objectives are returned."""
        initial_state = {"open_sources": []}
        
        solution = coordinator.coordinate(initial_state)
        
        assert len(solution.aggregated_objectives) == 4
        assert solution.aggregated_objectives[0] < np.inf  # Debt finite
    
    def test_get_allocation_summary(self, coordinator):
        """Test allocation summary method."""
        summary = coordinator.get_allocation_summary()
        
        assert len(summary) == 12
        
        for province, info in summary.items():
            assert "allocation_fraction" in info
            assert "budget_eur" in info
            assert "population_weight" in info
            
            assert 0 <= info["allocation_fraction"] <= 1
            assert info["budget_eur"] > 0


class TestMathematicalProperties:
    """Test mathematical properties of the algorithm."""
    
    @pytest.fixture
    def coordinator(self):
        """Create a coordinator for testing."""
        from optimization.hierarchical_coordinator import HierarchicalCoordinator
        
        system_data = {
            "national_budget": 1e9,
            "sources": {},
            "municipalities": {},
            "connections": {},
            "pipe_options": {},
            "pump_options": {},
        }
        
        config = {
            "max_iterations": 5,
            "use_parallel": False,
        }
        
        return HierarchicalCoordinator(
            system_data=system_data,
            config=config,
            moea_engine_factory=Mock(),
            evaluator_factory=Mock()
        )
    
    def test_allocation_simplex_constraint(self, coordinator):
        """Test that allocation always stays on the unit simplex."""
        initial_state = {"open_sources": []}
        
        solution = coordinator.coordinate(initial_state)
        
        # Check all iterations maintained simplex constraint
        for record in solution.convergence_history:
            # Note: We can't directly access allocation here,
            # but the final allocation should satisfy constraint
            pass
        
        assert np.isclose(solution.national_allocation.sum(), 1.0)
    
    def test_allocation_bounds_respected(self, coordinator):
        """Test that allocation bounds are respected."""
        initial_state = {"open_sources": []}
        
        solution = coordinator.coordinate(initial_state)
        
        for alpha in solution.national_allocation:
            assert alpha >= coordinator.min_allocation - 1e-6
            assert alpha <= coordinator.max_allocation + 1e-6
    
    def test_shadow_price_interpretation(self, coordinator):
        """Test shadow price economic interpretation."""
        # Shadow price should be higher for provinces that need more budget
        objectives_low_budget = np.array([1e8, 10000, 0.85, 0.07])  # Bad performance
        objectives_high_budget = np.array([5e7, 5000, 0.97, 0.03])  # Good performance
        
        sp_low = coordinator._compute_shadow_prices("NH", 5e7, objectives_low_budget, True)
        sp_high = coordinator._compute_shadow_prices("NH", 2e8, objectives_high_budget, True)
        
        # Province with low budget and bad performance should have higher shadow price
        # (indicating higher marginal value of additional budget)
        assert sp_low["budget"] >= sp_high["budget"]
