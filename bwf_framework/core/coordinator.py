"""
DAPP Coordinator - Strategic Level Orchestration

Implements the Dynamic Adaptive Policy Pathways methodology for
strategic coordination of the BWF optimization framework.

Reference: Haasnoot et al. (2013) - Dynamic adaptive policy pathways
"""

from dataclasses import dataclass, field
from typing import List, Dict, Optional, Tuple, Any
try:
    from loguru import logger
except ImportError:
    import logging
    logger = logging.getLogger(__name__)
import numpy as np

from .pathway import Pathway, Action, TransferRule
from .solution import Solution
from .scenario import Scenario


@dataclass
class AdaptationTippingPoint:
    """
    Represents an Adaptation Tipping Point (ATP).
    
    An ATP is a condition under which a current strategy
    becomes unacceptable and a switch to another strategy
    is warranted.
    """
    id: str
    condition: str  # e.g., "population_growth > 0.15"
    threshold: float
    affected_actions: List[str]
    transfer_to: Optional[str] = None


@dataclass
class Stage:
    """Represents a planning stage (25 years)."""
    number: int  # 1, 2, or 3
    start_year: int
    end_year: int
    masterplan: Optional[Solution] = None
    observations: Dict[str, Any] = field(default_factory=dict)


class DAPPCoordinator:
    """
    Dynamic Adaptive Policy Pathways Coordinator.
    
    Responsible for:
    - Coordinating the overall execution flow
    - Managing adaptive pathways
    - Handling stage transitions
    - Integrating information between stages
    
    This is the "brain" of the framework at the strategic level.
    """
    
    def __init__(self, system_data: dict, config: dict):
        """
        Initialize the DAPP Coordinator.
        
        Args:
            system_data: System configuration and data
            config: DAPP-specific configuration
        """
        self.system_data = system_data
        self.config = config
        
        # Planning horizon
        self.start_year = config.get("start_year", 2025)
        self.end_year = config.get("end_year", 2100)
        self.stage_duration = config.get("stage_duration", 25)
        
        # Initialize stages
        self.stages = self._initialize_stages()
        
        # Pathways and ATPs
        self.pathways: List[Pathway] = []
        self.atps: List[AdaptationTippingPoint] = []
        
        # Current state
        self.current_stage = 1
        self.current_pathway: Optional[Pathway] = None
        
        logger.info(f"DAPP Coordinator initialized: {self.start_year}-{self.end_year}")
    
    def _initialize_stages(self) -> List[Stage]:
        """Create the three 25-year planning stages."""
        stages = []
        for i in range(3):
            stage = Stage(
                number=i + 1,
                start_year=self.start_year + i * self.stage_duration,
                end_year=self.start_year + (i + 1) * self.stage_duration
            )
            stages.append(stage)
        return stages
    
    def generate_pathways(
        self,
        base_actions: List[dict],
        atps: List[AdaptationTippingPoint]
    ) -> List[Pathway]:
        """
        Generate adaptive pathways from base actions and ATPs.
        
        A pathway is a sequence of actions with defined transfer
        points where the strategy can change based on observations.
        
        Args:
            base_actions: List of possible actions
            atps: List of Adaptation Tipping Points
            
        Returns:
            List of feasible pathways
        """
        logger.info(f"Generating pathways from {len(base_actions)} actions")
        
        self.atps = atps
        
        # Convert to Action objects
        actions = [Action.from_dict(a) for a in base_actions]
        
        # Generate pathway combinations
        # Strategy: Create pathways of varying aggressiveness
        pathways = []
        
        # Pathway A: Aggressive expansion
        pathways.append(self._create_aggressive_pathway(actions))
        
        # Pathway B: Moderate/balanced
        pathways.append(self._create_moderate_pathway(actions))
        
        # Pathway C: Conservative
        pathways.append(self._create_conservative_pathway(actions))
        
        # Pathway D: Demand-focused (pricing + NRW)
        pathways.append(self._create_demand_focused_pathway(actions))
        
        # Pathway E: Supply-focused (new sources)
        pathways.append(self._create_supply_focused_pathway(actions))
        
        # Add transfer rules between pathways based on ATPs
        self._add_transfer_rules(pathways, atps)
        
        # Prune infeasible pathways
        feasible = self._prune_infeasible(pathways)
        
        self.pathways = feasible
        logger.info(f"Generated {len(feasible)} feasible pathways")
        
        return feasible
    
    def _create_aggressive_pathway(self, actions: List[Action]) -> Pathway:
        """Create an aggressive expansion pathway."""
        selected = [a for a in actions if a.type in [
            "EXPAND_GROUNDWATER", "BUILD_DESALINATION", 
            "CONNECT_PROVINCES", "INSTALL_SOLAR"
        ]]
        return Pathway(
            id="PATH-A",
            name="Aggressive Expansion",
            actions=selected,
            description="Focus on infrastructure expansion to meet growing demand"
        )
    
    def _create_moderate_pathway(self, actions: List[Action]) -> Pathway:
        """Create a balanced/moderate pathway."""
        selected = [a for a in actions if a.type in [
            "EXPAND_GROUNDWATER", "REDUCE_NRW", 
            "INCREASE_PRICES", "INSTALL_SOLAR"
        ]]
        return Pathway(
            id="PATH-B",
            name="Balanced Approach",
            actions=selected,
            description="Balance between supply expansion and demand management"
        )
    
    def _create_conservative_pathway(self, actions: List[Action]) -> Pathway:
        """Create a conservative pathway."""
        selected = [a for a in actions if a.type in [
            "REDUCE_NRW", "INCREASE_PRICES", 
            "CLOSE_INEFFICIENT", "REDISTRIBUTE_BUDGET"
        ]]
        return Pathway(
            id="PATH-C",
            name="Conservative",
            actions=selected,
            description="Focus on efficiency and demand management"
        )
    
    def _create_demand_focused_pathway(self, actions: List[Action]) -> Pathway:
        """Create a demand-management focused pathway."""
        selected = [a for a in actions if a.type in [
            "REDUCE_NRW", "INCREASE_PRICES"
        ]]
        return Pathway(
            id="PATH-D",
            name="Demand Management",
            actions=selected,
            description="Focus on reducing demand through pricing and NRW reduction"
        )
    
    def _create_supply_focused_pathway(self, actions: List[Action]) -> Pathway:
        """Create a supply-focused pathway."""
        selected = [a for a in actions if a.type in [
            "EXPAND_GROUNDWATER", "BUILD_DESALINATION", 
            "CONNECT_PROVINCES"
        ]]
        return Pathway(
            id="PATH-E",
            name="Supply Expansion",
            actions=selected,
            description="Focus on expanding water supply capacity"
        )
    
    def _add_transfer_rules(
        self,
        pathways: List[Pathway],
        atps: List[AdaptationTippingPoint]
    ):
        """Add transfer rules between pathways based on ATPs."""
        # Example transfer rules
        # In practice, these would be derived from vulnerability analysis
        
        for pathway in pathways:
            # If aggressive pathway and debt too high, transfer to conservative
            if pathway.id == "PATH-A":
                pathway.add_transfer_rule(TransferRule(
                    from_pathway="PATH-A",
                    to_pathway="PATH-C",
                    condition="debt > 500000000",
                    description="High debt triggers switch to conservative"
                ))
            
            # If conservative and reliability too low, transfer to aggressive
            if pathway.id == "PATH-C":
                pathway.add_transfer_rule(TransferRule(
                    from_pathway="PATH-C",
                    to_pathway="PATH-A",
                    condition="reliability < 0.93",
                    description="Low reliability triggers expansion"
                ))
    
    def _prune_infeasible(self, pathways: List[Pathway]) -> List[Pathway]:
        """Remove infeasible pathways (e.g., violating constraints)."""
        feasible = []
        for pathway in pathways:
            if self._is_feasible(pathway):
                feasible.append(pathway)
            else:
                logger.debug(f"Pruned infeasible pathway: {pathway.id}")
        return feasible
    
    def _is_feasible(self, pathway: Pathway) -> bool:
        """Check if a pathway is feasible."""
        # Basic feasibility checks
        # In practice, would check budget constraints, physical constraints, etc.
        return len(pathway.actions) > 0
    
    def select_pathway(
        self,
        robust_solutions: List[Solution],
        atps: List[AdaptationTippingPoint]
    ) -> Tuple[Pathway, Solution]:
        """
        Select the best pathway based on robust solutions and ATPs.
        
        Args:
            robust_solutions: Filtered robust solutions
            atps: Current ATPs
            
        Returns:
            Tuple of (selected pathway, best solution)
        """
        # Find solution with best overall performance
        best_solution = None
        best_score = float('-inf')
        
        for solution in robust_solutions:
            # Simple scoring: average of normalized objectives
            # F1, F2, F4 minimize; F3 maximize
            score = (
                -solution.fitness[0] / 1e9 +  # Debt (normalize)
                -solution.fitness[1] / 1e6 +  # GHG (normalize)
                solution.fitness[2] * 10 +     # Reliability
                -solution.fitness[3] * 10      # Affordability
            )
            if score > best_score:
                best_score = score
                best_solution = solution
        
        # Identify pathway from solution
        selected_pathway = self._identify_pathway(best_solution)
        
        logger.info(f"Selected pathway: {selected_pathway.id}")
        return selected_pathway, best_solution
    
    def _identify_pathway(self, solution: Solution) -> Pathway:
        """
        Identify which pathway a solution belongs to.
        
        Solutions are tagged with pathway_id during optimization.
        """
        if solution.pathway_id:
            # Find pathway by ID
            for pathway in self.pathways:
                if pathway.id == solution.pathway_id:
                    return pathway
        
        # Fallback: return first pathway if no tag
        return self.pathways[0] if self.pathways else None
    
    def transition_to_stage(self, stage_number: int, observations: dict):
        """
        Handle transition to a new planning stage.
        
        Args:
            stage_number: Stage to transition to (2 or 3)
            observations: Observations from the previous stage
        """
        if stage_number not in [2, 3]:
            raise ValueError(f"Invalid stage number: {stage_number}")
        
        logger.info(f"Transitioning to Stage {stage_number}")
        
        # Store observations
        previous_stage = self.stages[stage_number - 2]
        previous_stage.observations = observations
        
        # Update projections based on observations
        self._update_projections(observations)
        
        # Check for pathway transfer conditions
        if self._should_transfer_pathway(observations):
            self._execute_pathway_transfer(observations)
        
        self.current_stage = stage_number
    
    def _update_projections(self, observations: dict):
        """Update uncertainty projections based on observations."""
        # Bayesian updating of population, climate, energy projections
        logger.info("Updating projections with observed data")
        # Implementation would update scenario generator parameters
    
    def _should_transfer_pathway(self, observations: dict) -> bool:
        """Check if conditions warrant pathway transfer."""
        if self.current_pathway is None:
            return False
        
        for rule in self.current_pathway.transfer_rules:
            if self._evaluate_condition(rule.condition, observations):
                return True
        return False
    
    def _execute_pathway_transfer(self, observations: dict):
        """Execute transfer to a different pathway."""
        for rule in self.current_pathway.transfer_rules:
            if self._evaluate_condition(rule.condition, observations):
                new_pathway = self._find_pathway(rule.to_pathway)
                if new_pathway:
                    logger.info(f"Transferring from {self.current_pathway.id} "
                              f"to {new_pathway.id}")
                    self.current_pathway = new_pathway
                    break
    
    def _evaluate_condition(self, condition: str, observations: dict) -> bool:
        """
        Evaluate a transfer condition against observations.
        
        Condition format: "variable operator value"
        Example: "debt > 500000000", "reliability < 0.93"
        
        Args:
            condition: Condition string
            observations: Dictionary with observed values
            
        Returns:
            True if condition is satisfied
        """
        try:
            # Parse condition
            parts = condition.strip().split()
            if len(parts) != 3:
                return False
            
            var_name, operator, threshold_str = parts
            threshold = float(threshold_str)
            
            # Get observed value
            var_value = observations.get(var_name)
            if var_value is None:
                # Try nested access (e.g., "min_reliability")
                for key, val in observations.items():
                    if var_name.lower() in key.lower():
                        var_value = val
                        break
            
            if var_value is None:
                return False
            
            var_value = float(var_value)
            
            # Evaluate
            if operator == ">":
                return var_value > threshold
            elif operator == "<":
                return var_value < threshold
            elif operator == ">=":
                return var_value >= threshold
            elif operator == "<=":
                return var_value <= threshold
            elif operator in ["==", "="]:
                return abs(var_value - threshold) < 1e-10
            elif operator in ["!=", "<>"]:
                return abs(var_value - threshold) >= 1e-10
            else:
                return False
                
        except (ValueError, TypeError) as e:
            logger.debug(f"Could not evaluate condition '{condition}': {e}")
            return False
    
    def _find_pathway(self, pathway_id: str) -> Optional[Pathway]:
        """Find a pathway by ID."""
        for pathway in self.pathways:
            if pathway.id == pathway_id:
                return pathway
        return None
    
    def generate_masterplan(
        self,
        solution: Solution,
        stage: int
    ) -> dict:
        """
        Generate a masterplan for submission.
        
        Args:
            solution: Selected solution
            stage: Current stage number
            
        Returns:
            Masterplan in YAML-compatible format
        """
        return solution.to_yaml_stage(stage)
