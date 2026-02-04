"""
Optimization module for BWF Framework.

Contains MOEA engine, genetic operators, reference point generation,
and hierarchical multi-scale coordination.
"""

from .moea_engine import MOEAEngine
from .operators import SBXCrossover, PolynomialMutation, RepairOperator, AdaptiveMutationOperator
from .reference_points import (
    generate_reference_points,
    generate_two_layer_reference_points,
    associate_solutions_to_reference_points,
    niching_selection,
    count_associations,
)
from .hierarchical_coordinator import (
    HierarchicalCoordinator,
    HierarchicalSolution,
    ProvincialResult,
    BendersCut,
    MasterProblemState,
    ConvergenceStatus,
)

__all__ = [
    # MOEA
    "MOEAEngine",
    # Operators
    "SBXCrossover",
    "PolynomialMutation",
    "RepairOperator",
    "AdaptiveMutationOperator",
    # Reference Points
    "generate_reference_points",
    "generate_two_layer_reference_points",
    "associate_solutions_to_reference_points",
    "niching_selection",
    "count_associations",
    # Hierarchical Coordination
    "HierarchicalCoordinator",
    "HierarchicalSolution",
    "ProvincialResult",
    "BendersCut",
    "MasterProblemState",
    "ConvergenceStatus",
]
