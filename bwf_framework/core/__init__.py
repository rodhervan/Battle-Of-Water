"""
Core module for BWF Framework.

Contains fundamental data structures and the strategic coordinator.
"""

from .coordinator import DAPPCoordinator, AdaptationTippingPoint, Stage
from .solution import Solution, SolutionArchive, PolicyVariables, InfrastructureVariables
from .scenario import Scenario, ScenarioSet, UncertaintyFactors
from .pathway import Pathway, Action, TransferRule, ActionType, PathwayCatalog

__all__ = [
    # Coordinator
    "DAPPCoordinator",
    "AdaptationTippingPoint",
    "Stage",
    # Solution
    "Solution",
    "SolutionArchive",
    "PolicyVariables",
    "InfrastructureVariables",
    # Scenario
    "Scenario",
    "ScenarioSet",
    "UncertaintyFactors",
    # Pathway
    "Pathway",
    "Action",
    "TransferRule",
    "ActionType",
    "PathwayCatalog",
]
