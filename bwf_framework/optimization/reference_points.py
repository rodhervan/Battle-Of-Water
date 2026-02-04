"""
Reference Point Generation for NSGA-III

Generates structured reference points on the unit simplex for
many-objective optimization.

Reference: Deb & Jain (2014) - NSGA-III reference points
"""

import numpy as np
from typing import Tuple
from itertools import combinations_with_replacement


def generate_reference_points(n_objectives: int, p: int = 12) -> np.ndarray:
    """
    Generate Das and Dennis reference points on the unit simplex.
    
    The number of points is C(n_objectives + p - 1, p) where:
    - n_objectives: Number of objectives (e.g., 4 for BWF)
    - p: Number of divisions along each axis
    
    For BWF with 4 objectives and p=12:
    C(4+12-1, 12) = C(15, 12) = 455 points
    
    Args:
        n_objectives: Number of objectives
        p: Number of divisions per axis
        
    Returns:
        Array of shape (n_points, n_objectives) with reference points
    """
    # Generate all combinations that sum to p
    points = []
    
    def generate_recursive(n, total, current):
        """Recursively generate points."""
        if n == 1:
            current.append(total)
            points.append(current.copy())
            current.pop()
            return
        
        for i in range(total + 1):
            current.append(i)
            generate_recursive(n - 1, total - i, current)
            current.pop()
    
    generate_recursive(n_objectives, p, [])
    
    # Convert to numpy and normalize to [0, 1]
    ref_points = np.array(points, dtype=float) / p
    
    return ref_points


def generate_two_layer_reference_points(
    n_objectives: int,
    p_outer: int = 4,
    p_inner: int = 2
) -> np.ndarray:
    """
    Generate two-layer reference points for large objective spaces.
    
    Combines an outer layer (boundary points) with an inner layer
    (interior points) for better distribution.
    
    Args:
        n_objectives: Number of objectives
        p_outer: Divisions for outer layer
        p_inner: Divisions for inner layer (scaled by 0.5)
        
    Returns:
        Combined reference points
    """
    # Outer layer
    outer = generate_reference_points(n_objectives, p_outer)
    
    # Inner layer (shrunk toward center)
    inner = generate_reference_points(n_objectives, p_inner)
    center = np.ones(n_objectives) / n_objectives
    inner = 0.5 * inner + 0.5 * center
    
    # Combine
    return np.vstack([outer, inner])


def associate_solutions_to_reference_points(
    normalized_objectives: np.ndarray,
    reference_points: np.ndarray
) -> Tuple[np.ndarray, np.ndarray]:
    """
    Associate each solution with its nearest reference point.
    
    Uses perpendicular distance to the reference line from origin
    through each reference point.
    
    Args:
        normalized_objectives: Normalized objective values (n_solutions, n_obj)
        reference_points: Reference points (n_refs, n_obj)
        
    Returns:
        Tuple of (associations, distances)
        - associations: Index of nearest reference point per solution
        - distances: Perpendicular distance to nearest reference line
    """
    n_solutions = normalized_objectives.shape[0]
    n_refs = reference_points.shape[0]
    
    associations = np.zeros(n_solutions, dtype=int)
    distances = np.zeros(n_solutions)
    
    for i in range(n_solutions):
        point = normalized_objectives[i]
        
        min_dist = np.inf
        min_idx = 0
        
        for j in range(n_refs):
            ref = reference_points[j]
            
            # Perpendicular distance to line from origin through ref
            # Project point onto reference line
            ref_norm = np.linalg.norm(ref)
            if ref_norm < 1e-10:
                continue
                
            # Scalar projection
            t = np.dot(point, ref) / (ref_norm ** 2)
            
            # Projection point on line
            projection = t * ref
            
            # Perpendicular distance
            dist = np.linalg.norm(point - projection)
            
            if dist < min_dist:
                min_dist = dist
                min_idx = j
        
        associations[i] = min_idx
        distances[i] = min_dist
    
    return associations, distances


def count_associations(
    associations: np.ndarray,
    n_refs: int
) -> np.ndarray:
    """
    Count how many solutions are associated with each reference point.
    
    Args:
        associations: Reference point index per solution
        n_refs: Total number of reference points
        
    Returns:
        Count per reference point
    """
    counts = np.zeros(n_refs, dtype=int)
    for ref_idx in associations:
        counts[ref_idx] += 1
    return counts


def niching_selection(
    front: list,
    associations: np.ndarray,
    distances: np.ndarray,
    n_refs: int,
    n_select: int,
    current_counts: np.ndarray
) -> list:
    """
    Select solutions from a front using niching.
    
    Prioritizes solutions associated with reference points that
    have fewer associations (to maintain diversity).
    
    Args:
        front: List of solutions in the front
        associations: Reference point associations
        distances: Distances to reference lines
        n_refs: Number of reference points
        n_select: Number of solutions to select
        current_counts: Current count per reference point
        
    Returns:
        List of selected solutions
    """
    selected = []
    remaining_indices = set(range(len(front)))
    
    # Copy counts
    counts = current_counts.copy()
    
    while len(selected) < n_select and remaining_indices:
        # Find reference point with minimum count that has remaining solutions
        min_count = np.inf
        candidate_refs = []
        
        for i in remaining_indices:
            ref_idx = associations[i]
            if counts[ref_idx] < min_count:
                min_count = counts[ref_idx]
                candidate_refs = [(i, ref_idx)]
            elif counts[ref_idx] == min_count:
                candidate_refs.append((i, ref_idx))
        
        if not candidate_refs:
            break
        
        # Among candidates, select based on distance
        if min_count == 0:
            # Reference point has no associated solutions yet
            # Select closest to the reference line
            best_idx = min(candidate_refs, key=lambda x: distances[x[0]])[0]
        else:
            # Random selection
            best_idx = candidate_refs[np.random.randint(len(candidate_refs))][0]
        
        selected.append(front[best_idx])
        remaining_indices.remove(best_idx)
        counts[associations[best_idx]] += 1
    
    return selected


def get_extreme_points(
    objectives: np.ndarray
) -> np.ndarray:
    """
    Find extreme points of the Pareto front.
    
    Extreme points are solutions that minimize each objective.
    
    Args:
        objectives: Objective values (n_solutions, n_objectives)
        
    Returns:
        Extreme points (n_objectives, n_objectives)
    """
    n_objectives = objectives.shape[1]
    extreme = np.zeros((n_objectives, n_objectives))
    
    for j in range(n_objectives):
        # Find solution with minimum value for objective j
        if j == 2:  # Reliability - maximize
            idx = np.argmax(objectives[:, j])
        else:
            idx = np.argmin(objectives[:, j])
        extreme[j] = objectives[idx]
    
    return extreme


def compute_intercepts(
    extreme_points: np.ndarray,
    n_objectives: int
) -> np.ndarray:
    """
    Compute axis intercepts of the hyperplane through extreme points.
    
    Args:
        extreme_points: Extreme points
        n_objectives: Number of objectives
        
    Returns:
        Intercepts per axis
    """
    try:
        # Solve linear system to find hyperplane
        # ax = 1 where a is normal vector and x are extreme points
        b = np.ones(n_objectives)
        coefficients = np.linalg.solve(extreme_points.T, b)
        
        # Intercepts: where hyperplane intersects each axis
        intercepts = 1.0 / coefficients
        
        # Ensure positive intercepts
        intercepts = np.maximum(intercepts, 1e-10)
        
    except np.linalg.LinAlgError:
        # Fallback: use maximum values
        intercepts = extreme_points.max(axis=0)
    
    return intercepts
