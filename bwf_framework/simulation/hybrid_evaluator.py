"""
Hybrid Evaluator - Surrogate-Assisted Optimization

Combines surrogate predictions with real simulator evaluations
to accelerate optimization while maintaining accuracy.
"""

from typing import Tuple, Optional
import numpy as np
try:
    from loguru import logger
except ImportError:
    import logging
    logger = logging.getLogger(__name__)

from core.solution import Solution
from core.scenario import Scenario


class HybridEvaluator:
    """
    Hybrid evaluator combining surrogate and simulator.
    
    Strategy:
    - Use surrogate when uncertainty is low
    - Use real simulator when uncertainty is high or for validation
    - Update surrogate with real evaluations
    """
    
    def __init__(self, simulator, surrogate, config: dict):
        """
        Initialize the hybrid evaluator.
        
        Args:
            simulator: EPANET simulator
            surrogate: GP surrogate model
            config: Evaluator configuration
        """
        self.simulator = simulator
        self.surrogate = surrogate
        self.config = config
        
        # Thresholds for surrogate use
        self.uncertainty_threshold = config.get("uncertainty_threshold", 0.1)
        self.surrogate_ratio = config.get("surrogate_ratio", 0.8)
        
        # Statistics
        self.n_surrogate_evals = 0
        self.n_simulator_evals = 0
    
    def evaluate(
        self,
        solution: Solution,
        initial_state: dict,
        scenario: Optional[Scenario] = None,
        force_simulator: bool = False
    ) -> Tuple[float, float, float, float]:
        """
        Evaluate a solution using hybrid strategy.
        
        Args:
            solution: Solution to evaluate
            initial_state: Initial system state
            scenario: Uncertainty scenario
            force_simulator: Force use of real simulator
            
        Returns:
            Tuple of objective values
        """
        # Convert solution to vector for surrogate
        x = solution.to_vector()
        
        # Check if surrogate is available and should be used
        use_surrogate = (
            not force_simulator and
            self.surrogate is not None and
            self.surrogate.is_initialized
        )
        
        if use_surrogate:
            # Get surrogate prediction and uncertainty
            mu, var = self.surrogate.predict(x)
            uncertainty = self.surrogate.get_uncertainty(x)
            
            # Use surrogate if uncertainty is low
            if uncertainty < self.uncertainty_threshold:
                self.n_surrogate_evals += 1
                return tuple(mu)
        
        # Use real simulator
        fitness = self.simulator.evaluate(solution, initial_state, scenario)
        self.n_simulator_evals += 1
        
        # Update surrogate with new data
        if self.surrogate is not None and self.surrogate.is_initialized:
            self.surrogate.update(x, np.array(fitness))
        
        return fitness
    
    def evaluate_batch(
        self,
        solutions: list,
        initial_state: dict,
        scenarios: list = None
    ) -> list:
        """
        Evaluate a batch of solutions.
        
        Args:
            solutions: List of solutions
            initial_state: Initial system state
            scenarios: List of scenarios (cycles if shorter than solutions)
            
        Returns:
            List of fitness tuples
        """
        results = []
        
        for i, sol in enumerate(solutions):
            scenario = None
            if scenarios:
                scenario = scenarios[i % len(scenarios)]
            
            fitness = self.evaluate(sol, initial_state, scenario)
            results.append(fitness)
        
        return results
    
    def get_statistics(self) -> dict:
        """Get evaluation statistics."""
        total = self.n_surrogate_evals + self.n_simulator_evals
        
        return {
            "total_evaluations": total,
            "surrogate_evaluations": self.n_surrogate_evals,
            "simulator_evaluations": self.n_simulator_evals,
            "surrogate_ratio": self.n_surrogate_evals / max(total, 1),
            "speedup_factor": total / max(self.n_simulator_evals, 1)
        }
    
    def reset_statistics(self):
        """Reset evaluation counters."""
        self.n_surrogate_evals = 0
        self.n_simulator_evals = 0
