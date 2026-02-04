"""
Solution Encoding for MOEA

Defines encoding schemes for converting masterplans to/from
vectors suitable for evolutionary optimization.
"""

import numpy as np
from typing import Tuple, Dict
from core.solution import Solution


class SolutionEncoder:
    """
    Encoder for converting solutions to/from vector representation.
    
    Handles the mixed-integer nature of the problem by using
    continuous relaxation during optimization and rounding
    for discrete variables.
    """
    
    def __init__(
        self,
        n_sources: int,
        n_connections: int,
        n_years: int = 75,
        n_provinces: int = 12,
        n_pipe_options: int = 10,
        n_pump_types: int = 5
    ):
        """
        Initialize the encoder.
        
        Args:
            n_sources: Number of water sources
            n_connections: Number of connections
            n_years: Planning horizon
            n_provinces: Number of provinces
            n_pipe_options: Number of pipe options per connection
            n_pump_types: Number of pump types
        """
        self.n_sources = n_sources
        self.n_connections = n_connections
        self.n_years = n_years
        self.n_provinces = n_provinces
        self.n_pipe_options = n_pipe_options
        self.n_pump_types = n_pump_types
        
        # Calculate dimensions
        self.dimensions = self._calculate_dimensions()
        
        # Variable bounds
        self.lower_bounds, self.upper_bounds = self._get_bounds()
    
    def _calculate_dimensions(self) -> Dict[str, Tuple[int, int]]:
        """Calculate dimensions for each variable group."""
        dims = {}
        idx = 0
        
        # Policy variables
        dims["budget_allocation"] = (idx, idx + self.n_provinces)
        idx += self.n_provinces
        
        dims["nrw_budgets"] = (idx, idx + self.n_provinces)
        idx += self.n_provinces
        
        dims["pricing"] = (idx, idx + 2)
        idx += 2
        
        # Infrastructure variables
        dims["source_status"] = (idx, idx + self.n_sources * self.n_years)
        idx += self.n_sources * self.n_years
        
        dims["pipe_options"] = (idx, idx + self.n_connections * self.n_years)
        idx += self.n_connections * self.n_years
        
        dims["pump_config"] = (idx, idx + self.n_sources * self.n_years * 2)
        idx += self.n_sources * self.n_years * 2
        
        dims["solar_capacity"] = (idx, idx + self.n_sources * self.n_years)
        idx += self.n_sources * self.n_years
        
        self.total_dim = idx
        
        return dims
    
    def _get_bounds(self) -> Tuple[np.ndarray, np.ndarray]:
        """Get lower and upper bounds for all variables."""
        lower = np.zeros(self.total_dim)
        upper = np.ones(self.total_dim)
        
        d = self.dimensions
        
        # Budget allocation: [0, 1] (normalized)
        lower[d["budget_allocation"][0]:d["budget_allocation"][1]] = 0.01
        upper[d["budget_allocation"][0]:d["budget_allocation"][1]] = 1.0
        
        # NRW budgets: [0, 100M]
        lower[d["nrw_budgets"][0]:d["nrw_budgets"][1]] = 0
        upper[d["nrw_budgets"][0]:d["nrw_budgets"][1]] = 1e8
        
        # Pricing: [0, 0.1]
        lower[d["pricing"][0]:d["pricing"][1]] = 0
        upper[d["pricing"][0]:d["pricing"][1]] = 0.1
        
        # Source status: [0, 1] (binary)
        lower[d["source_status"][0]:d["source_status"][1]] = 0
        upper[d["source_status"][0]:d["source_status"][1]] = 1
        
        # Pipe options: [0, n_options]
        lower[d["pipe_options"][0]:d["pipe_options"][1]] = 0
        upper[d["pipe_options"][0]:d["pipe_options"][1]] = self.n_pipe_options
        
        # Pump config: [0, 10] for quantity, [0, n_types] for type
        lower[d["pump_config"][0]:d["pump_config"][1]] = 0
        upper[d["pump_config"][0]:d["pump_config"][1]] = 10
        
        # Solar capacity: [0, 2000 kW]
        lower[d["solar_capacity"][0]:d["solar_capacity"][1]] = 0
        upper[d["solar_capacity"][0]:d["solar_capacity"][1]] = 2000
        
        return lower, upper
    
    def encode(self, solution: Solution) -> np.ndarray:
        """
        Encode a Solution to a vector.
        
        Args:
            solution: Solution object
            
        Returns:
            Vector representation
        """
        return solution.to_vector()
    
    def decode(self, vector: np.ndarray) -> Solution:
        """
        Decode a vector to a Solution.
        
        Args:
            vector: Vector representation
            
        Returns:
            Solution object
        """
        # Apply bounds
        vector = np.clip(vector, self.lower_bounds, self.upper_bounds)
        
        # Create solution
        solution = Solution.from_vector(
            vector,
            self.n_sources,
            self.n_connections,
            self.n_years,
            self.n_provinces
        )
        
        # Round discrete variables
        solution = self._round_discrete(solution)
        
        return solution
    
    def _round_discrete(self, solution: Solution) -> Solution:
        """Round discrete variables to nearest integer."""
        # Source status (binary)
        solution.infrastructure.source_status = np.round(
            solution.infrastructure.source_status
        ).astype(int)
        
        # Pipe options (integer)
        solution.infrastructure.pipe_options = np.round(
            solution.infrastructure.pipe_options
        ).astype(int)
        
        # Pump config (integer)
        solution.infrastructure.pump_config = np.round(
            solution.infrastructure.pump_config
        ).astype(int)
        
        return solution
    
    def random_solution(self) -> Solution:
        """Generate a random solution within bounds."""
        vector = np.random.uniform(self.lower_bounds, self.upper_bounds)
        return self.decode(vector)
    
    def get_variable_info(self) -> Dict:
        """Get information about variable structure."""
        return {
            "total_dimensions": self.total_dim,
            "variable_groups": self.dimensions,
            "discrete_variables": [
                "source_status", "pipe_options", "pump_config"
            ],
            "continuous_variables": [
                "budget_allocation", "nrw_budgets", "pricing", "solar_capacity"
            ]
        }
