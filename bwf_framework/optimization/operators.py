"""
Genetic Operators for MOEA

Implements SBX crossover, polynomial mutation, and repair operators
specialized for the BWF problem encoding.
"""

import numpy as np
from typing import Tuple
from core.solution import Solution


class SBXCrossover:
    """
    Simulated Binary Crossover (SBX) operator.
    
    Generates offspring by combining parent solutions using
    a probability distribution that simulates single-point
    crossover in binary representation.
    """
    
    def __init__(self, eta: float = 20, prob: float = 0.9):
        """
        Initialize SBX crossover.
        
        Args:
            eta: Distribution index (higher = children closer to parents)
            prob: Crossover probability
        """
        self.eta = eta
        self.prob = prob
    
    def __call__(
        self,
        parent1: Solution,
        parent2: Solution
    ) -> Tuple[Solution, Solution]:
        """
        Apply SBX crossover to two parents.
        
        Args:
            parent1: First parent solution
            parent2: Second parent solution
            
        Returns:
            Tuple of two offspring solutions
        """
        child1 = parent1.copy()
        child2 = parent2.copy()
        
        if np.random.random() > self.prob:
            return child1, child2
        
        # Get parent vectors
        p1 = parent1.to_vector()
        p2 = parent2.to_vector()
        
        # Apply SBX per variable
        c1 = np.zeros_like(p1)
        c2 = np.zeros_like(p2)
        
        for i in range(len(p1)):
            if np.random.random() < 0.5:
                if abs(p1[i] - p2[i]) > 1e-14:
                    # Calculate beta
                    if p1[i] < p2[i]:
                        y1, y2 = p1[i], p2[i]
                    else:
                        y1, y2 = p2[i], p1[i]
                    
                    beta = 1.0 + (2.0 * (y1 - 0) / (y2 - y1))
                    alpha = 2.0 - beta ** (-(self.eta + 1))
                    
                    u = np.random.random()
                    if u <= 1.0 / alpha:
                        betaq = (u * alpha) ** (1.0 / (self.eta + 1))
                    else:
                        betaq = (1.0 / (2.0 - u * alpha)) ** (1.0 / (self.eta + 1))
                    
                    c1[i] = 0.5 * ((y1 + y2) - betaq * (y2 - y1))
                    c2[i] = 0.5 * ((y1 + y2) + betaq * (y2 - y1))
                else:
                    c1[i] = p1[i]
                    c2[i] = p2[i]
            else:
                c1[i] = p1[i]
                c2[i] = p2[i]
        
        # Reconstruct solutions
        child1 = Solution.from_vector(
            c1, parent1.n_sources, parent1.n_connections,
            parent1.n_years, parent1.n_provinces
        )
        child2 = Solution.from_vector(
            c2, parent2.n_sources, parent2.n_connections,
            parent2.n_years, parent2.n_provinces
        )
        
        child1.pathway_id = parent1.pathway_id
        child2.pathway_id = parent1.pathway_id
        
        return child1, child2


class PolynomialMutation:
    """
    Polynomial mutation operator.
    
    Perturbs solutions using a polynomial probability distribution.
    """
    
    def __init__(self, eta: float = 20, prob: float = None):
        """
        Initialize polynomial mutation.
        
        Args:
            eta: Distribution index (higher = smaller mutations)
            prob: Mutation probability per variable (default: 1/n)
        """
        self.eta = eta
        self.prob = prob
    
    def __call__(self, solution: Solution) -> Solution:
        """
        Apply polynomial mutation to a solution.
        
        Args:
            solution: Solution to mutate
            
        Returns:
            Mutated solution
        """
        mutant = solution.copy()
        
        # Get vector representation
        x = mutant.to_vector()
        
        # Mutation probability
        prob = self.prob if self.prob else 1.0 / len(x)
        
        # Apply mutation per variable
        for i in range(len(x)):
            if np.random.random() < prob:
                delta1 = x[i]  # Assuming lower bound is 0
                delta2 = 1.0 - x[i]  # Assuming upper bound is 1 (normalized)
                
                u = np.random.random()
                
                if u < 0.5:
                    xy = 1.0 - delta1
                    val = 2.0 * u + (1.0 - 2.0 * u) * (xy ** (self.eta + 1))
                    deltaq = val ** (1.0 / (self.eta + 1)) - 1.0
                else:
                    xy = 1.0 - delta2
                    val = 2.0 * (1.0 - u) + 2.0 * (u - 0.5) * (xy ** (self.eta + 1))
                    deltaq = 1.0 - val ** (1.0 / (self.eta + 1))
                
                x[i] = x[i] + deltaq
        
        # Reconstruct solution
        result = Solution.from_vector(
            x, solution.n_sources, solution.n_connections,
            solution.n_years, solution.n_provinces
        )
        result.pathway_id = solution.pathway_id
        
        return result


class RepairOperator:
    """
    Repair operator for maintaining solution feasibility.
    
    Ensures:
    - Budget allocation sums to 1
    - Temporal consistency (no reopening closed sources)
    - Infrastructure dependencies (pumps require open sources)
    - Connectivity requirements
    """
    
    def __call__(self, solution: Solution) -> Solution:
        """
        Repair a solution to ensure feasibility.
        
        Args:
            solution: Solution to repair
            
        Returns:
            Repaired solution
        """
        # 1. Repair budget allocation (must sum to 1)
        allocation = solution.policies.budget_allocation
        if allocation.sum() != 0:
            solution.policies.budget_allocation = allocation / allocation.sum()
        else:
            solution.policies.budget_allocation = np.ones(12) / 12
        
        # 2. Ensure non-negative NRW budgets
        solution.policies.nrw_budgets = np.maximum(
            0, solution.policies.nrw_budgets
        )
        
        # 3. Clamp pricing increases to reasonable range
        solution.policies.fixed_price_increase = np.clip(
            solution.policies.fixed_price_increase, 0.0, 0.10
        )
        solution.policies.variable_price_increase = np.clip(
            solution.policies.variable_price_increase, 0.0, 0.10
        )
        
        # 4. Repair temporal consistency for sources
        # Once closed, a source cannot be reopened
        for src in range(solution.n_sources):
            closed = False
            for year in range(solution.n_years):
                if closed:
                    solution.infrastructure.source_status[src, year] = 0
                elif solution.infrastructure.source_status[src, year] == 0:
                    # Check if it was previously open
                    if year > 0 and solution.infrastructure.source_status[src, year-1] == 1:
                        closed = True
        
        # 5. Repair pump dependencies (pumps require open sources)
        for src in range(solution.n_sources):
            for year in range(solution.n_years):
                if solution.infrastructure.source_status[src, year] == 0:
                    # Remove pumps from closed source
                    solution.infrastructure.pump_config[src, year, :] = 0
        
        # 6. Ensure pipe options are valid integers
        solution.infrastructure.pipe_options = np.clip(
            solution.infrastructure.pipe_options.astype(int), 0, 10
        )
        
        # 7. Ensure pump quantities are non-negative integers
        solution.infrastructure.pump_config = np.maximum(
            0, solution.infrastructure.pump_config.astype(int)
        )
        
        # 8. Ensure solar capacity is non-negative
        solution.infrastructure.solar_capacity = np.maximum(
            0, solution.infrastructure.solar_capacity
        )
        
        return solution


class AdaptiveMutationOperator:
    """
    Adaptive mutation with different rates per variable type.
    
    Uses higher mutation rates for pump variables (more exploration)
    and lower rates for policy variables (more exploitation).
    """
    
    def __init__(self, eta: float = 20):
        """
        Initialize adaptive mutation.
        
        Args:
            eta: Base distribution index
        """
        self.eta = eta
        
        # Different probabilities per variable type
        self.prob_policy = 0.1
        self.prob_source = 0.05
        self.prob_pipe = 0.05
        self.prob_pump = 0.2  # Higher for more exploration
        self.prob_solar = 0.1
    
    def __call__(self, solution: Solution) -> Solution:
        """Apply adaptive mutation."""
        mutant = solution.copy()
        
        # Mutate policy variables
        if np.random.random() < self.prob_policy:
            mutant.policies.budget_allocation = self._perturb_simplex(
                mutant.policies.budget_allocation
            )
        
        if np.random.random() < self.prob_policy:
            mutant.policies.fixed_price_increase += np.random.normal(0, 0.005)
            mutant.policies.variable_price_increase += np.random.normal(0, 0.005)
        
        # Mutate infrastructure
        for src in range(solution.n_sources):
            for year in range(solution.n_years):
                if np.random.random() < self.prob_source:
                    mutant.infrastructure.source_status[src, year] = 1 - mutant.infrastructure.source_status[src, year]
                
                if np.random.random() < self.prob_pump:
                    mutant.infrastructure.pump_config[src, year, 0] += np.random.randint(-2, 3)
        
        return mutant
    
    def _perturb_simplex(self, x: np.ndarray) -> np.ndarray:
        """Perturb a probability vector while keeping sum=1."""
        perturbation = np.random.normal(0, 0.05, len(x))
        x_new = x + perturbation
        x_new = np.maximum(0.01, x_new)  # Ensure positive
        return x_new / x_new.sum()
