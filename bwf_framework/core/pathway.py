"""
Pathway and Action Definitions for DAPP

Defines adaptive pathways, actions, and transfer rules for the
Dynamic Adaptive Policy Pathways methodology.
"""

from dataclasses import dataclass, field
from typing import List, Dict, Optional, Any
from enum import Enum


class ActionType(Enum):
    """Types of actions available in the BWF problem."""
    EXPAND_GROUNDWATER = "EXPAND_GROUNDWATER"
    BUILD_DESALINATION = "BUILD_DESALINATION"
    CONNECT_PROVINCES = "CONNECT_PROVINCES"
    INSTALL_SOLAR = "INSTALL_SOLAR"
    REDUCE_NRW = "REDUCE_NRW"
    INCREASE_PRICES = "INCREASE_PRICES"
    REDISTRIBUTE_BUDGET = "REDISTRIBUTE_BUDGET"
    CLOSE_INEFFICIENT = "CLOSE_INEFFICIENT"
    INSTALL_PUMPS = "INSTALL_PUMPS"
    OPEN_SOURCE = "OPEN_SOURCE"
    CLOSE_SOURCE = "CLOSE_SOURCE"


@dataclass
class Action:
    """
    Represents a base action that can be taken in a pathway.
    
    Actions are the building blocks of pathways. Each action has
    a type, parameters, and associated costs/effects.
    """
    id: str
    type: str  # ActionType value
    name: str = ""
    description: str = ""
    parameters: Dict[str, Any] = field(default_factory=dict)
    
    # Timing constraints
    earliest_year: int = 2025
    latest_year: int = 2100
    duration_years: int = 1  # Years to implement
    
    # Estimated effects (for pathway design)
    estimated_cost: float = 0.0
    estimated_capacity_gain: float = 0.0
    estimated_emission_change: float = 0.0
    
    @classmethod
    def from_dict(cls, data: dict) -> "Action":
        """Create an Action from a dictionary."""
        return cls(
            id=data.get("id", ""),
            type=data.get("type", ""),
            name=data.get("name", data.get("type", "")),
            description=data.get("description", ""),
            parameters=data.get("params", data.get("parameters", {})),
            earliest_year=data.get("earliest_year", 2025),
            latest_year=data.get("latest_year", 2100),
            duration_years=data.get("duration_years", 1)
        )
    
    def to_dict(self) -> dict:
        """Convert action to dictionary."""
        return {
            "id": self.id,
            "type": self.type,
            "name": self.name,
            "description": self.description,
            "parameters": self.parameters,
            "earliest_year": self.earliest_year,
            "latest_year": self.latest_year,
            "duration_years": self.duration_years
        }


@dataclass
class TransferRule:
    """
    Rule for transferring between pathways.
    
    Defines conditions under which a switch from one pathway
    to another is triggered.
    """
    from_pathway: str
    to_pathway: str
    condition: str  # Condition expression (e.g., "debt > 500000000")
    description: str = ""
    priority: int = 1  # Higher priority rules evaluated first
    
    def evaluate(self, state: dict) -> bool:
        """
        Evaluate the transfer condition against current state.
        
        Args:
            state: Dictionary with current system state
            
        Returns:
            True if condition is met
        """
        # Parse and evaluate condition
        # Format: "variable operator value"
        try:
            parts = self.condition.split()
            if len(parts) != 3:
                return False
            
            var_name, operator, threshold = parts
            var_value = state.get(var_name, 0)
            threshold = float(threshold)
            
            if operator == ">":
                return var_value > threshold
            elif operator == "<":
                return var_value < threshold
            elif operator == ">=":
                return var_value >= threshold
            elif operator == "<=":
                return var_value <= threshold
            elif operator == "==":
                return var_value == threshold
            else:
                return False
        except Exception:
            return False


@dataclass
class ActivationCriteria:
    """Criteria for when an action should be activated."""
    condition: str  # Condition expression
    earliest_year: int = 2025
    latest_year: int = 2100


class Pathway:
    """
    Represents an adaptive pathway.
    
    A pathway is a sequence of actions with defined transfer points
    where the strategy can change based on observations.
    
    Structure: p = (A_p, T_p, C_p)
    - A_p: Ordered sequence of actions
    - T_p: Transfer rules to other pathways
    - C_p: Activation criteria for each action
    """
    
    def __init__(
        self,
        id: str,
        name: str,
        actions: List[Action] = None,
        description: str = ""
    ):
        """
        Initialize a pathway.
        
        Args:
            id: Unique pathway identifier
            name: Human-readable name
            actions: List of actions in this pathway
            description: Pathway description
        """
        self.id = id
        self.name = name
        self.description = description
        
        # Actions in sequence
        self.actions: List[Action] = actions or []
        
        # Transfer rules to other pathways
        self.transfer_rules: List[TransferRule] = []
        
        # Activation criteria for actions
        self.activation_criteria: Dict[str, ActivationCriteria] = {}
        
        # Pathway characteristics (for pathway selection)
        self.aggressiveness: float = 0.5  # 0=conservative, 1=aggressive
        self.flexibility: float = 0.5  # 0=rigid, 1=flexible
        self.estimated_performance: Dict[str, float] = {}
    
    def add_action(self, action: Action):
        """Add an action to the pathway."""
        self.actions.append(action)
    
    def add_transfer_rule(self, rule: TransferRule):
        """Add a transfer rule to this pathway."""
        self.transfer_rules.append(rule)
    
    def set_activation_criteria(self, action_id: str, criteria: ActivationCriteria):
        """Set activation criteria for an action."""
        self.activation_criteria[action_id] = criteria
    
    def get_actions_for_year(self, year: int) -> List[Action]:
        """
        Get actions that should be activated in a specific year.
        
        Args:
            year: Target year
            
        Returns:
            List of actions to activate
        """
        active_actions = []
        for action in self.actions:
            if action.earliest_year <= year <= action.latest_year:
                criteria = self.activation_criteria.get(action.id)
                if criteria is None or criteria.earliest_year <= year:
                    active_actions.append(action)
        return active_actions
    
    def check_transfer(self, state: dict) -> Optional[str]:
        """
        Check if any transfer rule is triggered.
        
        Args:
            state: Current system state
            
        Returns:
            Target pathway ID if transfer triggered, None otherwise
        """
        # Sort by priority (higher first)
        sorted_rules = sorted(
            self.transfer_rules,
            key=lambda r: r.priority,
            reverse=True
        )
        
        for rule in sorted_rules:
            if rule.evaluate(state):
                return rule.to_pathway
        
        return None
    
    def to_dict(self) -> dict:
        """Convert pathway to dictionary."""
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "actions": [a.to_dict() for a in self.actions],
            "transfer_rules": [
                {
                    "from": r.from_pathway,
                    "to": r.to_pathway,
                    "condition": r.condition,
                    "description": r.description
                }
                for r in self.transfer_rules
            ],
            "aggressiveness": self.aggressiveness,
            "flexibility": self.flexibility
        }
    
    @classmethod
    def from_dict(cls, data: dict) -> "Pathway":
        """Create pathway from dictionary."""
        pathway = cls(
            id=data["id"],
            name=data["name"],
            description=data.get("description", "")
        )
        
        # Load actions
        for action_data in data.get("actions", []):
            pathway.add_action(Action.from_dict(action_data))
        
        # Load transfer rules
        for rule_data in data.get("transfer_rules", []):
            pathway.add_transfer_rule(TransferRule(
                from_pathway=rule_data["from"],
                to_pathway=rule_data["to"],
                condition=rule_data["condition"],
                description=rule_data.get("description", "")
            ))
        
        pathway.aggressiveness = data.get("aggressiveness", 0.5)
        pathway.flexibility = data.get("flexibility", 0.5)
        
        return pathway
    
    def __repr__(self) -> str:
        return f"Pathway(id={self.id}, name='{self.name}', actions={len(self.actions)})"


class PathwayCatalog:
    """
    Catalog of all available pathways.
    
    Manages the collection of pathways and provides methods
    for pathway selection and comparison.
    """
    
    def __init__(self):
        """Initialize an empty catalog."""
        self.pathways: Dict[str, Pathway] = {}
    
    def add(self, pathway: Pathway):
        """Add a pathway to the catalog."""
        self.pathways[pathway.id] = pathway
    
    def get(self, pathway_id: str) -> Optional[Pathway]:
        """Get a pathway by ID."""
        return self.pathways.get(pathway_id)
    
    def list_all(self) -> List[Pathway]:
        """Get all pathways."""
        return list(self.pathways.values())
    
    def filter_by_aggressiveness(
        self,
        min_agg: float = 0.0,
        max_agg: float = 1.0
    ) -> List[Pathway]:
        """Filter pathways by aggressiveness level."""
        return [
            p for p in self.pathways.values()
            if min_agg <= p.aggressiveness <= max_agg
        ]
    
    def __len__(self) -> int:
        return len(self.pathways)
    
    def __iter__(self):
        return iter(self.pathways.values())
