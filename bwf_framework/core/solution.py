"""
Solution Representation for BWF Masterplans

Defines the encoding and representation of solutions (masterplans)
for the multi-objective optimization problem.
"""

from dataclasses import dataclass, field
from typing import List, Dict, Optional, Any, Tuple
import numpy as np
from copy import deepcopy


@dataclass
class PolicyVariables:
    """Policy-related decision variables."""
    # Budget allocation (12 provinces, sum to 1)
    budget_allocation: np.ndarray  # shape: (12,)
    
    # NRW reduction budgets per province
    nrw_budgets: np.ndarray  # shape: (12,)
    
    # Pricing policy
    fixed_price_increase: float
    variable_price_increase: float


@dataclass
class InfrastructureVariables:
    """Infrastructure-related decision variables."""
    # Source activation over time: (n_sources, n_years)
    source_status: np.ndarray  # 0=closed, 1=open
    
    # Pipe installation: (n_connections, n_years) -> pipe option index
    pipe_options: np.ndarray  # 0=none, 1..K=pipe option
    
    # Pump installation: (n_sources, n_years, 2) -> (quantity, type)
    pump_config: np.ndarray
    
    # Solar installation: (n_sources, n_years) -> capacity in kW
    solar_capacity: np.ndarray


@dataclass
class Intervention:
    """A single intervention in a specific year."""
    year: int
    utility: str  # Province code
    action_type: str  # OPEN_SOURCE, INSTALL_PIPE, etc.
    parameters: Dict[str, Any] = field(default_factory=dict)


class Solution:
    """
    Represents a complete masterplan solution.
    
    Encoding structure (from architecture document):
    x = (x^pol | x^src | x^pipe | x^pump | x^solar)
    
    Attributes:
        policies: Policy decision variables
        infrastructure: Infrastructure decision variables
        fitness: 4-objective fitness vector [debt, ghg, reliability, affordability]
        robustness: Robustness metrics (CV, P95, max_regret)
        pathway_id: ID of the pathway this solution belongs to
    """
    
    def __init__(
        self,
        n_sources: int,
        n_connections: int,
        n_years: int = 75,
        n_provinces: int = 12
    ):
        """
        Initialize an empty solution.
        
        Args:
            n_sources: Number of water sources
            n_connections: Number of possible connections
            n_years: Planning horizon in years
            n_provinces: Number of provinces/utilities
        """
        self.n_sources = n_sources
        self.n_connections = n_connections
        self.n_years = n_years
        self.n_provinces = n_provinces
        
        # Initialize policy variables
        self.policies = PolicyVariables(
            budget_allocation=np.ones(n_provinces) / n_provinces,
            nrw_budgets=np.zeros(n_provinces),
            fixed_price_increase=0.02,
            variable_price_increase=0.02
        )
        
        # Initialize infrastructure variables
        self.infrastructure = InfrastructureVariables(
            source_status=np.zeros((n_sources, n_years), dtype=int),
            pipe_options=np.zeros((n_connections, n_years), dtype=int),
            pump_config=np.zeros((n_sources, n_years, 2), dtype=int),
            solar_capacity=np.zeros((n_sources, n_years))
        )
        
        # Fitness (4 objectives)
        self.fitness: np.ndarray = np.array([np.inf, np.inf, 0.0, np.inf])
        
        # Robustness metrics
        self.robustness: Dict[str, Any] = {
            "cv": None,
            "p95": None,
            "max_regret": None,
            "mean": None,
            "std": None
        }
        
        # Metadata
        self.pathway_id: Optional[str] = None
        self.id: Optional[str] = None
        self.evaluated: bool = False
    
    def to_vector(self) -> np.ndarray:
        """
        Convert solution to a flat vector for MOEA operations.
        
        Returns:
            Flat numpy array of all decision variables
        """
        parts = [
            self.policies.budget_allocation,
            self.policies.nrw_budgets,
            np.array([self.policies.fixed_price_increase,
                     self.policies.variable_price_increase]),
            self.infrastructure.source_status.flatten(),
            self.infrastructure.pipe_options.flatten(),
            self.infrastructure.pump_config.flatten(),
            self.infrastructure.solar_capacity.flatten()
        ]
        return np.concatenate(parts)
    
    @classmethod
    def from_vector(
        cls,
        vector: np.ndarray,
        n_sources: int,
        n_connections: int,
        n_years: int = 75,
        n_provinces: int = 12
    ) -> "Solution":
        """
        Create a solution from a flat vector.
        
        Args:
            vector: Flat numpy array
            n_sources: Number of sources
            n_connections: Number of connections
            n_years: Planning horizon
            n_provinces: Number of provinces
            
        Returns:
            Solution object
        """
        sol = cls(n_sources, n_connections, n_years, n_provinces)
        
        # Parse vector
        idx = 0
        
        # Budget allocation
        sol.policies.budget_allocation = vector[idx:idx + n_provinces]
        idx += n_provinces
        
        # NRW budgets
        sol.policies.nrw_budgets = vector[idx:idx + n_provinces]
        idx += n_provinces
        
        # Pricing
        sol.policies.fixed_price_increase = vector[idx]
        sol.policies.variable_price_increase = vector[idx + 1]
        idx += 2
        
        # Source status
        size = n_sources * n_years
        sol.infrastructure.source_status = vector[idx:idx + size].reshape(
            n_sources, n_years
        ).astype(int)
        idx += size
        
        # Pipe options
        size = n_connections * n_years
        sol.infrastructure.pipe_options = vector[idx:idx + size].reshape(
            n_connections, n_years
        ).astype(int)
        idx += size
        
        # Pump config
        size = n_sources * n_years * 2
        sol.infrastructure.pump_config = vector[idx:idx + size].reshape(
            n_sources, n_years, 2
        ).astype(int)
        idx += size
        
        # Solar capacity
        size = n_sources * n_years
        sol.infrastructure.solar_capacity = vector[idx:idx + size].reshape(
            n_sources, n_years
        )
        
        return sol
    
    def get_interventions(self, year: int) -> List[Intervention]:
        """
        Get all interventions for a specific year.
        
        Args:
            year: Year index (0-based)
            
        Returns:
            List of Intervention objects
        """
        interventions = []
        year_idx = year
        
        # Check source changes
        for src_idx in range(self.n_sources):
            if year_idx > 0:
                prev_status = self.infrastructure.source_status[src_idx, year_idx - 1]
                curr_status = self.infrastructure.source_status[src_idx, year_idx]
                
                if curr_status == 1 and prev_status == 0:
                    interventions.append(Intervention(
                        year=2025 + year_idx,
                        utility="",  # Would map to province
                        action_type="OPEN_SOURCE",
                        parameters={"source_idx": src_idx}
                    ))
                elif curr_status == 0 and prev_status == 1:
                    interventions.append(Intervention(
                        year=2025 + year_idx,
                        utility="",
                        action_type="CLOSE_SOURCE",
                        parameters={"source_idx": src_idx}
                    ))
        
        # Check pipe installations
        for conn_idx in range(self.n_connections):
            if year_idx > 0:
                prev_option = self.infrastructure.pipe_options[conn_idx, year_idx - 1]
                curr_option = self.infrastructure.pipe_options[conn_idx, year_idx]
                
                if curr_option != prev_option and curr_option > 0:
                    interventions.append(Intervention(
                        year=2025 + year_idx,
                        utility="",
                        action_type="INSTALL_PIPE",
                        parameters={
                            "connection_idx": conn_idx,
                            "pipe_option": curr_option
                        }
                    ))
        
        # Similar for pumps and solar...
        
        return interventions
    
    def to_yaml_stage(self, stage: int) -> dict:
        """
        Convert solution to YAML format for a specific stage.
        
        Args:
            stage: Stage number (1, 2, or 3)
            
        Returns:
            Dictionary in competition YAML format
        """
        start_year = 2025 + (stage - 1) * 25
        end_year = start_year + 25
        
        years_data = []
        for year in range(start_year, end_year):
            year_idx = year - 2025
            interventions = self.get_interventions(year_idx)
            
            year_entry = {
                "year": year,
                "national_policies": {
                    "budget_allocation": {
                        "policy": "CUSTOM",
                        "policy_args": self._get_budget_allocation_dict()
                    }
                },
                "water_utilities": self._get_utilities_interventions(year_idx)
            }
            years_data.append(year_entry)
        
        return {"years": years_data}
    
    def _get_budget_allocation_dict(self) -> dict:
        """Get budget allocation as dictionary."""
        provinces = ["DR", "FL", "FR", "GE", "GR", "LI", 
                    "NB", "NH", "OV", "UT", "ZE", "ZH"]
        return {p: float(v) for p, v in 
                zip(provinces, self.policies.budget_allocation)}
    
    def _get_utilities_interventions(self, year_idx: int) -> list:
        """Get interventions grouped by utility."""
        # Simplified - would need source/connection to utility mapping
        return []
    
    def copy(self) -> "Solution":
        """Create a deep copy of the solution."""
        return deepcopy(self)
    
    def dominates(self, other: "Solution") -> bool:
        """
        Check if this solution dominates another.
        
        Pareto dominance: A dominates B if A is at least as good in all
        objectives and strictly better in at least one.
        
        Objectives: [debt(-), ghg(-), reliability(+), affordability(-)]
        """
        # Transform to minimization (multiply reliability by -1)
        self_obj = self.fitness.copy()
        self_obj[2] *= -1  # Maximize reliability
        
        other_obj = other.fitness.copy()
        other_obj[2] *= -1
        
        at_least_as_good = all(self_obj <= other_obj)
        strictly_better = any(self_obj < other_obj)
        
        return at_least_as_good and strictly_better
    
    def __repr__(self) -> str:
        return (f"Solution(id={self.id}, "
                f"fitness=[{self.fitness[0]:.2e}, {self.fitness[1]:.2e}, "
                f"{self.fitness[2]:.4f}, {self.fitness[3]:.4f}])")


class SolutionArchive:
    """
    Archive of non-dominated solutions (Pareto front).
    
    Maintains a set of solutions where no solution dominates another.
    """
    
    def __init__(self, max_size: Optional[int] = None):
        """
        Initialize the archive.
        
        Args:
            max_size: Maximum archive size (None = unlimited)
        """
        self.solutions: List[Solution] = []
        self.max_size = max_size
    
    def add(self, solution: Solution) -> bool:
        """
        Add a solution to the archive if it's non-dominated.
        
        Args:
            solution: Solution to add
            
        Returns:
            True if solution was added
        """
        # Check if solution is dominated by any existing
        for existing in self.solutions:
            if existing.dominates(solution):
                return False
        
        # Remove solutions dominated by new solution
        self.solutions = [
            s for s in self.solutions if not solution.dominates(s)
        ]
        
        # Add new solution
        self.solutions.append(solution)
        
        # Truncate if needed
        if self.max_size and len(self.solutions) > self.max_size:
            self._truncate()
        
        return True
    
    def _truncate(self):
        """Truncate archive to max_size using crowding distance."""
        # Simplified: just keep first max_size
        # Full implementation would use crowding distance
        self.solutions = self.solutions[:self.max_size]
    
    def update(self, solutions: List[Solution]):
        """Add multiple solutions to the archive."""
        for sol in solutions:
            self.add(sol)
    
    def get_fitness_matrix(self) -> np.ndarray:
        """Get fitness values as a matrix."""
        if not self.solutions:
            return np.array([])
        return np.array([s.fitness for s in self.solutions])
    
    def __len__(self) -> int:
        return len(self.solutions)
    
    def __iter__(self):
        return iter(self.solutions)
