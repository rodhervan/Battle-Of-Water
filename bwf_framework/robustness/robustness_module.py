"""
Robustness Analysis Module

Evaluates solutions across multiple uncertainty scenarios to assess
their performance variability and identify robust solutions.

Reference: Lempert et al. (2003) - Robust Decision Making
"""

from typing import List, Dict, Tuple
import numpy as np
try:
    from loguru import logger
except ImportError:
    import logging
    logger = logging.getLogger(__name__)
from tqdm import tqdm

from core.solution import Solution
from core.scenario import Scenario
from .metrics import calculate_robustness_metrics


class RobustnessModule:
    """
    Module for analyzing solution robustness under uncertainty.
    
    Evaluates each candidate solution across many scenarios and
    computes robustness metrics to filter fragile solutions.
    """
    
    def __init__(self, evaluator, config: dict):
        """
        Initialize the robustness module.
        
        Args:
            evaluator: HybridEvaluator for solution evaluation
            config: Robustness configuration
        """
        self.evaluator = evaluator
        self.config = config
        
        # Robustness thresholds
        self.cv_threshold = config.get("cv_threshold", 0.20)
        self.max_regret_threshold = config.get("max_regret_threshold", 0.25)
        
        # Number of scenarios per solution
        self.n_scenarios = config.get("n_scenarios", 500)
        
        logger.info(f"Robustness module initialized with {self.n_scenarios} scenarios")
    
    def analyze(
        self,
        solutions: List[Solution],
        scenarios: List[Scenario]
    ) -> List[Solution]:
        """
        Analyze robustness of solutions across scenarios.
        
        Args:
            solutions: Pareto-optimal solutions to analyze
            scenarios: Uncertainty scenarios
            
        Returns:
            Filtered list of robust solutions
        """
        logger.info(f"Analyzing robustness of {len(solutions)} solutions "
                   f"across {len(scenarios)} scenarios")
        
        # Evaluate each solution across all scenarios
        for sol in tqdm(solutions, desc="Robustness analysis"):
            fitness_matrix = self._evaluate_across_scenarios(sol, scenarios)
            
            # Calculate robustness metrics
            metrics = calculate_robustness_metrics(fitness_matrix)
            
            # Store metrics in solution
            sol.robustness = metrics
        
        # Filter robust solutions
        robust = self._filter_robust(solutions)
        
        logger.info(f"Found {len(robust)} robust solutions "
                   f"(filtered {len(solutions) - len(robust)} fragile)")
        
        return robust
    
    def _evaluate_across_scenarios(
        self,
        solution: Solution,
        scenarios: List[Scenario]
    ) -> np.ndarray:
        """
        Evaluate a solution across all scenarios.
        
        Args:
            solution: Solution to evaluate
            scenarios: List of scenarios
            
        Returns:
            Fitness matrix of shape (n_scenarios, 4)
        """
        fitness_matrix = np.zeros((len(scenarios), 4))
        
        initial_state = {
            "n_sources": solution.n_sources,
            "n_connections": solution.n_connections,
            "open_sources": [],
        }
        
        for i, scenario in enumerate(scenarios):
            fitness = self.evaluator.evaluate(
                solution, initial_state, scenario,
                force_simulator=False  # Allow surrogate for speed
            )
            fitness_matrix[i] = fitness
        
        return fitness_matrix
    
    def _filter_robust(self, solutions: List[Solution]) -> List[Solution]:
        """
        Filter solutions based on robustness criteria.
        
        Criteria:
        1. Coefficient of variation <= threshold
        2. Maximum regret <= threshold
        """
        robust = []
        
        for sol in solutions:
            metrics = sol.robustness
            
            # Check CV threshold (max across objectives)
            cv = metrics.get("cv", np.array([1.0, 1.0, 1.0, 1.0]))
            if np.max(cv) > self.cv_threshold:
                continue
            
            # Check regret threshold
            regret = metrics.get("max_regret", 1.0)
            if regret > self.max_regret_threshold:
                continue
            
            robust.append(sol)
        
        return robust
    
    def calculate_regret(
        self,
        solutions: List[Solution],
        scenarios: List[Scenario]
    ) -> Dict[str, np.ndarray]:
        """
        Calculate regret for all solutions under all scenarios.
        
        Regret = f(x, ξ) - f*(ξ)
        where f*(ξ) is the best achievable under scenario ξ
        
        Args:
            solutions: List of solutions
            scenarios: List of scenarios
            
        Returns:
            Dictionary with regret matrices per objective
        """
        n_solutions = len(solutions)
        n_scenarios = len(scenarios)
        
        # Fitness tensor: (n_solutions, n_scenarios, 4)
        fitness_tensor = np.zeros((n_solutions, n_scenarios, 4))
        
        # Evaluate all
        for i, sol in enumerate(solutions):
            fitness_tensor[i] = self._evaluate_across_scenarios(sol, scenarios)
        
        # Calculate best per scenario (per objective)
        # For objectives 0,1,3: minimize; for objective 2: maximize
        best_per_scenario = np.zeros((n_scenarios, 4))
        best_per_scenario[:, 0] = fitness_tensor[:, :, 0].min(axis=0)  # Min debt
        best_per_scenario[:, 1] = fitness_tensor[:, :, 1].min(axis=0)  # Min GHG
        best_per_scenario[:, 2] = fitness_tensor[:, :, 2].max(axis=0)  # Max reliability
        best_per_scenario[:, 3] = fitness_tensor[:, :, 3].min(axis=0)  # Min affordability
        
        # Calculate regret
        regret = np.zeros((n_solutions, n_scenarios, 4))
        regret[:, :, 0] = fitness_tensor[:, :, 0] - best_per_scenario[:, 0]
        regret[:, :, 1] = fitness_tensor[:, :, 1] - best_per_scenario[:, 1]
        regret[:, :, 2] = best_per_scenario[:, 2] - fitness_tensor[:, :, 2]  # Reversed for max
        regret[:, :, 3] = fitness_tensor[:, :, 3] - best_per_scenario[:, 3]
        
        return {
            "regret_tensor": regret,
            "max_regret": regret.max(axis=(1, 2)),  # Per solution
            "mean_regret": regret.mean(axis=(1, 2)),
        }
