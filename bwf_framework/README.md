# BWF Framework - Battle of the Water Futures

Framework de optimización integrado para el problema Battle of the Water Futures (BWF).

## 🏗️ Arquitectura

```
┌─────────────────────────────────────────────────────────────────┐
│                     NIVEL 1: ESTRATÉGICO                        │
│                    (DAPP + Coordinación)                        │
├─────────────────────────────────────────────────────────────────┤
│                     NIVEL 2: OPTIMIZACIÓN                       │
│            MOEA (NSGA-III) │ Robustez │ RL (PPO)               │
├─────────────────────────────────────────────────────────────────┤
│                     NIVEL 3: SIMULACIÓN                         │
│              EPANET │ Surrogate (GP) │ Escenarios              │
└─────────────────────────────────────────────────────────────────┘
```

## 📁 Estructura del Proyecto

```
bwf_framework/
├── core/                    # Núcleo del framework
│   ├── coordinator.py       # Coordinador estratégico (DAPP Manager)
│   ├── solution.py          # Representación de soluciones/masterplans
│   ├── scenario.py          # Representación de escenarios
│   └── pathway.py           # Definición de pathways adaptativos
│
├── optimization/            # Motores de optimización
│   ├── moea_engine.py       # Motor NSGA-III / MOEA/D
│   ├── operators.py         # Operadores genéticos (SBX, mutación)
│   ├── encoding.py          # Codificación de individuos
│   └── reference_points.py  # Generación de puntos de referencia
│
├── simulation/              # Simulación y evaluación
│   ├── epanet_simulator.py  # Wrapper de EPANET/WNTR
│   ├── surrogate_model.py   # Modelo Gaussian Process
│   ├── hybrid_evaluator.py  # Evaluador híbrido (Surrogate + EPANET)
│   └── scenario_generator.py # Generador de escenarios LHS
│
├── robustness/              # Análisis de robustez
│   ├── robustness_module.py # Módulo principal de robustez
│   ├── metrics.py           # Métricas (CV, P95, Regret)
│   └── filters.py           # Filtros de soluciones robustas
│
├── learning/                # Aprendizaje por refuerzo
│   ├── rl_agent.py          # Agente PPO multi-objetivo
│   ├── environment.py       # Entorno Gym para BWF
│   ├── policy_network.py    # Red neuronal de política
│   └── reward.py            # Función de recompensa multi-objetivo
│
├── utils/                   # Utilidades
│   ├── logger.py            # Sistema de logging
│   ├── visualization.py     # Visualización de resultados
│   ├── io.py                # Lectura/escritura de archivos
│   └── parallel.py          # Utilidades de paralelización
│
├── data/                    # Datos del problema
│   └── README.md            # Instrucciones para datos
│
├── configs/                 # Configuraciones
│   ├── default_config.yaml  # Configuración por defecto
│   └── hyperparameters.yaml # Hiperparámetros
│
├── tests/                   # Tests unitarios
│   └── ...
│
├── scripts/                 # Scripts de ejecución
│   ├── run_full_pipeline.py # Pipeline completo
│   ├── run_optimization.py  # Solo optimización
│   └── run_analysis.py      # Análisis de resultados
│
├── main.py                  # Punto de entrada principal
├── requirements.txt         # Dependencias
└── setup.py                 # Instalación del paquete
```

## 🚀 Instalación

```bash
# Clonar repositorio
git clone https://github.com/uniandes/bwf-framework.git
cd bwf-framework

# Crear entorno virtual
python -m venv venv
source venv/bin/activate  # Linux/Mac
# venv\Scripts\activate   # Windows

# Instalar dependencias
pip install -r requirements.txt

# Instalar el paquete en modo desarrollo
pip install -e .
```

## 📖 Uso Básico

```python
from bwf_framework import BWFFramework

# Cargar configuración
framework = BWFFramework.from_config("configs/default_config.yaml")

# Cargar datos del sistema
framework.load_system_data("data/water_futures_battle-data/")

# Ejecutar pipeline completo
masterplan = framework.run()

# Guardar resultado
framework.save_masterplan("output/masterplan.yaml")
```

## 🔧 Pipeline de Ejecución

El framework ejecuta las siguientes fases:

1. **Exploración** (EMA Workbench): Análisis de acciones base y vulnerabilidades
2. **Pathways** (DAPP): Diseño de caminos adaptativos
3. **Optimización** (NSGA-III): Búsqueda de soluciones Pareto-óptimas
4. **Robustez**: Filtrado de soluciones robustas
5. **Aprendizaje** (RL-PPO): Entrenamiento de política adaptativa
6. **Selección** (TOPSIS): Selección final basada en preferencias

## 📊 Configuración

```yaml
# configs/default_config.yaml
framework:
  seed: 42
  n_workers: 4
  verbose: true

exploration:
  n_scenarios: 1000
  sampling: "LHS"

optimization:
  algorithm: "NSGA-III"
  population_size: 200
  n_generations: 500
  crossover_prob: 0.9
  mutation_prob: null  # auto: 1/n

surrogate:
  enabled: true
  n_initial: 100
  kernel: "ARD-RBF"
  uncertainty_threshold: 0.1

robustness:
  n_scenarios: 500
  cv_threshold: 0.20
  max_regret_threshold: 0.25

rl:
  algorithm: "PPO"
  n_episodes: 10000
  gamma: 0.99
  gae_lambda: 0.95
  clip_epsilon: 0.2
```

## 📈 Resultados

El framework genera:
- `masterplan.yaml`: Plan de intervenciones para la competencia
- `pareto_front.csv`: Frente de Pareto con todas las soluciones
- `robustness_report.json`: Métricas de robustez
- `rl_policy/`: Política entrenada del agente RL
- `visualizations/`: Gráficos y figuras

## 🧪 Tests

```bash
pytest tests/ -v
```

## 📚 Referencias

- Deb, K., & Jain, H. (2014). NSGA-III
- Haasnoot, M., et al. (2013). Dynamic Adaptive Policy Pathways
- Schulman, J., et al. (2017). Proximal Policy Optimization

## 👥 Equipo

Universidad de los Andes - Departamento de Ingeniería Industrial

## 📄 Licencia

MIT License
