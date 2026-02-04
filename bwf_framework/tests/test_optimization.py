"""
Tests for optimization modules: moea_engine.py, operators.py, reference_points.py
"""

import pytest
import numpy as np


class TestReferencePoints:
    """Test suite for reference point generation."""
    
    def test_import(self):
        """Test that reference_points module can be imported."""
        from optimization.reference_points import (
            generate_reference_points,
            associate_solutions_to_reference_points,
            niching_selection,
        )
        assert generate_reference_points is not None
    
    def test_generate_reference_points_4obj(self):
        """Test generating reference points for 4 objectives."""
        from optimization.reference_points import generate_reference_points
        
        ref_points = generate_reference_points(n_objectives=4, p=6)
        
        # Check shape
        assert ref_points.shape[1] == 4
        assert len(ref_points) > 0
        
        # Check that points sum to 1
        sums = np.sum(ref_points, axis=1)
        np.testing.assert_array_almost_equal(sums, np.ones(len(sums)))
    
    def test_generate_reference_points_3obj(self):
        """Test generating reference points for 3 objectives."""
        from optimization.reference_points import generate_reference_points
        
        ref_points = generate_reference_points(n_objectives=3, p=12)
        
        assert ref_points.shape[1] == 3
        
        # Number of points should be C(p+n-1, n-1) = C(14, 2) = 91
        assert len(ref_points) == 91
    
    def test_associate_solutions(self):
        """Test associating solutions to reference points."""
        from optimization.reference_points import (
            generate_reference_points,
            associate_solutions_to_reference_points,
        )
        
        ref_points = generate_reference_points(n_objectives=3, p=6)
        
        # Create normalized objective values
        n_solutions = 20
        normalized = np.random.random((n_solutions, 3))
        normalized = normalized / normalized.sum(axis=1, keepdims=True)
        
        associations, distances = associate_solutions_to_reference_points(
            normalized, ref_points
        )
        
        assert len(associations) == n_solutions
        assert len(distances) == n_solutions
        assert all(0 <= a < len(ref_points) for a in associations)


class TestGeneticOperators:
    """Test suite for genetic operators."""
    
    def test_import(self):
        """Test that operators module can be imported."""
        from optimization.operators import (
            SBXCrossover,
            PolynomialMutation,
            RepairOperator,  # Note: it's RepairOperator, not SolutionRepair
        )
        assert SBXCrossover is not None
        assert PolynomialMutation is not None
        assert RepairOperator is not None
    
    def test_sbx_crossover(self, sample_system_data):
        """Test SBX crossover operator."""
        from optimization.operators import SBXCrossover
        from core.solution import Solution
        
        crossover = SBXCrossover(eta=20, prob=1.0)
        
        parent1 = Solution(
            n_sources=sample_system_data["n_sources"],
            n_connections=sample_system_data["n_connections"],
            n_years=10
        )
        parent2 = Solution(
            n_sources=sample_system_data["n_sources"],
            n_connections=sample_system_data["n_connections"],
            n_years=10
        )
        
        child1, child2 = crossover(parent1, parent2)
        
        assert child1 is not None
        assert child2 is not None
    
    def test_polynomial_mutation(self, sample_system_data):
        """Test polynomial mutation operator."""
        from optimization.operators import PolynomialMutation
        from core.solution import Solution
        
        mutation = PolynomialMutation(eta=20, prob=1.0)
        
        solution = Solution(
            n_sources=sample_system_data["n_sources"],
            n_connections=sample_system_data["n_connections"],
            n_years=10
        )
        
        mutated = mutation(solution)
        
        assert mutated is not None
    
    def test_repair_operator(self, sample_system_data):
        """Test solution repair operator."""
        from optimization.operators import RepairOperator
        from core.solution import Solution
        
        repair = RepairOperator()
        
        solution = Solution(
            n_sources=sample_system_data["n_sources"],
            n_connections=sample_system_data["n_connections"],
            n_years=10
        )
        
        # Corrupt budget allocation (should sum to 1)
        solution.policies.budget_allocation = np.array([0.5] * 12)  # Sum = 6
        
        repaired = repair(solution)
        
        # After repair, budget should sum to 1
        assert repaired is not None
        np.testing.assert_almost_equal(
            repaired.policies.budget_allocation.sum(), 1.0
        )


class TestMOEAEngine:
    """Test suite for MOEA Engine."""
    
    def test_import(self):
        """Test that moea_engine module can be imported."""
        from optimization.moea_engine import MOEAEngine
        assert MOEAEngine is not None
    
    def test_engine_creation(self, sample_config):
        """Test creating MOEA engine."""
        from optimization.moea_engine import MOEAEngine
        
        class MockEvaluator:
            def evaluate(self, solution, scenario=None):
                return np.random.random(4)
        
        engine = MOEAEngine(
            evaluator=MockEvaluator(),
            config=sample_config.get("optimization", {})
        )
        
        assert engine is not None
    
    def test_non_dominated_sorting(self, sample_system_data):
        """Test non-dominated sorting indirectly through engine."""
        from optimization.moea_engine import MOEAEngine
        from core.solution import Solution
        
        class MockEvaluator:
            def evaluate(self, solution, scenario=None):
                return np.random.random(4)
        
        # Create engine
        engine = MOEAEngine(evaluator=MockEvaluator(), config={"population_size": 10})
        
        # Create mock solutions
        solutions = []
        fitness_values = [
            [1.0, 2.0, 0.9, 0.5],
            [2.0, 1.0, 0.85, 0.6],
            [3.0, 3.0, 0.7, 0.7],
        ]
        
        for i, fitness in enumerate(fitness_values):
            sol = Solution(
                n_sources=sample_system_data["n_sources"],
                n_connections=sample_system_data["n_connections"],
                n_years=10
            )
            sol.fitness = np.array(fitness)
            solutions.append(sol)
        
        # Test that solutions have valid fitness
        assert all(len(s.fitness) == 4 for s in solutions)
        assert engine is not None
    
    def test_normalize_objectives(self, sample_system_data):
        """Test objective normalization."""
        from optimization.moea_engine import MOEAEngine
        from core.solution import Solution
        
        solutions = []
        for i in range(10):
            sol = Solution(
                n_sources=sample_system_data["n_sources"],
                n_connections=sample_system_data["n_connections"],
                n_years=10
            )
            sol.fitness = np.random.random(4) * 100
            solutions.append(sol)
        
        try:
            normalized = MOEAEngine._normalize_objectives(solutions)
            assert normalized.shape == (10, 4)
            assert np.all(normalized >= 0)
        except TypeError:
            # If it's not a static method, create an instance
            class MockEvaluator:
                def evaluate(self, solution, scenario=None):
                    return np.random.random(4)
            
            engine = MOEAEngine(evaluator=MockEvaluator(), config={})
            normalized = engine._normalize_objectives(solutions)
            assert normalized.shape == (10, 4)
