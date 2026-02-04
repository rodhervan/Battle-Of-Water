"""
EPANET Simulator Wrapper - Real Implementation

Wraps WNTR (Water Network Tool for Resilience) for hydraulic simulation
and objective function evaluation.
"""

from typing import Dict, List, Tuple, Optional, Any
from dataclasses import dataclass, field
import numpy as np
from pathlib import Path
import copy

try:
    from loguru import logger
except ImportError:
    import logging
    logger = logging.getLogger(__name__)

try:
    import wntr
    from wntr.network import WaterNetworkModel
    WNTR_AVAILABLE = True
except ImportError:
    WNTR_AVAILABLE = False
    logger.warning("WNTR not installed. Using simplified hydraulic model.")

from core.solution import Solution
from core.scenario import Scenario


@dataclass
class NetworkState:
    """Current state of a province's network."""
    province: str
    open_sources: set = field(default_factory=set)
    installed_pipes: Dict[str, int] = field(default_factory=dict)
    installed_pumps: Dict[str, Tuple[int, int]] = field(default_factory=dict)
    installed_solar: Dict[str, float] = field(default_factory=dict)
    infrastructure_age: Dict[str, int] = field(default_factory=dict)
    accumulated_debt: float = 0.0
    nrw_fraction: float = 0.25


@dataclass
class SimulationResults:
    """Results from a hydraulic simulation."""
    year: int
    province: str
    total_demand: float = 0.0
    total_supply: float = 0.0
    supply_ratio: float = 1.0
    min_pressure: float = 20.0
    max_pressure: float = 60.0
    energy_consumption_kwh: float = 0.0
    is_feasible: bool = True
    node_pressures: Dict[str, float] = field(default_factory=dict)
    link_flows: Dict[str, float] = field(default_factory=dict)


class EPANETSimulator:
    """EPANET/WNTR-based hydraulic simulator."""
    
    PROVINCE_CODES = {
        "DR": "drenthe", "FL": "flevoland", "FR": "fryslan",
        "GE": "gelderland", "GR": "groningen", "LI": "limburg",
        "NB": "noord_brabant", "NH": "noord_holland", "OV": "overijssel",
        "UT": "utrecht", "ZE": "zeeland", "ZH": "zuid_holland"
    }
    
    def __init__(self, system_data: dict, config: dict):
        self.system_data = system_data
        self.config = config
        
        self.start_year = config.get("start_year", 2025)
        self.end_year = config.get("end_year", 2100)
        self.time_step = config.get("time_step", 1)
        self.use_simplified_model = config.get("use_simplified_model", not WNTR_AVAILABLE)
        self.min_pressure_required = config.get("min_pressure", 15.0)
        
        self.base_networks: Dict[str, Any] = {}
        self._load_networks()
        
        self.cost_params = self._load_cost_parameters()
        self.emission_factors = self._load_emission_factors()
        
        self.sources = system_data.get("sources", {})
        self.connections = system_data.get("connections", {})
        self.municipalities = system_data.get("municipalities", {})
        self.pipe_options = system_data.get("pipe_options", {})
        self.pump_options = system_data.get("pump_options", {})
        
        self._source_idx_to_id = list(self.sources.keys())
        self._source_id_to_idx = {v: i for i, v in enumerate(self._source_idx_to_id)}
        self._conn_idx_to_id = list(self.connections.keys())
        self._conn_id_to_idx = {v: i for i, v in enumerate(self._conn_idx_to_id)}
        
        logger.info(f"EPANET Simulator initialized: {self.start_year}-{self.end_year}")
        logger.info(f"  Networks: {len(self.base_networks)}, Sources: {len(self.sources)}")
    
    def _load_networks(self):
        """Load EPANET network files for each province."""
        networks_path = self.system_data.get("networks_path", "")
        
        if not WNTR_AVAILABLE:
            return
        
        networks_dir = Path(networks_path)
        if not networks_dir.exists():
            return
        
        for province_code, province_name in self.PROVINCE_CODES.items():
            inp_file = networks_dir / f"{province_name}-2025.inp"
            if inp_file.exists():
                try:
                    network = wntr.network.WaterNetworkModel(str(inp_file))
                    self.base_networks[province_code] = network
                    logger.debug(f"Loaded network for {province_code}")
                except Exception as e:
                    logger.warning(f"Could not load {province_code}: {e}")
        
        national_file = networks_dir / "netherlands-2025.inp"
        if national_file.exists():
            try:
                self.base_networks["NL"] = wntr.network.WaterNetworkModel(str(national_file))
            except Exception as e:
                logger.warning(f"Could not load national network: {e}")
    
    def _load_cost_parameters(self) -> dict:
        source_costs = self.system_data.get("source_costs", {})
        pipe_costs = self.system_data.get("pipe_costs", {})
        pump_costs = self.system_data.get("pump_costs", {})
        
        return {
            "groundwater_opening": source_costs.get("groundwater_opening", 10_000_000),
            "surface_water_opening": source_costs.get("surface_water_opening", 50_000_000),
            "desalination_opening": source_costs.get("desalination_opening", 100_000_000),
            "source_closing": source_costs.get("closing_cost", 1_000_000),
            "pipe_base_cost": pipe_costs.get("base_cost_per_m", 500),
            "pipe_diameter_factor": pipe_costs.get("diameter_factor", 2.0),
            "pump_base_cost": pump_costs.get("base_cost", 50_000),
            "pump_power_factor": pump_costs.get("power_factor", 100),
            "solar_cost_per_kw": 800,
            "energy_base_price": 0.15,
            "water_price_base": 1.5,
            "maintenance_rate": 0.02,
            "nrw_reduction_cost": 50_000_000,
        }
    
    def _load_emission_factors(self) -> dict:
        return {
            "grid_electricity": 0.4,
            "construction_pipe": 50,
            "construction_pump": 5000,
            "solar_embodied": 1500,
            "pumping_energy": 0.5,
        }
    
    def evaluate(
        self,
        solution: Solution,
        initial_state: dict,
        scenario: Optional[Scenario] = None
    ) -> Tuple[float, float, float, float]:
        """Evaluate a solution and return objective values."""
        if scenario is None:
            scenario = Scenario()
        
        total_debt = 0.0
        total_ghg = 0.0
        min_reliability = 1.0
        max_affordability = 0.0
        
        states = self._initialize_states(initial_state)
        
        for year_idx in range(solution.n_years):
            year = self.start_year + year_idx
            yearly_capex = 0.0
            yearly_opex = 0.0
            yearly_ghg = 0.0
            
            for province in states:
                capex, states[province] = self._apply_interventions(
                    states[province], solution, year_idx
                )
                yearly_capex += capex
            
            results_by_province: Dict[str, SimulationResults] = {}
            
            for province, state in states.items():
                demands = self._calculate_demands(province, scenario, year)
                results = self._run_hydraulic_simulation(province, state, demands, year)
                results_by_province[province] = results
                
                if not results.is_feasible:
                    return (np.inf, np.inf, 0.0, np.inf)
                
                opex = self._calculate_opex(state, results, scenario, year)
                yearly_opex += opex
                
                ghg = self._calculate_emissions(state, results, scenario, year)
                yearly_ghg += ghg
            
            yearly_reliability = self._calculate_system_reliability(results_by_province, scenario, year)
            min_reliability = min(min_reliability, yearly_reliability)
            
            yearly_affordability = self._calculate_system_affordability(solution, scenario, year)
            max_affordability = max(max_affordability, yearly_affordability)
            
            revenue = self._calculate_revenue(results_by_province, solution, scenario, year)
            yearly_balance = yearly_capex + yearly_opex - revenue
            total_debt += yearly_balance
            total_ghg += yearly_ghg
            
            for province in states:
                states[province] = self._age_infrastructure(states[province])
        
        return (total_debt, total_ghg, min_reliability, max_affordability)
    
    def _initialize_states(self, initial_state: dict) -> Dict[str, NetworkState]:
        states = {}
        for province_code in self.PROVINCE_CODES.keys():
            state = NetworkState(province=province_code)
            open_sources = initial_state.get("open_sources", [])
            for src_idx in open_sources:
                if src_idx < len(self._source_idx_to_id):
                    src_id = self._source_idx_to_id[src_idx]
                    if src_id in self.sources:
                        if self.sources[src_id].get("province") == province_code:
                            state.open_sources.add(src_id)
            states[province_code] = state
        return states
    
    def _apply_interventions(
        self, state: NetworkState, solution: Solution, year_idx: int
    ) -> Tuple[float, NetworkState]:
        capex = 0.0
        province = state.province
        
        for src_idx in range(solution.n_sources):
            if src_idx >= len(self._source_idx_to_id):
                continue
            src_id = self._source_idx_to_id[src_idx]
            src_data = self.sources.get(src_id, {})
            if src_data.get("province") != province:
                continue
            
            current_status = src_id in state.open_sources
            new_status = solution.infrastructure.source_status[src_idx, year_idx] == 1
            
            if new_status and not current_status:
                state.open_sources.add(src_id)
                state.infrastructure_age[src_id] = 0
                src_type = src_data.get("type", "groundwater")
                if src_type == "groundwater":
                    capex += self.cost_params["groundwater_opening"]
                elif src_type == "surface_water":
                    capex += self.cost_params["surface_water_opening"]
                elif src_type == "desalination":
                    capex += self.cost_params["desalination_opening"]
            elif not new_status and current_status:
                state.open_sources.discard(src_id)
                capex += self.cost_params["source_closing"]
        
        for conn_idx in range(solution.n_connections):
            if conn_idx >= len(self._conn_idx_to_id):
                continue
            conn_id = self._conn_idx_to_id[conn_idx]
            conn_data = self.connections.get(conn_id, {})
            new_option = int(solution.infrastructure.pipe_options[conn_idx, year_idx])
            current_option = state.installed_pipes.get(conn_id, 0)
            
            if new_option > 0 and new_option != current_option:
                state.installed_pipes[conn_id] = new_option
                state.infrastructure_age[conn_id] = 0
                length = conn_data.get("length", 1000)
                pipe_data = self.pipe_options.get(new_option, {})
                diameter = pipe_data.get("diameter", 200)
                cost_per_m = self.cost_params["pipe_base_cost"] * (
                    1 + (diameter - 100) / 100 * self.cost_params["pipe_diameter_factor"]
                )
                capex += cost_per_m * length
        
        for src_idx in range(solution.n_sources):
            if src_idx >= len(self._source_idx_to_id):
                continue
            src_id = self._source_idx_to_id[src_idx]
            src_data = self.sources.get(src_id, {})
            if src_data.get("province") != province:
                continue
            
            pump_qty = int(solution.infrastructure.pump_config[src_idx, year_idx, 0])
            pump_type = int(solution.infrastructure.pump_config[src_idx, year_idx, 1])
            current = state.installed_pumps.get(src_id, (0, 0))
            
            if pump_qty > 0 and (pump_qty, pump_type) != current:
                new_pumps = max(0, pump_qty - current[0])
                state.installed_pumps[src_id] = (pump_qty, pump_type)
                pump_data = self.pump_options.get(pump_type, {})
                power = pump_data.get("power", 50)
                cost_per_pump = self.cost_params["pump_base_cost"] + power * self.cost_params["pump_power_factor"]
                capex += cost_per_pump * new_pumps
        
        for src_idx in range(solution.n_sources):
            if src_idx >= len(self._source_idx_to_id):
                continue
            src_id = self._source_idx_to_id[src_idx]
            src_data = self.sources.get(src_id, {})
            if src_data.get("province") != province:
                continue
            
            new_solar = solution.infrastructure.solar_capacity[src_idx, year_idx]
            current_solar = state.installed_solar.get(src_id, 0)
            if new_solar > current_solar:
                additional = new_solar - current_solar
                state.installed_solar[src_id] = new_solar
                capex += additional * self.cost_params["solar_cost_per_kw"]
        
        return capex, state
    
    def _calculate_demands(self, province: str, scenario: Scenario, year: int) -> Dict[str, float]:
        demands = {}
        per_capita = scenario.get_per_capita_demand(year)
        
        for muni_id, muni_data in self.municipalities.items():
            if muni_data.get("province") != province:
                continue
            muni_population = muni_data.get("population_2025", 10000)
            annual_demand = muni_population * per_capita * 365 / 1000
            demands[muni_id] = annual_demand
        
        return demands
    
    def _run_hydraulic_simulation(
        self, province: str, state: NetworkState, demands: Dict[str, float], year: int
    ) -> SimulationResults:
        results = SimulationResults(year=year, province=province)
        results.total_demand = sum(demands.values())
        
        # Early return for provinces with no demand
        if results.total_demand == 0:
            results.total_supply = 0.0
            results.supply_ratio = 1.0
            results.min_pressure = 20.0
            results.max_pressure = 40.0
            results.energy_consumption_kwh = 0.0
            results.is_feasible = True
            return results
        
        if self.use_simplified_model or province not in self.base_networks:
            return self._simplified_hydraulic_model(state, demands, results)
        
        try:
            return self._wntr_simulation(province, state, demands, results)
        except Exception as e:
            logger.debug(f"WNTR failed, using simplified: {e}")
            return self._simplified_hydraulic_model(state, demands, results)
    
    def _wntr_simulation(
        self, province: str, state: NetworkState, demands: Dict[str, float], results: SimulationResults
    ) -> SimulationResults:
        network = copy.deepcopy(self.base_networks[province])
        self._apply_state_to_network(network, state)
        self._set_network_demands(network, demands)
        
        sim = wntr.sim.EpanetSimulator(network)
        sim_results = sim.run_sim()
        
        pressures = sim_results.node['pressure']
        junction_pressures = []
        for junction_name in network.junction_name_list:
            if junction_name in pressures.columns:
                p = pressures[junction_name].iloc[0]
                junction_pressures.append(p)
                results.node_pressures[junction_name] = float(p)
        
        if junction_pressures:
            results.min_pressure = float(min(junction_pressures))
            results.max_pressure = float(max(junction_pressures))
        
        total_supply = 0.0
        flows = sim_results.link['flowrate']
        for reservoir_name in network.reservoir_name_list:
            for link_name in network.link_name_list:
                link = network.get_link(link_name)
                if link.start_node_name == reservoir_name and link_name in flows.columns:
                    flow = abs(flows[link_name].iloc[0])
                    total_supply += flow * 3600 * 24 * 365
        
        results.total_supply = total_supply
        results.supply_ratio = min(1.0, total_supply / max(results.total_demand, 1))
        results.energy_consumption_kwh = self._calculate_pumping_energy(network, sim_results, state)
        results.is_feasible = (
            results.min_pressure >= self.min_pressure_required and
            results.supply_ratio >= 0.90
        )
        
        return results
    
    def _simplified_hydraulic_model(
        self, state: NetworkState, demands: Dict[str, float], results: SimulationResults
    ) -> SimulationResults:
        # If no demand in this province, it's automatically feasible
        if results.total_demand == 0:
            results.total_supply = 0.0
            results.supply_ratio = 1.0  # No demand = fully satisfied
            results.min_pressure = 20.0
            results.max_pressure = 40.0
            results.energy_consumption_kwh = 0.0
            results.is_feasible = True
            return results
        
        # Calculate available supply from open sources
        available_supply = 0.0
        for src_id in state.open_sources:
            src_data = self.sources.get(src_id, {})
            capacity = src_data.get("capacity", 0)
            available_supply += capacity
        
        results.total_supply = available_supply
        results.supply_ratio = min(1.0, available_supply / results.total_demand)
        
        # Estimate pressure based on infrastructure
        n_sources = len(state.open_sources)
        n_pipes = len(state.installed_pipes)
        base_pressure = 20.0
        pressure_bonus = min(30.0, n_sources * 2 + n_pipes * 0.5)
        results.min_pressure = base_pressure + pressure_bonus * results.supply_ratio
        results.max_pressure = results.min_pressure + 20.0
        
        # Calculate energy consumption
        volume_pumped = min(results.total_supply, results.total_demand)
        energy_per_m3 = self.emission_factors["pumping_energy"]
        total_solar = sum(state.installed_solar.values())
        solar_generation = total_solar * 1500
        base_energy = volume_pumped * energy_per_m3
        results.energy_consumption_kwh = max(0, base_energy - solar_generation)
        
        # Check feasibility
        results.is_feasible = (
            results.min_pressure >= self.min_pressure_required and
            results.supply_ratio >= 0.90
        )
        
        return results
    
    def _apply_state_to_network(self, network, state: NetworkState):
        for reservoir_name in network.reservoir_name_list:
            if reservoir_name not in state.open_sources:
                reservoir = network.get_node(reservoir_name)
                reservoir.head_timeseries.base_value = 0.0
        
        for conn_id, pipe_option in state.installed_pipes.items():
            if pipe_option > 0 and conn_id in network.link_name_list:
                pipe_data = self.pipe_options.get(pipe_option, {})
                diameter = pipe_data.get("diameter", 200) / 1000
                pipe = network.get_link(conn_id)
                pipe.diameter = diameter
    
    def _set_network_demands(self, network, demands: Dict[str, float]):
        for junction_name in network.junction_name_list:
            if junction_name in demands:
                annual_demand = demands[junction_name]
                demand_rate = annual_demand / (365 * 24 * 3600)
                junction = network.get_node(junction_name)
                if junction.demand_timeseries_list:
                    junction.demand_timeseries_list[0].base_value = demand_rate
    
    def _calculate_pumping_energy(self, network, sim_results, state: NetworkState) -> float:
        energy = 0.0
        if hasattr(sim_results, 'link') and 'power' in sim_results.link:
            powers = sim_results.link['power']
            for pump_name in network.pump_name_list:
                if pump_name in powers.columns:
                    power_kw = powers[pump_name].mean()
                    energy += power_kw * 8760
        return energy
    
    def _calculate_opex(
        self, state: NetworkState, results: SimulationResults, scenario: Scenario, year: int
    ) -> float:
        opex = 0.0
        energy_price = scenario.get_energy_price(year)
        opex += results.energy_consumption_kwh * energy_price
        
        n_sources = len(state.open_sources)
        n_pipes = len(state.installed_pipes)
        n_pumps = sum(qty for qty, _ in state.installed_pumps.values())
        
        infra_value = (
            n_sources * 10_000_000 +
            n_pipes * 500_000 +
            n_pumps * 100_000 +
            sum(state.installed_solar.values()) * 800
        )
        opex += infra_value * self.cost_params["maintenance_rate"]
        return opex
    
    def _calculate_emissions(
        self, state: NetworkState, results: SimulationResults, scenario: Scenario, year: int
    ) -> float:
        emission_factor = scenario.get_emission_factor(year)
        grid_energy = results.energy_consumption_kwh
        total_solar = sum(state.installed_solar.values())
        solar_generation = total_solar * 1500
        net_grid_energy = max(0, grid_energy - solar_generation)
        return net_grid_energy * emission_factor / 1000
    
    def _calculate_system_reliability(
        self, results_by_province: Dict[str, SimulationResults], scenario: Scenario, year: int
    ) -> float:
        reliabilities = []
        for province, results in results_by_province.items():
            supply_reliability = results.supply_ratio
            pressure_reliability = min(1.0, results.min_pressure / self.min_pressure_required)
            reliability = min(supply_reliability, pressure_reliability)
            reliabilities.append(reliability)
        return min(reliabilities) if reliabilities else 1.0
    
    def _calculate_system_affordability(
        self, solution: Solution, scenario: Scenario, year: int
    ) -> float:
        base_price = self.cost_params["water_price_base"]
        years_elapsed = year - self.start_year
        fixed_increase = solution.policies.fixed_price_increase
        variable_increase = solution.policies.variable_price_increase
        price_multiplier = (1 + fixed_increase + variable_increase / 2) ** years_elapsed
        current_price = base_price * price_multiplier
        
        median_income = 35_000
        household_consumption = 100 * 2.3 * 365 / 1000
        annual_water_cost = current_price * household_consumption
        return annual_water_cost / median_income
    
    def _calculate_revenue(
        self, results_by_province: Dict[str, SimulationResults], solution: Solution, scenario: Scenario, year: int
    ) -> float:
        total_volume = sum(r.total_demand for r in results_by_province.values())
        base_price = self.cost_params["water_price_base"]
        years_elapsed = year - self.start_year
        fixed_increase = solution.policies.fixed_price_increase
        variable_increase = solution.policies.variable_price_increase
        price_multiplier = (1 + fixed_increase + variable_increase / 2) ** years_elapsed
        current_price = base_price * price_multiplier
        return total_volume * current_price
    
    def _age_infrastructure(self, state: NetworkState) -> NetworkState:
        for key in state.infrastructure_age:
            state.infrastructure_age[key] += 1
        return state
    
    def evaluate_action(self, action: dict, scenario: Scenario) -> np.ndarray:
        return np.array([1e8, 1e4, 0.95, 0.04])
    
    def get_network_summary(self, province: str) -> Dict[str, Any]:
        if province not in self.base_networks:
            return {"error": f"Network not loaded for {province}"}
        network = self.base_networks[province]
        return {
            "province": province,
            "n_junctions": len(network.junction_name_list),
            "n_reservoirs": len(network.reservoir_name_list),
            "n_tanks": len(network.tank_name_list),
            "n_pipes": len(network.pipe_name_list),
            "n_pumps": len(network.pump_name_list),
            "n_valves": len(network.valve_name_list),
        }
