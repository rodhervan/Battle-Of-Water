"""
BWF Framework - Battle of the Water Futures
Main entry point for the optimization framework.

This module orchestrates the complete pipeline:
1. Exploration (EMA Workbench)
2. Pathway Design (DAPP)
3. Multi-Objective Optimization (NSGA-III)
4. Robustness Analysis
5. Reinforcement Learning (PPO)
6. Final Selection (TOPSIS)
"""

import click
import yaml
from pathlib import Path
from datetime import datetime

try:
    from loguru import logger
except ImportError:
    import logging
    logging.basicConfig(level=logging.INFO, format='[%(levelname)s] %(message)s')
    logger = logging.getLogger(__name__)

from core.coordinator import DAPPCoordinator
from optimization.moea_engine import MOEAEngine
from simulation.epanet_simulator import EPANETSimulator
from simulation.surrogate_model import SurrogateModel
from simulation.hybrid_evaluator import HybridEvaluator
from simulation.scenario_generator import ScenarioGenerator
from robustness.robustness_module import RobustnessModule
from learning.rl_agent import RLAgent
from utils.io import load_config, save_masterplan, load_system_data
from utils.visualization import visualize_pareto_front


class BWFFramework:
    """
    Main framework class that coordinates all components.
    
    Implements the integrated architecture from the technical document,
    managing the flow between strategic (DAPP), optimization (MOEA),
    and simulation (EPANET/Surrogate) levels.
    """
    
    def __init__(self, config: dict):
        """
        Initialize the framework with configuration.
        
        Args:
            config: Dictionary with all configuration parameters
        """
        self.config = config
        self.seed = config.get("framework", {}).get("seed", 42)
        self.n_workers = config.get("framework", {}).get("n_workers", 4)
        self.verbose = config.get("framework", {}).get("verbose", True)
        
        # Initialize components (lazy loading)
        self._coordinator = None
        self._moea_engine = None
        self._simulator = None
        self._surrogate = None
        self._evaluator = None
        self._scenario_generator = None
        self._robustness_module = None
        self._rl_agent = None
        
        # State
        self.system_data = None
        self.pathways = None
        self.pareto_front = None
        self.robust_solutions = None
        self.trained_policy = None
        self.final_masterplan = None
        
        logger.info(f"BWF Framework initialized with seed={self.seed}")
    
    @classmethod
    def from_config(cls, config_path: str) -> "BWFFramework":
        """Create framework instance from configuration file."""
        config = load_config(config_path)
        return cls(config)
    
    def load_system_data(self, data_path: str):
        """
        Load system data from the BWF data directory.
        
        Args:
            data_path: Path to water_futures_battle-data directory
        """
        logger.info(f"Loading system data from {data_path}")
        self.system_data = load_system_data(data_path)
        
        # Initialize simulator with system data
        self._simulator = EPANETSimulator(
            self.system_data,
            self.config.get("simulation", {})
        )
        
        logger.info(f"Loaded {len(self.system_data['sources'])} sources, "
                   f"{len(self.system_data['connections'])} connections, "
                   f"{len(self.system_data['municipalities'])} municipalities")
    
    def run(self) -> dict:
        """
        Execute the complete optimization pipeline.
        
        Returns:
            dict: Final masterplan in YAML-compatible format
        """
        start_time = datetime.now()
        logger.info("=" * 60)
        logger.info("Starting BWF Framework Pipeline")
        logger.info("=" * 60)
        
        # Phase 1: Exploration
        logger.info("\n[PHASE 1/6] Exploration (EMA Workbench)")
        self._run_exploration()
        
        # Phase 2: Pathway Design
        logger.info("\n[PHASE 2/6] Pathway Design (DAPP)")
        self._run_pathway_design()
        
        # Phase 3: Multi-Objective Optimization
        logger.info("\n[PHASE 3/6] Multi-Objective Optimization (NSGA-III)")
        self._run_optimization()
        
        # Phase 4: Robustness Analysis
        logger.info("\n[PHASE 4/6] Robustness Analysis")
        self._run_robustness_analysis()
        
        # Phase 5: Reinforcement Learning
        logger.info("\n[PHASE 5/6] Reinforcement Learning (PPO)")
        self._run_rl_training()
        
        # Phase 6: Final Selection
        logger.info("\n[PHASE 6/6] Final Selection (TOPSIS)")
        self._run_final_selection()
        
        elapsed = datetime.now() - start_time
        logger.info("=" * 60)
        logger.info(f"Pipeline completed in {elapsed}")
        logger.info("=" * 60)
        
        return self.final_masterplan
    
    def _run_exploration(self):
        """
        Phase 1: Exploratory analysis using EMA Workbench.
        
        - Generate scenarios with LHS
        - Evaluate base actions across scenarios
        - Identify vulnerabilities using PRIM
        - Determine Adaptation Tipping Points (ATPs)
        """
        exploration_config = self.config.get("exploration", {})
        n_scenarios = exploration_config.get("n_scenarios", 1000)
        
        # Initialize scenario generator
        self._scenario_generator = ScenarioGenerator(
            self.system_data,
            exploration_config
        )
        
        # Generate exploration scenarios
        logger.info(f"Generating {n_scenarios} exploration scenarios (LHS)")
        exploration_scenarios = self._scenario_generator.generate(n_scenarios)
        
        # Define and evaluate base actions
        base_actions = self._define_base_actions()
        logger.info(f"Evaluating {len(base_actions)} base actions")
        
        vulnerabilities = {}
        for action in base_actions:
            logger.debug(f"Evaluating action: {action['id']}")
            results = self._evaluate_action_across_scenarios(
                action, exploration_scenarios
            )
            vulnerabilities[action['id']] = self._identify_vulnerabilities(results)
        
        # Identify ATPs
        self.atps = self._identify_atps(vulnerabilities)
        logger.info(f"Identified {len(self.atps)} Adaptation Tipping Points")
    
    def _run_pathway_design(self):
        """
        Phase 2: Design adaptive pathways using DAPP methodology.
        
        - Generate pathway combinations
        - Define transfer rules between pathways
        - Prune infeasible pathways
        """
        # Initialize coordinator
        self._coordinator = DAPPCoordinator(
            self.system_data,
            self.config.get("dapp", {})
        )
        
        # Generate pathways
        base_actions = self._define_base_actions()
        self.pathways = self._coordinator.generate_pathways(
            base_actions, 
            self.atps
        )
        
        logger.info(f"Generated {len(self.pathways)} feasible pathways")
    
    def _run_optimization(self):
        """
        Phase 3: Multi-objective optimization with NSGA-III.
        
        - Initialize surrogate model
        - Run MOEA for each pathway
        - Merge non-dominated solutions
        """
        opt_config = self.config.get("optimization", {})
        surr_config = self.config.get("surrogate", {})
        
        # Initialize surrogate model
        if surr_config.get("enabled", True):
            logger.info("Initializing Surrogate Model (Gaussian Process)")
            self._surrogate = SurrogateModel(surr_config)
            self._surrogate.initialize(self._simulator)
        
        # Initialize hybrid evaluator
        self._evaluator = HybridEvaluator(
            simulator=self._simulator,
            surrogate=self._surrogate,
            config=surr_config
        )
        
        # Initialize MOEA engine
        self._moea_engine = MOEAEngine(
            evaluator=self._evaluator,
            config=opt_config
        )
        
        # Run optimization for each pathway
        all_solutions = []
        for i, pathway in enumerate(self.pathways):
            logger.info(f"Optimizing pathway {i+1}/{len(self.pathways)}")
            solutions = self._moea_engine.optimize(
                pathway=pathway,
                initial_state=self.system_data['initial_state']
            )
            all_solutions.extend(solutions)
        
        # Merge non-dominated solutions
        self.pareto_front = self._moea_engine.merge_non_dominated(all_solutions)
        logger.info(f"Pareto front size: {len(self.pareto_front)} solutions")
    
    def _run_robustness_analysis(self):
        """
        Phase 4: Analyze robustness of Pareto-optimal solutions.
        
        - Evaluate solutions across many scenarios
        - Calculate robustness metrics (CV, P95, Regret)
        - Filter robust solutions
        """
        robust_config = self.config.get("robustness", {})
        n_scenarios = robust_config.get("n_scenarios", 500)
        
        # Initialize robustness module
        self._robustness_module = RobustnessModule(
            evaluator=self._evaluator,
            config=robust_config
        )
        
        # Generate robustness scenarios
        logger.info(f"Generating {n_scenarios} robustness scenarios")
        robustness_scenarios = self._scenario_generator.generate(n_scenarios)
        
        # Analyze robustness
        logger.info(f"Analyzing robustness of {len(self.pareto_front)} solutions")
        self.robust_solutions = self._robustness_module.analyze(
            solutions=self.pareto_front,
            scenarios=robustness_scenarios
        )
        
        logger.info(f"Robust solutions: {len(self.robust_solutions)} "
                   f"(filtered from {len(self.pareto_front)})")
    
    def _run_rl_training(self):
        """
        Phase 5: Train RL agent for adaptive policies.
        
        - Pretrain from MOEA solutions
        - Train PPO agent with multi-objective rewards
        - Learn adaptive decision rules
        """
        rl_config = self.config.get("rl", {})
        
        # Initialize RL agent
        self._rl_agent = RLAgent(
            system_data=self.system_data,
            config=rl_config
        )
        
        # Pretrain from best solutions
        logger.info("Pretraining RL agent from MOEA solutions")
        self._rl_agent.pretrain_from_solutions(self.robust_solutions)
        
        # Train with PPO
        n_episodes = rl_config.get("n_episodes", 10000)
        logger.info(f"Training PPO agent for {n_episodes} episodes")
        self.trained_policy = self._rl_agent.train(
            n_episodes=n_episodes,
            simulator=self._simulator
        )
        
        logger.info("RL training completed")
    
    def _run_final_selection(self):
        """
        Phase 6: Select final solution and generate masterplan.
        
        - Combine MOEA solutions with RL policy
        - Apply TOPSIS for final selection
        - Generate YAML masterplan
        """
        selection_config = self.config.get("selection", {})
        
        # Get user preferences (default: equal weights)
        preferences = selection_config.get("preferences", [0.25, 0.25, 0.25, 0.25])
        
        # Apply TOPSIS
        logger.info("Applying TOPSIS for final selection")
        best_solution = self._apply_topsis(self.robust_solutions, preferences)
        
        # Generate masterplan
        logger.info("Generating final masterplan")
        self.final_masterplan = self._generate_masterplan(
            solution=best_solution,
            policy=self.trained_policy
        )
        
        logger.info(f"Final solution: F1={best_solution.fitness[0]:.2e}, "
                   f"F2={best_solution.fitness[1]:.2e}, "
                   f"F3={best_solution.fitness[2]:.4f}, "
                   f"F4={best_solution.fitness[3]:.4f}")
    
    # Helper methods
    def _define_base_actions(self) -> list:
        """Define the catalog of base actions for pathways."""
        return [
            {"id": "ACT-01", "type": "EXPAND_GROUNDWATER", "params": {}},
            {"id": "ACT-02", "type": "BUILD_DESALINATION", "params": {}},
            {"id": "ACT-03", "type": "CONNECT_PROVINCES", "params": {}},
            {"id": "ACT-04", "type": "INSTALL_SOLAR", "params": {}},
            {"id": "ACT-05", "type": "REDUCE_NRW", "params": {}},
            {"id": "ACT-06", "type": "INCREASE_PRICES", "params": {}},
            {"id": "ACT-07", "type": "REDISTRIBUTE_BUDGET", "params": {}},
            {"id": "ACT-08", "type": "CLOSE_INEFFICIENT", "params": {}},
        ]
    
    def _evaluate_action_across_scenarios(self, action: dict, scenarios: list) -> dict:
        """Evaluate a single action across all scenarios."""
        results = {"fitness": [], "scenarios": []}
        for scenario in scenarios:
            fitness = self._simulator.evaluate_action(action, scenario)
            results["fitness"].append(fitness)
            results["scenarios"].append(scenario)
        return results
    
    def _identify_vulnerabilities(self, results: dict) -> dict:
        """Use PRIM to identify vulnerability regions."""
        # Simplified PRIM bump hunting
        # Full implementation would use SALib or EMA Workbench
        return {"regions": [], "coverage": 0.0}
    
    def _identify_atps(self, vulnerabilities: dict) -> list:
        """Identify Adaptation Tipping Points from vulnerabilities."""
        atps = []
        # Extract critical thresholds from vulnerability analysis
        return atps
    
    def _apply_topsis(self, solutions: list, weights: list):
        """Apply TOPSIS for multi-criteria decision making."""
        # Simplified TOPSIS implementation
        # Full implementation in utils/mcdm.py
        return solutions[0] if solutions else None
    
    def _generate_masterplan(self, solution, policy) -> dict:
        """Generate the final masterplan YAML structure."""
        return {
            "metadata": {
                "framework_version": "0.1.0",
                "generated": datetime.now().isoformat(),
            },
            "stage_1": solution.to_yaml_stage(1),
            "stage_2": {"adaptive_rules": policy.extract_rules() if policy else []},
            "stage_3": {"adaptive_rules": []},
        }
    
    def save_masterplan(self, output_path: str):
        """Save the final masterplan to a YAML file."""
        save_masterplan(self.final_masterplan, output_path)
        logger.info(f"Masterplan saved to {output_path}")


@click.command()
@click.option("--config", "-c", default="configs/default_config.yaml",
              help="Path to configuration file")
@click.option("--data", "-d", default=None,
              help="Path to water_futures_battle-data directory (default from config)")
@click.option("--output", "-o", default="output/masterplan.yaml",
              help="Output path for masterplan")
@click.option("--verbose", "-v", is_flag=True, help="Verbose output")
def main(config: str, data: str, output: str, verbose: bool):
    """
    BWF Framework - Battle of the Water Futures Optimizer
    
    Run the complete optimization pipeline to generate a masterplan
    for the BWF competition.
    """
    # Setup logging
    if verbose:
        try:
            logger.add("logs/bwf_{time}.log", rotation="100 MB")
        except AttributeError:
            pass  # Standard logging doesn't have add
    
    # Create output directory
    Path(output).parent.mkdir(parents=True, exist_ok=True)
    
    # Load configuration first
    framework = BWFFramework.from_config(config)
    
    # Get data path from config if not provided
    if data is None:
        data = framework.config.get("data", {}).get("data_path", "../water_futures_battle-data")
        click.echo(f"Using data path from config: {data}")
    
    # Load system data
    framework.load_system_data(data)
    
    # Run pipeline
    masterplan = framework.run()
    framework.save_masterplan(output)
    
    click.echo(f"\n✅ Masterplan generated: {output}")


if __name__ == "__main__":
    main()
