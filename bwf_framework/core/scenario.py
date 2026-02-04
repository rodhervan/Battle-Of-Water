"""
Scenario Definition for Uncertainty Modeling

Defines the structure for uncertainty scenarios including population growth,
climate change, energy prices, and other stochastic factors.

Reference: Kwakkel & Pruyt (2013) - Exploratory modeling and analysis
"""

from dataclasses import dataclass, field
from typing import Dict, Optional, List, Any
import numpy as np


@dataclass
class UncertaintyFactors:
    """Container for all uncertainty factors."""
    # Population growth rates (per province)
    population_growth: Dict[str, float] = field(default_factory=dict)
    
    # Climate factors
    temperature_increase: float = 0.0  # °C per year
    precipitation_change: float = 0.0  # % change
    
    # Economic factors
    energy_price_growth: float = 0.0  # Annual growth rate
    inflation_rate: float = 0.02
    
    # Construction factors
    construction_delay_factor: float = 1.0  # Multiplier for construction times


class Scenario:
    """
    Represents an uncertainty scenario for BWF simulation.
    
    A scenario defines how uncertain parameters evolve over the
    75-year planning horizon.
    """
    
    def __init__(
        self,
        id: Optional[str] = None,
        seed: Optional[int] = None,
        factors: Optional[UncertaintyFactors] = None
    ):
        """
        Initialize a scenario.
        
        Args:
            id: Unique scenario identifier
            seed: Random seed for reproducibility
            factors: Uncertainty factors (defaults if None)
        """
        self.id = id or f"SCEN-{np.random.randint(10000):04d}"
        self.seed = seed
        
        if seed is not None:
            np.random.seed(seed)
        
        # Use provided factors or defaults
        self.factors = factors or self._generate_default_factors()
        
        # Precomputed trajectories
        self._population_trajectories: Dict[str, np.ndarray] = {}
        self._energy_price_trajectory: Optional[np.ndarray] = None
        self._temperature_trajectory: Optional[np.ndarray] = None
        
        # Initialize trajectories
        self._compute_trajectories()
    
    def _generate_default_factors(self) -> UncertaintyFactors:
        """Generate default uncertainty factors (base case)."""
        # Province codes
        provinces = ["DR", "FL", "FR", "GE", "GR", "LI", 
                    "NB", "NH", "OV", "UT", "ZE", "ZH"]
        
        return UncertaintyFactors(
            population_growth={p: 0.005 for p in provinces},  # 0.5% annual
            temperature_increase=0.02,  # 0.02°C per year
            precipitation_change=-0.005,  # -0.5% per year
            energy_price_growth=0.02,  # 2% annual increase
            inflation_rate=0.02,
            construction_delay_factor=1.0
        )
    
    def _compute_trajectories(self):
        """Precompute trajectories for efficient simulation."""
        n_years = 75
        base_year = 2025
        
        # Population trajectories per province
        for province, growth_rate in self.factors.population_growth.items():
            # Initial populations (approximations for Netherlands)
            initial_pop = self._get_initial_population(province)
            trajectory = np.zeros(n_years)
            
            for t in range(n_years):
                # Logistic growth with some randomness
                growth_factor = (1 + growth_rate) ** t
                noise = 1 + np.random.normal(0, 0.01)
                trajectory[t] = initial_pop * growth_factor * noise
            
            self._population_trajectories[province] = trajectory
        
        # Energy price trajectory
        base_price = 0.15  # EUR/kWh
        self._energy_price_trajectory = np.zeros(n_years)
        for t in range(n_years):
            growth = (1 + self.factors.energy_price_growth) ** t
            noise = 1 + np.random.normal(0, 0.02)
            self._energy_price_trajectory[t] = base_price * growth * noise
        
        # Temperature trajectory
        base_temp = 15.0  # °C average
        self._temperature_trajectory = np.zeros(n_years)
        for t in range(n_years):
            increase = self.factors.temperature_increase * t
            noise = np.random.normal(0, 0.3)
            self._temperature_trajectory[t] = base_temp + increase + noise
    
    def _get_initial_population(self, province: str) -> float:
        """Get initial population for a province (2025 estimates)."""
        # Approximate populations for Dutch provinces
        populations = {
            "DR": 500_000,
            "FL": 450_000,
            "FR": 650_000,
            "GE": 2_100_000,
            "GR": 580_000,
            "LI": 1_100_000,
            "NB": 2_600_000,
            "NH": 2_900_000,
            "OV": 1_200_000,
            "UT": 1_400_000,
            "ZE": 390_000,
            "ZH": 3_700_000,
        }
        return populations.get(province, 1_000_000)
    
    def get_population(self, province: str, year: int) -> float:
        """
        Get population for a province in a specific year.
        
        Args:
            province: Province code
            year: Target year (2025-2099)
            
        Returns:
            Population estimate
        """
        year_idx = year - 2025
        year_idx = np.clip(year_idx, 0, 74)
        
        if province in self._population_trajectories:
            return self._population_trajectories[province][year_idx]
        return 1_000_000  # Default
    
    def get_energy_price(self, year: int) -> float:
        """
        Get energy price for a specific year.
        
        Args:
            year: Target year
            
        Returns:
            Energy price in EUR/kWh
        """
        year_idx = year - 2025
        year_idx = np.clip(year_idx, 0, 74)
        return self._energy_price_trajectory[year_idx]
    
    def get_temperature(self, year: int) -> float:
        """
        Get average temperature for a specific year.
        
        Args:
            year: Target year
            
        Returns:
            Temperature in °C
        """
        year_idx = year - 2025
        year_idx = np.clip(year_idx, 0, 74)
        return self._temperature_trajectory[year_idx]
    
    def get_per_capita_demand(self, year: int) -> float:
        """
        Get per capita water demand for a year.
        
        Accounts for temperature effects on demand.
        
        Args:
            year: Target year
            
        Returns:
            Per capita demand in L/day
        """
        base_demand = 120  # L/person/day
        
        # Temperature effect: +2% per degree above 20°C
        temp = self.get_temperature(year)
        temp_effect = max(0, (temp - 20) * 0.02)
        
        return base_demand * (1 + temp_effect)
    
    def get_emission_factor(self, year: int) -> float:
        """
        Get grid emission factor for a year.
        
        Assumes gradual decarbonization of the grid.
        
        Args:
            year: Target year
            
        Returns:
            Emission factor in kg CO2/kWh
        """
        # Base: 0.4 kg CO2/kWh, decreasing 2% per year
        base_factor = 0.4
        years_elapsed = year - 2025
        decarbonization_rate = 0.02
        
        return base_factor * ((1 - decarbonization_rate) ** years_elapsed)
    
    def to_dict(self) -> dict:
        """Convert scenario to dictionary."""
        return {
            "id": self.id,
            "seed": self.seed,
            "factors": {
                "population_growth": self.factors.population_growth,
                "temperature_increase": self.factors.temperature_increase,
                "precipitation_change": self.factors.precipitation_change,
                "energy_price_growth": self.factors.energy_price_growth,
                "inflation_rate": self.factors.inflation_rate,
                "construction_delay_factor": self.factors.construction_delay_factor,
            }
        }
    
    @classmethod
    def from_dict(cls, data: dict) -> "Scenario":
        """Create scenario from dictionary."""
        factors = UncertaintyFactors(**data.get("factors", {}))
        return cls(
            id=data.get("id"),
            seed=data.get("seed"),
            factors=factors
        )
    
    def __repr__(self) -> str:
        return f"Scenario(id={self.id})"


class ScenarioSet:
    """Collection of scenarios for robustness analysis."""
    
    def __init__(self, scenarios: List[Scenario] = None):
        """Initialize scenario set."""
        self.scenarios = scenarios or []
    
    def add(self, scenario: Scenario):
        """Add a scenario to the set."""
        self.scenarios.append(scenario)
    
    def get_factor_ranges(self) -> Dict[str, tuple]:
        """Get min/max ranges for all factors across scenarios."""
        ranges = {}
        
        if not self.scenarios:
            return ranges
        
        # Temperature increase
        temps = [s.factors.temperature_increase for s in self.scenarios]
        ranges["temperature_increase"] = (min(temps), max(temps))
        
        # Energy price growth
        energy = [s.factors.energy_price_growth for s in self.scenarios]
        ranges["energy_price_growth"] = (min(energy), max(energy))
        
        return ranges
    
    def __len__(self) -> int:
        return len(self.scenarios)
    
    def __iter__(self):
        return iter(self.scenarios)
    
    def __getitem__(self, idx):
        return self.scenarios[idx]
