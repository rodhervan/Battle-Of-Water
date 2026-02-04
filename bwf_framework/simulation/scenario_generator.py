"""
Scenario Generator Module

Generates uncertainty scenarios using Latin Hypercube Sampling (LHS)
for exploration and robustness analysis.

Reference: McKay et al. (1979) - Latin Hypercube Sampling
"""

from typing import List, Dict, Optional, Tuple
import numpy as np
try:
    from loguru import logger
except ImportError:
    import logging
    logger = logging.getLogger(__name__)

from core.scenario import Scenario, UncertaintyFactors, ScenarioSet


class ScenarioGenerator:
    """
    Generator for uncertainty scenarios.
    
    Uses Latin Hypercube Sampling to efficiently cover the uncertainty
    space with a limited number of samples.
    """
    
    def __init__(self, system_data: dict, config: dict):
        """
        Initialize the scenario generator.
        
        Args:
            system_data: System configuration
            config: Generator configuration
        """
        self.system_data = system_data
        self.config = config
        
        # Provinces
        self.provinces = ["DR", "FL", "FR", "GE", "GR", "LI", 
                        "NB", "NH", "OV", "UT", "ZE", "ZH"]
        
        # Uncertainty ranges (from BWF problem specification)
        self.uncertainty_ranges = self._define_uncertainty_ranges()
        
        # Random state
        self.seed = config.get("seed", 42)
        
        logger.info("Scenario generator initialized")
    
    def _define_uncertainty_ranges(self) -> Dict[str, Tuple[float, float]]:
        """Define ranges for each uncertainty factor."""
        return {
            # Population growth per province: -0.5% to +2% annual
            "population_growth_min": -0.005,
            "population_growth_max": 0.02,
            
            # Temperature increase: 0.01 to 0.05 °C/year (RCP scenarios)
            "temperature_increase": (0.01, 0.05),
            
            # Precipitation change: -20% to +10%
            "precipitation_change": (-0.20, 0.10),
            
            # Energy price growth: -2% to +5% annual
            "energy_price_growth": (-0.02, 0.05),
            
            # Inflation: 0% to 5%
            "inflation_rate": (0.0, 0.05),
            
            # Construction delay: 1.0x to 2.0x
            "construction_delay_factor": (1.0, 2.0),
        }
    
    def generate(
        self,
        n_scenarios: int,
        method: str = "LHS"
    ) -> List[Scenario]:
        """
        Generate a set of uncertainty scenarios.
        
        Args:
            n_scenarios: Number of scenarios to generate
            method: Sampling method ("LHS", "random", "sobol")
            
        Returns:
            List of Scenario objects
        """
        logger.info(f"Generating {n_scenarios} scenarios using {method}")
        
        if method == "LHS":
            samples = self._latin_hypercube_sampling(n_scenarios)
        elif method == "random":
            samples = self._random_sampling(n_scenarios)
        elif method == "sobol":
            samples = self._sobol_sampling(n_scenarios)
        else:
            raise ValueError(f"Unknown sampling method: {method}")
        
        # Convert samples to scenarios
        scenarios = []
        for i, sample in enumerate(samples):
            scenario = self._sample_to_scenario(sample, i)
            scenarios.append(scenario)
        
        return scenarios
    
    def _latin_hypercube_sampling(self, n: int) -> np.ndarray:
        """
        Generate Latin Hypercube samples.
        
        Ensures that each dimension is stratified into n equal intervals,
        with exactly one sample per interval.
        
        Args:
            n: Number of samples
            
        Returns:
            Array of shape (n, n_dimensions)
        """
        np.random.seed(self.seed)
        
        # Number of dimensions
        n_dims = 12 + 5  # 12 provinces + 5 global factors
        
        # Initialize samples
        samples = np.zeros((n, n_dims))
        
        for d in range(n_dims):
            # Create permutation of intervals
            perm = np.random.permutation(n)
            
            # Sample uniformly within each interval
            for i in range(n):
                lower = perm[i] / n
                upper = (perm[i] + 1) / n
                samples[i, d] = np.random.uniform(lower, upper)
        
        return samples
    
    def _random_sampling(self, n: int) -> np.ndarray:
        """Generate random samples (baseline)."""
        np.random.seed(self.seed)
        n_dims = 12 + 5
        return np.random.rand(n, n_dims)
    
    def _sobol_sampling(self, n: int) -> np.ndarray:
        """
        Generate Sobol sequence samples (quasi-random).
        
        Uses scipy if available, otherwise falls back to LHS.
        """
        try:
            from scipy.stats import qmc
            n_dims = 12 + 5
            sampler = qmc.Sobol(d=n_dims, scramble=True, seed=self.seed)
            return sampler.random(n)
        except ImportError:
            logger.warning("scipy not available, using LHS instead of Sobol")
            return self._latin_hypercube_sampling(n)
    
    def _sample_to_scenario(
        self,
        sample: np.ndarray,
        idx: int
    ) -> Scenario:
        """
        Convert a unit hypercube sample to a Scenario.
        
        Args:
            sample: Unit hypercube sample [0, 1]^d
            idx: Scenario index
            
        Returns:
            Scenario object
        """
        # Map samples to actual ranges
        
        # Population growth per province (first 12 dimensions)
        pop_growth_range = (
            self.uncertainty_ranges["population_growth_min"],
            self.uncertainty_ranges["population_growth_max"]
        )
        population_growth = {}
        for i, province in enumerate(self.provinces):
            population_growth[province] = self._map_to_range(
                sample[i], pop_growth_range
            )
        
        # Global factors (dimensions 12-16)
        temp_range = self.uncertainty_ranges["temperature_increase"]
        precip_range = self.uncertainty_ranges["precipitation_change"]
        energy_range = self.uncertainty_ranges["energy_price_growth"]
        inflation_range = self.uncertainty_ranges["inflation_rate"]
        delay_range = self.uncertainty_ranges["construction_delay_factor"]
        
        factors = UncertaintyFactors(
            population_growth=population_growth,
            temperature_increase=self._map_to_range(sample[12], temp_range),
            precipitation_change=self._map_to_range(sample[13], precip_range),
            energy_price_growth=self._map_to_range(sample[14], energy_range),
            inflation_rate=self._map_to_range(sample[15], inflation_range),
            construction_delay_factor=self._map_to_range(sample[16], delay_range),
        )
        
        return Scenario(
            id=f"SCEN-{idx:04d}",
            seed=self.seed + idx,
            factors=factors
        )
    
    def _map_to_range(
        self,
        value: float,
        range_tuple: Tuple[float, float]
    ) -> float:
        """Map a [0, 1] value to a specified range."""
        low, high = range_tuple
        return low + value * (high - low)
    
    def generate_extreme_scenarios(self) -> List[Scenario]:
        """
        Generate extreme scenarios for stress testing.
        
        Creates scenarios at the corners of the uncertainty hypercube.
        """
        scenarios = []
        
        # Best case: low growth, stable climate, cheap energy
        best_case = Scenario(
            id="SCEN-BEST",
            factors=UncertaintyFactors(
                population_growth={p: 0.005 for p in self.provinces},
                temperature_increase=0.01,
                precipitation_change=0.05,
                energy_price_growth=-0.01,
                inflation_rate=0.01,
                construction_delay_factor=1.0,
            )
        )
        scenarios.append(best_case)
        
        # Worst case: high growth, severe climate change, expensive energy
        worst_case = Scenario(
            id="SCEN-WORST",
            factors=UncertaintyFactors(
                population_growth={p: 0.02 for p in self.provinces},
                temperature_increase=0.05,
                precipitation_change=-0.20,
                energy_price_growth=0.05,
                inflation_rate=0.04,
                construction_delay_factor=2.0,
            )
        )
        scenarios.append(worst_case)
        
        # High demand scenario
        high_demand = Scenario(
            id="SCEN-HIGHDEM",
            factors=UncertaintyFactors(
                population_growth={p: 0.02 for p in self.provinces},
                temperature_increase=0.04,  # Hot summers
                precipitation_change=-0.10,
                energy_price_growth=0.02,
                inflation_rate=0.02,
                construction_delay_factor=1.0,
            )
        )
        scenarios.append(high_demand)
        
        # Economic stress scenario
        economic_stress = Scenario(
            id="SCEN-ECON",
            factors=UncertaintyFactors(
                population_growth={p: 0.0 for p in self.provinces},
                temperature_increase=0.02,
                precipitation_change=0.0,
                energy_price_growth=0.05,
                inflation_rate=0.05,
                construction_delay_factor=1.5,
            )
        )
        scenarios.append(economic_stress)
        
        return scenarios
    
    def create_scenario_set(
        self,
        n_lhs: int = 500,
        include_extreme: bool = True
    ) -> ScenarioSet:
        """
        Create a complete scenario set for analysis.
        
        Args:
            n_lhs: Number of LHS scenarios
            include_extreme: Whether to include extreme scenarios
            
        Returns:
            ScenarioSet containing all scenarios
        """
        scenario_set = ScenarioSet()
        
        # Add LHS scenarios
        lhs_scenarios = self.generate(n_lhs, method="LHS")
        for s in lhs_scenarios:
            scenario_set.add(s)
        
        # Add extreme scenarios
        if include_extreme:
            extreme_scenarios = self.generate_extreme_scenarios()
            for s in extreme_scenarios:
                scenario_set.add(s)
        
        logger.info(f"Created scenario set with {len(scenario_set)} scenarios")
        
        return scenario_set
