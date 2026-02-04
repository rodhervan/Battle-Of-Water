# Battle of Water Futures (BWF) - Modelo AMPL

**Universidad de los Andes - Departamento de Ingeniería Industrial**
**Enero 2026**

---

## 📋 Descripción General

Este directorio contiene un modelo matemático completo en AMPL para el problema "Battle of the Water Futures" (BWF), un problema de optimización estocástica multi-objetivo multi-etapa para la planificación de sistemas de distribución de agua bajo incertidumbre profunda.

### Características del Modelo

- **Tipo**: Problema de optimización MINLP (Mixed-Integer Nonlinear Programming)
- **Objetivos**: 4 objetivos en conflicto (multi-objetivo)
- **Horizonte**: Multi-etapa (75 años en el problema completo, 3 años en la instancia de juguete)
- **Incertidumbre**: Modelo estocástico con escenarios
- **Hidráulica**: Formulación matemática explícita de flujo y presión en redes

---

## 📁 Archivos del Modelo

### 1. `bwf_model.mod` (Modelo)

Contiene la formulación matemática completa del problema:

- **Conjuntos**: Años, provincias, municipios, fuentes, conexiones, escenarios, etc.
- **Parámetros**: Demanda, costos, capacidades, características hidráulicas
- **Variables de decisión**:
  - Políticas: Asignación presupuestal, precios, reducción NRW
  - Intervenciones: Apertura de fuentes, instalación de tuberías, bombas, solar
  - Operación: Flujos, presiones, producción, energía
  - Finanzas: Balance, deuda, ingresos, costos
  - Emisiones: GHG embebidas y operacionales
- **Restricciones**:
  - Balance de masa en nodos
  - Ecuaciones hidráulicas (Hazen-Williams)
  - Límites de presión
  - Capacidad de fuentes
  - Lógica de infraestructura
  - Balance financiero
- **Objetivos**:
  1. Minimizar deuda final
  2. Minimizar emisiones GHG totales
  3. Maximizar confiabilidad mínima
  4. Minimizar inequidad máxima

### 2. `bwf_data.dat` (Datos)

Instancia de juguete con:

- **3 provincias** (NorthProv, CentralProv, SouthProv)
- **8 municipios** distribuidos entre las provincias
- **4 fuentes de agua**:
  - 2 de agua subterránea (Source_GW1, Source_GW2)
  - 1 de agua superficial (Source_SW1)
  - 1 de desalinización (Source_DE1)
- **12 conexiones** posibles en la red
- **4 opciones de tuberías** (diámetros de 300-1200 mm)
- **3 opciones de bombas**
- **2 escenarios** de incertidumbre (Low, High)
- **3 años** de horizonte temporal (2025-2027)
- **2 periodos** representativos (Summer, Winter)
- **24 horas** por periodo

### 3. `bwf_run.run` (Script de Ejecución)

Script AMPL que:

- Carga el modelo y los datos
- Configura el solver (Bonmin por defecto)
- Inicializa variables
- Resuelve el problema
- Reporta resultados detallados
- Exporta resultados a archivos de texto

---

## 🚀 Cómo Ejecutar el Modelo

### Requisitos Previos

1. **AMPL** instalado en el sistema
2. **Solver MINLP** (al menos uno de los siguientes):
   - Bonmin (open-source, recomendado para empezar)
   - CPLEX (comercial, muy potente)
   - Gurobi (comercial)
   - BARON (especializado en MINLP)
   - KNITRO (comercial)

### Instalación de Bonmin (Linux/Mac)

```bash
# Opción 1: Usando conda
conda install -c conda-forge coinbonmin

# Opción 2: Compilar desde fuente
# Ver: https://github.com/coin-or/Bonmin
```

### Ejecución Básica

```bash
# Navegar al directorio del modelo
cd ampl_bwf_model

# Ejecutar desde AMPL
ampl bwf_run.run

# O ejecutar desde línea de comandos
ampl < bwf_run.run > output.log
```

### Ejecución Interactiva

```ampl
# Iniciar AMPL
ampl

# Cargar modelo y datos
ampl: model bwf_model.mod;
ampl: data bwf_data.dat;

# Configurar solver
ampl: option solver bonmin;

# Resolver
ampl: solve;

# Inspeccionar resultados
ampl: display total_objective;
ampl: display obj_debt, obj_emissions, obj_min_reliability, obj_max_affordability;

# Visualizar decisiones
ampl: display {s in SOURCES, y in YEARS} source_capacity[s, y];
ampl: display {p in PROVINCES, y in YEARS} budget_allocation[p, y];
```

---

## 📊 Resultados Esperados

El modelo genera varios archivos de salida:

### 1. `results_objective.txt`

Valores de la función objetivo y sus componentes:

```
          Total           Deuda       Emisiones  Confiabilidad      Inequidad
       X.XXXX      XXXXXXXXX.XX      XXXXXXXX.XX        X.XXXX         X.XXXX
```

### 2. `results_debt.txt`

Evolución de la deuda por provincia y escenario:

```
       Scenario        Province       Year            Debt
  Scenario_Low       NorthProv       2025      XXXXXX.XX
  Scenario_Low       NorthProv       2026      XXXXXX.XX
  ...
```

### 3. `results_reliability.txt`

Confiabilidad del servicio por municipio:

```
       Scenario    Municipality       Year     Reliability
  Scenario_Low          Mun_N1       2025        X.XXXXXX
  ...
```

### 4. `results_infrastructure.txt`

Decisiones de infraestructura:

```
         Source       Year        Capacity
    Source_GW1       2025      XXXXXXX.XX
    ...
```

---

## 🔧 Configuración Avanzada

### Cambiar el Solver

Editar [`bwf_run.run`](bwf_run.run:33-54) y descomentar el solver deseado:

```ampl
# Para usar CPLEX
option solver cplex;
option cplex_options 'mipgap=0.01 timelimit=3600';

# Para usar Gurobi
option solver gurobi;
option gurobi_options 'mipgap=0.01 timelimit=3600 nonconvex=2';
```

### Ajustar Pesos de la Función Objetivo

Editar [`bwf_data.dat`](bwf_data.dat:535-538):

```ampl
param weight_debt := 0.30;          # Peso para deuda
param weight_emissions := 0.25;      # Peso para emisiones
param weight_reliability := 0.25;    # Peso para confiabilidad
param weight_affordability := 0.20;  # Peso para inequidad
```

### Extender el Horizonte Temporal

Editar [`bwf_data.dat`](bwf_data.dat:9):

```ampl
set YEARS := 2025 2026 2027 2028 2029 2030;  # Ampliar a 6 años
```

Y agregar datos correspondientes para los nuevos años.

### Agregar Más Escenarios

Editar [`bwf_data.dat`](bwf_data.dat:102-107):

```ampl
set SCENARIOS := Scenario_Low Scenario_Med Scenario_High;

param prob_scenario :=
    Scenario_Low   0.33
    Scenario_Med   0.34
    Scenario_High  0.33;
```

---

## 📐 Formulación Matemática

### Función Objetivo Agregada

$$
\min \quad \omega_1 \frac{F_1}{\bar{F}_1} + \omega_2 \frac{F_2}{\bar{F}_2} + \omega_3 \frac{1-F_3}{\bar{F}_3} + \omega_4 \frac{F_4}{\bar{F}_4}
$$

donde:

- $F_1$: Deuda total final
- $F_2$: Emisiones GHG totales
- $F_3$: Confiabilidad mínima (maximizar → minimizar $1-F_3$)
- $F_4$: Inequidad máxima
- $\omega_i$: Pesos
- $\bar{F}_i$: Valores de normalización

### Restricciones Hidráulicas

**Balance de masa en nodos fuente**:

$$
V_s(t) = \sum_{c: \text{from}=s} Q_c(t) - \sum_{c: \text{to}=s} Q_c(t)
$$

**Balance de masa en nodos municipio**:

$$
\sum_{c: \text{to}=m} Q_c(t) - \sum_{c: \text{from}=m} Q_c(t) = D_m^{\text{met}}(t) + D_m^{\text{NRW}}(t)
$$

**Ecuación de Hazen-Williams (pérdida de carga)**:

$$
H_{\text{from}} - H_{\text{to}} \geq \Delta z + K \cdot L \cdot \frac{Q^{1.852}}{C^{1.852} \cdot d^{4.87}}
$$

donde:

- $H$: Presión [m]
- $\Delta z$: Diferencia de elevación [m]
- $L$: Longitud tubería [m]
- $Q$: Caudal [m³/h]
- $C$: Coeficiente Hazen-Williams
- $d$: Diámetro [m]

### Balance Financiero

$$
F_w(y+1) = F_w(y) + B(y) \alpha_w(y) - \text{CAPEX}_w(y) - \text{OPEX}_w(y) - I_w(y) + \text{REV}_w(y)
$$

$$
D_w(y+1) = D_w(y)(1+r) + \max(0, -F_w(y))
$$

---

## 🎯 Interpretación de Resultados

### Valores Típicos Esperados

Para la instancia de juguete:

- **Deuda final**: 10-50 millones €
- **Emisiones totales**: 1-5 millones kgCO₂
- **Confiabilidad mínima**: 0.90-0.99 (90-99%)
- **Inequidad máxima**: 0.02-0.05 (2-5% del ingreso)

### Análisis de Soluciones

1. **Solución factible**: El modelo encuentra una configuración que satisface todas las restricciones
2. **Solución óptima**: La configuración minimiza la función objetivo agregada
3. **Solución Pareto-óptima**: No existe otra solución que mejore un objetivo sin empeorar otro

### Trade-offs Esperados

- **Deuda vs. Emisiones**: Inversión en solar reduce emisiones pero aumenta CAPEX
- **Confiabilidad vs. Costo**: Mayor capacidad de fuentes mejora confiabilidad pero aumenta costo
- **Equidad vs. Finanzas**: Precios bajos mejoran equidad pero generan más deuda

---

## 🔍 Troubleshooting

### Problema: "No se encontró solución factible"

**Causas posibles:**

1. Restricciones muy estrictas (ej. presión mínima muy alta)
2. Capacidad insuficiente de fuentes
3. Demanda demasiado alta para la red

**Soluciones:**

- Relajar `min_pressure` en el modelo
- Aumentar `source_capacity_max` en los datos
- Reducir `demand_baseline` en los datos
- Permitir más `demand_unmet`

### Problema: "El solver tarda demasiado"

**Soluciones:**

1. Reducir horizonte temporal (menos años)
2. Reducir resolución temporal (menos periodos/horas)
3. Reducir número de escenarios
4. Aumentar tolerancia del solver (`mipgap`)
5. Usar un solver más potente (CPLEX, Gurobi)

### Problema: "Errores de sintaxis al cargar el modelo"

**Verificar:**

- Versión de AMPL compatible (≥ 20180000)
- Que todos los archivos estén en el mismo directorio
- Que los nombres de archivos sean exactos (case-sensitive)

### Problema: "El solver no está disponible"

**Solución:**

1. Verificar instalación del solver:
   ```bash
   ampl -v
   ampl: option solver;
   ```

2. Cambiar a otro solver en `bwf_run.run`

---

## 📈 Extensiones Posibles

### 1. Agregar Más Municipios y Fuentes

Extender los conjuntos en [`bwf_data.dat`](bwf_data.dat:16-31) y agregar datos correspondientes.

### 2. Incluir Variabilidad Horaria Completa

Usar las 8760 horas del año en lugar de periodos representativos:

```ampl
set HOURS := 1..8760;
```

### 3. Modelar Degradación de Tuberías

Agregar restricciones que relacionen la edad de las tuberías con su rugosidad:

```ampl
param roughness_decay_rate;
var pipe_roughness_actual{CONNECTIONS, YEARS} >= 0;

subject to roughness_degradation{c in CONNECTIONS, y in YEARS}:
    pipe_roughness_actual[c, y] =
        sum{po in PIPE_OPTIONS} (
            pipe_roughness[po] * (1 - roughness_decay_rate * pipe_age[c, y])
        ) * pipe_active[c, po, y];
```

### 4. Optimización Multi-Etapa Explícita

Implementar árbol de escenarios con decisiones de adaptación:

```ampl
set STAGES ordered;
var x_stage{STAGES, ...};
subject to non_anticipativity{...}: ...
```

### 5. Incorporar Opciones Reales

Modelar flexibilidad de decisiones con value of information:

```ampl
var option_value{SOURCES} >= 0;
subject to option_valuation{s in SOURCES}:
    option_value[s] = ...;
```

---

## 📚 Referencias

1. **Battle of Water Futures**: [https://waterfutures.eu/](https://waterfutures.eu/)
2. **AMPL Documentation**: [https://ampl.com/resources/](https://ampl.com/resources/)
3. **Bonmin Solver**: [https://github.com/coin-or/Bonmin](https://github.com/coin-or/Bonmin)
4. **Hazen-Williams Equation**: Williams, G. S., & Hazen, A. (1920)
5. **Multi-Objective Optimization**: Deb, K. (2001). Multi-Objective Optimization using Evolutionary Algorithms

---

## 👥 Autores

**Universidad de los Andes**
Departamento de Ingeniería Industrial
Cursos 2026-01

---

## 📝 Licencia

Este modelo se proporciona con fines educativos y de investigación.

---

## 📧 Contacto

Para preguntas o comentarios sobre el modelo:
- Crear un issue en el repositorio
- Contactar al instructor del curso

---

**Última actualización**: Enero 2026
