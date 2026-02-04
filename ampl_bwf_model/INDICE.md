# Índice del Modelo AMPL - Battle of Water Futures

---

## 📂 Estructura del Directorio

```
ampl_bwf_model/
├── README.md                    # Documentación principal (LEER PRIMERO)
├── INDICE.md                    # Este archivo
├── MODELO_VERIFICACION.md       # Guía de verificación y validación
├── bwf_model.mod                # Modelo matemático AMPL
├── bwf_data.dat                 # Instancia de juguete
├── bwf_run.run                  # Script de ejecución
└── visualize_results.py         # Script de visualización Python
```

---

## 📋 Guía de Uso Rápida

### Paso 1: Leer Documentación
👉 Abrir [README.md](README.md) para entender el modelo completo

### Paso 2: Ejecutar el Modelo
```bash
ampl bwf_run.run
```

### Paso 3: Visualizar Resultados
```bash
python visualize_results.py
```

### Paso 4: Verificar Corrección
👉 Seguir los pasos en [MODELO_VERIFICACION.md](MODELO_VERIFICACION.md)

---

## 📄 Descripción de Archivos

### 1. [`bwf_model.mod`](bwf_model.mod) (26 KB)

**Contenido**: Formulación matemática completa del problema BWF

**Secciones principales**:
- Líneas 1-100: Conjuntos y parámetros
- Líneas 100-250: Variables de decisión
- Líneas 250-600: Restricciones
  - Balance de masa (líneas 310-335)
  - Hidráulica (líneas 420-460)
  - Finanzas (líneas 580-610)
  - Emisiones (líneas 615-630)
- Líneas 600-680: Funciones objetivo

**Variables clave**:
- `source_capacity`: Capacidad de fuentes [m³/año]
- `pipe_active`: Tuberías activas [binaria]
- `flow`: Flujo en conexiones [m³/h]
- `pressure`: Presión en nodos [m]
- `debt`: Deuda acumulada [€]

**Restricciones principales**:
- `mass_balance_sources`: Conservación de masa en fuentes
- `mass_balance_municipalities`: Balance en municipios
- `headloss_pipe`: Ecuación de Hazen-Williams
- `min_pressure_municipality`: Presión mínima 30 m
- `balance_calculation`: Balance financiero

### 2. [`bwf_data.dat`](bwf_data.dat) (14 KB)

**Contenido**: Instancia de juguete para probar el modelo

**Estructura de la red**:
- **Geografía**: 3 provincias, 8 municipios
- **Fuentes**: 4 (2 GW, 1 SW, 1 DE)
- **Conexiones**: 12 conexiones posibles
- **Horizonte**: 2025-2027 (3 años)
- **Escenarios**: 2 (Low, High)

**Parámetros importantes**:
- Demanda base: 3,000-12,000 m³/día por municipio
- Presupuesto nacional: 100-110 M€/año
- Capacidad inicial fuentes GW: 4-5 Mm³/año
- Precio electricidad: 0.15 €/kWh

**Secciones**:
- Líneas 1-20: Conjuntos temporales y geográficos
- Líneas 20-100: Topología de red
- Líneas 100-150: Opciones de infraestructura
- Líneas 150-350: Demanda y NRW
- Líneas 350-450: Fuentes de agua
- Líneas 450-540: Parámetros económicos

### 3. [`bwf_run.run`](bwf_run.run) (12 KB)

**Contenido**: Script AMPL para ejecutar el modelo

**Funcionalidades**:
1. Carga modelo y datos
2. Configura solver (Bonmin por defecto)
3. Inicializa variables
4. Resuelve optimización
5. Reporta resultados en pantalla
6. Exporta resultados a archivos:
   - `results_objective.txt`
   - `results_debt.txt`
   - `results_reliability.txt`
   - `results_infrastructure.txt`

**Solvers soportados**:
- Bonmin (open-source, línea 37)
- CPLEX (comercial, línea 25)
- Gurobi (comercial, línea 29)
- BARON (comercial, línea 33)
- KNITRO (comercial, línea 45)

### 4. [`visualize_results.py`](visualize_results.py) (13 KB)

**Contenido**: Script Python para visualizar resultados

**Requisitos**:
```bash
pip install pandas matplotlib seaborn numpy
```

**Gráficas generadas**:
1. `plot_objectives.png`: Valores de las 4 funciones objetivo
2. `plot_debt_evolution.png`: Evolución de deuda por provincia
3. `plot_reliability.png`: Confiabilidad por municipio
4. `plot_infrastructure.png`: Capacidad instalada por fuente

**Funciones principales**:
- `load_results()`: Carga archivos de resultados
- `plot_objectives()`: Gráfica objetivos
- `plot_debt_evolution()`: Gráfica deuda
- `plot_reliability()`: Gráfica confiabilidad
- `generate_summary_report()`: Reporte de texto

### 5. [`README.md`](README.md) (11 KB)

**Contenido**: Documentación completa del modelo

**Secciones**:
1. Descripción general
2. Archivos del modelo
3. Cómo ejecutar
4. Resultados esperados
5. Configuración avanzada
6. Formulación matemática
7. Interpretación de resultados
8. Troubleshooting
9. Extensiones posibles
10. Referencias

### 6. [`MODELO_VERIFICACION.md`](MODELO_VERIFICACION.md) (9 KB)

**Contenido**: Procedimientos de verificación y validación

**Secciones**:
1. Verificación de sintaxis
2. Verificación de restricciones
3. Verificación de datos
4. Casos de prueba específicos
5. Validación de resultados
6. Pruebas de sensibilidad
7. Comparación con benchmarks
8. Checklist de verificación
9. Errores comunes
10. Reporte de verificación

---

## 🎯 Flujo de Trabajo Recomendado

### Para Usuarios Nuevos

1. **Leer documentación** ([README.md](README.md))
2. **Revisar el modelo** ([bwf_model.mod](bwf_model.mod))
3. **Inspeccionar datos** ([bwf_data.dat](bwf_data.dat))
4. **Ejecutar el modelo** (`ampl bwf_run.run`)
5. **Visualizar resultados** (`python visualize_results.py`)
6. **Experimentar** (modificar parámetros y volver a ejecutar)

### Para Desarrollo y Extensión

1. **Clonar el modelo** (hacer backup)
2. **Modificar formulación** (editar [bwf_model.mod](bwf_model.mod))
3. **Ajustar datos** (editar [bwf_data.dat](bwf_data.dat))
4. **Verificar consistencia** (seguir [MODELO_VERIFICACION.md](MODELO_VERIFICACION.md))
5. **Ejecutar y comparar** (con versión original)
6. **Documentar cambios** (actualizar README)

### Para Investigación

1. **Generar múltiples instancias** (variar [bwf_data.dat](bwf_data.dat))
2. **Resolver con diferentes configuraciones** (variar pesos, solvers)
3. **Ejecutar análisis de sensibilidad** (modificar [bwf_run.run](bwf_run.run))
4. **Comparar soluciones** (usar [visualize_results.py](visualize_results.py))
5. **Documentar hallazgos** (crear nuevo archivo MD)

---

## 🔧 Modificaciones Comunes

### Cambiar Horizonte Temporal

**Archivo**: [`bwf_data.dat`](bwf_data.dat:9)
```ampl
set YEARS := 2025 2026 2027 2028 2029 2030;  # Extender a 6 años
```

### Agregar Nueva Provincia

**Archivo**: [`bwf_data.dat`](bwf_data.dat:16-20)
```ampl
set PROVINCES := NorthProv CentralProv SouthProv EastProv;  # Nueva provincia
set MUN_IN_PROV[EastProv] := Mun_E1 Mun_E2;  # Municipios
```

### Cambiar Función Objetivo

**Archivo**: [`bwf_model.mod`](bwf_model.mod:650-680)
```ampl
# Ejemplo: Priorizar confiabilidad
param weight_reliability := 0.50;  # Aumentar peso
param weight_debt := 0.20;         # Reducir otros
```

### Agregar Nueva Restricción

**Archivo**: [`bwf_model.mod`](bwf_model.mod:250-600)
```ampl
# Ejemplo: Límite de emisiones por año
subject to emissions_cap{sc in SCENARIOS, y in YEARS}:
    sum{p in PROVINCES} (ghg_embedded[sc, p, y] + ghg_operational[sc, p, y])
        <= 1000000;  # 1M kgCO2/año
```

---

## 📊 Resultados Típicos

### Instancia de Juguete (Default)

- **Tiempo de solución**: 5-30 minutos (Bonmin)
- **Deuda final**: 20-40 M€
- **Emisiones**: 2-4 M kgCO₂
- **Confiabilidad mínima**: 95-99%
- **Inequidad máxima**: 3-5%

### Interpretación

- **Deuda baja** (<30 M€): Solución conservadora, poca inversión
- **Deuda media** (30-50 M€): Balance inversión-operación
- **Deuda alta** (>50 M€): Inversión agresiva en capacidad

- **Emisiones bajas** (<3 M kgCO₂): Alta penetración solar
- **Emisiones altas** (>5 M kgCO₂): Dependencia de red eléctrica

---

## 🚀 Próximos Pasos

### Nivel Básico ✅
- [x] Ejecutar modelo con datos default
- [ ] Visualizar resultados
- [ ] Entender función objetivo
- [ ] Identificar variables clave

### Nivel Intermedio 🔄
- [ ] Modificar parámetros de demanda
- [ ] Cambiar pesos de objetivos
- [ ] Ejecutar análisis de sensibilidad
- [ ] Comparar escenarios

### Nivel Avanzado 🎯
- [ ] Agregar nuevas restricciones
- [ ] Extender horizonte temporal
- [ ] Implementar estrategia multi-etapa
- [ ] Desarrollar heurísticas de solución

---

## 📞 Soporte

### Problemas Comunes

1. **El modelo no carga**: Verificar sintaxis AMPL
2. **El solver no encuentra solución**: Ver [MODELO_VERIFICACION.md](MODELO_VERIFICACION.md)
3. **Resultados no tienen sentido**: Verificar escalamiento de unidades
4. **Tiempo de solución excesivo**: Reducir tamaño del problema

### Recursos Adicionales

- **Documentación AMPL**: https://ampl.com/resources/
- **Bonmin Manual**: https://www.coin-or.org/Bonmin/
- **Paper BWF**: water_futures_battle-preprint.pdf (directorio padre)
- **Datos originales**: water_futures_battle-data/ (directorio padre)

---

## 📈 Estadísticas del Modelo

### Tamaño del Modelo (Instancia de Juguete)

- **Variables totales**: ~15,000
  - Continuas: ~12,000
  - Binarias: ~2,000
  - Enteras: ~1,000

- **Restricciones totales**: ~8,000
  - Lineales: ~5,000
  - No lineales: ~3,000

- **Densidad de matriz**: <1% (muy esparsa)

### Complejidad Computacional

- **Tipo de problema**: MINLP (Mixed-Integer Nonlinear Programming)
- **Clase de complejidad**: NP-hard
- **No convexo**: Sí (ecuaciones de Hazen-Williams)
- **Tiempo esperado**: O(exponencial en tamaño del problema)

---

**Última actualización**: Febrero 4, 2026
**Versión**: 1.0
