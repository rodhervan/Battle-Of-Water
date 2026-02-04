# Data Directory

Este directorio contiene los datos de la competencia BWF (Battle of the Water Futures).

## ✅ Estado Actual

El framework está configurado para cargar automáticamente los datos desde:
- **Ruta default**: `../water_futures_battle-data` (relativa al directorio `bwf_framework/`)
- **Symlink local**: `./data/water_futures_battle-data` → `../../water_futures_battle-data`

## Datos Cargados

El módulo `utils/data_loader.py` lee los siguientes archivos:

| Archivo | Descripción | Contenido |
|---------|-------------|-----------|
| `configuration.yaml` | Configuración global | Años, presupuesto |
| `sources/*.xlsx` | Fuentes de agua | Groundwater, Surface, Desalination |
| `connections/*.xlsx` | Conexiones de red | 1329 conexiones |
| `jurisdictions/*.xlsx` | Provincias y municipios | 12 provincias |
| `pipes/*.xlsx` | Opciones de tuberías | Diámetros, costos |
| `pumps/*.xlsx` | Opciones de bombas | Potencia, eficiencia |
| `epanet-networks/*.inp` | Redes hidráulicas | 13 archivos EPANET |

## Estructura de Datos BWF

```
water_futures_battle-data/
├── configuration.yaml          # Configuración global
├── masterplan.yaml             # Template de salida
├── connections/
│   └── connections-static_properties.xlsx
├── epanet-networks/
│   ├── drenthe-2025.inp
│   ├── flevoland-2025.inp
│   ├── fryslan-2025.inp
│   └── ... (13 provincias)
├── jurisdictions/
│   ├── jurisdictions-static_properties.xlsx
│   └── municipalities-dynamic_properties.xlsx
├── pipes/
│   ├── pipe_options-dynamic_properties.xlsx
│   └── pipe_options-static_properties.xlsx
├── pumps/
│   ├── pump_options-dynamic_properties.xlsx
│   └── pump_options-static_properties.xlsx
├── sources/
│   ├── desalination-dynamic_properties.xlsx
│   ├── groundwater-dynamic_properties.xlsx
│   ├── sources-static_properties.xlsx
│   └── surface_water-dynamic_properties.xlsx
└── water_utilities/
    └── water_utilities-static_properties.xlsx
```

## Uso en el Framework

```python
from utils.data_loader import BWFDataLoader

# Cargar datos
loader = BWFDataLoader("../water_futures_battle-data")
system_data = loader.load_all()

# Acceder a datos
print(f"Fuentes: {system_data['n_sources']}")
print(f"Conexiones: {system_data['n_connections']}")
print(f"Redes EPANET: {list(system_data['network_files'].keys())}")
```

## Verificar Carga de Datos

```bash
cd bwf_framework
python scripts/test_data_loading.py
```

## Referencia

- Competition: [Water Futures Battle](https://www.waterfutures.eu)
- GitHub: [Water Futures Repository](https://github.com/waterfutures/battle)
