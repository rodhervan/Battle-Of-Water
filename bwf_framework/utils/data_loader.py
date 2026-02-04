"""
BWF Data Loader

Loads the actual competition data from Excel files and YAML configuration.
This module connects the framework with the real water_futures_battle-data.
"""

from pathlib import Path
from typing import Dict, Any, Optional, List
import yaml

try:
    from loguru import logger
except ImportError:
    # Fallback logger if loguru not installed
    import logging
    logging.basicConfig(level=logging.INFO)
    logger = logging.getLogger(__name__)

try:
    import pandas as pd
    PANDAS_AVAILABLE = True
except ImportError:
    PANDAS_AVAILABLE = False
    logger.warning("pandas not available. Data loading will be limited.")


class BWFDataLoader:
    """
    Loader for Battle of Water Futures competition data.
    
    Reads:
    - configuration.yaml: Global settings
    - sources/*.xlsx: Water source properties
    - connections/*.xlsx: Network connection properties
    - jurisdictions/*.xlsx: Province/municipality data
    - pipes/*.xlsx: Pipe options
    - pumps/*.xlsx: Pump options
    - epanet-networks/*.inp: EPANET network files
    """
    
    def __init__(self, data_path: str):
        """
        Initialize the data loader.
        
        Args:
            data_path: Path to water_futures_battle-data directory
        """
        self.data_path = Path(data_path)
        
        if not self.data_path.exists():
            raise FileNotFoundError(f"Data directory not found: {data_path}")
        
        # Configuration
        self.config: Dict[str, Any] = {}
        self.settings: Dict[str, Any] = {}
        
        # Data containers
        self.sources: Dict[str, pd.DataFrame] = {}
        self.connections: Optional[pd.DataFrame] = None
        self.jurisdictions: Optional[pd.DataFrame] = None
        self.municipalities: Optional[pd.DataFrame] = None
        self.pipes: Optional[pd.DataFrame] = None
        self.pumps: Optional[pd.DataFrame] = None
        self.water_utilities: Optional[pd.DataFrame] = None
        self.water_demand: Optional[pd.DataFrame] = None
        self.nrw_model: Optional[pd.DataFrame] = None
        
        # EPANET networks
        self.network_files: Dict[str, Path] = {}
        
        logger.info(f"BWF Data Loader initialized: {data_path}")
    
    def load_all(self) -> Dict[str, Any]:
        """
        Load all data from the BWF data directory.
        
        Returns:
            Dictionary with all loaded data
        """
        logger.info("Loading all BWF data...")
        
        # Load configuration
        self._load_configuration()
        
        # Load sources
        self._load_sources()
        
        # Load connections
        self._load_connections()
        
        # Load jurisdictions and municipalities
        self._load_jurisdictions()
        
        # Load pipes and pumps
        self._load_pipes()
        self._load_pumps()
        
        # Load water utilities
        self._load_water_utilities()
        
        # Load demand model
        self._load_water_demand()
        
        # Find EPANET networks
        self._find_network_files()
        
        # Compile into system data
        system_data = self._compile_system_data()
        
        logger.info(f"Loaded: {len(self.sources.get('static', []))} sources, "
                   f"{len(self.connections) if self.connections is not None else 0} connections, "
                   f"{len(self.municipalities) if self.municipalities is not None else 0} municipalities")
        
        return system_data
    
    def _load_configuration(self):
        """Load configuration.yaml."""
        config_file = self.data_path / "configuration.yaml"
        
        if config_file.exists():
            with open(config_file, 'r') as f:
                self.config = yaml.safe_load(f) or {}
            
            self.settings = self.config.get("settings", {})
            logger.debug(f"Loaded configuration: {self.settings}")
        else:
            logger.warning("configuration.yaml not found")
    
    def _load_sources(self):
        """Load all source data from Excel files."""
        if not PANDAS_AVAILABLE:
            return
        
        sources_dir = self.data_path / "sources"
        
        # Static properties (main source list)
        static_file = sources_dir / "sources-static_properties.xlsx"
        if static_file.exists():
            self.sources['static'] = pd.read_excel(static_file)
            logger.debug(f"Loaded {len(self.sources['static'])} sources (static)")
        
        # Dynamic properties by type
        for source_type in ["groundwater", "surface_water", "desalination"]:
            dynamic_file = sources_dir / f"{source_type}-dynamic_properties.xlsx"
            if dynamic_file.exists():
                self.sources[source_type] = pd.read_excel(dynamic_file)
                logger.debug(f"Loaded {source_type} dynamic properties")
    
    def _load_connections(self):
        """Load connection data."""
        if not PANDAS_AVAILABLE:
            return
        
        conn_file = self.data_path / "connections" / "connections-static_properties.xlsx"
        if conn_file.exists():
            self.connections = pd.read_excel(conn_file)
            logger.debug(f"Loaded {len(self.connections)} connections")
    
    def _load_jurisdictions(self):
        """Load jurisdiction and municipality data."""
        if not PANDAS_AVAILABLE:
            return
        
        jurisdictions_dir = self.data_path / "jurisdictions"
        
        # Jurisdictions (provinces)
        juris_file = jurisdictions_dir / "jurisdictions-static_properties.xlsx"
        if juris_file.exists():
            self.jurisdictions = pd.read_excel(juris_file)
            logger.debug(f"Loaded {len(self.jurisdictions)} jurisdictions")
        
        # Municipalities
        muni_file = jurisdictions_dir / "municipalities-dynamic_properties.xlsx"
        if muni_file.exists():
            self.municipalities = pd.read_excel(muni_file)
            logger.debug(f"Loaded municipalities data")
    
    def _load_pipes(self):
        """Load pipe options data."""
        if not PANDAS_AVAILABLE:
            return
        
        pipes_dir = self.data_path / "pipes"
        
        static_file = pipes_dir / "pipe_options-static_properties.xlsx"
        if static_file.exists():
            self.pipes = pd.read_excel(static_file)
            logger.debug(f"Loaded {len(self.pipes)} pipe options")
    
    def _load_pumps(self):
        """Load pump options data."""
        if not PANDAS_AVAILABLE:
            return
        
        pumps_dir = self.data_path / "pumps"
        
        static_file = pumps_dir / "pump_options-static_properties.xlsx"
        if static_file.exists():
            self.pumps = pd.read_excel(static_file)
            logger.debug(f"Loaded {len(self.pumps)} pump options")
    
    def _load_water_utilities(self):
        """Load water utilities data."""
        if not PANDAS_AVAILABLE:
            return
        
        util_file = self.data_path / "water_utilities" / "water_utilities-static_properties.xlsx"
        if util_file.exists():
            self.water_utilities = pd.read_excel(util_file)
            logger.debug(f"Loaded {len(self.water_utilities)} water utilities")
    
    def _load_water_demand(self):
        """Load water demand model data."""
        if not PANDAS_AVAILABLE:
            return
        
        demand_file = self.data_path / "water_demand_model" / "water_demand_model-dynamic_properties.xlsx"
        if demand_file.exists():
            self.water_demand = pd.read_excel(demand_file)
            logger.debug("Loaded water demand model")
        
        nrw_file = self.data_path / "nrw_model" / "nrw_model-dynamic_properties.xlsx"
        if nrw_file.exists():
            self.nrw_model = pd.read_excel(nrw_file)
            logger.debug("Loaded NRW model")
    
    def _find_network_files(self):
        """Find EPANET network files."""
        networks_dir = self.data_path / "epanet-networks"
        
        if networks_dir.exists():
            for inp_file in networks_dir.glob("*.inp"):
                province = inp_file.stem.split("-")[0]
                self.network_files[province] = inp_file
            
            logger.debug(f"Found {len(self.network_files)} EPANET network files")
    
    def _compile_system_data(self) -> Dict[str, Any]:
        """
        Compile all loaded data into a system_data dictionary
        compatible with the framework.
        """
        system_data = {
            # Settings
            "start_year": self.settings.get("start_year", 2025),
            "end_year": self.settings.get("end_year", 2100),
            "national_budget": self.settings.get("national_budget", 1e9),
            
            # Sources
            "sources": self._compile_sources(),
            "n_sources": len(self.sources.get('static', [])) if PANDAS_AVAILABLE and self.sources.get('static') is not None else 0,
            
            # Connections
            "connections": self._compile_connections(),
            "n_connections": len(self.connections) if PANDAS_AVAILABLE and self.connections is not None else 0,
            
            # Municipalities
            "municipalities": self._compile_municipalities(),
            "n_municipalities": len(self.municipalities) if PANDAS_AVAILABLE and self.municipalities is not None else 0,
            
            # Provinces (jurisdictions)
            "provinces": self._compile_provinces(),
            "n_provinces": 12,
            
            # Options
            "pipe_options": self._compile_pipe_options(),
            "pump_options": self._compile_pump_options(),
            
            # Networks
            "networks_path": str(self.data_path / "epanet-networks"),
            "network_files": {k: str(v) for k, v in self.network_files.items()},
            
            # Initial state
            "initial_state": self._get_initial_state(),
            
            # Costs and parameters
            "source_costs": self._get_source_costs(),
            "pipe_costs": self._get_pipe_costs(),
            "pump_costs": self._get_pump_costs(),
        }
        
        return system_data
    
    def _compile_sources(self) -> Dict[str, Dict]:
        """Compile sources into a dictionary."""
        sources_dict = {}
        
        if not PANDAS_AVAILABLE or self.sources.get('static') is None:
            return sources_dict
        
        static_df = self.sources['static']
        
        for _, row in static_df.iterrows():
            # Use actual column names from BWF data
            source_id = row.get('source_id')
            if source_id:
                # Determine source type from ID prefix
                source_type = 'unknown'
                if source_id.startswith('SG'):
                    source_type = 'groundwater'
                elif source_id.startswith('SS'):
                    source_type = 'surface_water'
                elif source_id.startswith('SD'):
                    source_type = 'desalination'
                
                sources_dict[source_id] = {
                    "id": source_id,
                    "type": source_type,
                    "province": row.get('province', 'NH'),
                    "capacity": row.get('capacity-nominal', 0) or 0,
                    "latitude": row.get('latitude', 0),
                    "longitude": row.get('longitude', 0),
                    "elevation": row.get('elevation', 0),
                    "municipality": row.get('closest_municipality', ''),
                    "activation_date": row.get('activation_date'),
                    "closure_date": row.get('closure_date'),
                    "energy_factor": row.get('opex-volum-energy_factor', 0) or 0,
                    "initial_status": 1 if pd.notna(row.get('activation_date')) else 0,
                }
        
        return sources_dict
    
    def _compile_connections(self) -> Dict[str, Dict]:
        """Compile connections into a dictionary."""
        conn_dict = {}
        
        if not PANDAS_AVAILABLE or self.connections is None:
            return conn_dict
        
        for _, row in self.connections.iterrows():
            # Use actual column names from BWF data
            conn_id = row.get('connection_id')
            if conn_id:
                conn_dict[conn_id] = {
                    "id": conn_id,
                    "from": row.get('from_node', ''),
                    "to": row.get('to_node', ''),
                    "length": row.get('distance', 0) or 0,
                    "minor_loss": row.get('minor_loss_coefficient', 0) or 0,
                    "installation_dates": row.get('pipes-installation_dates', ''),
                    "pipe_option": row.get('pipes-option_ids', ''),
                }
        
        return conn_dict
    
    def _compile_municipalities(self) -> Dict[str, Dict]:
        """Compile municipalities into a dictionary."""
        muni_dict = {}
        
        if not PANDAS_AVAILABLE or self.municipalities is None:
            return muni_dict
        
        for _, row in self.municipalities.iterrows():
            muni_id = row.get('ID') or row.get('id') or row.get('MUNICIPALITY_ID')
            if muni_id:
                muni_dict[muni_id] = {
                    "id": muni_id,
                    "province": row.get('PV') or row.get('PROVINCE') or row.get('province'),
                    "population_2025": row.get('POPULATION_2025') or row.get('population', 0),
                }
        
        return muni_dict
    
    def _compile_provinces(self) -> Dict[str, Dict]:
        """Compile provinces (jurisdictions) into a dictionary."""
        prov_dict = {}
        
        if not PANDAS_AVAILABLE or self.jurisdictions is None:
            # Return standard Dutch provinces
            standard_provinces = {
                "DR": "Drenthe", "FL": "Flevoland", "FR": "Friesland",
                "GE": "Gelderland", "GR": "Groningen", "LI": "Limburg",
                "NB": "Noord-Brabant", "NH": "Noord-Holland", "OV": "Overijssel",
                "UT": "Utrecht", "ZE": "Zeeland", "ZH": "Zuid-Holland"
            }
            return {k: {"id": k, "name": v} for k, v in standard_provinces.items()}
        
        for _, row in self.jurisdictions.iterrows():
            # Use actual column names from BWF data
            prov_id = row.get('cbs_id', '')
            prov_name = row.get('name', '')
            if prov_id or prov_name:
                key = prov_id or prov_name[:2].upper()
                prov_dict[key] = {
                    "id": prov_id,
                    "name": prov_name,
                    "state": row.get('state', 'NL0000'),
                }
        
        return prov_dict
    
    def _compile_pipe_options(self) -> Dict[int, Dict]:
        """Compile pipe options."""
        options = {}
        
        if not PANDAS_AVAILABLE or self.pipes is None:
            return options
        
        for idx, row in self.pipes.iterrows():
            options[idx + 1] = {
                "diameter": row.get('DIAMETER') or row.get('diameter', 0),
                "cost_per_m": row.get('COST_PER_M') or row.get('cost', 0),
            }
        
        return options
    
    def _compile_pump_options(self) -> Dict[int, Dict]:
        """Compile pump options."""
        options = {}
        
        if not PANDAS_AVAILABLE or self.pumps is None:
            return options
        
        for idx, row in self.pumps.iterrows():
            options[idx + 1] = {
                "power": row.get('POWER') or row.get('power', 0),
                "cost": row.get('COST') or row.get('cost', 0),
                "efficiency": row.get('EFFICIENCY') or row.get('efficiency', 0.8),
            }
        
        return options
    
    def _get_initial_state(self) -> Dict[str, Any]:
        """Get initial system state."""
        n_sources = len(self.sources.get('static', [])) if PANDAS_AVAILABLE and self.sources.get('static') is not None else 50
        n_connections = len(self.connections) if PANDAS_AVAILABLE and self.connections is not None else 100
        
        # Determine which sources are initially open
        open_sources = []
        if PANDAS_AVAILABLE and self.sources.get('static') is not None:
            static_df = self.sources['static']
            for idx, row in static_df.iterrows():
                status = row.get('STATUS') or row.get('status') or row.get('INITIAL_STATUS', 0)
                if status == 1:
                    open_sources.append(idx)
        
        return {
            "n_sources": n_sources,
            "n_connections": n_connections,
            "open_sources": open_sources,
            "year": self.settings.get("start_year", 2025),
        }
    
    def _get_source_costs(self) -> Dict[str, float]:
        """Get source-related costs."""
        return {
            "groundwater_opening": 10_000_000,  # EUR
            "surface_water_opening": 50_000_000,
            "desalination_opening": 100_000_000,
            "closing_cost": 1_000_000,
        }
    
    def _get_pipe_costs(self) -> Dict[str, float]:
        """Get pipe-related costs."""
        return {
            "base_cost_per_m": 500,  # EUR/m base
            "diameter_factor": 2.0,  # Cost multiplier per diameter increase
        }
    
    def _get_pump_costs(self) -> Dict[str, float]:
        """Get pump-related costs."""
        return {
            "base_cost": 50_000,  # EUR per pump
            "power_factor": 100,  # EUR per kW
        }


def load_bwf_data(data_path: str) -> Dict[str, Any]:
    """
    Convenience function to load BWF data.
    
    Args:
        data_path: Path to water_futures_battle-data directory
        
    Returns:
        System data dictionary
    """
    loader = BWFDataLoader(data_path)
    return loader.load_all()
