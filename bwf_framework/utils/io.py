"""
I/O Utilities for BWF Framework

Functions for loading configuration, system data, and saving results.
"""

from pathlib import Path
from typing import Dict, Any, Optional, List
import yaml
import json
import numpy as np
try:
    from loguru import logger
except ImportError:
    import logging
    logging.basicConfig(level=logging.INFO, format='[%(levelname)s] %(message)s')
    logger = logging.getLogger(__name__)


def load_config(config_path: str) -> dict:
    """
    Load configuration from YAML file.
    
    Args:
        config_path: Path to configuration file
        
    Returns:
        Configuration dictionary
    """
    path = Path(config_path)
    
    if not path.exists():
        logger.warning(f"Config file not found: {config_path}, using defaults")
        return {}
    
    with open(path, 'r') as f:
        config = yaml.safe_load(f)
    
    logger.info(f"Loaded configuration from {config_path}")
    return config or {}


def save_config(config: dict, config_path: str):
    """
    Save configuration to YAML file.
    
    Args:
        config: Configuration dictionary
        config_path: Path to save
    """
    path = Path(config_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    
    with open(path, 'w') as f:
        yaml.dump(config, f, default_flow_style=False)
    
    logger.info(f"Saved configuration to {config_path}")


def load_system_data(data_path: str) -> dict:
    """
    Load BWF system data from the competition data directory.
    
    Uses BWFDataLoader to read Excel files and YAML configuration
    from the water_futures_battle-data directory.
    
    Args:
        data_path: Path to water_futures_battle-data directory
        
    Returns:
        Dictionary with all system data
    """
    from .data_loader import BWFDataLoader
    
    data_dir = Path(data_path)
    
    # Check if path exists
    if not data_dir.exists():
        logger.warning(f"Data directory not found: {data_path}")
        return _get_empty_system_data()
    
    # Check if it's the actual BWF data directory
    config_file = data_dir / "configuration.yaml"
    sources_dir = data_dir / "sources"
    
    if config_file.exists() or sources_dir.exists():
        # Use the real data loader
        try:
            loader = BWFDataLoader(data_path)
            system_data = loader.load_all()
            logger.info("Loaded real BWF competition data")
            return system_data
        except Exception as e:
            logger.error(f"Failed to load BWF data: {e}")
            return _get_empty_system_data()
    else:
        # Fallback to legacy loading
        logger.warning("BWF data structure not found, using empty data")
        return _get_empty_system_data()


def _get_empty_system_data() -> dict:
    """Return empty system data structure for testing."""
    return {
        "sources": {},
        "connections": {},
        "municipalities": {},
        "provinces": {},
        "initial_state": {
            "n_sources": 50,
            "n_connections": 100,
            "open_sources": [],
        },
        "n_sources": 50,
        "n_connections": 100,
        "n_municipalities": 0,
        "n_provinces": 12,
        "networks_path": "",
        "network_files": {},
        "pipe_options": {},
        "pump_options": {},
        "source_costs": {},
        "pipe_costs": {},
        "pump_costs": {},
        "start_year": 2025,
        "end_year": 2100,
        "national_budget": 1_000_000_000,
    }


def save_masterplan(masterplan: dict, output_path: str):
    """
    Save masterplan to YAML file in competition format.
    
    Args:
        masterplan: Masterplan dictionary
        output_path: Path to save
    """
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    
    # Convert numpy arrays to lists for YAML serialization
    masterplan_serializable = _convert_numpy(masterplan)
    
    with open(path, 'w') as f:
        yaml.dump(masterplan_serializable, f, default_flow_style=False)
    
    logger.info(f"Saved masterplan to {output_path}")


def _convert_numpy(obj: Any) -> Any:
    """Recursively convert numpy types to Python types for serialization."""
    if isinstance(obj, np.ndarray):
        return obj.tolist()
    elif isinstance(obj, (np.int64, np.int32)):
        return int(obj)
    elif isinstance(obj, (np.float64, np.float32)):
        return float(obj)
    elif isinstance(obj, dict):
        return {k: _convert_numpy(v) for k, v in obj.items()}
    elif isinstance(obj, list):
        return [_convert_numpy(item) for item in obj]
    return obj


def load_masterplan(input_path: str) -> dict:
    """
    Load masterplan from YAML file.
    
    Args:
        input_path: Path to masterplan file
        
    Returns:
        Masterplan dictionary
    """
    with open(input_path, 'r') as f:
        masterplan = yaml.safe_load(f)
    return masterplan


def save_pareto_front(
    solutions: List,
    output_path: str,
    format: str = "csv"
):
    """
    Save Pareto front solutions to file.
    
    Args:
        solutions: List of Solution objects
        output_path: Path to save
        format: Output format ("csv", "json", "yaml")
    """
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    
    # Extract fitness values
    data = []
    for sol in solutions:
        data.append({
            "id": sol.id,
            "pathway_id": sol.pathway_id,
            "debt": float(sol.fitness[0]),
            "ghg": float(sol.fitness[1]),
            "reliability": float(sol.fitness[2]),
            "affordability": float(sol.fitness[3]),
        })
    
    if format == "csv":
        import csv
        with open(path, 'w', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=data[0].keys())
            writer.writeheader()
            writer.writerows(data)
    elif format == "json":
        with open(path, 'w') as f:
            json.dump(data, f, indent=2)
    elif format == "yaml":
        with open(path, 'w') as f:
            yaml.dump(data, f)
    
    logger.info(f"Saved Pareto front ({len(solutions)} solutions) to {output_path}")


def save_robustness_report(
    solutions: List,
    output_path: str
):
    """
    Save robustness analysis report.
    
    Args:
        solutions: List of Solution objects with robustness metrics
        output_path: Path to save
    """
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    
    report = {
        "summary": {
            "total_solutions": len(solutions),
            "robust_solutions": sum(1 for s in solutions if s.robustness.get("cv") is not None),
        },
        "solutions": []
    }
    
    for sol in solutions:
        sol_report = {
            "id": sol.id,
            "fitness": sol.fitness.tolist() if hasattr(sol.fitness, 'tolist') else list(sol.fitness),
            "robustness": _convert_numpy(sol.robustness),
        }
        report["solutions"].append(sol_report)
    
    with open(path, 'w') as f:
        yaml.dump(report, f, default_flow_style=False)
    
    logger.info(f"Saved robustness report to {output_path}")


def load_solution_archive(archive_path: str) -> List[dict]:
    """
    Load solution archive from file.
    
    Args:
        archive_path: Path to archive file
        
    Returns:
        List of solution dictionaries
    """
    path = Path(archive_path)
    
    if path.suffix == '.json':
        with open(path, 'r') as f:
            return json.load(f)
    elif path.suffix in ['.yaml', '.yml']:
        with open(path, 'r') as f:
            return yaml.safe_load(f)
    else:
        raise ValueError(f"Unknown archive format: {path.suffix}")


def ensure_directory(path: str) -> Path:
    """
    Ensure directory exists, creating if necessary.
    
    Args:
        path: Directory path
        
    Returns:
        Path object
    """
    p = Path(path)
    p.mkdir(parents=True, exist_ok=True)
    return p


class ResultsLogger:
    """Logger for optimization results and progress."""
    
    def __init__(self, output_dir: str):
        """
        Initialize results logger.
        
        Args:
            output_dir: Directory for output files
        """
        self.output_dir = ensure_directory(output_dir)
        self.log_file = self.output_dir / "optimization_log.yaml"
        self.entries = []
    
    def log_generation(
        self,
        generation: int,
        best_fitness: np.ndarray,
        population_size: int,
        archive_size: int
    ):
        """Log generation statistics."""
        entry = {
            "generation": generation,
            "best_fitness": best_fitness.tolist() if hasattr(best_fitness, 'tolist') else list(best_fitness),
            "population_size": population_size,
            "archive_size": archive_size,
        }
        self.entries.append(entry)
    
    def save(self):
        """Save log to file."""
        with open(self.log_file, 'w') as f:
            yaml.dump({"entries": self.entries}, f)
        logger.info(f"Saved optimization log to {self.log_file}")
