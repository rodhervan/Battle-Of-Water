"""
BWF Gymnasium Environment

Defines the reinforcement learning environment for the
Battle of Water Futures problem.
"""

from typing import Dict, Tuple, Any, Optional
import numpy as np
try:
    from loguru import logger
except ImportError:
    import logging
    logger = logging.getLogger(__name__)

try:
    import gymnasium as gym
    from gymnasium import spaces
    GYM_AVAILABLE = True
except ImportError:
    GYM_AVAILABLE = False
    logger.warning("gymnasium not installed. Using dummy environment.")
    
    # Dummy classes
    class gym:
        class Env:
            pass
    
    class spaces:
        @staticmethod
        def Box(*args, **kwargs):
            return None
        
        @staticmethod
        def Dict(*args, **kwargs):
            return None


class BWFEnvironment(gym.Env if GYM_AVAILABLE else object):
    """
    Gymnasium environment for the BWF problem.
    
    State: Current system state (infrastructure, finances, demand, etc.)
    Action: Interventions and policy decisions for current year
    Reward: Multi-objective reward based on preference weights
    """
    
    metadata = {"render_modes": ["human"]}
    
    def __init__(
        self,
        system_data: dict,
        simulator,
        config: dict
    ):
        """
        Initialize the BWF environment.
        
        Args:
            system_data: System configuration
            simulator: EPANET simulator
            config: Environment configuration
        """
        super().__init__()
        
        self.system_data = system_data
        self.simulator = simulator
        self.config = config
        
        # Problem dimensions
        self.n_sources = config.get("n_sources", 50)
        self.n_connections = config.get("n_connections", 100)
        self.n_years = config.get("n_years", 75)
        self.n_provinces = 12
        
        # State dimensions
        self.state_dim = self._calculate_state_dim()
        
        # Action dimensions
        self.action_dim = self._calculate_action_dim()
        
        # Define spaces
        if GYM_AVAILABLE:
            self.observation_space = spaces.Box(
                low=-np.inf,
                high=np.inf,
                shape=(self.state_dim,),
                dtype=np.float32
            )
            
            self.action_space = spaces.Box(
                low=-1.0,
                high=1.0,
                shape=(self.action_dim,),
                dtype=np.float32
            )
        
        # Episode state
        self.current_year = 0
        self.current_state = None
        self.preferences = None
        self.episode_rewards = []
        
        # Accumulated objectives
        self.accumulated_debt = 0.0
        self.accumulated_ghg = 0.0
        self.min_reliability = 1.0
        self.max_affordability = 0.0
        
        logger.debug(f"BWF Environment: state_dim={self.state_dim}, "
                    f"action_dim={self.action_dim}")
    
    def _calculate_state_dim(self) -> int:
        """Calculate state vector dimension."""
        dim = 0
        dim += self.n_sources  # Source status
        dim += self.n_connections  # Pipe status
        dim += self.n_sources  # Solar capacity
        dim += self.n_provinces  # Provincial balance
        dim += self.n_provinces  # Provincial demand
        dim += 3  # External factors (temp, precip, energy price)
        dim += 2  # Time (year, stage)
        dim += 4  # Preferences (λ1, λ2, λ3, λ4)
        
        return dim
    
    def _calculate_action_dim(self) -> int:
        """Calculate action vector dimension."""
        dim = 0
        dim += self.n_provinces  # Budget allocation
        dim += 2  # Pricing (fixed, variable)
        dim += self.n_sources  # Source open/close
        dim += 10  # Top connections to install
        dim += self.n_sources  # Solar installation
        
        return dim
    
    def reset(
        self,
        seed: Optional[int] = None,
        options: Optional[Dict] = None
    ) -> Tuple[np.ndarray, Dict]:
        """
        Reset the environment for a new episode.
        
        Args:
            seed: Random seed
            options: Reset options
            
        Returns:
            Tuple of (initial state, info dict)
        """
        if seed is not None:
            np.random.seed(seed)
        
        # Reset year
        self.current_year = 0
        
        # Sample preferences from Dirichlet
        self.preferences = np.random.dirichlet(np.ones(4))
        
        # Initialize state
        self.current_state = self._get_initial_state()
        
        # Reset accumulators
        self.accumulated_debt = 0.0
        self.accumulated_ghg = 0.0
        self.min_reliability = 1.0
        self.max_affordability = 0.0
        self.episode_rewards = []
        
        return self._state_to_vector(self.current_state), {}
    
    def step(self, action: np.ndarray) -> Tuple[np.ndarray, float, bool, bool, Dict]:
        """
        Execute one step in the environment.
        
        Args:
            action: Action vector
            
        Returns:
            Tuple of (next_state, reward, terminated, truncated, info)
        """
        # Decode action
        decoded_action = self._decode_action(action)
        
        # Apply action and simulate year
        next_state, objectives = self._simulate_year(decoded_action)
        
        # Update accumulators
        self.accumulated_debt += objectives["debt"]
        self.accumulated_ghg += objectives["ghg"]
        self.min_reliability = min(self.min_reliability, objectives["reliability"])
        self.max_affordability = max(self.max_affordability, objectives["affordability"])
        
        # Calculate reward
        reward = self._calculate_reward(objectives)
        self.episode_rewards.append(reward)
        
        # Update state
        self.current_state = next_state
        self.current_year += 1
        
        # Check termination
        terminated = self.current_year >= self.n_years
        truncated = False
        
        info = {
            "year": self.current_year,
            "objectives": objectives,
            "accumulated": {
                "debt": self.accumulated_debt,
                "ghg": self.accumulated_ghg,
                "min_reliability": self.min_reliability,
                "max_affordability": self.max_affordability
            }
        }
        
        return self._state_to_vector(next_state), reward, terminated, truncated, info
    
    def _get_initial_state(self) -> Dict:
        """Get initial system state."""
        return {
            "sources_open": np.zeros(self.n_sources),
            "pipes_installed": np.zeros(self.n_connections),
            "solar_capacity": np.zeros(self.n_sources),
            "provincial_balance": np.zeros(self.n_provinces),
            "provincial_demand": np.ones(self.n_provinces) * 1e8,  # m³/year
            "temperature": 15.0,
            "precipitation": 1.0,
            "energy_price": 0.15,
            "year": 0,
            "stage": 1
        }
    
    def _state_to_vector(self, state: Dict) -> np.ndarray:
        """Convert state dictionary to vector."""
        parts = [
            state["sources_open"],
            state["pipes_installed"],
            state["solar_capacity"] / 1000,  # Normalize
            state["provincial_balance"] / 1e9,  # Normalize
            state["provincial_demand"] / 1e8,  # Normalize
            np.array([state["temperature"] / 40, 
                     state["precipitation"],
                     state["energy_price"]]),
            np.array([state["year"] / 75, state["stage"] / 3]),
            self.preferences
        ]
        
        return np.concatenate(parts).astype(np.float32)
    
    def _decode_action(self, action: np.ndarray) -> Dict:
        """Decode action vector to interpretable format."""
        idx = 0
        
        # Budget allocation (softmax to ensure sum=1)
        budget_raw = action[idx:idx + self.n_provinces]
        budget_allocation = np.exp(budget_raw) / np.sum(np.exp(budget_raw))
        idx += self.n_provinces
        
        # Pricing
        pricing = {
            "fixed": (action[idx] + 1) * 0.025,  # Map [-1,1] to [0, 0.05]
            "variable": (action[idx + 1] + 1) * 0.025
        }
        idx += 2
        
        # Source decisions
        source_actions = (action[idx:idx + self.n_sources] > 0).astype(int)
        idx += self.n_sources
        
        # Pipe installations (top 10 by value)
        pipe_values = action[idx:idx + 10]
        idx += 10
        
        # Solar installation
        solar_actions = np.maximum(0, action[idx:idx + self.n_sources]) * 500
        
        return {
            "budget_allocation": budget_allocation,
            "pricing": pricing,
            "source_actions": source_actions,
            "solar_actions": solar_actions
        }
    
    def _simulate_year(self, action: Dict) -> Tuple[Dict, Dict]:
        """Simulate one year with given action."""
        state = self.current_state.copy()
        
        # Apply actions
        state["sources_open"] = np.maximum(
            state["sources_open"], 
            action["source_actions"]
        )
        state["solar_capacity"] += action["solar_actions"]
        
        # Update time
        state["year"] = self.current_year + 1
        state["stage"] = (state["year"] // 25) + 1
        
        # Simulate external factors (simplified)
        state["temperature"] += np.random.normal(0.03, 0.1)
        state["energy_price"] *= 1 + np.random.normal(0.02, 0.01)
        
        # Calculate objectives (simplified)
        objectives = {
            "debt": np.sum(action["solar_actions"]) * 800 + 1e7,  # Simplified cost
            "ghg": np.sum(state["provincial_demand"]) * 0.5 * state["energy_price"],
            "reliability": 0.9 + 0.1 * np.mean(state["sources_open"]),
            "affordability": 0.03 + 0.01 * action["pricing"]["fixed"]
        }
        
        return state, objectives
    
    def _calculate_reward(self, objectives: Dict) -> float:
        """
        Calculate scalarized multi-objective reward.
        
        Uses preference weights to combine objectives.
        """
        # Normalize objectives
        norm_debt = -objectives["debt"] / 1e9
        norm_ghg = -objectives["ghg"] / 1e6
        norm_rel = objectives["reliability"]
        norm_aff = -objectives["affordability"]
        
        # Scalarize with preferences
        reward = (
            self.preferences[0] * norm_debt +
            self.preferences[1] * norm_ghg +
            self.preferences[2] * norm_rel +
            self.preferences[3] * norm_aff
        )
        
        return float(reward)
    
    def render(self, mode: str = "human"):
        """Render the environment state."""
        if mode == "human":
            print(f"Year: {self.current_year}")
            print(f"Open sources: {np.sum(self.current_state['sources_open'])}")
            print(f"Accumulated debt: €{self.accumulated_debt:,.0f}")
            print(f"Min reliability: {self.min_reliability:.3f}")
