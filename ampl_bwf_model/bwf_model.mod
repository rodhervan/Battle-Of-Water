########################################################################
# BATTLE OF WATER FUTURES (BWF) - MODELO AMPL
########################################################################
# Modelo matemático de optimización estocástica multi-objetivo multi-etapa
# para planificación de sistemas de distribución de agua bajo incertidumbre
#
# Universidad de los Andes - Departamento de Ingeniería Industrial
# Enero 2026
########################################################################

########################################################################
# CONJUNTOS FUNDAMENTALES
########################################################################

# Horizonte temporal
set YEARS ordered;                    # Años de planificación (ej. 2025-2100)
set STAGES ordered;                   # Etapas de decisión (1, 2, 3)
set PERIODS within YEARS;             # Periodos representativos por año
set HOURS := 1..24;                   # Horas del día

# Geografía y entidades organizacionales
set PROVINCES;                        # Provincias (empresas de agua)
set MUNICIPALITIES;                   # Municipios (nodos de demanda)
set MUN_IN_PROV{PROVINCES} within MUNICIPALITIES;  # Municipios por provincia

# Infraestructura física
set SOURCES;                          # Fuentes de agua
set SOURCE_TYPES := {'GW', 'SW', 'DE'};  # Tipos: Groundwater, Surface Water, Desalination
set SOURCES_BY_TYPE{SOURCE_TYPES} within SOURCES;
set SOURCES_IN_PROV{PROVINCES} within SOURCES;

set CONNECTIONS;                      # Conexiones posibles (arcos)
set NODES := SOURCES union MUNICIPALITIES;  # Todos los nodos de la red

# Opciones de diseño
set PIPE_OPTIONS;                     # Opciones de tuberías disponibles
set PUMP_OPTIONS;                     # Opciones de bombas disponibles

# Escenarios de incertidumbre
set SCENARIOS;                        # Escenarios estocásticos
param prob_scenario{SCENARIOS} >= 0, <= 1;  # Probabilidad de cada escenario
check: sum{s in SCENARIOS} prob_scenario[s] = 1;  # Verificación

########################################################################
# PARÁMETROS DE LA RED FÍSICA
########################################################################

# Topología de la red
param conn_from{CONNECTIONS} symbolic in NODES;     # Nodo origen
param conn_to{CONNECTIONS} symbolic in NODES;       # Nodo destino
param conn_length{CONNECTIONS} >= 0;                # Longitud [m]
param conn_exists_initial{CONNECTIONS} binary;      # Conexión existente al inicio

# Ubicación geográfica
param node_elevation{NODES} >= -10;                 # Elevación [m]
param node_latitude{NODES};                         # Latitud
param node_longitude{NODES};                        # Longitud

########################################################################
# PARÁMETROS DE OPCIONES DE INFRAESTRUCTURA
########################################################################

# Opciones de tuberías
param pipe_diameter{PIPE_OPTIONS} >= 0;             # Diámetro interno [mm]
param pipe_roughness{PIPE_OPTIONS} >= 0;            # Coeficiente rugosidad Hazen-Williams
param pipe_cost_per_m{PIPE_OPTIONS} >= 0;           # Costo unitario [€/m]
param pipe_lifetime{PIPE_OPTIONS} >= 0;             # Vida útil [años]
param pipe_carbon_per_m{PIPE_OPTIONS} >= 0;         # Emisiones carbono embebidas [kgCO2/m]

# Opciones de bombas
param pump_flow_nominal{PUMP_OPTIONS} >= 0;         # Caudal nominal [m³/h]
param pump_head_nominal{PUMP_OPTIONS} >= 0;         # Altura nominal [m]
param pump_efficiency{PUMP_OPTIONS} >= 0, <= 1;     # Eficiencia [-]
param pump_cost{PUMP_OPTIONS} >= 0;                 # Costo unitario [€]
param pump_lifetime{PUMP_OPTIONS} >= 0;             # Vida útil [años]

########################################################################
# PARÁMETROS DE DEMANDA DE AGUA
########################################################################

# Demanda por municipio (estocástica)
param demand_baseline{MUNICIPALITIES, YEARS} >= 0;  # Demanda base [m³/día]
param demand_hourly_profile{MUNICIPALITIES, HOURS} >= 0;  # Perfil horario normalizado
param demand_scenario_factor{SCENARIOS, MUNICIPALITIES, YEARS} >= 0;  # Factor de escenario

# Parámetros NRW (Non-Revenue Water)
param nrw_rate_initial{MUNICIPALITIES} >= 0, <= 2;  # Tasa NRW inicial [fracción]
param nrw_reduction_cost{MUNICIPALITIES} >= 0;      # Costo reducción NRW [€/(m³/día)]
param idn_age_initial{MUNICIPALITIES} >= 0;         # Edad inicial red interna [años]

########################################################################
# PARÁMETROS DE FUENTES DE AGUA
########################################################################

# Capacidad y disponibilidad
param source_capacity_initial{SOURCES} >= 0;        # Capacidad inicial [m³/año]
param source_capacity_max{SOURCES} >= 0;            # Capacidad máxima posible [m³/año]
param source_availability{SCENARIOS, SOURCES, YEARS, PERIODS} >= 0, <= 1;  # Factor disponibilidad

# Costos de fuentes
param source_capex_per_m3{SOURCES} >= 0;            # CAPEX específico [€/(m³/año)]
param source_opex_fixed{SOURCES, YEARS} >= 0;       # OPEX fijo [€/año]
param source_opex_var_energy{SOURCES} >= 0;         # OPEX variable energía [€/m³]
param source_opex_var_other{SOURCES} >= 0;          # OPEX variable no-energía [€/m³]

# Permisos y restricciones (agua subterránea)
param source_permit{s in SOURCES: s in SOURCES_BY_TYPE['GW']} >= 0;  # Permiso extracción [m³/año]
param source_penalty_over{SOURCES} >= 0;            # Multa sobreextracción [€/m³]

########################################################################
# PARÁMETROS ECONÓMICOS Y ENERGÉTICOS
########################################################################

# Sistema económico
param discount_rate >= 0, <= 1;                     # Tasa de descuento
param inflation_rate{YEARS} >= -0.1, <= 0.5;        # Tasa de inflación
param bond_interest_rate >= 0, <= 0.2;              # Tasa de interés bonos
param national_budget{YEARS} >= 0;                  # Presupuesto nacional [€]

# Sistema energético
param elec_price{SCENARIOS, YEARS, HOURS} >= 0;     # Precio electricidad [€/kWh]
param elec_carbon_factor{SCENARIOS, YEARS} >= 0;    # Factor emisiones red [kgCO2/kWh]
param solar_cost{YEARS} >= 0;                       # Costo paneles solares [€/kW]
param solar_irradiance{YEARS, PERIODS, HOURS} >= 0; # Irradiancia solar [kW/m²]

# Tarifas de agua
param water_price_fixed_init{PROVINCES} >= 0;       # Tarifa fija inicial [€/conexión/año]
param water_price_var_init{PROVINCES} >= 0;         # Tarifa variable inicial [€/m³]

# Datos demográficos y sociales
param population{SCENARIOS, MUNICIPALITIES, YEARS} >= 0;  # Población
param connections{SCENARIOS, MUNICIPALITIES, YEARS} >= 0;  # Número de conexiones
param income_p20{SCENARIOS, PROVINCES, YEARS} >= 0;       # Ingreso percentil 20 [€/año]

########################################################################
# PARÁMETROS HIDRÁULICOS
########################################################################

# Constantes físicas
param gravity := 9.81;                              # Aceleración gravedad [m/s²]
param water_density := 1000;                        # Densidad agua [kg/m³]
param min_pressure := 30;                           # Presión mínima servicio [m]
param max_pressure := 100;                          # Presión máxima permitida [m]

# Parámetros para ecuación de Hazen-Williams
param hw_constant := 1.852;                         # Exponente Hazen-Williams

########################################################################
# VARIABLES DE DECISIÓN
########################################################################

# === POLÍTICAS (Variables estratégicas que persisten en el tiempo) ===

# Asignación del presupuesto nacional
var budget_allocation{PROVINCES, YEARS} >= 0, <= 1;  # Fracción del presupuesto
subject to budget_allocation_sum{y in YEARS}:
    sum{p in PROVINCES} budget_allocation[p, y] = 1;

# Política de precios del agua
var water_price_fixed{PROVINCES, YEARS} >= 0;       # Tarifa fija [€/conexión/año]
var water_price_var{PROVINCES, YEARS} >= 0;         # Tarifa variable [€/m³]

# Presupuesto para reducción de NRW
var nrw_budget{PROVINCES, YEARS} >= 0;              # Presupuesto anual NRW [€]

# === INTERVENCIONES (Decisiones de infraestructura) ===

# Fuentes de agua
var source_open{SOURCES, YEARS} binary;             # Abrir fuente en año y
var source_close{SOURCES, YEARS} binary;            # Cerrar fuente en año y
var source_capacity{SOURCES, YEARS} >= 0;           # Capacidad instalada [m³/año]
var source_operational{SOURCES, YEARS} binary;      # Fuente operacional

# Tuberías
var pipe_install{CONNECTIONS, PIPE_OPTIONS, YEARS} binary;  # Instalar tubería
var pipe_active{CONNECTIONS, PIPE_OPTIONS, YEARS} binary;   # Tubería activa
var pipe_age{CONNECTIONS, YEARS} >= 0;              # Edad de la tubería [años]

# Bombas
var pump_install{SOURCES, PUMP_OPTIONS, YEARS} binary;  # Instalar bombas
var pump_count{SOURCES, PUMP_OPTIONS, YEARS} integer >= 0;  # Número de bombas
var pump_active{SOURCES, PUMP_OPTIONS, YEARS} binary;       # Bombas activas

# Paneles solares
var solar_capacity{SOURCES, YEARS} >= 0;            # Capacidad solar instalada [kW]

# === VARIABLES DE OPERACIÓN HIDRÁULICA ===

# Flujos en la red (por escenario, periodo y hora)
var flow{SCENARIOS, CONNECTIONS, YEARS, PERIODS, HOURS} >= 0;  # Caudal [m³/h]
var flow_direction{SCENARIOS, CONNECTIONS, YEARS, PERIODS, HOURS} binary;  # Dirección flujo

# Producción de fuentes
var production{SCENARIOS, SOURCES, YEARS, PERIODS, HOURS} >= 0;  # Producción [m³/h]

# Presiones en nodos
var pressure{SCENARIOS, NODES, YEARS, PERIODS, HOURS} >= 0;  # Presión [m]

# Demanda satisfecha
var demand_met{SCENARIOS, MUNICIPALITIES, YEARS, PERIODS, HOURS} >= 0;  # Demanda atendida [m³/h]
var demand_unmet{SCENARIOS, MUNICIPALITIES, YEARS, PERIODS, HOURS} >= 0;  # Demanda no atendida [m³/h]

# Demanda NRW
var nrw_demand{SCENARIOS, MUNICIPALITIES, YEARS, PERIODS} >= 0;  # Demanda NRW [m³/h]
var nrw_rate{MUNICIPALITIES, YEARS} >= 0, <= 2;     # Tasa NRW dinámica

# === VARIABLES ENERGÉTICAS ===

# Energía de bombeo
var pump_energy{SCENARIOS, SOURCES, YEARS, PERIODS, HOURS} >= 0;  # Energía bombas [kWh]
var solar_generation{SCENARIOS, SOURCES, YEARS, PERIODS, HOURS} >= 0;  # Generación solar [kWh]
var grid_energy{SCENARIOS, SOURCES, YEARS, PERIODS, HOURS} >= 0;  # Energía de red [kWh]

# === VARIABLES FINANCIERAS ===

# Balance financiero por provincia
var balance{SCENARIOS, PROVINCES, YEARS} >= -1e9;   # Balance financiero [€]
var debt{SCENARIOS, PROVINCES, YEARS} >= 0;         # Deuda acumulada [€]
var revenue{SCENARIOS, PROVINCES, YEARS} >= 0;      # Ingresos [€]

# Costos
var capex{SCENARIOS, PROVINCES, YEARS} >= 0;        # CAPEX total [€]
var opex{SCENARIOS, PROVINCES, YEARS} >= 0;         # OPEX total [€]
var interest_payment{SCENARIOS, PROVINCES, YEARS} >= 0;  # Pago de intereses [€]

# === VARIABLES DE EMISIONES ===

var ghg_embedded{SCENARIOS, PROVINCES, YEARS} >= 0;  # Emisiones embebidas [kgCO2]
var ghg_operational{SCENARIOS, PROVINCES, YEARS} >= 0;  # Emisiones operacionales [kgCO2]

# === VARIABLES AUXILIARES ===

var reliability{SCENARIOS, MUNICIPALITIES, YEARS} >= 0, <= 1;  # Confiabilidad
var affordability{SCENARIOS, PROVINCES, YEARS} >= 0;  # Asequibilidad

########################################################################
# RESTRICCIONES DEL MODELO
########################################################################

# ======================================================================
# 1. LÓGICA DE FUENTES DE AGUA
# ======================================================================

# Una fuente no puede abrir y cerrar en el mismo año
subject to source_not_open_and_close{s in SOURCES, y in YEARS}:
    source_open[s, y] + source_close[s, y] <= 1;

# Una fuente está operacional si fue abierta y no ha sido cerrada
subject to source_operational_logic{s in SOURCES, y in YEARS: ord(y) > 1}:
    source_operational[s, y] =
        source_operational[s, prev(y)] + source_open[s, y] - source_close[s, y];

# Capacidad solo puede existir si la fuente está operacional
subject to source_capacity_if_operational{s in SOURCES, y in YEARS}:
    source_capacity[s, y] <= source_capacity_max[s] * source_operational[s, y];

# Capacidad inicial
subject to source_capacity_initial_set{s in SOURCES, y in YEARS: ord(y) = 1}:
    source_capacity[s, y] >= source_capacity_initial[s];

# Capacidad no decrece (no se puede reducir una vez instalada)
subject to source_capacity_monotonic{s in SOURCES, y in YEARS: ord(y) > 1}:
    source_capacity[s, y] >= source_capacity[s, prev(y)];

# Límite de extracción para agua subterránea
subject to groundwater_permit_limit{sc in SCENARIOS, s in SOURCES_BY_TYPE['GW'],
                                     y in YEARS}:
    sum{p in PERIODS, h in HOURS} production[sc, s, y, p, h]
        <= source_permit[s] * 1.3 / card(PERIODS);  # Factor de periodicidad

# ======================================================================
# 2. LÓGICA DE TUBERÍAS
# ======================================================================

# Solo una opción de tubería por conexión
subject to pipe_one_option{c in CONNECTIONS, y in YEARS}:
    sum{po in PIPE_OPTIONS} pipe_active[c, po, y] <= 1;

# Si se instala una tubería, queda activa
subject to pipe_installation_logic{c in CONNECTIONS, po in PIPE_OPTIONS,
                                    y in YEARS: ord(y) > 1}:
    pipe_active[c, po, y] >= pipe_active[c, po, prev(y)] + pipe_install[c, po, y];

# Edad de tubería incrementa si está activa
subject to pipe_aging{c in CONNECTIONS, y in YEARS: ord(y) > 1}:
    pipe_age[c, y] >= pipe_age[c, prev(y)] +
        sum{po in PIPE_OPTIONS} pipe_active[c, po, y];

# ======================================================================
# 3. BALANCE DE MASA EN NODOS
# ======================================================================

# Balance en nodos fuente (producción = salida)
subject to mass_balance_sources{sc in SCENARIOS, s in SOURCES, y in YEARS,
                                 p in PERIODS, h in HOURS}:
    production[sc, s, y, p, h] =
        sum{c in CONNECTIONS: conn_from[c] = s} flow[sc, c, y, p, h] -
        sum{c in CONNECTIONS: conn_to[c] = s} flow[sc, c, y, p, h];

# Balance en nodos municipio (entrada = demanda)
subject to mass_balance_municipalities{sc in SCENARIOS, m in MUNICIPALITIES,
                                        y in YEARS, p in PERIODS, h in HOURS}:
    sum{c in CONNECTIONS: conn_to[c] = m} flow[sc, c, y, p, h] -
    sum{c in CONNECTIONS: conn_from[c] = m} flow[sc, c, y, p, h] =
        demand_met[sc, m, y, p, h] + nrw_demand[sc, m, y, p];

# ======================================================================
# 4. DEMANDA DE AGUA Y CONFIABILIDAD
# ======================================================================

# Demanda total = demanda base * factor de escenario * perfil horario
param total_demand{sc in SCENARIOS, m in MUNICIPALITIES, y in YEARS,
                   p in PERIODS, h in HOURS} :=
    demand_baseline[m, y] * demand_scenario_factor[sc, m, y] *
    demand_hourly_profile[m, h] / 24;

# Demanda satisfecha + no satisfecha = demanda total
subject to demand_satisfaction{sc in SCENARIOS, m in MUNICIPALITIES,
                               y in YEARS, p in PERIODS, h in HOURS}:
    demand_met[sc, m, y, p, h] + demand_unmet[sc, m, y, p, h] =
        total_demand[sc, m, y, p, h];

# Cálculo de confiabilidad
subject to reliability_calc{sc in SCENARIOS, m in MUNICIPALITIES, y in YEARS}:
    reliability[sc, m, y] = 1 -
        (sum{p in PERIODS, h in HOURS} demand_unmet[sc, m, y, p, h]) /
        (sum{p in PERIODS, h in HOURS} total_demand[sc, m, y, p, h] + 1e-6);

# ======================================================================
# 5. MODELO NRW (Non-Revenue Water)
# ======================================================================

# Evolución de la tasa de NRW con inversión
subject to nrw_rate_evolution{m in MUNICIPALITIES, y in YEARS: ord(y) > 1}:
    nrw_rate[m, y] <= nrw_rate[m, prev(y)] -
        0.05 * (sum{pr in PROVINCES: m in MUN_IN_PROV[pr]}
                nrw_budget[pr, y] / (card(MUN_IN_PROV[pr]) * 1e6));

# Tasa inicial NRW
subject to nrw_rate_initial_set{m in MUNICIPALITIES, y in YEARS: ord(y) = 1}:
    nrw_rate[m, y] = nrw_rate_initial[m];

# Demanda NRW proporcional a la demanda facturable
subject to nrw_demand_calc{sc in SCENARIOS, m in MUNICIPALITIES,
                           y in YEARS, p in PERIODS}:
    nrw_demand[sc, m, y, p] =
        nrw_rate[m, y] * (sum{h in HOURS} demand_met[sc, m, y, p, h]);

# ======================================================================
# 6. ECUACIONES HIDRÁULICAS (Hazen-Williams Simplificado)
# ======================================================================

# Pérdida de carga en tubería (aproximación linealizada)
subject to headloss_pipe{sc in SCENARIOS, c in CONNECTIONS, y in YEARS,
                         p in PERIODS, h in HOURS}:
    pressure[sc, conn_from[c], y, p, h] - pressure[sc, conn_to[c], y, p, h] >=
        (node_elevation[conn_from[c]] - node_elevation[conn_to[c]]) +
        0.001 * conn_length[c] * (flow[sc, c, y, p, h])^1.852 *
        sum{po in PIPE_OPTIONS} (
            pipe_active[c, po, y] / (pipe_roughness[po]^1.852 *
                                     (pipe_diameter[po]/1000)^4.87)
        );

# Presión mínima en nodos municipio
subject to min_pressure_municipality{sc in SCENARIOS, m in MUNICIPALITIES,
                                      y in YEARS, p in PERIODS, h in HOURS}:
    pressure[sc, m, y, p, h] >= min_pressure;

# Presión máxima en todos los nodos
subject to max_pressure_all{sc in SCENARIOS, n in NODES, y in YEARS,
                            p in PERIODS, h in HOURS}:
    pressure[sc, n, y, p, h] <= max_pressure;

# Presión en fuentes determinada por bombas
subject to pressure_at_sources{sc in SCENARIOS, s in SOURCES, y in YEARS,
                               p in PERIODS, h in HOURS}:
    pressure[sc, s, y, p, h] = node_elevation[s] +
        sum{po in PUMP_OPTIONS} (pump_count[s, po, y] * pump_head_nominal[po] /
                                 (1 + card(PUMP_OPTIONS)));

# ======================================================================
# 7. ENERGÍA DE BOMBEO Y PANELES SOLARES
# ======================================================================

# Energía requerida por bombas (ecuación fundamental)
subject to pump_energy_calc{sc in SCENARIOS, s in SOURCES, y in YEARS,
                            p in PERIODS, h in HOURS}:
    pump_energy[sc, s, y, p, h] =
        water_density * gravity * production[sc, s, y, p, h] *
        pressure[sc, s, y, p, h] / (3600 * 1000 *
        sum{po in PUMP_OPTIONS} (pump_efficiency[po] * pump_active[s, po, y]));

# Generación solar limitada por capacidad instalada e irradiancia
subject to solar_generation_limit{sc in SCENARIOS, s in SOURCES, y in YEARS,
                                  p in PERIODS, h in HOURS}:
    solar_generation[sc, s, y, p, h] <=
        solar_capacity[s, y] * solar_irradiance[y, p, h];

# Balance energético
subject to energy_balance{sc in SCENARIOS, s in SOURCES, y in YEARS,
                          p in PERIODS, h in HOURS}:
    grid_energy[sc, s, y, p, h] + solar_generation[sc, s, y, p, h] >=
        pump_energy[sc, s, y, p, h];

# ======================================================================
# 8. COSTOS DE CAPITAL (CAPEX)
# ======================================================================

# CAPEX por provincia
subject to capex_calculation{sc in SCENARIOS, pr in PROVINCES, y in YEARS}:
    capex[sc, pr, y] =
        # Nuevas fuentes
        sum{s in SOURCES_IN_PROV[pr]} (
            source_capex_per_m3[s] * source_capacity[s, y] * source_open[s, y]
        ) +
        # Nuevas tuberías
        sum{c in CONNECTIONS, po in PIPE_OPTIONS} (
            pipe_install[c, po, y] * pipe_cost_per_m[po] * conn_length[c]
        ) +
        # Nuevas bombas
        sum{s in SOURCES_IN_PROV[pr], po in PUMP_OPTIONS} (
            pump_install[s, po, y] * pump_cost[po] * pump_count[s, po, y]
        ) +
        # Paneles solares
        sum{s in SOURCES_IN_PROV[pr]} (
            solar_cost[y] * (solar_capacity[s, y] -
                (if ord(y) > 1 then solar_capacity[s, prev(y)] else 0))
        ) +
        # Reducción NRW
        nrw_budget[pr, y];

# ======================================================================
# 9. COSTOS OPERATIVOS (OPEX)
# ======================================================================

# OPEX por provincia
subject to opex_calculation{sc in SCENARIOS, pr in PROVINCES, y in YEARS}:
    opex[sc, pr, y] =
        # Costos fijos de fuentes
        sum{s in SOURCES_IN_PROV[pr]} (
            source_opex_fixed[s, y] * source_operational[s, y]
        ) +
        # Costos variables de producción
        sum{s in SOURCES_IN_PROV[pr], p in PERIODS, h in HOURS} (
            production[sc, s, y, p, h] *
            (source_opex_var_energy[s] + source_opex_var_other[s])
        ) +
        # Costos de energía eléctrica
        sum{s in SOURCES_IN_PROV[pr], p in PERIODS, h in HOURS} (
            grid_energy[sc, s, y, p, h] * elec_price[sc, y, h]
        ) +
        # Multas por sobreextracción
        sum{s in SOURCES_IN_PROV[pr] inter SOURCES_BY_TYPE['GW']} (
            source_penalty_over[s] * max(0,
                sum{p in PERIODS, h in HOURS} production[sc, s, y, p, h] -
                source_permit[s] / card(PERIODS))
        );

# ======================================================================
# 10. BALANCE FINANCIERO Y DEUDA
# ======================================================================

# Ingresos por tarifas de agua
subject to revenue_calculation{sc in SCENARIOS, pr in PROVINCES, y in YEARS}:
    revenue[sc, pr, y] =
        sum{m in MUN_IN_PROV[pr]} (
            water_price_fixed[pr, y] * connections[sc, m, y] +
            water_price_var[pr, y] *
            sum{p in PERIODS, h in HOURS} demand_met[sc, m, y, p, h]
        );

# Balance financiero
subject to balance_calculation{sc in SCENARIOS, pr in PROVINCES, y in YEARS}:
    balance[sc, pr, y] =
        national_budget[y] * budget_allocation[pr, y] +
        revenue[sc, pr, y] -
        capex[sc, pr, y] -
        opex[sc, pr, y] -
        interest_payment[sc, pr, y];

# Deuda acumulada
subject to debt_accumulation{sc in SCENARIOS, pr in PROVINCES, y in YEARS: ord(y) > 1}:
    debt[sc, pr, y] = debt[sc, pr, prev(y)] * (1 + bond_interest_rate) +
        max(0, -balance[sc, pr, y]);

# Pago de intereses
subject to interest_calc{sc in SCENARIOS, pr in PROVINCES, y in YEARS: ord(y) > 1}:
    interest_payment[sc, pr, y] = debt[sc, pr, prev(y)] * bond_interest_rate;

# ======================================================================
# 11. EMISIONES DE GHG
# ======================================================================

# Emisiones embebidas (construcción de tuberías)
subject to ghg_embedded_calc{sc in SCENARIOS, pr in PROVINCES, y in YEARS}:
    ghg_embedded[sc, pr, y] =
        sum{c in CONNECTIONS, po in PIPE_OPTIONS} (
            pipe_install[c, po, y] * pipe_carbon_per_m[po] * conn_length[c]
        );

# Emisiones operacionales (energía)
subject to ghg_operational_calc{sc in SCENARIOS, pr in PROVINCES, y in YEARS}:
    ghg_operational[sc, pr, y] =
        sum{s in SOURCES_IN_PROV[pr], p in PERIODS, h in HOURS} (
            grid_energy[sc, s, y, p, h] * elec_carbon_factor[sc, y]
        );

# ======================================================================
# 12. ASEQUIBILIDAD (AFFORDABILITY)
# ======================================================================

# Asequibilidad = fracción del ingreso gastada en agua
param water_subsistence := 50;  # Volumen de subsistencia [m³/año]

subject to affordability_calc{sc in SCENARIOS, pr in PROVINCES, y in YEARS}:
    affordability[sc, pr, y] =
        (water_price_fixed[pr, y] + water_price_var[pr, y] * water_subsistence) /
        (income_p20[sc, pr, y] + 1);

########################################################################
# FUNCIONES OBJETIVO
########################################################################

# Peso de escenarios en la función objetivo
param objective_weight := 1.0 / card(SCENARIOS);

# === OBJETIVO 1: MINIMIZAR DEUDA FINAL ===
var obj_debt >= 0;
subject to obj_debt_calc:
    obj_debt = objective_weight *
        sum{sc in SCENARIOS, pr in PROVINCES}
            debt[sc, pr, last(YEARS)];

# === OBJETIVO 2: MINIMIZAR EMISIONES TOTALES ===
var obj_emissions >= 0;
subject to obj_emissions_calc:
    obj_emissions = objective_weight *
        sum{sc in SCENARIOS, pr in PROVINCES, y in YEARS}
            (ghg_embedded[sc, pr, y] + ghg_operational[sc, pr, y]);

# === OBJETIVO 3: MAXIMIZAR CONFIABILIDAD MÍNIMA ===
var obj_min_reliability >= 0, <= 1;
subject to obj_min_reliability_calc{sc in SCENARIOS, m in MUNICIPALITIES, y in YEARS}:
    obj_min_reliability <= reliability[sc, m, y];

# === OBJETIVO 4: MINIMIZAR INEQUIDAD MÁXIMA ===
var obj_max_affordability >= 0;
subject to obj_max_affordability_calc{sc in SCENARIOS, pr in PROVINCES, y in YEARS}:
    obj_max_affordability >= affordability[sc, pr, y];

# === FUNCIÓN OBJETIVO AGREGADA (Epsilon-constraint o ponderada) ===

# Pesos para función objetivo agregada
param weight_debt default 0.25;
param weight_emissions default 0.25;
param weight_reliability default 0.25;
param weight_affordability default 0.25;

# Normalización de objetivos (valores de referencia)
param norm_debt default 1e9;
param norm_emissions default 1e9;
param norm_reliability default 1.0;
param norm_affordability default 0.1;

minimize total_objective:
    weight_debt * (obj_debt / norm_debt) +
    weight_emissions * (obj_emissions / norm_emissions) +
    weight_reliability * ((1 - obj_min_reliability) / norm_reliability) +
    weight_affordability * (obj_max_affordability / norm_affordability);

########################################################################
# FIN DEL MODELO
########################################################################
