"""
Pytest configuration and shared fixtures for BWF Framework tests.
"""

import pytest
import sys
from pathlib import Path
import numpy as np

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))


@pytest.fixture
def sample_config():
    """Sample configuration for testing."""
    return {
        "framework": {
            "seed": 42,
            "n_workers": 2,
            "verbose": False,
        },
        "data": {
            "data_path": "../water_futures_battle-data",
        },
        "optimization": {
            "algorithm": "NSGA-III",
            "population_size": 20,
            "n_generations": 10,
            "n_objectives": 4,
            "crossover_prob": 0.9,
            "mutation_prob": 0.1,
        },
        "surrogate": {
            "enabled": True,
            "n_initial": 10,
            "uncertainty_threshold": 0.1,
        },
        "robustness": {
            "n_scenarios": 10,
            "cv_threshold": 0.20,
            "failure_thresholds": {
                "debt": 500000000,
                "ghg": 100000,
                "reliability": 0.93,
                "affordability": 0.06,
            },
        },
        "rl": {
            "algorithm": "PPO",
            "n_episodes": 10,
            "learning_rate": 0.0003,
        },
        "dapp": {
            "start_year": 2025,
            "end_year": 2100,
            "stage_duration": 25,
        },
        "simulation": {
            "start_year": 2025,
            "end_year": 2100,
        },
    }


@pytest.fixture
def sample_system_data():
    """Sample system data for testing."""
    return {
        "sources": {
            "SG001": {"id": "SG001", "type": "groundwater", "province": "NH", "capacity": 1000000},
            "SS001": {"id": "SS001", "type": "surface_water", "province": "ZH", "capacity": 5000000},
            "SD001": {"id": "SD001", "type": "desalination", "province": "NH", "capacity": 2000000},
        },
        "connections": {
            "C001": {"id": "C001", "from": "NH", "to": "ZH", "length": 5000},
            "C002": {"id": "C002", "from": "ZH", "to": "UT", "length": 3000},
        },
        "municipalities": {
            "M001": {"id": "M001", "province": "NH", "population_2025": 100000},
            "M002": {"id": "M002", "province": "ZH", "population_2025": 200000},
        },
        "provinces": {
            "NH": {"id": "NH", "name": "Noord-Holland"},
            "ZH": {"id": "ZH", "name": "Zuid-Holland"},
            "UT": {"id": "UT", "name": "Utrecht"},
        },
        "n_sources": 3,
        "n_connections": 2,
        "n_municipalities": 2,
        "n_provinces": 12,
        "start_year": 2025,
        "end_year": 2100,
        "national_budget": 1_000_000_000,
        "initial_state": {
            "n_sources": 3,
            "n_connections": 2,
            "open_sources": [0],
            "year": 2025,
        },
        "networks_path": "",
        "network_files": {},
        "pipe_options": {1: {"diameter": 100, "cost_per_m": 500}},
        "pump_options": {1: {"power": 50, "cost": 50000}},
        "source_costs": {"groundwater_opening": 10000000},
        "pipe_costs": {"base_cost_per_m": 500},
        "pump_costs": {"base_cost": 50000},
    }


@pytest.fixture
def sample_solution(sample_system_data):
    """Sample solution for testing."""
    from core.solution import Solution
    
    np.random.seed(42)
    
    solution = Solution(
        n_sources=sample_system_data["n_sources"],
        n_connections=sample_system_data["n_connections"],
        n_years=75,
        n_provinces=12
    )
    solution.fitness = np.array([1e8, 50000, 0.95, 0.04])
    
    return solution


@pytest.fixture
def sample_scenarios():
    """Sample scenarios for testing."""
    from core.scenario import Scenario, UncertaintyFactors
    
    scenarios = []
    for i in range(5):
        factors = UncertaintyFactors(
            population_growth={"NH": 0.01 + i * 0.002, "ZH": 0.012 + i * 0.001},
            temperature_increase=0.02 + i * 0.005,
            energy_price_growth=0.03 + i * 0.01,
        )
        scenario = Scenario(
            id=f"scenario_{i:03d}",
            seed=42 + i,
            factors=factors
        )
        scenarios.append(scenario)
    
    return scenarios


@pytest.fixture
def sample_pathway():
    """Sample pathway for testing."""
    from core.pathway import Pathway, Action
    
    pathway = Pathway(
        id="pathway_test",
        name="Test Pathway",
        description="A test pathway"
    )
    
    pathway.add_action(Action(
        id="ACT-01",
        type="EXPAND_GROUNDWATER",
        name="Expand Groundwater"
    ))
    
    return pathway


@pytest.fixture
def data_path():
    """Path to BWF data directory."""
    path = Path(__file__).parent.parent.parent / "water_futures_battle-data"
    return str(path) if path.exists() else None
