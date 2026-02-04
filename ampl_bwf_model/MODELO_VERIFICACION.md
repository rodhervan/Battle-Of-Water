# Verificación y Validación del Modelo BWF

Este documento describe los pasos para verificar la correctitud matemática y consistencia del modelo AMPL del Battle of Water Futures.

---

## 1. Verificación de Sintaxis

### Paso 1.1: Verificar que el modelo carga sin errores

```bash
ampl
ampl: model bwf_model.mod;
ampl: data bwf_data.dat;
```

**Resultado esperado**: No debe haber errores de sintaxis.

### Paso 1.2: Verificar estadísticas del modelo

```ampl
ampl: expand _nvars, _ncons;
```

**Resultado esperado**:
- Miles de variables (dependiendo del horizonte temporal)
- Cientos de restricciones

---

## 2. Verificación de Restricciones

### Paso 2.1: Verificar balance de masa

**Restricción a verificar**: `mass_balance_sources` y `mass_balance_municipalities`

```ampl
ampl: expand mass_balance_sources;
ampl: expand mass_balance_municipalities;
```

**Verificación manual**:
Para cada nodo $n$:
$$\sum_{\text{flujo entrante}} Q_{\text{in}} - \sum_{\text{flujo saliente}} Q_{\text{out}} = \text{Demanda}_n$$

### Paso 2.2: Verificar restricciones hidráulicas

```ampl
ampl: expand headloss_pipe;
ampl: expand min_pressure_municipality;
```

**Verificación**:
- La pérdida de carga debe ser proporcional a $Q^{1.852}$
- La presión mínima debe ser ≥ 30 m en todos los municipios

### Paso 2.3: Verificar conservación de energía

```ampl
ampl: expand energy_balance;
```

**Verificación**:
$$E_{\text{bombas}} = E_{\text{red}} + E_{\text{solar}}$$

---

## 3. Verificación de Datos

### Paso 3.1: Verificar consistencia de la topología

```ampl
ampl: display conn_from, conn_to;
```

**Verificar**:
- Todas las conexiones tienen origen y destino válidos
- No hay ciclos imposibles en la red
- Todos los municipios están conectados (directa o indirectamente)

### Paso 3.2: Verificar probabilidades de escenarios

```ampl
ampl: display prob_scenario;
ampl: display sum{s in SCENARIOS} prob_scenario[s];
```

**Resultado esperado**: La suma debe ser exactamente 1.0

### Paso 3.3: Verificar perfiles de demanda

```ampl
ampl: display demand_hourly_profile;
ampl: display {m in MUNICIPALITIES} sum{h in HOURS} demand_hourly_profile[m, h];
```

**Resultado esperado**: La suma para cada municipio debe ser 24 (horas del día).

---

## 4. Casos de Prueba Específicos

### Caso 4.1: Red sin restricciones

**Objetivo**: Verificar que el modelo encuentra la solución trivial.

**Modificaciones**:
```ampl
# En bwf_data.dat, establecer:
param source_capacity_max := [valores muy grandes];
param national_budget := [valor muy grande];
param min_pressure := 0;  # Sin restricción de presión
```

**Resultado esperado**:
- Deuda = 0
- Confiabilidad = 100%
- Solo se usan las fuentes más baratas

### Caso 4.2: Red con demanda imposible

**Objetivo**: Verificar que el modelo detecta infactibilidad.

**Modificaciones**:
```ampl
# En bwf_data.dat:
param source_capacity_max := [valores muy pequeños];
param demand_baseline := [multiplicar por 100];
```

**Resultado esperado**:
- El solver debe reportar "infeasible"
- O debe haber alta demanda no satisfecha

### Caso 4.3: Costo cero de infraestructura

**Objetivo**: Verificar que se instala todo cuando no hay restricción financiera.

**Modificaciones**:
```ampl
param pipe_cost_per_m := 0;
param source_capex_per_m3 := 0;
param national_budget := [muy grande];
```

**Resultado esperado**:
- Se instala capacidad máxima en todas las fuentes
- Se instalan tuberías de mayor diámetro
- Deuda ≈ 0

---

## 5. Validación de Resultados

### Paso 5.1: Verificar factibilidad hidráulica

Después de resolver, verificar manualmente:

```ampl
ampl: solve;

# Verificar presiones
ampl: display {sc in SCENARIOS, m in MUNICIPALITIES, y in YEARS, p in PERIODS, h in HOURS:
              pressure[sc, m, y, p, h] < min_pressure}
              (sc, m, y, p, h, pressure[sc, m, y, p, h]);
```

**Resultado esperado**: No debe haber nodos con presión < 30 m.

### Paso 5.2: Verificar balance financiero

```ampl
# Verificar que deuda = suma de déficits acumulados
ampl: display {sc in SCENARIOS, p in PROVINCES, y in YEARS}
              (balance[sc, p, y], debt[sc, p, y]);
```

**Verificación manual**:
$$D_t = D_{t-1}(1+r) + \max(0, -B_t)$$

### Paso 5.3: Verificar confiabilidad

```ampl
# Verificar cálculo de confiabilidad
ampl: display {sc in SCENARIOS, m in MUNICIPALITIES, y in YEARS}
              (sum{p in PERIODS, h in HOURS} demand_met[sc, m, y, p, h],
               sum{p in PERIODS, h in HOURS} total_demand[sc, m, y, p, h],
               reliability[sc, m, y]);
```

**Verificación manual**:
$$\text{Reliability}_m = 1 - \frac{\text{Demanda no satisfecha}}{\text{Demanda total}}$$

### Paso 5.4: Verificar emisiones

```ampl
# Verificar emisiones operacionales
ampl: display {sc in SCENARIOS, p in PROVINCES, y in YEARS}
              (sum{s in SOURCES_IN_PROV[p], pe in PERIODS, h in HOURS}
               grid_energy[sc, s, y, pe, h] * elec_carbon_factor[sc, y],
               ghg_operational[sc, p, y]);
```

---

## 6. Pruebas de Sensibilidad

### Test 6.1: Sensibilidad a precios de energía

```ampl
# Duplicar precio de energía
param elec_price := 0.30;  # Original: 0.15
solve;
# Comparar obj_emissions (debe aumentar menos inversión en solar)
```

### Test 6.2: Sensibilidad a tasa de descuento

```ampl
# Variar tasa de descuento
param discount_rate := 0.10;  # Original: 0.05
solve;
# Comparar obj_debt (debe cambiar preferencia temporal)
```

### Test 6.3: Sensibilidad a demanda

```ampl
# Aumentar demanda 20%
param demand_scenario_factor := [multiplicar por 1.2];
solve;
# Comparar obj_min_reliability (debe disminuir)
```

---

## 7. Comparación con Soluciones Conocidas

### Benchmark 7.1: Solución greedy (solo operación)

**Estrategia**:
- No construir nueva infraestructura
- Usar solo capacidad existente
- Minimizar OPEX

**Comparación**:
- La solución óptima debe tener costo total ≤ solución greedy

### Benchmark 7.2: Solución óptima por objetivo individual

**Estrategia**:
- Resolver 4 veces, optimizando cada objetivo por separado
- Crear frontera de Pareto manual

**Comparación**:
- La solución multi-objetivo debe estar en la frontera de Pareto

---

## 8. Checklist de Verificación Completo

### ✅ Verificaciones de Sintaxis
- [ ] Modelo carga sin errores
- [ ] Datos cargan sin errores
- [ ] No hay warnings de variables no utilizadas

### ✅ Verificaciones de Consistencia
- [ ] Suma de probabilidades de escenarios = 1.0
- [ ] Perfiles horarios suman 24
- [ ] Asignación presupuestal suma 1.0
- [ ] Capacidades dentro de límites físicos

### ✅ Verificaciones de Restricciones
- [ ] Balance de masa se cumple en todos los nodos
- [ ] Presiones dentro de límites [30, 100] m
- [ ] Capacidad de fuentes respeta límites
- [ ] Balance energético se cumple
- [ ] Balance financiero es consistente

### ✅ Verificaciones de Resultados
- [ ] Solución es factible
- [ ] Función objetivo es finita
- [ ] Valores de variables tienen sentido físico
- [ ] No hay valores NaN o infinitos

### ✅ Pruebas de Sensibilidad
- [ ] Modelo responde correctamente a cambios de parámetros
- [ ] Trade-offs entre objetivos son razonables
- [ ] Resultados son estables (múltiples runs con mismo seed)

---

## 9. Errores Comunes y Soluciones

### Error: "Infeasible problem"

**Causas posibles**:
1. Restricciones hidráulicas demasiado estrictas
2. Capacidad insuficiente de fuentes
3. Presupuesto insuficiente

**Solución**:
```ampl
# Relajar restricciones gradualmente
param min_pressure := 20;  # En lugar de 30
param source_capacity_max := [aumentar valores];
```

### Error: "Variables unbounded"

**Causa**: Falta de límites superiores en alguna variable.

**Solución**:
```ampl
# Agregar cotas en el modelo
var solar_capacity{SOURCES, YEARS} >= 0, <= 100000;  # Agregar límite
```

### Error: "Numerical issues"

**Causa**: Mal escalamiento de variables (diferencia de órdenes de magnitud).

**Solución**:
```ampl
# Escalar unidades
# Cambiar m³ → Mm³
# Cambiar € → M€
# Cambiar kgCO₂ → tCO₂
```

---

## 10. Reporte de Verificación

### Plantilla de Reporte

```
REPORTE DE VERIFICACIÓN DEL MODELO BWF
======================================

Fecha: _______________
Verificador: _______________

1. SINTAXIS
   [ ] Modelo carga correctamente
   [ ] Datos cargan correctamente
   Observaciones: _______________

2. CONSISTENCIA DE DATOS
   [ ] Probabilidades suman 1.0
   [ ] Perfiles horarios correctos
   [ ] Topología de red válida
   Observaciones: _______________

3. RESTRICCIONES
   [ ] Balance de masa verificado
   [ ] Hidráulica verificada
   [ ] Balance financiero verificado
   Observaciones: _______________

4. RESULTADOS
   [ ] Solución factible obtenida
   [ ] Valores físicamente razonables
   [ ] Confiabilidad ≥ umbral
   Observaciones: _______________

5. PRUEBAS DE SENSIBILIDAD
   [ ] Respuesta a cambio de demanda
   [ ] Respuesta a cambio de precios
   [ ] Estabilidad de resultados
   Observaciones: _______________

CONCLUSIÓN:
[ ] Modelo VERIFICADO - Listo para producción
[ ] Modelo REQUIERE AJUSTES - Ver observaciones
[ ] Modelo NO VERIFICADO - Revisar implementación

Firma: _______________
```

---

**Última actualización**: Enero 2026
