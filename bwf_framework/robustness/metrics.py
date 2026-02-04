"""
Robustness Metrics Module

Implements various robustness metrics for evaluating solution performance
under uncertainty.

Reference: Herman et al. (2015) - How should robustness be defined
"""

from typing import Dict, List, Optional
import numpy as np


def calculate_robustness_metrics(
    fitness_matrix: np.ndarray,
    failure_thresholds: Optional[Dict[str, float]] = None
) -> Dict[str, np.ndarray]:
    """
    Calculate comprehensive robustness metrics for a solution.
    
    Args:
        fitness_matrix: Matrix of shape (n_scenarios, 4) with objective values
        failure_thresholds: Thresholds for defining failure per objective
        
    Returns:
        Dictionary with robustness metrics
    """
    n_scenarios, n_objectives = fitness_matrix.shape
    
    # Default failure thresholds
    if failure_thresholds is None:
        failure_thresholds = {
            "debt": 500_000_000,      # €500M
            "ghg": 100_000,           # 100kt CO2
            "reliability": 0.93,      # 93% (below this is failure)
            "affordability": 0.06    # 6% of income (above is failure)
        }
    
    # Calculate basic statistics
    mean = fitness_matrix.mean(axis=0)
    std = fitness_matrix.std(axis=0)
    
    # Coefficient of variation
    cv = np.where(np.abs(mean) > 1e-10, std / np.abs(mean), np.inf)
    
    # Percentiles
    p5 = np.percentile(fitness_matrix, 5, axis=0)
    p25 = np.percentile(fitness_matrix, 25, axis=0)
    p50 = np.percentile(fitness_matrix, 50, axis=0)
    p75 = np.percentile(fitness_matrix, 75, axis=0)
    p95 = np.percentile(fitness_matrix, 95, axis=0)
    
    # Probability of failure per objective
    prob_failure = np.zeros(n_objectives)
    
    # Objective 0 (debt): Minimize - failure if > threshold
    threshold_debt = failure_thresholds.get("debt", 500_000_000)
    prob_failure[0] = np.mean(fitness_matrix[:, 0] > threshold_debt)
    
    # Objective 1 (GHG): Minimize - failure if > threshold
    threshold_ghg = failure_thresholds.get("ghg", 100_000)
    prob_failure[1] = np.mean(fitness_matrix[:, 1] > threshold_ghg)
    
    # Objective 2 (reliability): Maximize - failure if < threshold
    threshold_rel = failure_thresholds.get("reliability", 0.93)
    prob_failure[2] = np.mean(fitness_matrix[:, 2] < threshold_rel)
    
    # Objective 3 (affordability): Minimize - failure if > threshold
    threshold_aff = failure_thresholds.get("affordability", 0.06)
    prob_failure[3] = np.mean(fitness_matrix[:, 3] > threshold_aff)
    
    # Signal-to-noise ratio
    snr = np.where(std > 1e-10, np.abs(mean) / std, np.inf)
    
    # Interquartile range
    iqr = p75 - p25
    
    return {
        "mean": mean,
        "std": std,
        "cv": cv,
        "p5": p5,
        "p25": p25,
        "p50": p50,
        "p75": p75,
        "p95": p95,
        "prob_failure": prob_failure,
        "snr": snr,
        "iqr": iqr,
        "max_regret": None,  # Calculated separately with all solutions
    }


def calculate_regret(
    fitness: np.ndarray,
    best_per_scenario: np.ndarray,
    objective_idx: int
) -> float:
    """
    Calculate regret for a single objective.
    
    Regret = f(x, ξ) - f*(ξ) for minimization
    Regret = f*(ξ) - f(x, ξ) for maximization
    
    Args:
        fitness: Fitness values across scenarios
        best_per_scenario: Best achievable per scenario
        objective_idx: Index of objective (2 = reliability is maximized)
        
    Returns:
        Regret value
    """
    if objective_idx == 2:
        # Maximize reliability: regret = best - actual
        return best_per_scenario - fitness
    else:
        # Minimize others: regret = actual - best
        return fitness - best_per_scenario


def calculate_satisficing_metric(
    fitness_matrix: np.ndarray,
    thresholds: Dict[str, float],
    weights: Optional[np.ndarray] = None
) -> float:
    """
    Calculate satisficing metric (fraction of scenarios meeting all thresholds).
    
    Args:
        fitness_matrix: Matrix of shape (n_scenarios, 4)
        thresholds: Threshold per objective
        weights: Optional weights for scenarios
        
    Returns:
        Satisficing probability (0-1)
    """
    n_scenarios = fitness_matrix.shape[0]
    
    if weights is None:
        weights = np.ones(n_scenarios) / n_scenarios
    
    satisficing = np.ones(n_scenarios, dtype=bool)
    
    # Check each objective
    # Debt: must be below threshold
    satisficing &= fitness_matrix[:, 0] <= thresholds.get("debt", np.inf)
    
    # GHG: must be below threshold  
    satisficing &= fitness_matrix[:, 1] <= thresholds.get("ghg", np.inf)
    
    # Reliability: must be above threshold
    satisficing &= fitness_matrix[:, 2] >= thresholds.get("reliability", 0)
    
    # Affordability: must be below threshold
    satisficing &= fitness_matrix[:, 3] <= thresholds.get("affordability", np.inf)
    
    return np.sum(weights * satisficing)


def calculate_domain_criterion(
    fitness_matrix: np.ndarray,
    thresholds: Dict[str, float],
    beta: float = 0.9
) -> bool:
    """
    Check if solution satisfies domain criterion.
    
    A solution satisfies domain criterion if it meets thresholds
    in at least beta fraction of scenarios.
    
    Args:
        fitness_matrix: Matrix of shape (n_scenarios, 4)
        thresholds: Thresholds per objective
        beta: Required fraction (default 90%)
        
    Returns:
        True if domain criterion is satisfied
    """
    satisficing_prob = calculate_satisficing_metric(fitness_matrix, thresholds)
    return satisficing_prob >= beta


def normalize_fitness(
    fitness_matrix: np.ndarray,
    ideal: Optional[np.ndarray] = None,
    nadir: Optional[np.ndarray] = None
) -> np.ndarray:
    """
    Normalize fitness values to [0, 1] range.
    
    Args:
        fitness_matrix: Raw fitness values
        ideal: Ideal point (best per objective)
        nadir: Nadir point (worst per objective)
        
    Returns:
        Normalized fitness matrix
    """
    if ideal is None:
        # Objectives: minimize [0,1,3], maximize [2]
        ideal = fitness_matrix.min(axis=0)
        ideal[2] = fitness_matrix[:, 2].max()  # Max reliability
    
    if nadir is None:
        nadir = fitness_matrix.max(axis=0)
        nadir[2] = fitness_matrix[:, 2].min()  # Min reliability
    
    # Normalize
    range_vals = nadir - ideal
    range_vals[range_vals == 0] = 1  # Avoid division by zero
    
    normalized = (fitness_matrix - ideal) / range_vals
    
    # Invert reliability (originally: higher is better)
    normalized[:, 2] = 1 - normalized[:, 2]
    
    return normalized


def aggregate_robustness_score(
    metrics: Dict[str, np.ndarray],
    weights: Optional[np.ndarray] = None
) -> float:
    """
    Calculate aggregate robustness score from multiple metrics.
    
    Combines:
    - Low CV (stability)
    - Low probability of failure
    - High satisficing probability
    
    Args:
        metrics: Dictionary with robustness metrics
        weights: Objective weights
        
    Returns:
        Aggregate score (higher = more robust)
    """
    if weights is None:
        weights = np.ones(4) / 4
    
    # Component scores (all converted to "higher is better")
    cv_score = 1 - np.clip(np.sum(weights * metrics["cv"]), 0, 1)
    failure_score = 1 - np.sum(weights * metrics["prob_failure"])
    
    # Combine
    aggregate = 0.5 * cv_score + 0.5 * failure_score
    
    return float(aggregate)
