#!/usr/bin/env python3
"""
Battle of Water Futures - Visualización de Resultados
=====================================================

Script para visualizar los resultados del modelo AMPL BWF.

Uso:
    python visualize_results.py

Requisitos:
    pip install pandas matplotlib seaborn numpy
"""

import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import numpy as np
from pathlib import Path

# Configuración de estilo
sns.set_theme(style="whitegrid", palette="colorblind")
plt.rcParams['figure.figsize'] = (12, 8)
plt.rcParams['font.size'] = 10

def load_results():
    """Carga los archivos de resultados generados por AMPL."""

    results = {}

    # Archivo de función objetivo
    try:
        df_obj = pd.read_csv('results_objective.txt', sep=r'\s+')
        results['objective'] = df_obj
        print("✓ Archivo de objetivos cargado")
    except FileNotFoundError:
        print("✗ No se encontró results_objective.txt")
        results['objective'] = None

    # Archivo de deuda
    try:
        df_debt = pd.read_csv('results_debt.txt', sep=r'\s+')
        results['debt'] = df_debt
        print("✓ Archivo de deuda cargado")
    except FileNotFoundError:
        print("✗ No se encontró results_debt.txt")
        results['debt'] = None

    # Archivo de confiabilidad
    try:
        df_rel = pd.read_csv('results_reliability.txt', sep=r'\s+')
        results['reliability'] = df_rel
        print("✓ Archivo de confiabilidad cargado")
    except FileNotFoundError:
        print("✗ No se encontró results_reliability.txt")
        results['reliability'] = None

    # Archivo de infraestructura
    try:
        df_infra = pd.read_csv('results_infrastructure.txt', sep=r'\s+')
        results['infrastructure'] = df_infra
        print("✓ Archivo de infraestructura cargado")
    except FileNotFoundError:
        print("✗ No se encontró results_infrastructure.txt")
        results['infrastructure'] = None

    return results

def plot_objectives(results):
    """Gráfica los valores de la función objetivo."""

    if results['objective'] is None:
        print("No se puede graficar objetivos: datos no disponibles")
        return

    df = results['objective']

    # Crear figura con subplots
    fig, axes = plt.subplots(2, 2, figsize=(14, 10))
    fig.suptitle('Funciones Objetivo - Battle of Water Futures', fontsize=16, fontweight='bold')

    # Objetivo 1: Deuda
    ax1 = axes[0, 0]
    ax1.bar(['Deuda Final'], [df['Deuda'].iloc[0]], color='#d62728', alpha=0.7)
    ax1.set_ylabel('Euros (€)', fontsize=11)
    ax1.set_title('Objetivo 1: Deuda Acumulada', fontweight='bold')
    ax1.ticklabel_format(style='plain', axis='y')
    ax1.grid(axis='y', alpha=0.3)

    # Objetivo 2: Emisiones
    ax2 = axes[0, 1]
    ax2.bar(['Emisiones GHG'], [df['Emisiones'].iloc[0]], color='#2ca02c', alpha=0.7)
    ax2.set_ylabel('kg CO₂eq', fontsize=11)
    ax2.set_title('Objetivo 2: Emisiones Totales', fontweight='bold')
    ax2.ticklabel_format(style='plain', axis='y')
    ax2.grid(axis='y', alpha=0.3)

    # Objetivo 3: Confiabilidad
    ax3 = axes[1, 0]
    confiabilidad = df['Confiabilidad'].iloc[0] * 100
    ax3.bar(['Confiabilidad Mínima'], [confiabilidad], color='#1f77b4', alpha=0.7)
    ax3.set_ylabel('Porcentaje (%)', fontsize=11)
    ax3.set_title('Objetivo 3: Confiabilidad Mínima', fontweight='bold')
    ax3.set_ylim([0, 100])
    ax3.grid(axis='y', alpha=0.3)

    # Objetivo 4: Inequidad
    ax4 = axes[1, 1]
    inequidad = df['Inequidad'].iloc[0] * 100
    ax4.bar(['Inequidad Máxima'], [inequidad], color='#ff7f0e', alpha=0.7)
    ax4.set_ylabel('Porcentaje del ingreso (%)', fontsize=11)
    ax4.set_title('Objetivo 4: Inequidad Máxima', fontweight='bold')
    ax4.grid(axis='y', alpha=0.3)

    plt.tight_layout()
    plt.savefig('plot_objectives.png', dpi=300, bbox_inches='tight')
    print("✓ Gráfica guardada: plot_objectives.png")
    plt.show()

def plot_debt_evolution(results):
    """Gráfica la evolución de la deuda por provincia."""

    if results['debt'] is None:
        print("No se puede graficar deuda: datos no disponibles")
        return

    df = results['debt']

    # Crear figura
    fig, axes = plt.subplots(1, 2, figsize=(15, 6))
    fig.suptitle('Evolución de la Deuda por Provincia', fontsize=16, fontweight='bold')

    # Gráfica 1: Evolución temporal por escenario
    ax1 = axes[0]
    for scenario in df['Scenario'].unique():
        df_scenario = df[df['Scenario'] == scenario]
        for province in df_scenario['Province'].unique():
            df_prov = df_scenario[df_scenario['Province'] == province]
            ax1.plot(df_prov['Year'], df_prov['Debt'],
                    marker='o', label=f'{province} ({scenario})', alpha=0.7)

    ax1.set_xlabel('Año', fontsize=11)
    ax1.set_ylabel('Deuda (€)', fontsize=11)
    ax1.set_title('Evolución Temporal', fontweight='bold')
    ax1.legend(bbox_to_anchor=(1.05, 1), loc='upper left', fontsize=9)
    ax1.grid(True, alpha=0.3)
    ax1.ticklabel_format(style='plain', axis='y')

    # Gráfica 2: Deuda final por provincia (promedio de escenarios)
    ax2 = axes[1]
    df_final = df[df['Year'] == df['Year'].max()]
    debt_avg = df_final.groupby('Province')['Debt'].mean().sort_values()

    colors = plt.cm.viridis(np.linspace(0.2, 0.8, len(debt_avg)))
    bars = ax2.barh(debt_avg.index, debt_avg.values, color=colors, alpha=0.7)
    ax2.set_xlabel('Deuda Final Promedio (€)', fontsize=11)
    ax2.set_title('Deuda Final por Provincia', fontweight='bold')
    ax2.grid(axis='x', alpha=0.3)
    ax2.ticklabel_format(style='plain', axis='x')

    # Agregar valores en las barras
    for bar in bars:
        width = bar.get_width()
        ax2.text(width, bar.get_y() + bar.get_height()/2,
                f'{width:,.0f}', ha='left', va='center', fontsize=9)

    plt.tight_layout()
    plt.savefig('plot_debt_evolution.png', dpi=300, bbox_inches='tight')
    print("✓ Gráfica guardada: plot_debt_evolution.png")
    plt.show()

def plot_reliability(results):
    """Gráfica la confiabilidad por municipio."""

    if results['reliability'] is None:
        print("No se puede graficar confiabilidad: datos no disponibles")
        return

    df = results['reliability']

    # Calcular confiabilidad promedio por municipio (todos los años y escenarios)
    rel_avg = df.groupby('Municipality')['Reliability'].mean().sort_values()

    # Crear figura
    fig, axes = plt.subplots(1, 2, figsize=(15, 6))
    fig.suptitle('Confiabilidad del Servicio', fontsize=16, fontweight='bold')

    # Gráfica 1: Confiabilidad promedio por municipio
    ax1 = axes[0]
    colors = ['#d62728' if x < 0.95 else '#2ca02c' for x in rel_avg.values]
    bars = ax1.barh(rel_avg.index, rel_avg.values * 100, color=colors, alpha=0.7)
    ax1.set_xlabel('Confiabilidad Promedio (%)', fontsize=11)
    ax1.set_title('Promedio por Municipio', fontweight='bold')
    ax1.axvline(x=95, color='red', linestyle='--', linewidth=1, label='Umbral 95%')
    ax1.set_xlim([0, 100])
    ax1.legend()
    ax1.grid(axis='x', alpha=0.3)

    # Agregar valores en las barras
    for bar in bars:
        width = bar.get_width()
        ax1.text(width, bar.get_y() + bar.get_height()/2,
                f'{width:.2f}%', ha='left', va='center', fontsize=9)

    # Gráfica 2: Boxplot por escenario
    ax2 = axes[1]
    df_pivot = df.pivot_table(index=['Municipality', 'Year'],
                               columns='Scenario',
                               values='Reliability')

    box_data = [df[df['Scenario'] == sc]['Reliability'].values * 100
                for sc in df['Scenario'].unique()]
    bp = ax2.boxplot(box_data, labels=df['Scenario'].unique(), patch_artist=True)

    # Colorear boxplots
    for patch, color in zip(bp['boxes'], sns.color_palette("Set2", len(box_data))):
        patch.set_facecolor(color)
        patch.set_alpha(0.7)

    ax2.set_ylabel('Confiabilidad (%)', fontsize=11)
    ax2.set_title('Distribución por Escenario', fontweight='bold')
    ax2.axhline(y=95, color='red', linestyle='--', linewidth=1, label='Umbral 95%')
    ax2.set_ylim([0, 100])
    ax2.legend()
    ax2.grid(axis='y', alpha=0.3)

    plt.tight_layout()
    plt.savefig('plot_reliability.png', dpi=300, bbox_inches='tight')
    print("✓ Gráfica guardada: plot_reliability.png")
    plt.show()

def plot_infrastructure(results):
    """Gráfica las decisiones de infraestructura."""

    if results['infrastructure'] is None:
        print("No se puede graficar infraestructura: datos no disponibles")
        return

    df = results['infrastructure']

    # Crear figura
    fig, ax = plt.subplots(figsize=(12, 6))
    fig.suptitle('Capacidad Instalada de Fuentes de Agua', fontsize=16, fontweight='bold')

    # Preparar datos para gráfica de barras apiladas
    sources = df['Source'].unique()
    years = sorted(df['Year'].unique())

    # Crear matriz de capacidades
    capacity_matrix = np.zeros((len(sources), len(years)))
    for i, source in enumerate(sources):
        for j, year in enumerate(years):
            cap = df[(df['Source'] == source) & (df['Year'] == year)]['Capacity']
            if len(cap) > 0:
                capacity_matrix[i, j] = cap.iloc[0]

    # Crear gráfica de barras agrupadas
    x = np.arange(len(years))
    width = 0.15
    colors = sns.color_palette("husl", len(sources))

    for i, source in enumerate(sources):
        offset = width * (i - len(sources)/2 + 0.5)
        ax.bar(x + offset, capacity_matrix[i], width,
               label=source, color=colors[i], alpha=0.8)

    ax.set_xlabel('Año', fontsize=11)
    ax.set_ylabel('Capacidad (m³/año)', fontsize=11)
    ax.set_title('Capacidad por Fuente y Año', fontweight='bold')
    ax.set_xticks(x)
    ax.set_xticklabels(years)
    ax.legend(loc='upper left')
    ax.grid(axis='y', alpha=0.3)
    ax.ticklabel_format(style='plain', axis='y')

    plt.tight_layout()
    plt.savefig('plot_infrastructure.png', dpi=300, bbox_inches='tight')
    print("✓ Gráfica guardada: plot_infrastructure.png")
    plt.show()

def generate_summary_report(results):
    """Genera un reporte resumen en texto."""

    print("\n" + "="*70)
    print("REPORTE RESUMEN - BATTLE OF WATER FUTURES")
    print("="*70 + "\n")

    # Función objetivo
    if results['objective'] is not None:
        df = results['objective']
        print("FUNCIÓN OBJETIVO")
        print("-" * 70)
        print(f"  Valor total objetivo:     {df['Total'].iloc[0]:15.4f}")
        print(f"  Deuda final:              {df['Deuda'].iloc[0]:15,.2f} €")
        print(f"  Emisiones totales:        {df['Emisiones'].iloc[0]:15,.2f} kgCO₂")
        print(f"  Confiabilidad mínima:     {df['Confiabilidad'].iloc[0]:15.4f} ({df['Confiabilidad'].iloc[0]*100:.2f}%)")
        print(f"  Inequidad máxima:         {df['Inequidad'].iloc[0]:15.4f} ({df['Inequidad'].iloc[0]*100:.2f}%)")
        print()

    # Deuda
    if results['debt'] is not None:
        df = results['debt']
        df_final = df[df['Year'] == df['Year'].max()]
        print("DEUDA FINAL POR PROVINCIA")
        print("-" * 70)
        for province in df_final['Province'].unique():
            avg_debt = df_final[df_final['Province'] == province]['Debt'].mean()
            print(f"  {province:20s} {avg_debt:15,.2f} € (promedio)")
        print()

    # Confiabilidad
    if results['reliability'] is not None:
        df = results['reliability']
        rel_avg = df.groupby('Municipality')['Reliability'].mean()
        rel_min = df.groupby('Municipality')['Reliability'].min()

        print("CONFIABILIDAD POR MUNICIPIO")
        print("-" * 70)
        for municipality in rel_avg.index:
            avg = rel_avg[municipality]
            min_val = rel_min[municipality]
            status = "✓" if min_val >= 0.95 else "✗"
            print(f"  {status} {municipality:20s} Promedio: {avg*100:6.2f}%  Mínimo: {min_val*100:6.2f}%")
        print()

    # Infraestructura
    if results['infrastructure'] is not None:
        df = results['infrastructure']
        print("INFRAESTRUCTURA INSTALADA")
        print("-" * 70)
        for source in df['Source'].unique():
            df_source = df[df['Source'] == source]
            total_cap = df_source['Capacity'].max()
            print(f"  {source:20s} {total_cap:15,.0f} m³/año")
        print()

    print("="*70 + "\n")

def main():
    """Función principal."""

    print("\n" + "="*70)
    print("VISUALIZACIÓN DE RESULTADOS - BATTLE OF WATER FUTURES")
    print("="*70 + "\n")

    # Cargar resultados
    print("Cargando archivos de resultados...\n")
    results = load_results()

    if all(v is None for v in results.values()):
        print("\n✗ No se encontraron archivos de resultados.")
        print("Ejecuta primero el modelo AMPL con: ampl bwf_run.run\n")
        return

    print("\n" + "-"*70 + "\n")

    # Generar reporte de texto
    generate_summary_report(results)

    # Generar gráficas
    print("Generando visualizaciones...\n")

    plot_objectives(results)
    plot_debt_evolution(results)
    plot_reliability(results)
    plot_infrastructure(results)

    print("\n" + "="*70)
    print("VISUALIZACIÓN COMPLETADA")
    print("="*70 + "\n")
    print("Archivos generados:")
    print("  - plot_objectives.png")
    print("  - plot_debt_evolution.png")
    print("  - plot_reliability.png")
    print("  - plot_infrastructure.png")
    print()

if __name__ == "__main__":
    main()
