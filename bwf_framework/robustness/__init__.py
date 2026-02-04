"""
Robustness module for BWF Framework.

Contains robustness analysis and metrics calculation.
"""

from .robustness_module import RobustnessModule
from .metrics import (
    calculate_robustness_metrics,
    calculate_regret,
    calculate_satisficing_metric,
    calculate_domain_criterion,
    normalize_fitness,
    aggregate_robustness_score,
)

__all__ = [
    "RobustnessModule",
    "calculate_robustness_metrics",
    "calculate_regret",
    "calculate_satisficing_metric",
    "calculate_domain_criterion",
    "normalize_fitness",
    "aggregate_robustness_score",
]
