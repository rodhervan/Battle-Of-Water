#!/usr/bin/env python3
"""
Script de prueba para verificar la carga de datos BWF.

Este script verifica que el framework puede cargar correctamente
los datos de la competencia.
"""

import sys
from pathlib import Path

# Agregar el directorio raíz al path
sys.path.insert(0, str(Path(__file__).parent.parent))

# Mock loguru si no está instalado
try:
    from loguru import logger
except ImportError:
    import logging
    logging.basicConfig(level=logging.INFO, format='[%(levelname)s] %(message)s')
    logger = logging.getLogger(__name__)

from utils.data_loader import BWFDataLoader


def main():
    # Ruta a los datos (relativa al directorio del script)
    data_path = Path(__file__).parent.parent.parent / "water_futures_battle-data"
    
    if not data_path.exists():
        print(f"❌ ERROR: No se encontró el directorio de datos: {data_path}")
        return 1
    
    print(f"📂 Cargando datos desde: {data_path}")
    print("=" * 60)
    
    # Cargar datos
    loader = BWFDataLoader(str(data_path))
    data = loader.load_all()
    
    # Mostrar resumen
    print("\n📊 RESUMEN DE DATOS CARGADOS")
    print("=" * 60)
    print(f"  • Fuentes (sources): {data['n_sources']}")
    print(f"  • Conexiones: {data['n_connections']}")
    print(f"  • Municipios: {data['n_municipalities']}")
    print(f"  • Provincias: {data['n_provinces']}")
    print(f"  • Redes EPANET: {len(data['network_files'])}")
    print()
    print(f"  • Año inicio: {data['start_year']}")
    print(f"  • Año fin: {data['end_year']}")
    print(f"  • Presupuesto nacional: €{data['national_budget']:,.0f}")
    
    # Mostrar detalles de fuentes
    if data['sources']:
        print("\n📍 FUENTES DE AGUA")
        print("-" * 40)
        for source_id, source in list(data['sources'].items())[:5]:
            print(f"  {source_id}: tipo={source['type']}, "
                  f"provincia={source['province']}, "
                  f"cap={source.get('capacity', 'N/A')}")
        if len(data['sources']) > 5:
            print(f"  ... y {len(data['sources']) - 5} más")
    
    # Mostrar redes EPANET
    if data['network_files']:
        print("\n🌊 REDES EPANET DISPONIBLES")
        print("-" * 40)
        for name, path in list(data['network_files'].items())[:5]:
            print(f"  • {name}: {Path(path).name}")
        if len(data['network_files']) > 5:
            print(f"  ... y {len(data['network_files']) - 5} más")
    
    # Mostrar conexiones
    if data['connections']:
        print("\n🔗 CONEXIONES")
        print("-" * 40)
        for conn_id, conn in list(data['connections'].items())[:3]:
            print(f"  {conn_id}: {conn['from']} → {conn['to']} ({conn['length']:.0f}m)")
        if len(data['connections']) > 3:
            print(f"  ... y {len(data['connections']) - 3} más")
    
    print("\n" + "=" * 60)
    print("✅ Datos cargados exitosamente!")
    print("=" * 60)
    
    return 0


if __name__ == "__main__":
    sys.exit(main())
