"""
Tests for learning modules: rl_agent.py, environment.py
"""

import pytest
import numpy as np


class TestRLAgent:
    """Test suite for RL Agent."""
    
    def test_import(self):
        """Test that rl_agent module can be imported."""
        from learning.rl_agent import RLAgent
        assert RLAgent is not None
    
    def test_agent_creation(self, sample_system_data, sample_config):
        """Test creating an RL agent."""
        from learning.rl_agent import RLAgent
        
        agent = RLAgent(
            system_data=sample_system_data,
            config=sample_config.get("rl", {})
        )
        
        assert agent is not None
        assert agent.is_trained == False
    
    def test_agent_hyperparameters(self, sample_system_data, sample_config):
        """Test agent hyperparameters are set correctly."""
        from learning.rl_agent import RLAgent
        
        config = {
            "learning_rate": 0.001,
            "gamma": 0.95,
            "gae_lambda": 0.9,
        }
        
        agent = RLAgent(
            system_data=sample_system_data,
            config=config
        )
        
        assert agent.learning_rate == 0.001
        assert agent.gamma == 0.95
        assert agent.gae_lambda == 0.9
    
    def test_agent_pretrain(self, sample_system_data, sample_config, sample_solution):
        """Test pretraining from solutions."""
        from learning.rl_agent import RLAgent
        
        agent = RLAgent(
            system_data=sample_system_data,
            config=sample_config.get("rl", {})
        )
        
        # Should not crash even without stable-baselines3
        agent.pretrain_from_solutions([sample_solution])
        
        assert True  # No crash = success
    
    def test_agent_learned_rules_attribute(self, sample_system_data, sample_config):
        """Test that agent has learned_rules attribute."""
        from learning.rl_agent import RLAgent
        
        agent = RLAgent(
            system_data=sample_system_data,
            config=sample_config.get("rl", {})
        )
        
        # Check learned_rules attribute exists
        assert hasattr(agent, 'learned_rules')
        assert isinstance(agent.learned_rules, list)


class TestBWFEnvironment:
    """Test suite for BWF Environment."""
    
    def test_import(self):
        """Test that environment module can be imported."""
        from learning.environment import BWFEnvironment
        assert BWFEnvironment is not None
    
    def test_environment_creation(self, sample_system_data, sample_config):
        """Test creating an environment."""
        from learning.environment import BWFEnvironment
        from simulation.epanet_simulator import EPANETSimulator
        
        simulator = EPANETSimulator(sample_system_data, sample_config.get("simulation", {}))
        
        env = BWFEnvironment(
            system_data=sample_system_data,
            simulator=simulator,
            config=sample_config.get("rl", {})
        )
        
        assert env is not None
    
    def test_environment_reset(self, sample_system_data, sample_config):
        """Test environment reset."""
        from learning.environment import BWFEnvironment
        from simulation.epanet_simulator import EPANETSimulator
        
        simulator = EPANETSimulator(sample_system_data, sample_config.get("simulation", {}))
        
        env = BWFEnvironment(
            system_data=sample_system_data,
            simulator=simulator,
            config=sample_config.get("rl", {})
        )
        
        obs, info = env.reset()
        
        assert obs is not None
        assert isinstance(obs, np.ndarray)
    
    def test_environment_step(self, sample_system_data, sample_config):
        """Test environment step."""
        from learning.environment import BWFEnvironment
        from simulation.epanet_simulator import EPANETSimulator
        
        simulator = EPANETSimulator(sample_system_data, sample_config.get("simulation", {}))
        
        env = BWFEnvironment(
            system_data=sample_system_data,
            simulator=simulator,
            config=sample_config.get("rl", {})
        )
        
        obs, info = env.reset()
        
        # Take a random action
        action = env.action_space.sample()
        next_obs, reward, terminated, truncated, info = env.step(action)
        
        assert next_obs is not None
        assert isinstance(reward, (int, float))
        assert isinstance(terminated, bool)
        assert isinstance(truncated, bool)
    
    def test_environment_spaces(self, sample_system_data, sample_config):
        """Test observation and action spaces."""
        from learning.environment import BWFEnvironment
        from simulation.epanet_simulator import EPANETSimulator
        
        simulator = EPANETSimulator(sample_system_data, sample_config.get("simulation", {}))
        
        env = BWFEnvironment(
            system_data=sample_system_data,
            simulator=simulator,
            config=sample_config.get("rl", {})
        )
        
        # Check spaces are defined
        assert env.observation_space is not None
        assert env.action_space is not None
