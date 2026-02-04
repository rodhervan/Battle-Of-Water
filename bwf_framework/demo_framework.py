#!/usr/bin/env python3
"""
BWF Framework - Demo Interactivo
================================

Este script demuestra el funcionamiento del framework paso a paso
con una instancia pequeña del problema.

Ejecutar con:
    python demo_framework.py

O importar funciones individuales:
    from demo_framework import demo_solutions, demo_optimization
"""

import numpy as np
import sys
from pathlib import Path
from datetime import datetime

# Configurar path
sys.path.insert(0, str(Path(__file__).parent))

from core.solution import Solution
from core.scenario import Scenario, UncertaintyFactors
from core.pathway import Pathway, Action
from core.coordinator import DAPPCoordinator
from simulation.scenario_generator import ScenarioGenerator
from simulation.epanet_simulator import EPANETSimulator
from robustness.metrics import calculate_robustness_metrics
from optimization.reference_points import generate_reference_points
from utils.data_loader import BWFDataLoader


def print_header(title: str):
    """Imprime un encabezado formateado."""
    print("\n" + "=" * 60)
    print(f"  {title}")
    print("=" * 60)


def print_section(title: str):
    """Imprime una sección."""
    print(f"\n--- {title} ---")


# =============================================================================
# DEMO 1: Explorar los Datos del Problema
# =============================================================================

def demo_data():
    """Demuestra la carga y exploración de datos del problema BWF."""
    print_header("DEMO 1: Exploración de Datos del Problema")
    
    # Cargar datos reales
    data_path = Path(__file__).parent.parent / "water_futures_battle-data"
    
    if not data_path.exists():
        print(f"⚠️  Datos no encontrados en: {data_path}")
        print("    Usando datos sintéticos para la demo...")
        return _create_synthetic_data()
    
    loader = BWFDataLoader(str(data_path))
    data = loader.load_all()
    
    print_section("Resumen del Sistema")
    print(f"  📍 Fuentes de agua: {len(data['sources'])}")
    print(f"  🔗 Conexiones: {len(data['connections'])}")
    print(f"  🏘️  Municipios: {len(data.get('municipalities', {}))}")
    
    # Config puede estar bajo 'config' o 'configuration'
    config = data.get('config', data.get('configuration', {}))
    print(f"  📅 Horizonte: {config.get('start_year', 2025)} - {config.get('end_year', 2100)}")
    print(f"  💰 Presupuesto nacional: €{config.get('national_budget', 0):,.0f}")
    
    print_section("Provincias")
    provinces = list(set(s.get('province', 'N/A') for s in data['sources'].values()))
    for i, prov in enumerate(provinces[:6], 1):
        sources_in_prov = sum(1 for s in data['sources'].values() if s.get('province') == prov)
        print(f"  {i}. {prov}: {sources_in_prov} fuentes")
    if len(provinces) > 6:
        print(f"  ... y {len(provinces) - 6} provincias más")
    
    print_section("Tipos de Fuentes")
    source_types = {}
    for s in data['sources'].values():
        st = s.get('type', 'unknown')
        source_types[st] = source_types.get(st, 0) + 1
    for st, count in source_types.items():
        print(f"  • {st}: {count}")
    
    return data


def _create_synthetic_data():
    """Crea datos sintéticos para demostración."""
    return {
        "sources": {f"S{i:03d}": {"id": f"S{i:03d}", "capacity": 100 + i*10, "province": f"P{i%3}"} 
                   for i in range(10)},
        "connections": {f"C{i:03d}": {"id": f"C{i:03d}", "length": 5 + i*2} 
                       for i in range(15)},
        "municipalities": {f"M{i:03d}": {"id": f"M{i:03d}", "population": 10000 + i*5000} 
                          for i in range(12)},
        "config": {"start_year": 2025, "end_year": 2100, "national_budget": 1e9},
        "initial_state": {"open_sources": [], "installed_pipes": [], "year": 2025},
        "n_sources": 10,
        "n_connections": 15,
    }


# =============================================================================
# DEMO 2: Crear y Visualizar Soluciones
# =============================================================================

def demo_solutions():
    """Demuestra la creación y manipulación de soluciones."""
    print_header("DEMO 2: Soluciones (Masterplans)")
    
    print_section("Crear una Solución")
    
    # Crear solución
    sol = Solution(n_sources=10, n_connections=15, n_years=75, n_provinces=12)
    
    print(f"  Dimensiones de la solución:")
    print(f"    • Fuentes: {sol.n_sources}")
    print(f"    • Conexiones: {sol.n_connections}")
    print(f"    • Años: {sol.n_years}")
    print(f"    • Provincias: {sol.n_provinces}")
    
    print_section("Variables de Política")
    print(f"  • Asignación de presupuesto por provincia:")
    for i, (prov, alloc) in enumerate(zip(
        ["DR", "FL", "FR", "GE", "GR", "LI", "NB", "NH", "OV", "UT", "ZE", "ZH"],
        sol.policies.budget_allocation
    )):
        bar = "█" * int(alloc * 50)
        print(f"    {prov}: {bar} {alloc:.1%}")
    
    print(f"\n  • Incremento precio fijo: {sol.policies.fixed_price_increase:.1%}")
    print(f"  • Incremento precio variable: {sol.policies.variable_price_increase:.1%}")
    
    print_section("Variables de Infraestructura")
    print(f"  • Estado de fuentes (primeras 5): {sol.infrastructure.source_status[:5]}")
    print(f"  • Capacidad solar (primeras 3 provincias): {sol.infrastructure.solar_capacity[:3]}")
    
    print_section("Representación Vectorial")
    vector = sol.to_vector()
    print(f"  • Dimensión del vector: {len(vector)}")
    print(f"  • Primeros 10 valores: {vector[:10].round(3)}")
    
    # Crear segunda solución y comparar
    print_section("Comparación de Soluciones (Dominancia)")
    
    sol1 = Solution(n_sources=10, n_connections=15)
    sol1.fitness = np.array([1e8, 50000, 0.95, 0.04])  # debt, ghg, reliability, affordability
    
    sol2 = Solution(n_sources=10, n_connections=15)
    sol2.fitness = np.array([1.2e8, 60000, 0.90, 0.05])
    
    sol3 = Solution(n_sources=10, n_connections=15)
    sol3.fitness = np.array([0.9e8, 70000, 0.92, 0.035])
    
    print(f"\n  Objetivos (minimizar debt, ghg, afford; maximizar reliability):")
    print(f"  Sol1: debt={sol1.fitness[0]:.2e}, ghg={sol1.fitness[1]:.0f}, rel={sol1.fitness[2]:.2f}, aff={sol1.fitness[3]:.3f}")
    print(f"  Sol2: debt={sol2.fitness[0]:.2e}, ghg={sol2.fitness[1]:.0f}, rel={sol2.fitness[2]:.2f}, aff={sol2.fitness[3]:.3f}")
    print(f"  Sol3: debt={sol3.fitness[0]:.2e}, ghg={sol3.fitness[1]:.0f}, rel={sol3.fitness[2]:.2f}, aff={sol3.fitness[3]:.3f}")
    
    print(f"\n  ¿Sol1 domina a Sol2? {sol1.dominates(sol2)}")
    print(f"  ¿Sol1 domina a Sol3? {sol1.dominates(sol3)}")
    print(f"  ¿Sol3 domina a Sol1? {sol3.dominates(sol1)}")
    
    return sol1, sol2, sol3


# =============================================================================
# DEMO 3: Escenarios de Incertidumbre
# =============================================================================

def demo_scenarios():
    """Demuestra la generación y uso de escenarios de incertidumbre."""
    print_header("DEMO 3: Escenarios de Incertidumbre")
    
    print_section("Crear Escenario Manual")
    
    # Escenario optimista
    optimistic = Scenario(
        id="SCEN-OPT",
        seed=42,
        factors=UncertaintyFactors(
            population_growth={"UT": 0.005, "NH": 0.008, "ZH": 0.01},
            temperature_increase=0.02,
            precipitation_change=0.05,
            energy_price_growth=-0.01,
            inflation_rate=0.02,
            construction_delay_factor=1.0
        )
    )
    
    # Escenario pesimista
    pessimistic = Scenario(
        id="SCEN-PES",
        seed=123,
        factors=UncertaintyFactors(
            population_growth={"UT": 0.02, "NH": 0.025, "ZH": 0.03},
            temperature_increase=0.05,
            precipitation_change=-0.15,
            energy_price_growth=0.04,
            inflation_rate=0.05,
            construction_delay_factor=1.8
        )
    )
    
    print(f"  Escenario Optimista (ID: {optimistic.id}):")
    print(f"    • Crecimiento población UT: {optimistic.factors.population_growth.get('UT', 0):.1%}/año")
    print(f"    • Aumento temperatura: {optimistic.factors.temperature_increase}°C/año")
    print(f"    • Crecimiento precio energía: {optimistic.factors.energy_price_growth:.1%}/año")
    
    print(f"\n  Escenario Pesimista (ID: {pessimistic.id}):")
    print(f"    • Crecimiento población UT: {pessimistic.factors.population_growth.get('UT', 0):.1%}/año")
    print(f"    • Aumento temperatura: {pessimistic.factors.temperature_increase}°C/año")
    print(f"    • Crecimiento precio energía: {pessimistic.factors.energy_price_growth:.1%}/año")
    
    print_section("Proyecciones en el Tiempo")
    
    years = [2025, 2050, 2075, 2100]
    print(f"\n  Población en Utrecht (base: 1.5M):")
    for year in years:
        pop_opt = optimistic.get_population("UT", year)
        pop_pes = pessimistic.get_population("UT", year)
        print(f"    {year}: Optimista={pop_opt:,.0f}  Pesimista={pop_pes:,.0f}")
    
    print(f"\n  Precio energía (base: €0.20/kWh):")
    for year in years:
        price_opt = optimistic.get_energy_price(year)
        price_pes = pessimistic.get_energy_price(year)
        print(f"    {year}: Optimista=€{price_opt:.3f}  Pesimista=€{price_pes:.3f}")
    
    print_section("Generación Automática con LHS")
    
    # Generar escenarios con Latin Hypercube Sampling
    synthetic_data = _create_synthetic_data()
    generator = ScenarioGenerator(synthetic_data, {"seed": 42})
    scenarios = generator.generate(n_scenarios=5, method="LHS")
    
    print(f"  Generados {len(scenarios)} escenarios con LHS:")
    for scen in scenarios:
        growth = list(scen.factors.population_growth.values())[0] if scen.factors.population_growth else 0
        print(f"    • {scen.id}: temp={scen.factors.temperature_increase:.3f}°C/año, "
              f"energy={scen.factors.energy_price_growth:.1%}")
    
    return optimistic, pessimistic, scenarios


# =============================================================================
# DEMO 4: Evaluación de Soluciones
# =============================================================================

def demo_evaluation():
    """Demuestra la evaluación de soluciones bajo diferentes escenarios."""
    print_header("DEMO 4: Evaluación de Soluciones")
    
    # Crear datos y componentes
    data = _create_synthetic_data()
    simulator = EPANETSimulator(data, {})
    
    # Crear solución
    solution = Solution(n_sources=10, n_connections=15)
    
    # Crear escenarios
    scenarios = [
        Scenario(id=f"SCEN-{i}", seed=i*10) for i in range(5)
    ]
    
    print_section("Evaluación bajo Múltiples Escenarios")
    
    fitness_matrix = []
    print(f"\n  {'Escenario':<12} {'Deuda':>12} {'GHG':>10} {'Reliab':>8} {'Afford':>8}")
    print(f"  {'-'*50}")
    
    for scenario in scenarios:
        fitness = simulator.evaluate(solution, data["initial_state"], scenario)
        fitness_matrix.append(fitness)
        print(f"  {scenario.id:<12} €{fitness[0]:>10.2e} {fitness[1]:>10.0f} {fitness[2]:>8.2%} {fitness[3]:>8.2%}")
    
    fitness_matrix = np.array(fitness_matrix)
    
    print_section("Análisis de Robustez")
    
    metrics = calculate_robustness_metrics(fitness_matrix)
    
    obj_names = ["Deuda", "GHG", "Reliabil.", "Afford."]
    print(f"\n  {'Objetivo':<12} {'Media':>12} {'Std':>12} {'CV':>8} {'P95':>12}")
    print(f"  {'-'*56}")
    
    for i, name in enumerate(obj_names):
        print(f"  {name:<12} {metrics['mean'][i]:>12.2e} {metrics['std'][i]:>12.2e} "
              f"{metrics['cv'][i]:>8.2f} {metrics['p95'][i]:>12.2e}")
    
    print(f"\n  Interpretación:")
    print(f"  • CV (Coeficiente de Variación): Menor = más estable bajo incertidumbre")
    print(f"  • P95: El 95% de los escenarios tienen valores ≤ este valor")
    
    return fitness_matrix, metrics


# =============================================================================
# DEMO 5: Optimización Multi-Objetivo (Mini)
# =============================================================================

def demo_optimization():
    """Demuestra una mini-optimización para ver el proceso."""
    print_header("DEMO 5: Optimización Multi-Objetivo (Mini)")
    
    print_section("Configuración")
    print(f"  • Algoritmo: NSGA-III")
    print(f"  • Objetivos: 4 (Deuda, GHG, Confiabilidad, Asequibilidad)")
    print(f"  • Población: 10 individuos")
    print(f"  • Generaciones: 5")
    
    print_section("Puntos de Referencia para NSGA-III")
    
    ref_points = generate_reference_points(n_objectives=4, p=3)
    print(f"  Generados {len(ref_points)} puntos de referencia")
    print(f"  Primeros 5 puntos:")
    for i, rp in enumerate(ref_points[:5]):
        print(f"    {i+1}. [{rp[0]:.2f}, {rp[1]:.2f}, {rp[2]:.2f}, {rp[3]:.2f}]")
    
    print_section("Simulación de Evolución")
    
    # Simular evolución de la población
    np.random.seed(42)
    n_pop = 10
    n_gen = 5
    
    # Población inicial
    population = []
    for i in range(n_pop):
        sol = Solution(n_sources=10, n_connections=15)
        sol.fitness = np.array([
            np.random.uniform(0.5e8, 2e8),   # debt
            np.random.uniform(30000, 80000), # ghg
            np.random.uniform(0.85, 0.98),   # reliability
            np.random.uniform(0.03, 0.08),   # affordability
        ])
        population.append(sol)
    
    print(f"\n  Generación 0 (Inicial):")
    print(f"    Mejor deuda: €{min(s.fitness[0] for s in population):.2e}")
    print(f"    Mejor GHG: {min(s.fitness[1] for s in population):.0f} ton")
    print(f"    Mejor reliab: {max(s.fitness[2] for s in population):.2%}")
    print(f"    Mejor afford: {min(s.fitness[3] for s in population):.2%}")
    
    # Simular mejora progresiva
    for gen in range(1, n_gen + 1):
        # Simular mejora (en realidad sería crossover + mutación + selección)
        for sol in population:
            sol.fitness[0] *= np.random.uniform(0.9, 1.0)  # Mejorar deuda
            sol.fitness[1] *= np.random.uniform(0.92, 1.0) # Mejorar GHG
            sol.fitness[2] = min(0.99, sol.fitness[2] * np.random.uniform(1.0, 1.02))
            sol.fitness[3] *= np.random.uniform(0.95, 1.0)
        
        if gen == n_gen:
            print(f"\n  Generación {gen} (Final):")
            print(f"    Mejor deuda: €{min(s.fitness[0] for s in population):.2e}")
            print(f"    Mejor GHG: {min(s.fitness[1] for s in population):.0f} ton")
            print(f"    Mejor reliab: {max(s.fitness[2] for s in population):.2%}")
            print(f"    Mejor afford: {min(s.fitness[3] for s in population):.2%}")
    
    print_section("Frente de Pareto Final")
    
    # Identificar soluciones no dominadas
    pareto_front = []
    for sol in population:
        is_dominated = False
        for other in population:
            if other.dominates(sol):
                is_dominated = True
                break
        if not is_dominated:
            pareto_front.append(sol)
    
    print(f"  Soluciones no-dominadas: {len(pareto_front)}/{n_pop}")
    print(f"\n  {'#':<3} {'Deuda':>12} {'GHG':>10} {'Reliab':>8} {'Afford':>8}")
    print(f"  {'-'*44}")
    
    for i, sol in enumerate(pareto_front[:5], 1):
        print(f"  {i:<3} €{sol.fitness[0]:>10.2e} {sol.fitness[1]:>10.0f} "
              f"{sol.fitness[2]:>8.2%} {sol.fitness[3]:>8.2%}")
    
    return pareto_front


# =============================================================================
# DEMO 6: Pathways Adaptativos (DAPP)
# =============================================================================

def demo_pathways():
    """Demuestra la creación de pathways adaptativos."""
    print_header("DEMO 6: Pathways Adaptativos (DAPP)")
    
    print_section("Concepto")
    print("""
  Un Pathway representa una secuencia de acciones que se activan
  según las condiciones del sistema. Permite adaptarse a la 
  incertidumbre mediante reglas de transferencia.
    """)
    
    print_section("Crear Pathway")
    
    # Crear acciones con años de activación
    action1 = Action(
        id="ACT-001",
        type="EXPAND_GROUNDWATER",
        name="Expandir Agua Subterránea",
        earliest_year=2040,
        parameters={"capacity_increase": 50000, "province": "UT"}
    )
    
    action2 = Action(
        id="ACT-002", 
        type="INSTALL_SOLAR",
        name="Instalar Solar",
        earliest_year=2030,
        parameters={"capacity_mw": 10, "province": "ZH"}
    )
    
    action3 = Action(
        id="ACT-003",
        type="REDUCE_NRW",
        name="Reducir Pérdidas",
        earliest_year=2026,
        parameters={"target_nrw": 0.15, "province": "NH"}
    )
    
    # Crear pathway
    pathway = Pathway(
        id="PATH-001",
        name="Expansión Conservadora",
        description="Prioriza eficiencia antes de nueva infraestructura"
    )
    
    pathway.add_action(action3)
    pathway.add_action(action2)
    pathway.add_action(action1)
    
    print(f"  Pathway: {pathway.name}")
    print(f"  ID: {pathway.id}")
    print(f"  Acciones: {len(pathway.actions)}")
    
    print(f"\n  Secuencia de acciones:")
    for action in pathway.actions:
        province = action.parameters.get('province', 'N/A')
        print(f"    {action.earliest_year}: {action.name} ({province})")
    
    print_section("Reglas de Transferencia")
    
    # Agregar regla de transferencia
    from core.pathway import TransferRule
    
    rule = TransferRule(
        from_pathway="PATH-001",
        to_pathway="PATH-002",
        condition="demand_gap > 0.15",
        description="Si el déficit de demanda supera 15%, cambiar a expansión agresiva"
    )
    
    pathway.add_transfer_rule(rule)
    
    print(f"  Si {rule.condition}:")
    print(f"    → Transferir a {rule.to_pathway}")
    print(f"    Razón: {rule.description}")
    
    return pathway


# =============================================================================
# DEMO COMPLETA
# =============================================================================

def run_full_demo():
    """Ejecuta todas las demos en secuencia."""
    print("\n" + "🌊" * 30)
    print("  BWF FRAMEWORK - DEMO COMPLETA")
    print("🌊" * 30)
    
    print(f"\nEsta demo muestra el funcionamiento del framework")
    print(f"para el problema Battle of Water Futures.\n")
    
    input("Presiona Enter para comenzar...")
    
    # Demo 1: Datos
    data = demo_data()
    input("\nPresiona Enter para continuar a Demo 2...")
    
    # Demo 2: Soluciones
    solutions = demo_solutions()
    input("\nPresiona Enter para continuar a Demo 3...")
    
    # Demo 3: Escenarios
    scenarios = demo_scenarios()
    input("\nPresiona Enter para continuar a Demo 4...")
    
    # Demo 4: Evaluación
    fitness, metrics = demo_evaluation()
    input("\nPresiona Enter para continuar a Demo 5...")
    
    # Demo 5: Optimización
    pareto = demo_optimization()
    input("\nPresiona Enter para continuar a Demo 6...")
    
    # Demo 6: Pathways
    pathway = demo_pathways()
    
    print_header("¡DEMO COMPLETA!")
    print("""
  Has visto:
    1. ✅ Carga y exploración de datos
    2. ✅ Creación de soluciones (masterplans)
    3. ✅ Generación de escenarios de incertidumbre
    4. ✅ Evaluación y métricas de robustez
    5. ✅ Optimización multi-objetivo
    6. ✅ Pathways adaptativos
    
  Para ejecutar el pipeline completo:
    python main.py --data ../water_futures_battle-data
    
  Para ejecutar demos individuales:
    python -c "from demo_framework import demo_solutions; demo_solutions()"
    """)


if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1:
        demo_name = sys.argv[1]
        demos = {
            "data": demo_data,
            "solutions": demo_solutions,
            "scenarios": demo_scenarios,
            "evaluation": demo_evaluation,
            "optimization": demo_optimization,
            "pathways": demo_pathways,
        }
        if demo_name in demos:
            demos[demo_name]()
        else:
            print(f"Demo '{demo_name}' no encontrada. Opciones: {list(demos.keys())}")
    else:
        run_full_demo()
