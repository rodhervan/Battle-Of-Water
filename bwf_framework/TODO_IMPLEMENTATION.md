# BWF Framework - TODO de Implementación

Este documento compara la implementación actual con la arquitectura especificada en `arquitectura_solucion_BWF.tex` e identifica las tareas pendientes para completar el framework.

---

## 📊 Resumen de Estado

| Componente | Estado | Completitud |
|------------|--------|-------------|
| Coordinador DAPP | ⚠️ Parcial | 60% |
| Motor MOEA (NSGA-III) | ✅ Funcional | 85% |
| Módulo de Robustez | ⚠️ Parcial | 70% |
| Agente RL (PPO) | ⚠️ Básico | 50% |
| Simulador EPANET | ✅ Implementado | 85% |
| Modelo Surrogate | ⚠️ Parcial | 65% |
| Evaluador Híbrido | ✅ Funcional | 80% |
| Generador de Escenarios | ✅ Funcional | 85% |
| Cargador de Datos | ✅ Funcional | 90% |
| Multi-Escala/Multi-Etapa | ✅ Implementado | 85% |

---

## 🔴 Alta Prioridad

### 1. Simulador EPANET Real ✅ COMPLETADO

**Archivo:** `simulation/epanet_simulator.py`

**Estado actual:** ✅ Implementado con soporte WNTR real y modelo simplificado de respaldo

**Implementación realizada:**
- [x] Integración de biblioteca `wntr` para cargar archivos `.inp`
- [x] `_load_networks()`: Carga las 13 redes provinciales + red nacional
- [x] `_apply_interventions()`: Modifica estado de red según masterplan
- [x] Cálculo real de objetivos:
  - [x] `_calculate_opex()` + CAPEX en `_apply_interventions()`
  - [x] `_calculate_emissions()` con factores de emisión y solar
  - [x] `_calculate_system_reliability()` basado en presiones y supply_ratio
  - [x] `_calculate_system_affordability()` basado en precios y consumo
- [x] Verificación de factibilidad hidráulica (presión mínima 15m, supply_ratio >= 90%)
- [x] Modelo simplificado como fallback cuando WNTR no está disponible
- [x] Dataclasses `NetworkState` y `SimulationResults` para estructura clara

**Características adicionales:**
- Soporte para simulación completa WNTR o modelo simplificado
- Cálculo de CAPEX por tipo de fuente (groundwater, surface_water, desalination)
- Integración de paneles solares con reducción de consumo de red
- Mapeo automático de índices de solución a IDs de fuentes/conexiones

---

### 2. Coordinación Multi-Escala (Descomposición de Benders) ✅ COMPLETADO

**Archivo:** `optimization/hierarchical_coordinator.py`

**Estado actual:** ✅ Implementado con rigor matemático

**Implementación realizada:**
- [x] `HierarchicalCoordinator`: Coordinador principal con descomposición de Benders
- [x] `MasterProblemState`: Estado del problema maestro con límites inferior/superior
- [x] `ProvincialResult`: Resultados de subproblemas con precios sombra
- [x] `BendersCut`: Cortes de factibilidad y optimalidad
- [x] Problema maestro con scipy.linprog (LP con cortes de Benders)
- [x] Subproblemas provinciales en paralelo (ThreadPoolExecutor)
- [x] Cálculo de precios sombra basado en sensibilidades
- [x] Proyección de asignación en simplex con restricciones de caja
- [x] Criterio de convergencia: ||α^(k) - α^(k-1)|| < ε
- [x] 27 tests unitarios pasando

**Características matemáticas:**
```
Problema Maestro:
  min   θ  (variable epigráfica)
  s.t.  Σ_w α_w = 1  (asignación suma a 1)
        α_min ≤ α_w ≤ α_max  (límites por provincia)
        θ ≥ c_i^T α + d_i  (cortes de Benders)

Subproblema Provincial:
  min   F_w(x_w) = [Deuda, GHG, -Rel, Asequibilidad]
  s.t.  costo(x_w) ≤ B_w = α_w × B_total
```

---

### 3. Estructura Multi-Etapa con Actualización de Proyecciones

**Archivo:** `core/coordinator.py`

**Estado actual:** Estructura básica, sin actualización real de proyecciones

**Especificación (LaTeX Sección 3):**
```
- Etapa 1 (2025-2050): Solo proyecciones iniciales, alta incertidumbre
- Etapa 2 (2050-2075): Actualizar proyecciones con 25 años de datos
- Etapa 3 (2075-2100): Actualizar con 50 años de datos

Al inicio de cada etapa:
1. Observar resultados reales
2. Actualizar distribuciones de incertidumbre (Bayesiano)
3. Re-optimizar masterplan para años restantes
```

**TODOs:**
- [ ] Implementar `_update_projections()` con actualización Bayesiana
- [ ] Conectar observaciones reales del simulador a la actualización
- [ ] Implementar re-optimización parcial del masterplan
- [ ] Agregar mecanismo de "rolling horizon" para años restantes

---

## 🟡 Prioridad Media

### 4. Agente RL Completo

**Archivo:** `learning/rl_agent.py`

**Estado actual:** Estructura básica con plantillas de reglas

**Especificación (LaTeX Sección 2.4):**
```
MDP completo:
- Estado s_t: (infraestructura, finanzas, demanda, ambiente, tiempo)
- Acción a_t: (fuentes, tuberías, bombas, solar, políticas)
- Recompensa r_t: λᵀ × [−ΔDeuda, −GHG, Rel, −AF]

Entrenamiento PPO:
- Muestrear preferencias λ ~ Dirichlet(1,1,1,1)
- Calcular ventajas con GAE
- Actualizar con PPO-Clip
```

**TODOs:**
- [ ] Completar `BWFEnvironment` con espacio de observación real
- [ ] Implementar espacio de acción completo (no solo placeholder)
- [ ] Implementar función de recompensa multi-objetivo con preferencias
- [ ] Implementar muestreo de preferencias Dirichlet
- [ ] Agregar condicionamiento de política en preferencias λ
- [ ] Implementar pre-entrenamiento desde soluciones MOEA (imitation learning)
- [ ] Mejorar extracción de reglas con CART o decision trees

---

### 5. Análisis Exploratorio (EMA Workbench)

**Archivo:** Nuevo: `exploration/ema_analysis.py`

**Estado actual:** No implementado

**Especificación (LaTeX Algoritmo 1, Fase 2):**
```
1. Generar escenarios con LHS (N=1000)
2. Para cada acción base:
   - Evaluar en todos los escenarios
   - Identificar condiciones de falla (PRIM BumpHunting)
3. Identificar ATPs (Adaptation Tipping Points)
```

**TODOs:**
- [ ] Integrar o simular EMA Workbench
- [ ] Implementar PRIM (Patient Rule Induction Method) para scenario discovery
- [ ] Implementar identificación automática de ATPs
- [ ] Generar análisis de vulnerabilidad por acción

---

### 6. Modelo Surrogate - Expected Hypervolume Improvement

**Archivo:** `simulation/surrogate_model.py`

**Estado actual:** EHVI simplificado

**Especificación (LaTeX Sección 2.5):**
```
EHVI completo para adquisición:
- Calcular hipervolumen actual del frente
- Calcular mejora esperada sobre cada objetivo
- Considerar correlaciones entre objetivos
```

**TODOs:**
- [ ] Implementar cálculo de hipervolumen real
- [ ] Implementar EHVI exacto (o aproximación Monte Carlo)
- [ ] Agregar correlaciones entre GPs de objetivos (Multi-output GP)
- [ ] Implementar actualización incremental eficiente

---

### 7. Operador de Reparación Completo

**Archivo:** `optimization/operators.py`

**Estado actual:** Reparación básica de normalización

**Especificación (LaTeX Algoritmo 3):**
```
RepararFactibilidad:
1. Normalizar asignación de presupuesto (∑α = 1)
2. Reparar secuencia temporal (no reabrir fuentes cerradas)
3. Reparar dependencias de bombas (no bombas en fuentes cerradas)
4. Verificar conectividad hidráulica
5. Agregar conexiones mínimas si es necesario
```

**TODOs:**
- [ ] Implementar reparación de secuencia temporal de fuentes
- [ ] Implementar reparación de dependencias bomba-fuente
- [ ] Implementar verificación de conectividad (grafo)
- [ ] Implementar agregado de conexiones mínimas

---

## 🟢 Prioridad Baja

### 8. Selección Final con TOPSIS

**Archivo:** Nuevo: `utils/selection.py`

**Estado actual:** Selección simple basada en scoring lineal

**Especificación (LaTeX Algoritmo 5, Fase 7):**
```
TOPSIS para selección final:
1. Normalizar frente de Pareto
2. Calcular distancia a ideal y anti-ideal
3. Calcular score TOPSIS
4. Seleccionar solución con mayor score
```

**TODOs:**
- [ ] Implementar normalización por vector
- [ ] Implementar TOPSIS completo
- [ ] Permitir pesos de preferencia del usuario
- [ ] Agregar opciones alternativas (knee point, etc.)

---

### 9. Generación Completa de Masterplan YAML

**Archivo:** `utils/io.py`

**Estado actual:** Estructura básica

**Especificación (LaTeX Sección 7.1):**
```yaml
stage_1:
  years:
    - year: 2025
      national_policies:
        budget_allocation: {...}
      water_utilities:
        - utility: NH
          policies: {...}
          interventions:
            open_source: [...]
            install_pipe: [...]
            install_solar: [...]
            install_pumps: [...]
```

**TODOs:**
- [ ] Mapear `Solution` a estructura YAML exacta de la competencia
- [ ] Incluir todas las intervenciones por año y provincia
- [ ] Agregar metadatos (versión, fecha, estadísticas)
- [ ] Validar contra esquema oficial de BWF

---

### 10. Visualizaciones Avanzadas

**Archivo:** `utils/visualization.py`

**Estado actual:** Frente de Pareto básico

**Especificación (LaTeX Sección 7.2):**
```
Visualizaciones requeridas:
- Frente de Pareto 4D (3D + color)
- Convergencia por generación
- Distribución de robustez
- Diagrama de pathways con ATPs
- Mapa de infraestructura por provincia
```

**TODOs:**
- [ ] Implementar visualización 3D con plotly
- [ ] Implementar diagrama de pathways (timeline con transferencias)
- [ ] Implementar mapa geográfico de Países Bajos con infraestructura
- [ ] Agregar dashboard interactivo (opcional: Streamlit)

---

### 11. Paralelización Completa

**Archivo:** `optimization/moea_engine.py`

**Estado actual:** Evaluación secuencial

**Especificación (LaTeX Sección 6):**
```
Arquitectura de cómputo paralelo:
- Cola de entrada/salida
- N workers con simuladores EPANET independientes
- Evaluación paralela de población
```

**TODOs:**
- [ ] Implementar evaluación paralela con `ProcessPoolExecutor`
- [ ] Manejar estado compartido correctamente
- [ ] Agregar métricas de speedup
- [ ] Considerar Ray/Dask para escalabilidad

---

### 12. Métricas de Rendimiento

**Archivo:** Nuevo: `utils/metrics.py`

**Estado actual:** No implementado

**TODOs:**
- [ ] Implementar cálculo de Hypervolume Indicator
- [ ] Implementar Inverted Generational Distance (IGD)
- [ ] Implementar Generational Distance (GD)
- [ ] Agregar tracking de convergencia

---

## 📋 Checklist de Integración

### Flujo Completo (main.py)

- [x] Fase 1: Carga de datos
- [ ] Fase 2: Análisis exploratorio (EMA) - **Falta**
- [x] Fase 3: Diseño de pathways (básico)
- [x] Fase 4: Optimización MOEA
- [x] Fase 5: Análisis de robustez
- [ ] Fase 6: Entrenamiento RL - **Parcial**
- [ ] Fase 7: Selección TOPSIS - **Falta**
- [x] Fase 8: Generación de masterplan

### Tests Adicionales Necesarios

- [ ] Test de integración con datos reales de BWF
- [ ] Test de convergencia de NSGA-III
- [ ] Test de robustez con 500+ escenarios
- [ ] Test de coordinación multi-escala
- [ ] Benchmark de rendimiento (tiempo de ejecución)

---

## 🎯 Priorización Sugerida

### Sprint 1 (Alta prioridad - Funcionalidad core)
1. Simulador EPANET real con `wntr`
2. Operador de reparación completo
3. Generación de masterplan YAML conforme

### Sprint 2 (Media prioridad - Escalabilidad)
4. Coordinación multi-escala (Benders)
5. Paralelización de evaluación
6. Modelo surrogate mejorado (EHVI)

### Sprint 3 (Media prioridad - Adaptabilidad)
7. Estructura multi-etapa completa
8. Agente RL completo con preferencias
9. Actualización Bayesiana de proyecciones

### Sprint 4 (Baja prioridad - Refinamiento)
10. Análisis exploratorio EMA
11. TOPSIS para selección
12. Visualizaciones avanzadas

---

## 📚 Referencias

- **Documento principal:** `arquitectura_solucion_BWF.tex`
- **Tests existentes:** `tests/` (83 tests pasando)
- **Configuración:** `configs/default_config.yaml`
- **Datos:** `water_futures_battle-data/`

---

*Última actualización: 15 de enero de 2026*

---

## 📝 Historial de Cambios

### 2026-01-15: Coordinador Multi-Escala (Benders)
- Implementado `HierarchicalCoordinator` con descomposición de Benders completa
- Agregadas dataclasses: `ProvincialResult`, `BendersCut`, `MasterProblemState`, `HierarchicalSolution`
- Problema maestro LP con scipy.linprog
- Subproblemas provinciales en paralelo con ThreadPoolExecutor
- Precios sombra y cortes de Benders para convergencia
- Proyección robusta en simplex con restricciones de caja
- 27 tests nuevos, total 134 tests pasando

### 2026-01-15: Simulador EPANET Real
- Implementado `EPANETSimulator` completo con integración WNTR
- Agregadas dataclasses `NetworkState` y `SimulationResults`
- Implementado modelo simplificado como fallback
- Corregido manejo de provincias sin demanda
- Todos los tests pasando
