"""
Visualization Utilities for BWF Framework

Functions for visualizing Pareto fronts, robustness analysis,
and optimization progress.
"""

from typing import List, Optional, Dict, Tuple
import numpy as np
from pathlib import Path
try:
    from loguru import logger
except ImportError:
    import logging
    logger = logging.getLogger(__name__)

try:
    import matplotlib.pyplot as plt
    from mpl_toolkits.mplot3d import Axes3D
    MATPLOTLIB_AVAILABLE = True
except ImportError:
    MATPLOTLIB_AVAILABLE = False
    logger.warning("matplotlib not available. Visualization disabled.")


def visualize_pareto_front(
    solutions: List,
    output_path: Optional[str] = None,
    objectives_names: Optional[List[str]] = None,
    highlight_indices: Optional[List[int]] = None
) -> Optional[plt.Figure]:
    """
    Visualize 4-objective Pareto front using parallel coordinates.
    
    Args:
        solutions: List of Solution objects
        output_path: Path to save figure (optional)
        objectives_names: Names for objectives
        highlight_indices: Indices of solutions to highlight
        
    Returns:
        Matplotlib figure or None if matplotlib unavailable
    """
    if not MATPLOTLIB_AVAILABLE:
        logger.warning("Cannot visualize: matplotlib not available")
        return None
    
    if not solutions:
        logger.warning("No solutions to visualize")
        return None
    
    # Default objective names
    if objectives_names is None:
        objectives_names = ["Debt (€)", "GHG (t CO₂)", "Reliability", "Affordability"]
    
    # Extract fitness values
    fitness_matrix = np.array([s.fitness for s in solutions])
    
    # Normalize for visualization
    normalized = _normalize_for_viz(fitness_matrix)
    
    # Create figure
    fig, axes = plt.subplots(1, 3, figsize=(15, 5))
    
    # Plot 1: Parallel coordinates
    ax1 = axes[0]
    _parallel_coordinates(ax1, normalized, objectives_names, highlight_indices)
    ax1.set_title("Parallel Coordinates Plot")
    
    # Plot 2: 2D projection (Debt vs GHG)
    ax2 = axes[1]
    ax2.scatter(fitness_matrix[:, 0]/1e9, fitness_matrix[:, 1]/1000, 
                alpha=0.6, c='blue', s=30)
    if highlight_indices:
        ax2.scatter(fitness_matrix[highlight_indices, 0]/1e9, 
                   fitness_matrix[highlight_indices, 1]/1000,
                   c='red', s=100, marker='*')
    ax2.set_xlabel("Debt (€ billion)")
    ax2.set_ylabel("GHG (kt CO₂)")
    ax2.set_title("Debt vs GHG Emissions")
    ax2.grid(True, alpha=0.3)
    
    # Plot 3: 2D projection (Reliability vs Affordability)
    ax3 = axes[2]
    ax3.scatter(fitness_matrix[:, 2], fitness_matrix[:, 3]*100, 
                alpha=0.6, c='green', s=30)
    if highlight_indices:
        ax3.scatter(fitness_matrix[highlight_indices, 2], 
                   fitness_matrix[highlight_indices, 3]*100,
                   c='red', s=100, marker='*')
    ax3.set_xlabel("Reliability")
    ax3.set_ylabel("Affordability (% of income)")
    ax3.set_title("Reliability vs Affordability")
    ax3.grid(True, alpha=0.3)
    
    plt.tight_layout()
    
    if output_path:
        plt.savefig(output_path, dpi=150, bbox_inches='tight')
        logger.info(f"Saved Pareto front visualization to {output_path}")
    
    return fig


def _normalize_for_viz(fitness_matrix: np.ndarray) -> np.ndarray:
    """Normalize fitness values to [0, 1] for visualization."""
    normalized = np.zeros_like(fitness_matrix)
    
    for j in range(fitness_matrix.shape[1]):
        col = fitness_matrix[:, j]
        min_val, max_val = col.min(), col.max()
        
        if max_val - min_val > 1e-10:
            normalized[:, j] = (col - min_val) / (max_val - min_val)
        else:
            normalized[:, j] = 0.5
        
        # Invert objectives that need to be maximized (reliability)
        if j == 2:
            normalized[:, j] = 1 - normalized[:, j]
    
    return normalized


def _parallel_coordinates(
    ax: plt.Axes,
    data: np.ndarray,
    labels: List[str],
    highlight_indices: Optional[List[int]] = None
):
    """Plot parallel coordinates."""
    n_samples, n_dims = data.shape
    x = np.arange(n_dims)
    
    # Plot all lines
    for i in range(n_samples):
        alpha = 0.3
        color = 'blue'
        linewidth = 0.5
        
        if highlight_indices and i in highlight_indices:
            alpha = 1.0
            color = 'red'
            linewidth = 2
        
        ax.plot(x, data[i], alpha=alpha, color=color, linewidth=linewidth)
    
    ax.set_xticks(x)
    ax.set_xticklabels(labels, rotation=15)
    ax.set_ylabel("Normalized Value (0=best, 1=worst)")
    ax.set_ylim(-0.05, 1.05)


def visualize_robustness(
    solutions: List,
    output_path: Optional[str] = None
) -> Optional[plt.Figure]:
    """
    Visualize robustness analysis results.
    
    Args:
        solutions: List of solutions with robustness metrics
        output_path: Path to save figure
        
    Returns:
        Matplotlib figure or None
    """
    if not MATPLOTLIB_AVAILABLE:
        return None
    
    # Extract robustness metrics
    cvs = []
    mean_fitness = []
    prob_failures = []
    
    for sol in solutions:
        if sol.robustness and sol.robustness.get("cv") is not None:
            cvs.append(sol.robustness["cv"])
            mean_fitness.append(sol.robustness.get("mean", sol.fitness))
            prob_failures.append(sol.robustness.get("prob_failure", np.zeros(4)))
    
    if not cvs:
        logger.warning("No robustness data to visualize")
        return None
    
    cvs = np.array(cvs)
    prob_failures = np.array(prob_failures)
    
    fig, axes = plt.subplots(1, 2, figsize=(12, 5))
    
    # Plot 1: CV distribution per objective
    ax1 = axes[0]
    objectives = ["Debt", "GHG", "Reliability", "Affordability"]
    positions = np.arange(4)
    
    bp = ax1.boxplot([cvs[:, i] for i in range(4)], positions=positions)
    ax1.set_xticks(positions)
    ax1.set_xticklabels(objectives)
    ax1.set_ylabel("Coefficient of Variation")
    ax1.set_title("Robustness: CV Distribution by Objective")
    ax1.axhline(y=0.2, color='r', linestyle='--', label='Threshold (0.2)')
    ax1.legend()
    
    # Plot 2: Failure probabilities
    ax2 = axes[1]
    mean_pf = prob_failures.mean(axis=0)
    ax2.bar(positions, mean_pf, color=['tab:blue', 'tab:orange', 'tab:green', 'tab:red'])
    ax2.set_xticks(positions)
    ax2.set_xticklabels(objectives)
    ax2.set_ylabel("Average Probability of Failure")
    ax2.set_title("Robustness: Average Failure Probability")
    ax2.set_ylim(0, 1)
    
    plt.tight_layout()
    
    if output_path:
        plt.savefig(output_path, dpi=150, bbox_inches='tight')
        logger.info(f"Saved robustness visualization to {output_path}")
    
    return fig


def visualize_convergence(
    generation_history: List[Dict],
    output_path: Optional[str] = None
) -> Optional[plt.Figure]:
    """
    Visualize optimization convergence over generations.
    
    Args:
        generation_history: List of dicts with generation stats
        output_path: Path to save figure
        
    Returns:
        Matplotlib figure or None
    """
    if not MATPLOTLIB_AVAILABLE:
        return None
    
    if not generation_history:
        return None
    
    generations = [h["generation"] for h in generation_history]
    best_fitness = np.array([h["best_fitness"] for h in generation_history])
    
    fig, axes = plt.subplots(2, 2, figsize=(12, 10))
    
    objectives = ["Debt (€)", "GHG (t CO₂)", "Reliability", "Affordability"]
    colors = ['tab:blue', 'tab:orange', 'tab:green', 'tab:red']
    
    for i, ax in enumerate(axes.flat):
        ax.plot(generations, best_fitness[:, i], color=colors[i], linewidth=2)
        ax.set_xlabel("Generation")
        ax.set_ylabel(objectives[i])
        ax.set_title(f"Convergence: {objectives[i]}")
        ax.grid(True, alpha=0.3)
    
    plt.tight_layout()
    
    if output_path:
        plt.savefig(output_path, dpi=150, bbox_inches='tight')
        logger.info(f"Saved convergence plot to {output_path}")
    
    return fig


def visualize_pathways(
    pathways: List,
    output_path: Optional[str] = None
) -> Optional[plt.Figure]:
    """
    Visualize adaptive pathways structure.
    
    Args:
        pathways: List of Pathway objects
        output_path: Path to save figure
        
    Returns:
        Matplotlib figure or None
    """
    if not MATPLOTLIB_AVAILABLE:
        return None
    
    fig, ax = plt.subplots(figsize=(14, 6))
    
    colors = plt.cm.tab10.colors
    y_positions = {p.id: i * 2 for i, p in enumerate(pathways)}
    
    for i, pathway in enumerate(pathways):
        y = y_positions[pathway.id]
        color = colors[i % len(colors)]
        
        # Draw pathway line
        ax.axhline(y=y, xmin=0.05, xmax=0.95, color=color, 
                  linewidth=3, alpha=0.7, label=pathway.name)
        
        # Draw actions
        for j, action in enumerate(pathway.actions):
            x = 0.1 + j * 0.15
            ax.scatter(x, y, s=200, c=[color], marker='s', zorder=5)
            ax.annotate(action.type[:10], (x, y), 
                       textcoords="offset points", xytext=(0, 15),
                       ha='center', fontsize=8)
        
        # Draw transfer rules
        for rule in pathway.transfer_rules:
            if rule.to_pathway in y_positions:
                target_y = y_positions[rule.to_pathway]
                ax.annotate("", xy=(0.5, target_y), xytext=(0.5, y),
                           arrowprops=dict(arrowstyle="->", color='gray',
                                          linestyle='dashed'))
    
    ax.set_xlim(0, 1)
    ax.set_ylim(-1, len(pathways) * 2)
    ax.set_xlabel("Time")
    ax.set_ylabel("Pathway")
    ax.set_title("Adaptive Pathways Structure")
    ax.legend(loc='upper right')
    
    # Timeline
    for year, x in [(2025, 0.05), (2050, 0.35), (2075, 0.65), (2100, 0.95)]:
        ax.axvline(x=x, color='gray', linestyle=':', alpha=0.5)
        ax.text(x, -0.5, str(year), ha='center')
    
    plt.tight_layout()
    
    if output_path:
        plt.savefig(output_path, dpi=150, bbox_inches='tight')
        logger.info(f"Saved pathways visualization to {output_path}")
    
    return fig


def create_summary_dashboard(
    solutions: List,
    pathways: List,
    generation_history: List[Dict],
    output_dir: str
):
    """
    Create a complete visualization dashboard.
    
    Args:
        solutions: Pareto-optimal solutions
        pathways: Adaptive pathways
        generation_history: Optimization history
        output_dir: Directory to save figures
    """
    if not MATPLOTLIB_AVAILABLE:
        logger.warning("Cannot create dashboard: matplotlib not available")
        return
    
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)
    
    # Generate all visualizations
    visualize_pareto_front(solutions, str(output_path / "pareto_front.png"))
    visualize_robustness(solutions, str(output_path / "robustness.png"))
    visualize_convergence(generation_history, str(output_path / "convergence.png"))
    visualize_pathways(pathways, str(output_path / "pathways.png"))
    
    logger.info(f"Created visualization dashboard in {output_dir}")
