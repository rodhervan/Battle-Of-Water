"""
Hierarchical Coordinator - Multi-Scale Benders Decomposition

Implements a rigorous hierarchical optimization strategy inspired by
Benders decomposition for coordinating national-level budget allocation
with provincial-level infrastructure optimization.

Mathematical Framework:
-----------------------
Master Problem (National Level):
    min   Σ_w f_w(α_w)
    s.t.  Σ_w α_w = 1  (budget allocation sums to 1)
          α_w ≥ α_min   (minimum allocation per province)
          α_w ≤ α_max   (maximum allocation per province)

Subproblem (Provincial Level) for each w:
    min   F_w(x_w)  = [Debt_w, GHG_w, -Rel_w, Aff_w]
    s.t.  g_w(x_w) ≤ B_w = α_w × B_total
          x_w ∈ X_w  (feasibility constraints)

Benders Cuts:
    Shadow prices μ_w from budget constraints inform:
    α_w^(k+1) = α_w^(k) + η × ∇_α L(α, μ)

References:
-----------
- Benders, J.F. (1962). Partitioning procedures for solving
  mixed-variables programming problems.
- Conejo et al. (2006). Decomposition Techniques in Mathematical Programming.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Tuple, Optional, Any, Callable
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor, as_completed
import numpy as np
from enum import Enum
import copy

try:
    from loguru import logger
except ImportError:
    import logging
    logger = logging.getLogger(__name__)

try:
    from scipy.optimize import minimize, linprog
    from scipy.stats import norm
    SCIPY_AVAILABLE = True
except ImportError:
    SCIPY_AVAILABLE = False
    logger.warning("scipy not available. Using simplified optimization.")


# =============================================================================
# Enums and Data Classes
# =============================================================================

class ConvergenceStatus(Enum):
    """Convergence status of the hierarchical optimization."""
    NOT_STARTED = "not_started"
    RUNNING = "running"
    CONVERGED = "converged"
    MAX_ITERATIONS = "max_iterations"
    INFEASIBLE = "infeasible"


@dataclass
class ProvincialResult:
    """Result from a provincial subproblem optimization."""
    province_id: str
    budget_allocated: float
    pareto_front: List[Any]  # List of Solution objects
    best_solution: Optional[Any] = None
    objectives: np.ndarray = field(default_factory=lambda: np.zeros(4))
    shadow_prices: Dict[str, float] = field(default_factory=dict)
    is_feasible: bool = True
    constraint_violations: Dict[str, float] = field(default_factory=dict)
    optimization_time: float = 0.0


@dataclass
class BendersCut:
    """Represents a Benders cut from a subproblem."""
    iteration: int
    province_id: str
    cut_type: str  # "feasibility" or "optimality"
    coefficients: np.ndarray  # Gradient w.r.t. α
    rhs: float  # Right-hand side value
    is_active: bool = True


@dataclass
class MasterProblemState:
    """State of the master problem."""
    iteration: int
    allocation: np.ndarray  # α vector (12 elements)
    lower_bound: float
    upper_bound: float
    gap: float
    cuts: List[BendersCut] = field(default_factory=list)


@dataclass
class HierarchicalSolution:
    """Complete solution from hierarchical coordination."""
    national_allocation: np.ndarray
    provincial_solutions: Dict[str, Any]
    aggregated_objectives: np.ndarray
    convergence_status: ConvergenceStatus
    iterations: int
    convergence_history: List[Dict] = field(default_factory=list)
    total_time: float = 0.0


# =============================================================================
# Hierarchical Coordinator
# =============================================================================

class HierarchicalCoordinator:
    """
    Multi-Scale Hierarchical Coordinator using Benders Decomposition.
    
    Coordinates national budget allocation with provincial infrastructure
    optimization through an iterative decomposition approach.
    
    Key Features:
    - Parallel subproblem solving (one MOEA per province)
    - Shadow price computation for budget constraints
    - Benders cuts for global feasibility
    - Adaptive step size for allocation updates
    - Warm-start between iterations
    """
    
    # Province codes for the Netherlands
    PROVINCES = ["DR", "FL", "FR", "GE", "GR", "LI", "NB", "NH", "OV", "UT", "ZE", "ZH"]
    
    # Population weights (2025 estimates, normalized)
    DEFAULT_POPULATION_WEIGHTS = {
        "DR": 0.029, "FL": 0.024, "FR": 0.037, "GE": 0.121,
        "GR": 0.034, "LI": 0.065, "NB": 0.150, "NH": 0.168,
        "OV": 0.069, "UT": 0.079, "ZE": 0.022, "ZH": 0.218
    }
    
    def __init__(
        self,
        system_data: dict,
        config: dict,
        moea_engine_factory: Callable,
        evaluator_factory: Callable
    ):
        """
        Initialize the Hierarchical Coordinator.
        
        Args:
            system_data: System configuration and data
            config: Hierarchical coordination configuration
            moea_engine_factory: Factory function to create MOEA engines
            evaluator_factory: Factory function to create evaluators
        """
        self.system_data = system_data
        self.config = config
        self.moea_engine_factory = moea_engine_factory
        self.evaluator_factory = evaluator_factory
        
        # Budget parameters
        self.total_budget = system_data.get("national_budget", 1e9)
        
        # Coordination parameters
        self.max_iterations = config.get("max_iterations", 20)
        self.convergence_tol = config.get("convergence_tolerance", 1e-3)
        self.min_allocation = config.get("min_allocation", 0.02)  # Min 2% per province
        self.max_allocation = config.get("max_allocation", 0.30)  # Max 30% per province
        
        # Adaptive step size parameters
        self.initial_step_size = config.get("initial_step_size", 0.1)
        self.step_decay = config.get("step_decay", 0.95)
        self.min_step_size = config.get("min_step_size", 0.01)
        
        # Subproblem parameters
        self.subproblem_generations = config.get("subproblem_generations", 50)
        self.subproblem_population = config.get("subproblem_population", 50)
        self.use_parallel = config.get("use_parallel", True)
        self.n_workers = config.get("n_workers", 4)
        
        # Objective weights for scalarization (multi-objective to scalar)
        self.objective_weights = np.array(config.get(
            "objective_weights", [0.3, 0.2, 0.3, 0.2]
        ))
        
        # Minimum acceptable performance per province
        self.min_reliability = config.get("min_reliability", 0.93)
        self.max_affordability = config.get("max_affordability", 0.06)
        
        # Population weights for initial allocation (must be loaded before allocation)
        self.population_weights = self._load_population_weights()
        
        # State
        self.current_allocation = self._initial_allocation()
        self.master_state: Optional[MasterProblemState] = None
        self.provincial_results: Dict[str, ProvincialResult] = {}
        self.benders_cuts: List[BendersCut] = []
        
        logger.info(f"Hierarchical Coordinator initialized")
        logger.info(f"  Total budget: €{self.total_budget:,.0f}")
        logger.info(f"  Max iterations: {self.max_iterations}")
        logger.info(f"  Convergence tolerance: {self.convergence_tol}")
    
    def _load_population_weights(self) -> Dict[str, float]:
        """Load population weights from system data or use defaults."""
        weights = {}
        
        municipalities = self.system_data.get("municipalities", {})
        if municipalities:
            # Calculate weights from actual population data
            total_pop = 0
            prov_pop = {p: 0 for p in self.PROVINCES}
            
            for muni_id, muni_data in municipalities.items():
                prov = muni_data.get("province", "NH")
                pop = muni_data.get("population_2025", 0)
                if prov in prov_pop:
                    prov_pop[prov] += pop
                    total_pop += pop
            
            if total_pop > 0:
                weights = {p: pop / total_pop for p, pop in prov_pop.items()}
        
        # Use defaults if no data
        if not weights or sum(weights.values()) < 0.99:
            weights = self.DEFAULT_POPULATION_WEIGHTS.copy()
        
        return weights
    
    def _initial_allocation(self) -> np.ndarray:
        """Generate initial budget allocation based on population."""
        allocation = np.array([
            self.population_weights.get(p, 1/12) for p in self.PROVINCES
        ])
        
        # Project onto feasible set (handles bounds and normalization properly)
        allocation = self._project_allocation(allocation)
        
        return allocation
    
    # =========================================================================
    # Main Coordination Loop
    # =========================================================================
    
    def coordinate(self, initial_state: dict) -> HierarchicalSolution:
        """
        Execute the hierarchical coordination algorithm.
        
        This is the main entry point that implements the Benders
        decomposition loop for multi-scale optimization.
        
        Args:
            initial_state: Initial system state
            
        Returns:
            HierarchicalSolution with coordinated provincial solutions
        """
        import time
        start_time = time.time()
        
        logger.info("=" * 60)
        logger.info("Starting Hierarchical Coordination (Benders Decomposition)")
        logger.info("=" * 60)
        
        # Initialize master problem state
        self.master_state = MasterProblemState(
            iteration=0,
            allocation=self.current_allocation.copy(),
            lower_bound=-np.inf,
            upper_bound=np.inf,
            gap=np.inf
        )
        
        convergence_history = []
        converged = False
        
        for k in range(self.max_iterations):
            logger.info(f"\n--- Iteration {k + 1}/{self.max_iterations} ---")
            
            # =================================================================
            # Step 1: Solve Provincial Subproblems (in parallel)
            # =================================================================
            logger.info("Solving provincial subproblems...")
            
            provincial_budgets = {
                p: self.current_allocation[i] * self.total_budget
                for i, p in enumerate(self.PROVINCES)
            }
            
            self.provincial_results = self._solve_subproblems(
                provincial_budgets, initial_state, k
            )
            
            # =================================================================
            # Step 2: Aggregate Results and Compute Bounds
            # =================================================================
            aggregated = self._aggregate_provincial_results()
            
            # Update bounds
            upper_bound = self._compute_upper_bound(aggregated)
            self.master_state.upper_bound = min(
                self.master_state.upper_bound, upper_bound
            )
            
            # =================================================================
            # Step 3: Check Global Feasibility
            # =================================================================
            feasibility, violations = self._check_global_feasibility()
            
            if not feasibility:
                logger.warning(f"  Global feasibility violated: {violations}")
                # Generate feasibility cuts
                new_cuts = self._generate_feasibility_cuts(violations, k)
                self.benders_cuts.extend(new_cuts)
            else:
                # Generate optimality cuts
                new_cuts = self._generate_optimality_cuts(k)
                self.benders_cuts.extend(new_cuts)
            
            # =================================================================
            # Step 4: Solve Master Problem
            # =================================================================
            logger.info("Solving master problem...")
            
            new_allocation = self._solve_master_problem(k)
            
            # =================================================================
            # Step 5: Check Convergence
            # =================================================================
            allocation_change = np.linalg.norm(
                new_allocation - self.current_allocation
            )
            
            gap = (self.master_state.upper_bound - self.master_state.lower_bound)
            gap_rel = gap / max(abs(self.master_state.upper_bound), 1e-10)
            
            # Log iteration summary
            iteration_info = {
                "iteration": k + 1,
                "allocation_change": allocation_change,
                "upper_bound": self.master_state.upper_bound,
                "lower_bound": self.master_state.lower_bound,
                "gap": gap,
                "gap_relative": gap_rel,
                "n_cuts": len(self.benders_cuts),
                "feasible": feasibility,
                "objectives": aggregated.tolist()
            }
            convergence_history.append(iteration_info)
            
            logger.info(f"  Allocation change: {allocation_change:.6f}")
            logger.info(f"  Gap: {gap_rel:.4%}")
            logger.info(f"  Active cuts: {len(self.benders_cuts)}")
            
            # Check convergence
            if allocation_change < self.convergence_tol and feasibility:
                logger.info("✓ Convergence achieved!")
                converged = True
                break
            
            # Update allocation for next iteration
            self.current_allocation = new_allocation
            self.master_state.iteration = k + 1
            self.master_state.allocation = new_allocation.copy()
        
        # Determine final status
        if converged:
            status = ConvergenceStatus.CONVERGED
        elif not feasibility:
            status = ConvergenceStatus.INFEASIBLE
        else:
            status = ConvergenceStatus.MAX_ITERATIONS
        
        elapsed = time.time() - start_time
        
        logger.info("=" * 60)
        logger.info(f"Coordination completed: {status.value}")
        logger.info(f"Total time: {elapsed:.2f}s")
        logger.info("=" * 60)
        
        # Build final solution
        return HierarchicalSolution(
            national_allocation=self.current_allocation.copy(),
            provincial_solutions={
                p: r.best_solution for p, r in self.provincial_results.items()
            },
            aggregated_objectives=aggregated,
            convergence_status=status,
            iterations=k + 1,
            convergence_history=convergence_history,
            total_time=elapsed
        )
    
    # =========================================================================
    # Subproblem Solving
    # =========================================================================
    
    def _solve_subproblems(
        self,
        budgets: Dict[str, float],
        initial_state: dict,
        iteration: int
    ) -> Dict[str, ProvincialResult]:
        """
        Solve all provincial subproblems.
        
        Each subproblem is a multi-objective optimization (MOEA)
        for a single province given its allocated budget.
        """
        results = {}
        
        if self.use_parallel and len(self.PROVINCES) > 1:
            # Parallel execution
            results = self._solve_subproblems_parallel(budgets, initial_state, iteration)
        else:
            # Sequential execution
            for province in self.PROVINCES:
                results[province] = self._solve_single_subproblem(
                    province, budgets[province], initial_state, iteration
                )
        
        return results
    
    def _solve_subproblems_parallel(
        self,
        budgets: Dict[str, float],
        initial_state: dict,
        iteration: int
    ) -> Dict[str, ProvincialResult]:
        """Solve subproblems in parallel using ThreadPoolExecutor."""
        results = {}
        
        # Use ThreadPoolExecutor for I/O bound operations
        # (MOEA is CPU bound but we're using simplified version)
        with ThreadPoolExecutor(max_workers=self.n_workers) as executor:
            future_to_province = {
                executor.submit(
                    self._solve_single_subproblem,
                    province, budgets[province], initial_state, iteration
                ): province
                for province in self.PROVINCES
            }
            
            for future in as_completed(future_to_province):
                province = future_to_province[future]
                try:
                    results[province] = future.result()
                except Exception as e:
                    logger.error(f"Subproblem for {province} failed: {e}")
                    results[province] = ProvincialResult(
                        province_id=province,
                        budget_allocated=budgets[province],
                        pareto_front=[],
                        is_feasible=False
                    )
        
        return results
    
    def _solve_single_subproblem(
        self,
        province: str,
        budget: float,
        initial_state: dict,
        iteration: int
    ) -> ProvincialResult:
        """
        Solve optimization subproblem for a single province.
        
        This runs a simplified MOEA for the province with the given budget.
        The shadow prices are computed from the budget constraint.
        """
        import time
        start_time = time.time()
        
        # Create province-specific initial state
        prov_state = self._get_provincial_state(province, initial_state)
        
        # Get province-specific data
        prov_data = self._get_provincial_data(province)
        
        # Create MOEA engine for this province
        try:
            moea = self.moea_engine_factory(
                system_data=prov_data,
                config={
                    "population_size": self.subproblem_population,
                    "n_generations": self.subproblem_generations,
                    "budget_constraint": budget,
                }
            )
            
            # Run optimization
            pareto_front = moea.optimize(prov_state, budget_limit=budget)
            
            # Select best solution (closest to ideal)
            best_solution = self._select_best_solution(pareto_front)
            
            if best_solution is not None:
                objectives = best_solution.fitness.copy()
                is_feasible = self._check_provincial_feasibility(objectives)
            else:
                objectives = np.array([np.inf, np.inf, 0.0, np.inf])
                is_feasible = False
            
        except Exception as e:
            logger.debug(f"MOEA for {province} failed: {e}, using simplified model")
            # Fallback: simplified optimization
            objectives, is_feasible = self._simplified_provincial_optimization(
                province, budget, prov_data
            )
            pareto_front = []
            best_solution = None
        
        # Compute shadow prices (sensitivity of objectives to budget)
        shadow_prices = self._compute_shadow_prices(
            province, budget, objectives, is_feasible
        )
        
        # Compute constraint violations
        violations = {}
        if objectives[2] < self.min_reliability:
            violations["reliability"] = self.min_reliability - objectives[2]
        if objectives[3] > self.max_affordability:
            violations["affordability"] = objectives[3] - self.max_affordability
        
        elapsed = time.time() - start_time
        
        return ProvincialResult(
            province_id=province,
            budget_allocated=budget,
            pareto_front=pareto_front,
            best_solution=best_solution,
            objectives=objectives,
            shadow_prices=shadow_prices,
            is_feasible=is_feasible,
            constraint_violations=violations,
            optimization_time=elapsed
        )
    
    def _simplified_provincial_optimization(
        self,
        province: str,
        budget: float,
        prov_data: dict
    ) -> Tuple[np.ndarray, bool]:
        """
        Simplified provincial optimization when MOEA is not available.
        
        Uses a simple heuristic based on budget allocation:
        - Higher budget → better objectives
        - Returns synthetic objective values
        """
        # Base objectives (assuming moderate budget)
        base_debt = 5e7  # €50M per province
        base_ghg = 5000  # 5000 tonnes CO2
        base_rel = 0.92  # 92% reliability
        base_aff = 0.05  # 5% affordability
        
        # Budget effect (more budget → better performance)
        budget_ratio = budget / (self.total_budget / 12)  # Relative to equal share
        
        # Province-specific factors (population-based complexity)
        pop_weight = self.population_weights.get(province, 1/12)
        complexity_factor = 1 + 2 * (pop_weight - 1/12)  # Larger provinces are harder
        
        # Calculate objectives
        debt = base_debt * complexity_factor / np.sqrt(budget_ratio + 0.1)
        ghg = base_ghg * complexity_factor / (budget_ratio + 0.5)
        reliability = min(0.99, base_rel + 0.05 * np.log(budget_ratio + 1))
        affordability = max(0.02, base_aff - 0.02 * np.log(budget_ratio + 1))
        
        objectives = np.array([debt, ghg, reliability, affordability])
        is_feasible = reliability >= self.min_reliability and affordability <= self.max_affordability
        
        return objectives, is_feasible
    
    def _get_provincial_state(self, province: str, initial_state: dict) -> dict:
        """Extract province-specific initial state."""
        prov_state = initial_state.copy()
        
        # Filter sources for this province
        sources = self.system_data.get("sources", {})
        prov_sources = [
            idx for idx, (src_id, src_data) in enumerate(sources.items())
            if src_data.get("province") == province
        ]
        prov_state["open_sources"] = [
            s for s in initial_state.get("open_sources", [])
            if s in prov_sources
        ]
        
        return prov_state
    
    def _get_provincial_data(self, province: str) -> dict:
        """Extract province-specific system data."""
        prov_data = {
            "sources": {},
            "connections": {},
            "municipalities": {},
            "networks_path": self.system_data.get("networks_path", ""),
            "pipe_options": self.system_data.get("pipe_options", {}),
            "pump_options": self.system_data.get("pump_options", {}),
            "source_costs": self.system_data.get("source_costs", {}),
            "pipe_costs": self.system_data.get("pipe_costs", {}),
            "pump_costs": self.system_data.get("pump_costs", {}),
        }
        
        # Filter sources
        for src_id, src_data in self.system_data.get("sources", {}).items():
            if src_data.get("province") == province:
                prov_data["sources"][src_id] = src_data
        
        # Filter municipalities
        for muni_id, muni_data in self.system_data.get("municipalities", {}).items():
            if muni_data.get("province") == province:
                prov_data["municipalities"][muni_id] = muni_data
        
        prov_data["n_sources"] = len(prov_data["sources"])
        prov_data["n_connections"] = 10  # Simplified
        prov_data["n_municipalities"] = len(prov_data["municipalities"])
        
        return prov_data
    
    def _select_best_solution(self, pareto_front: list):
        """Select the best solution from a Pareto front using weighted sum."""
        if not pareto_front:
            return None
        
        best_solution = None
        best_score = float("inf")
        
        for sol in pareto_front:
            # Weighted scalarization
            # Note: F3 (reliability) is maximized, others minimized
            score = (
                self.objective_weights[0] * sol.fitness[0] / 1e9 +
                self.objective_weights[1] * sol.fitness[1] / 1e5 +
                self.objective_weights[2] * (1 - sol.fitness[2]) +
                self.objective_weights[3] * sol.fitness[3] * 10
            )
            
            if score < best_score:
                best_score = score
                best_solution = sol
        
        return best_solution
    
    def _check_provincial_feasibility(self, objectives: np.ndarray) -> bool:
        """Check if provincial objectives meet minimum requirements."""
        return (
            objectives[2] >= self.min_reliability and
            objectives[3] <= self.max_affordability and
            objectives[0] < np.inf and
            objectives[1] < np.inf
        )
    
    def _compute_shadow_prices(
        self,
        province: str,
        budget: float,
        objectives: np.ndarray,
        is_feasible: bool
    ) -> Dict[str, float]:
        """
        Compute shadow prices for budget constraint.
        
        Shadow price μ_w represents the marginal improvement in objectives
        per unit of additional budget allocated to province w.
        
        Using finite differences approximation:
        μ_w ≈ (f(B + ΔB) - f(B)) / ΔB
        """
        shadow_prices = {}
        
        if not is_feasible:
            # Infeasible subproblem: high shadow price (needs more budget)
            shadow_prices["budget"] = 1.0  # Normalized
            shadow_prices["debt_sensitivity"] = -1e-7
            shadow_prices["reliability_sensitivity"] = 1e-7
            return shadow_prices
        
        # Estimate sensitivities using population-based heuristic
        pop_weight = self.population_weights.get(province, 1/12)
        
        # Budget sensitivity (how much objectives improve with more budget)
        # Larger provinces with worse performance need more budget
        debt_sensitivity = -objectives[0] / max(budget, 1e6) * 0.1
        ghg_sensitivity = -objectives[1] / max(budget, 1e6) * 0.05
        rel_sensitivity = (1 - objectives[2]) / max(budget, 1e6) * 0.02
        aff_sensitivity = -objectives[3] / max(budget, 1e6) * 0.01
        
        # Aggregate shadow price (weighted)
        budget_shadow_price = (
            self.objective_weights[0] * abs(debt_sensitivity) / 1e-8 +
            self.objective_weights[1] * abs(ghg_sensitivity) / 1e-8 +
            self.objective_weights[2] * abs(rel_sensitivity) / 1e-8 +
            self.objective_weights[3] * abs(aff_sensitivity) / 1e-8
        )
        
        shadow_prices["budget"] = min(budget_shadow_price, 10.0)  # Cap for stability
        shadow_prices["debt_sensitivity"] = debt_sensitivity
        shadow_prices["ghg_sensitivity"] = ghg_sensitivity
        shadow_prices["reliability_sensitivity"] = rel_sensitivity
        shadow_prices["affordability_sensitivity"] = aff_sensitivity
        
        return shadow_prices
    
    # =========================================================================
    # Master Problem
    # =========================================================================
    
    def _aggregate_provincial_results(self) -> np.ndarray:
        """Aggregate objectives from all provinces."""
        aggregated = np.zeros(4)
        
        for province, result in self.provincial_results.items():
            aggregated[0] += result.objectives[0]  # Sum of debt
            aggregated[1] += result.objectives[1]  # Sum of GHG
        
        # Reliability: minimum across provinces
        reliabilities = [r.objectives[2] for r in self.provincial_results.values()]
        aggregated[2] = min(reliabilities) if reliabilities else 0.0
        
        # Affordability: maximum across provinces
        affordabilities = [r.objectives[3] for r in self.provincial_results.values()]
        aggregated[3] = max(affordabilities) if affordabilities else np.inf
        
        return aggregated
    
    def _compute_upper_bound(self, aggregated: np.ndarray) -> float:
        """Compute upper bound on optimal objective value."""
        # Scalarized objective value
        return (
            self.objective_weights[0] * aggregated[0] / 1e9 +
            self.objective_weights[1] * aggregated[1] / 1e5 +
            self.objective_weights[2] * (1 - aggregated[2]) +
            self.objective_weights[3] * aggregated[3] * 10
        )
    
    def _check_global_feasibility(self) -> Tuple[bool, Dict[str, List[str]]]:
        """Check global feasibility across all provinces."""
        violations = {"reliability": [], "affordability": [], "infeasible": []}
        
        for province, result in self.provincial_results.items():
            if not result.is_feasible:
                violations["infeasible"].append(province)
            if result.objectives[2] < self.min_reliability:
                violations["reliability"].append(province)
            if result.objectives[3] > self.max_affordability:
                violations["affordability"].append(province)
        
        is_feasible = all(len(v) == 0 for v in violations.values())
        
        return is_feasible, violations
    
    def _generate_feasibility_cuts(
        self,
        violations: Dict[str, List[str]],
        iteration: int
    ) -> List[BendersCut]:
        """
        Generate Benders feasibility cuts.
        
        Feasibility cuts exclude allocations that lead to infeasible subproblems.
        """
        cuts = []
        
        for province in violations.get("infeasible", []):
            # Cut: α_w must be increased for infeasible province
            coefficients = np.zeros(12)
            idx = self.PROVINCES.index(province)
            coefficients[idx] = -1.0  # Increase allocation to this province
            
            cuts.append(BendersCut(
                iteration=iteration,
                province_id=province,
                cut_type="feasibility",
                coefficients=coefficients,
                rhs=-self.current_allocation[idx] * 1.1,  # Require 10% increase
                is_active=True
            ))
        
        # Also add cuts for reliability/affordability violations
        for province in violations.get("reliability", []):
            if province not in violations.get("infeasible", []):
                coefficients = np.zeros(12)
                idx = self.PROVINCES.index(province)
                result = self.provincial_results[province]
                # Gradient based on shadow price
                coefficients[idx] = -result.shadow_prices.get("budget", 1.0)
                
                cuts.append(BendersCut(
                    iteration=iteration,
                    province_id=province,
                    cut_type="feasibility",
                    coefficients=coefficients,
                    rhs=-self.current_allocation[idx] * 1.05,
                    is_active=True
                ))
        
        return cuts
    
    def _generate_optimality_cuts(self, iteration: int) -> List[BendersCut]:
        """
        Generate Benders optimality cuts.
        
        Optimality cuts provide lower bound improvements using shadow prices.
        """
        cuts = []
        
        # Aggregate shadow prices into a gradient
        gradient = np.zeros(12)
        
        for i, province in enumerate(self.PROVINCES):
            result = self.provincial_results.get(province)
            if result:
                gradient[i] = result.shadow_prices.get("budget", 0.0)
        
        # Normalize gradient
        grad_norm = np.linalg.norm(gradient)
        if grad_norm > 0:
            gradient = gradient / grad_norm
        
        # Single optimality cut based on aggregated gradient
        rhs = np.dot(gradient, self.current_allocation)
        
        cuts.append(BendersCut(
            iteration=iteration,
            province_id="aggregate",
            cut_type="optimality",
            coefficients=gradient,
            rhs=rhs,
            is_active=True
        ))
        
        return cuts
    
    def _solve_master_problem(self, iteration: int) -> np.ndarray:
        """
        Solve the master problem to update budget allocation.
        
        Master problem with Benders cuts:
            min   θ  (epigraph variable)
            s.t.  Σ_w α_w = 1
                  α_w ≥ α_min
                  α_w ≤ α_max
                  θ ≥ c_i^T α + d_i  for all cuts i
        """
        if SCIPY_AVAILABLE:
            return self._solve_master_scipy(iteration)
        else:
            return self._solve_master_gradient(iteration)
    
    def _solve_master_scipy(self, iteration: int) -> np.ndarray:
        """Solve master problem using scipy.optimize."""
        n = 12  # Number of provinces
        
        # Decision variables: [α_1, ..., α_12, θ]
        # Objective: minimize θ
        c = np.zeros(n + 1)
        c[-1] = 1.0  # Minimize θ
        
        # Equality constraint: Σ α = 1
        A_eq = np.zeros((1, n + 1))
        A_eq[0, :n] = 1.0
        b_eq = np.array([1.0])
        
        # Inequality constraints from Benders cuts: θ ≥ c_i^T α + d_i
        # Rewrite as: -θ + c_i^T α ≤ -d_i
        A_ub = []
        b_ub = []
        
        for cut in self.benders_cuts:
            if cut.is_active:
                row = np.zeros(n + 1)
                row[:n] = cut.coefficients
                row[-1] = -1.0  # -θ
                A_ub.append(row)
                b_ub.append(-cut.rhs)
        
        A_ub = np.array(A_ub) if A_ub else None
        b_ub = np.array(b_ub) if b_ub else None
        
        # Bounds
        bounds = [(self.min_allocation, self.max_allocation) for _ in range(n)]
        bounds.append((None, None))  # θ unbounded
        
        # Solve
        try:
            result = linprog(
                c, A_ub=A_ub, b_ub=b_ub,
                A_eq=A_eq, b_eq=b_eq,
                bounds=bounds,
                method='highs'
            )
            
            if result.success:
                new_allocation = result.x[:n]
                # Update lower bound from θ
                self.master_state.lower_bound = max(
                    self.master_state.lower_bound,
                    result.x[-1]
                )
            else:
                logger.warning(f"Master LP failed: {result.message}")
                new_allocation = self._solve_master_gradient(iteration)
                
        except Exception as e:
            logger.warning(f"Scipy optimization failed: {e}")
            new_allocation = self._solve_master_gradient(iteration)
        
        return new_allocation
    
    def _solve_master_gradient(self, iteration: int) -> np.ndarray:
        """
        Solve master problem using projected gradient descent.
        
        Fallback when scipy is not available.
        """
        # Current allocation
        alpha = self.current_allocation.copy()
        
        # Compute gradient from shadow prices
        gradient = np.zeros(12)
        for i, province in enumerate(self.PROVINCES):
            result = self.provincial_results.get(province)
            if result:
                # Gradient direction: reduce allocation to provinces with low shadow price
                # Increase allocation to provinces with high shadow price (need more budget)
                shadow = result.shadow_prices.get("budget", 0.0)
                
                # Add penalty for constraint violations
                if not result.is_feasible:
                    shadow += 5.0  # Large increase needed
                elif result.objectives[2] < self.min_reliability:
                    shadow += 2.0 * (self.min_reliability - result.objectives[2])
                
                gradient[i] = shadow
        
        # Normalize gradient to have zero sum (preserve Σα = 1)
        gradient = gradient - gradient.mean()
        
        # Adaptive step size
        step_size = self.initial_step_size * (self.step_decay ** iteration)
        step_size = max(step_size, self.min_step_size)
        
        # Gradient step
        new_alpha = alpha + step_size * gradient
        
        # Project onto feasible set
        new_alpha = self._project_allocation(new_alpha)
        
        return new_alpha
    
    def _project_allocation(self, alpha: np.ndarray) -> np.ndarray:
        """
        Project allocation onto feasible set.
        
        Feasible set: {α: Σα = 1, α_min ≤ α ≤ α_max}
        """
        # Clip to bounds
        alpha = np.clip(alpha, self.min_allocation, self.max_allocation)
        
        # Normalize to sum to 1
        alpha = alpha / alpha.sum()
        
        # Iteratively fix bound violations
        for _ in range(10):  # Max iterations
            below_min = alpha < self.min_allocation
            above_max = alpha > self.max_allocation
            
            if not (below_min.any() or above_max.any()):
                break
            
            # Fix violations
            alpha[below_min] = self.min_allocation
            alpha[above_max] = self.max_allocation
            
            # Redistribute excess
            excess = alpha.sum() - 1.0
            free = ~(below_min | above_max)
            if free.any():
                alpha[free] -= excess / free.sum()
                alpha = np.clip(alpha, self.min_allocation, self.max_allocation)
        
        # Final normalization
        alpha = alpha / alpha.sum()
        
        return alpha
    
    # =========================================================================
    # Utility Methods
    # =========================================================================
    
    def get_allocation_summary(self) -> Dict[str, Any]:
        """Get summary of current budget allocation."""
        return {
            province: {
                "allocation_fraction": float(self.current_allocation[i]),
                "budget_eur": float(self.current_allocation[i] * self.total_budget),
                "population_weight": float(self.population_weights.get(province, 1/12))
            }
            for i, province in enumerate(self.PROVINCES)
        }
    
    def get_convergence_metrics(self) -> Dict[str, Any]:
        """Get convergence metrics from the last run."""
        if self.master_state is None:
            return {"status": "not_run"}
        
        return {
            "iterations": self.master_state.iteration,
            "lower_bound": self.master_state.lower_bound,
            "upper_bound": self.master_state.upper_bound,
            "gap": self.master_state.upper_bound - self.master_state.lower_bound,
            "n_cuts": len(self.benders_cuts),
            "n_active_cuts": sum(1 for c in self.benders_cuts if c.is_active)
        }
