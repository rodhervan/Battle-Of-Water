"""
Multi-Objective Evolutionary Algorithm Engine

Implements NSGA-III for the BWF optimization problem.

Reference: Deb & Jain (2014) - An Evolutionary Many-Objective Optimization
Algorithm Using Reference-Point-Based Nondominated Sorting Approach
"""

from typing import List, Optional, Tuple, Callable
from concurrent.futures import ProcessPoolExecutor, as_completed
import numpy as np
try:
    from loguru import logger
except ImportError:
    import logging
    logger = logging.getLogger(__name__)
from tqdm import tqdm

from core.solution import Solution, SolutionArchive
from core.pathway import Pathway
from .operators import SBXCrossover, PolynomialMutation, RepairOperator
from .reference_points import (
    generate_reference_points,
    associate_solutions_to_reference_points,
    niching_selection,
    count_associations
)


class MOEAEngine:
    """
    Multi-Objective Evolutionary Algorithm Engine.
    
    Implements NSGA-III with:
    - Reference point-based selection
    - SBX crossover
    - Polynomial mutation
    - Feasibility repair
    - Parallel evaluation
    """
    
    def __init__(self, evaluator, config: dict):
        """
        Initialize the MOEA engine.
        
        Args:
            evaluator: HybridEvaluator for fitness evaluation
            config: Optimization configuration
        """
        self.evaluator = evaluator
        self.config = config
        
        # Algorithm parameters
        self.pop_size = config.get("population_size", 200)
        self.n_gen = config.get("n_generations", 500)
        self.n_obj = config.get("n_objectives", 4)
        
        # Operator parameters
        self.crossover_prob = config.get("crossover_prob", 0.9)
        self.mutation_prob = config.get("mutation_prob", None)  # Auto: 1/n
        self.eta_c = config.get("eta_crossover", 20)
        self.eta_m = config.get("eta_mutation", 20)
        
        # Initialize operators
        self.crossover = SBXCrossover(eta=self.eta_c, prob=self.crossover_prob)
        self.mutation = PolynomialMutation(eta=self.eta_m)
        self.repair = RepairOperator()
        
        # Generate reference points for NSGA-III
        # For 4 objectives with p=12: C(4+12-1, 12) = 455 points
        self.ref_points = generate_reference_points(self.n_obj, p=12)
        logger.info(f"Generated {len(self.ref_points)} reference points")
        
        # Archive for best solutions
        self.archive = SolutionArchive(max_size=1000)
        
        # Problem dimensions (set during optimization)
        self.n_sources = None
        self.n_connections = None
        self.n_years = 75
    
    def optimize(
        self,
        pathway: Pathway,
        initial_state: dict,
        callback: Optional[Callable] = None
    ) -> List[Solution]:
        """
        Run NSGA-III optimization for a specific pathway.
        
        Args:
            pathway: Pathway to optimize
            initial_state: Initial system state
            callback: Optional callback function(generation, population)
            
        Returns:
            List of Pareto-optimal solutions
        """
        logger.info(f"Starting NSGA-III optimization for pathway {pathway.id}")
        
        # Get problem dimensions from initial state
        self.n_sources = initial_state.get("n_sources", 50)
        self.n_connections = initial_state.get("n_connections", 100)
        
        # Set mutation probability if not specified
        n_vars = self._get_n_variables()
        if self.mutation_prob is None:
            self.mutation_prob = 1.0 / n_vars
        self.mutation.prob = self.mutation_prob
        
        # Initialize population
        logger.info(f"Initializing population of {self.pop_size} individuals")
        population = self._initialize_population(pathway)
        
        # Evaluate initial population
        logger.info("Evaluating initial population")
        population = self._evaluate_population(population, initial_state)
        
        # Main evolutionary loop
        logger.info(f"Running {self.n_gen} generations")
        for gen in tqdm(range(self.n_gen), desc="NSGA-III"):
            # Generate offspring
            offspring = self._generate_offspring(population)
            
            # Evaluate offspring
            offspring = self._evaluate_population(offspring, initial_state)
            
            # Combine parent and offspring
            combined = population + offspring
            
            # Environmental selection (NSGA-III)
            population = self._environmental_selection(combined)
            
            # Update archive
            self.archive.update(population)
            
            # Callback
            if callback:
                callback(gen, population)
            
            # Log progress
            if (gen + 1) % 50 == 0:
                best_fitness = self._get_best_fitness(population)
                logger.info(f"Gen {gen+1}: Best fitness = {best_fitness}")
        
        # Return non-dominated solutions
        return list(self.archive)
    
    def _get_n_variables(self) -> int:
        """Calculate total number of decision variables."""
        n_provinces = 12
        n_policy = n_provinces + n_provinces + 2  # budget + nrw + pricing
        n_sources = self.n_sources * self.n_years  # source status
        n_pipes = self.n_connections * self.n_years  # pipe options
        n_pumps = self.n_sources * self.n_years * 2  # pump config
        n_solar = self.n_sources * self.n_years  # solar capacity
        
        return n_policy + n_sources + n_pipes + n_pumps + n_solar
    
    def _initialize_population(self, pathway: Pathway) -> List[Solution]:
        """Initialize random population guided by pathway."""
        population = []
        
        for _ in range(self.pop_size):
            sol = Solution(
                n_sources=self.n_sources,
                n_connections=self.n_connections,
                n_years=self.n_years
            )
            
            # Random initialization
            sol.policies.budget_allocation = np.random.dirichlet(np.ones(12))
            sol.policies.nrw_budgets = np.random.uniform(0, 50e6, 12)
            sol.policies.fixed_price_increase = np.random.uniform(0.01, 0.05)
            sol.policies.variable_price_increase = np.random.uniform(0.01, 0.05)
            
            # Random infrastructure decisions
            sol.infrastructure.source_status = np.random.randint(
                0, 2, (self.n_sources, self.n_years)
            )
            sol.infrastructure.pipe_options = np.random.randint(
                0, 5, (self.n_connections, self.n_years)
            )
            sol.infrastructure.pump_config = np.random.randint(
                0, 5, (self.n_sources, self.n_years, 2)
            )
            sol.infrastructure.solar_capacity = np.random.uniform(
                0, 1000, (self.n_sources, self.n_years)
            )
            
            # Apply repair
            sol = self.repair(sol)
            
            # Tag with pathway
            sol.pathway_id = pathway.id
            
            population.append(sol)
        
        return population
    
    def _evaluate_population(
        self,
        population: List[Solution],
        initial_state: dict
    ) -> List[Solution]:
        """Evaluate fitness of all solutions in population."""
        for sol in population:
            if not sol.evaluated:
                fitness = self.evaluator.evaluate(sol, initial_state)
                sol.fitness = np.array(fitness)
                sol.evaluated = True
        return population
    
    def _generate_offspring(self, population: List[Solution]) -> List[Solution]:
        """Generate offspring population through crossover and mutation."""
        offspring = []
        
        while len(offspring) < self.pop_size:
            # Binary tournament selection
            p1 = self._tournament_select(population)
            p2 = self._tournament_select(population)
            
            # Crossover
            c1, c2 = self.crossover(p1, p2)
            
            # Mutation
            c1 = self.mutation(c1)
            c2 = self.mutation(c2)
            
            # Repair
            c1 = self.repair(c1)
            c2 = self.repair(c2)
            
            c1.evaluated = False
            c2.evaluated = False
            
            offspring.extend([c1, c2])
        
        return offspring[:self.pop_size]
    
    def _tournament_select(self, population: List[Solution]) -> Solution:
        """Binary tournament selection."""
        i1, i2 = np.random.choice(len(population), 2, replace=False)
        
        sol1, sol2 = population[i1], population[i2]
        
        if sol1.dominates(sol2):
            return sol1.copy()
        elif sol2.dominates(sol1):
            return sol2.copy()
        else:
            return population[np.random.choice([i1, i2])].copy()
    
    def _environmental_selection(
        self,
        combined: List[Solution]
    ) -> List[Solution]:
        """
        NSGA-III environmental selection.
        
        1. Non-dominated sorting
        2. Reference point association
        3. Niching-based selection
        """
        # Non-dominated sorting
        fronts = self._fast_non_dominated_sort(combined)
        
        # Build new population from fronts
        new_pop = []
        front_idx = 0
        
        while len(new_pop) + len(fronts[front_idx]) <= self.pop_size:
            new_pop.extend(fronts[front_idx])
            front_idx += 1
            if front_idx >= len(fronts):
                break
        
        # If we need to select from last front
        if len(new_pop) < self.pop_size and front_idx < len(fronts):
            remaining = self.pop_size - len(new_pop)
            last_front = fronts[front_idx]
            
            # Normalize objectives
            all_selected = new_pop + last_front
            normalized = self._normalize_objectives(all_selected)
            
            # Associate with reference points
            associations, distances = self._associate_reference_points(
                normalized[len(new_pop):], self.ref_points
            )
            
            # Count current associations
            current_counts = count_associations(
                np.array([self._get_association(s, normalized[:len(new_pop)]) 
                         for s in range(len(new_pop))]),
                len(self.ref_points)
            ) if new_pop else np.zeros(len(self.ref_points), dtype=int)
            
            # Niching selection
            selected = niching_selection(
                last_front, 
                np.array(associations),
                np.array(distances),
                len(self.ref_points),
                remaining,
                current_counts
            )
            new_pop.extend(selected)
        
        return new_pop
    
    def _fast_non_dominated_sort(
        self,
        population: List[Solution]
    ) -> List[List[Solution]]:
        """Fast non-dominated sorting algorithm."""
        n = len(population)
        domination_count = [0] * n
        dominated_solutions = [[] for _ in range(n)]
        fronts = [[]]
        
        for i in range(n):
            for j in range(i + 1, n):
                if population[i].dominates(population[j]):
                    dominated_solutions[i].append(j)
                    domination_count[j] += 1
                elif population[j].dominates(population[i]):
                    dominated_solutions[j].append(i)
                    domination_count[i] += 1
        
        for i in range(n):
            if domination_count[i] == 0:
                fronts[0].append(population[i])
        
        current_front = 0
        while fronts[current_front]:
            next_front = []
            for sol in fronts[current_front]:
                idx = population.index(sol)
                for j in dominated_solutions[idx]:
                    domination_count[j] -= 1
                    if domination_count[j] == 0:
                        next_front.append(population[j])
            current_front += 1
            if next_front:
                fronts.append(next_front)
        
        return fronts
    
    def _normalize_objectives(
        self,
        population: List[Solution]
    ) -> np.ndarray:
        """Normalize objective values to [0, 1]."""
        fitness_matrix = np.array([s.fitness for s in population])
        
        # Find ideal and nadir points
        ideal = fitness_matrix.min(axis=0)
        nadir = fitness_matrix.max(axis=0)
        
        # Normalize
        range_vals = nadir - ideal
        range_vals[range_vals == 0] = 1  # Avoid division by zero
        
        normalized = (fitness_matrix - ideal) / range_vals
        
        return normalized
    
    def _associate_reference_points(
        self,
        normalized: np.ndarray,
        ref_points: np.ndarray
    ) -> Tuple[List[int], List[float]]:
        """
        Associate solutions with nearest reference points.
        
        Uses perpendicular distance to reference line (NSGA-III method).
        
        Returns:
            Tuple of (associations, distances)
        """
        associations, distances = associate_solutions_to_reference_points(
            normalized, ref_points
        )
        return list(associations), list(distances)
    
    def _get_association(self, sol_idx: int, normalized: np.ndarray) -> int:
        """Get reference point association for a solution in new_pop."""
        if sol_idx >= len(normalized):
            return 0
        sol_obj = normalized[sol_idx]
        distances = np.linalg.norm(self.ref_points - sol_obj, axis=1)
        return int(np.argmin(distances))
    
    def _niching(
        self,
        front: List[Solution],
        associations: List[int],
        n_select: int
    ) -> List[Solution]:
        """Niching-based selection from last front."""
        # Count associations per reference point
        ref_counts = {}
        for i, ref_idx in enumerate(associations):
            if ref_idx not in ref_counts:
                ref_counts[ref_idx] = []
            ref_counts[ref_idx].append(i)
        
        selected = []
        selected_indices = set()
        
        # Iterate until we have enough
        while len(selected) < n_select:
            # Find reference point with minimum count
            min_count = float('inf')
            min_refs = []
            
            for ref_idx, members in ref_counts.items():
                available = [m for m in members if m not in selected_indices]
                if len(available) > 0 and len(available) < min_count:
                    min_count = len(available)
                    min_refs = [(ref_idx, available)]
                elif len(available) == min_count:
                    min_refs.append((ref_idx, available))
            
            if not min_refs:
                break
            
            # Random choice among minimum
            ref_idx, available = min_refs[np.random.randint(len(min_refs))]
            
            # Select one from available
            chosen = np.random.choice(available)
            selected.append(front[chosen])
            selected_indices.add(chosen)
        
        return selected
    
    def _get_best_fitness(self, population: List[Solution]) -> np.ndarray:
        """
        Get best fitness across population (per objective).
        
        Objectives:
        - F1 (debt): Minimize -> report min
        - F2 (GHG): Minimize -> report min
        - F3 (reliability): Maximize -> report max
        - F4 (affordability): Minimize -> report min
        """
        fitness_matrix = np.array([s.fitness for s in population])
        return np.array([
            fitness_matrix[:, 0].min(),  # Best = Min debt
            fitness_matrix[:, 1].min(),  # Best = Min GHG
            fitness_matrix[:, 2].max(),  # Best = Max reliability
            fitness_matrix[:, 3].min()   # Best = Min affordability (fraction)
        ])
    
    def merge_non_dominated(
        self,
        solutions: List[Solution]
    ) -> List[Solution]:
        """Merge multiple solution sets keeping non-dominated only."""
        archive = SolutionArchive()
        archive.update(solutions)
        return list(archive)
