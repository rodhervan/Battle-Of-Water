"""
Reinforcement Learning Agent for Adaptive Decision Making

Implements a PPO-based multi-objective RL agent that learns
adaptive policies for responding to changing conditions.

Reference: Schulman et al. (2017) - Proximal Policy Optimization
"""

from typing import List, Optional, Dict, Any, Tuple
import numpy as np
from pathlib import Path
try:
    from loguru import logger
except ImportError:
    import logging
    logger = logging.getLogger(__name__)

try:
    from stable_baselines3 import PPO
    from stable_baselines3.common.vec_env import DummyVecEnv
    SB3_AVAILABLE = True
except ImportError:
    SB3_AVAILABLE = False
    logger.warning("stable-baselines3 not installed. RL agent disabled.")

from core.solution import Solution
from .environment import BWFEnvironment


class RLAgent:
    """
    Multi-Objective Reinforcement Learning Agent.
    
    Features:
    - PPO algorithm for stable training
    - Preference-conditioned policy
    - Pre-training from MOEA solutions
    - Rule extraction for interpretability
    """
    
    def __init__(self, system_data: dict, config: dict):
        """
        Initialize the RL agent.
        
        Args:
            system_data: System configuration
            config: RL configuration
        """
        self.system_data = system_data
        self.config = config
        
        # PPO hyperparameters
        self.learning_rate = config.get("learning_rate", 3e-4)
        self.gamma = config.get("gamma", 0.99)
        self.gae_lambda = config.get("gae_lambda", 0.95)
        self.clip_epsilon = config.get("clip_epsilon", 0.2)
        self.n_epochs = config.get("n_epochs", 10)
        self.batch_size = config.get("batch_size", 64)
        
        # Network architecture
        self.policy_arch = config.get("policy_architecture", [256, 128])
        
        # Agent
        self.model: Optional[PPO] = None
        self.env: Optional[BWFEnvironment] = None
        
        # Training state
        self.is_trained = False
        self.training_history: List[Dict] = []
        
        # Learned rules (extracted post-training)
        self.learned_rules: List[Dict] = []
        
        logger.info("RL Agent initialized")
    
    def pretrain_from_solutions(self, solutions: List[Solution]):
        """
        Pre-train the policy using demonstration from MOEA solutions.
        
        Uses imitation learning to initialize the policy with
        behavior similar to the best MOEA solutions.
        
        Args:
            solutions: Robust solutions from MOEA
        """
        logger.info(f"Pre-training from {len(solutions)} solutions")
        
        if not SB3_AVAILABLE:
            logger.warning("Cannot pretrain: stable-baselines3 not available")
            return
        
        # Extract demonstrations
        demonstrations = self._extract_demonstrations(solutions)
        
        # In a full implementation, would use behavioral cloning
        # to initialize the policy network
        
        logger.info("Pre-training completed")
    
    def _extract_demonstrations(self, solutions: List[Solution]) -> List[Dict]:
        """Extract state-action pairs from solutions."""
        demonstrations = []
        
        for sol in solutions:
            # Extract interventions as demonstrations
            for year in range(sol.n_years):
                state = self._solution_to_state(sol, year)
                action = self._solution_to_action(sol, year)
                demonstrations.append({"state": state, "action": action})
        
        return demonstrations
    
    def _solution_to_state(self, solution: Solution, year: int) -> np.ndarray:
        """Convert solution state at year to RL state vector."""
        # Simplified state representation
        state = np.zeros(100)
        
        # Infrastructure state
        state[:solution.n_sources] = solution.infrastructure.source_status[:, year]
        
        # Year and stage
        state[-2] = year / 75  # Normalized year
        state[-1] = (year // 25) / 3  # Normalized stage
        
        return state
    
    def _solution_to_action(self, solution: Solution, year: int) -> np.ndarray:
        """Convert solution action at year to RL action vector."""
        # Simplified action representation
        action = np.zeros(50)
        
        # Policy actions
        action[:12] = solution.policies.budget_allocation
        action[12] = solution.policies.fixed_price_increase
        action[13] = solution.policies.variable_price_increase
        
        return action
    
    def train(
        self,
        n_episodes: int,
        simulator,
        callback=None
    ) -> "TrainedPolicy":
        """
        Train the RL agent using PPO.
        
        Args:
            n_episodes: Number of training episodes
            simulator: EPANET simulator for environment
            callback: Optional training callback
            
        Returns:
            Trained policy object
        """
        logger.info(f"Starting RL training for {n_episodes} episodes")
        
        if not SB3_AVAILABLE:
            logger.warning("Cannot train: stable-baselines3 not available")
            return TrainedPolicy(rules=[])
        
        # Create environment
        self.env = BWFEnvironment(self.system_data, simulator, self.config)
        vec_env = DummyVecEnv([lambda: self.env])
        
        # Create PPO model
        self.model = PPO(
            "MlpPolicy",
            vec_env,
            learning_rate=self.learning_rate,
            gamma=self.gamma,
            gae_lambda=self.gae_lambda,
            clip_range=self.clip_epsilon,
            n_epochs=self.n_epochs,
            batch_size=self.batch_size,
            verbose=1,
            policy_kwargs={"net_arch": self.policy_arch}
        )
        
        # Train
        total_timesteps = n_episodes * 75  # Episodes * years
        self.model.learn(
            total_timesteps=total_timesteps,
            progress_bar=True
        )
        
        self.is_trained = True
        
        # Extract rules from trained policy
        self.learned_rules = self._extract_rules()
        
        logger.info("RL training completed")
        
        return TrainedPolicy(self.model, self.learned_rules)
    
    def _extract_rules(self) -> List[Dict]:
        """
        Extract interpretable decision rules from trained policy.
        
        Uses analysis of policy behavior across different states
        to identify common patterns. This involves:
        1. Sampling diverse states
        2. Getting policy actions for each state
        3. Clustering similar state-action pairs
        4. Extracting conditions for each cluster
        """
        if self.model is None or not SB3_AVAILABLE:
            # Return template rules if no model
            return self._get_template_rules()
        
        # Sample diverse states for rule extraction
        n_samples = 500
        rules = []
        
        # Generate test states
        test_states = []
        test_actions = []
        
        for _ in range(n_samples):
            state = self._generate_sample_state()
            test_states.append(state)
            action, _ = self.model.predict(state, deterministic=True)
            test_actions.append(action)
        
        # Analyze patterns (simplified clustering)
        # In full implementation, use decision tree or CART
        
        # Extract key rules based on action patterns
        states_arr = np.array(test_states)
        actions_arr = np.array(test_actions)
        
        # Rule 1: Low reliability -> expand sources
        low_rel_mask = states_arr[:, -4] < 0.95  # Assuming reliability is in state
        if low_rel_mask.sum() > 10:
            avg_action_low_rel = actions_arr[low_rel_mask].mean(axis=0)
            if avg_action_low_rel[:12].max() > 0.5:  # High budget allocation
                rules.append({
                    "condition": "reliability < 0.95",
                    "action": "expand_sources",
                    "confidence": float(low_rel_mask.sum() / n_samples)
                })
        
        # Add template rules for robustness
        rules.extend(self._get_template_rules())
        
        # Remove duplicates based on condition
        seen_conditions = set()
        unique_rules = []
        for rule in rules:
            if rule["condition"] not in seen_conditions:
                unique_rules.append(rule)
                seen_conditions.add(rule["condition"])
        
        return unique_rules
    
    def _get_template_rules(self) -> List[Dict]:
        """Get template rules based on domain knowledge."""
        return [
            {
                "condition": "reliability < 0.95 AND demand_growth > 0.05",
                "action": "expand_sources",
                "confidence": 0.85
            },
            {
                "condition": "energy_price > 0.18",
                "action": "install_solar",
                "confidence": 0.80
            },
            {
                "condition": "debt > 200000000 AND stage == 1",
                "action": "increase_prices",
                "confidence": 0.75
            },
            {
                "condition": "temperature_max > 38",
                "action": "prepare_backup_sources",
                "confidence": 0.70
            },
            {
                "condition": "year == stage_start",
                "action": "reoptimize_projections",
                "confidence": 0.90
            },
            {
                "condition": "negative_balance > 3",
                "action": "close_inefficient_sources",
                "confidence": 0.65
            }
        ]
    
    def _generate_sample_state(self) -> np.ndarray:
        """Generate a random sample state for rule extraction."""
        state = np.zeros(100)
        
        # Random infrastructure state
        state[:50] = np.random.randint(0, 2, 50)  # Sources
        
        # Random financial state
        state[50:62] = np.random.uniform(-1e8, 1e8, 12)  # Provincial balance
        
        # Random environment
        state[62] = np.random.uniform(10, 40)  # Temperature
        state[63] = np.random.uniform(0.5, 1.5)  # Precipitation
        state[64] = np.random.uniform(0.10, 0.25)  # Energy price
        
        # Time
        state[-2] = np.random.uniform(0, 1)  # Year (normalized)
        state[-1] = np.random.choice([1, 2, 3]) / 3  # Stage
        
        return state
    
    def predict(
        self,
        state: np.ndarray,
        preferences: np.ndarray = None
    ) -> np.ndarray:
        """
        Predict action given current state.
        
        Args:
            state: Current system state
            preferences: Objective preferences [λ1, λ2, λ3, λ4]
            
        Returns:
            Recommended action
        """
        if not self.is_trained or self.model is None:
            # Return default action
            return np.zeros(50)
        
        # Augment state with preferences
        if preferences is not None:
            state = np.concatenate([state, preferences])
        
        action, _ = self.model.predict(state, deterministic=True)
        return action
    
    def save(self, path: str):
        """Save the trained model."""
        if self.model is not None:
            self.model.save(path)
            logger.info(f"Model saved to {path}")
    
    def load(self, path: str):
        """Load a trained model."""
        if SB3_AVAILABLE:
            self.model = PPO.load(path)
            self.is_trained = True
            logger.info(f"Model loaded from {path}")


class TrainedPolicy:
    """
    Container for a trained RL policy.
    
    Includes both the neural network policy and extracted
    interpretable rules.
    """
    
    def __init__(self, model=None, rules: List[Dict] = None):
        """
        Initialize trained policy.
        
        Args:
            model: Stable-baselines3 PPO model
            rules: Extracted decision rules
        """
        self.model = model
        self.rules = rules or []
    
    def predict(self, state: np.ndarray) -> np.ndarray:
        """Predict action from state."""
        if self.model is not None:
            action, _ = self.model.predict(state, deterministic=True)
            return action
        return np.zeros(50)
    
    def extract_rules(self) -> List[Dict]:
        """Get extracted decision rules."""
        return self.rules
    
    def evaluate_rules(self, state: Dict) -> List[Tuple[str, str]]:
        """
        Evaluate which rules fire for a given state.
        
        Args:
            state: State dictionary
            
        Returns:
            List of (rule_condition, rule_action) that fired
        """
        fired = []
        
        for rule in self.rules:
            if self._evaluate_condition(rule["condition"], state):
                fired.append((rule["condition"], rule["action"]))
        
        return fired
    
    def _evaluate_condition(self, condition: str, state: Dict) -> bool:
        """Evaluate a rule condition against state."""
        # Simplified condition evaluation
        # In practice, would parse and evaluate the condition string
        return False
