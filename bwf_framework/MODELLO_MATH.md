# FORMULACIÓN MATEMÁTICA DEL PROBLEMA BWF

# 1. NATURALEZA DEL PROBLEMA
El BWF es un problema de optimización estocástica multi-objetivo multi-etapa con incertidumbre profunda, que se formula como:

$$
\min_{\mathbf{x} \in \mathcal{X}} \mathbf{F}(\mathbf{x}, \boldsymbol{\xi}) = \begin{pmatrix}
F_1(\mathbf{x}, \boldsymbol{\xi}) \
F_2(\mathbf{x}, \boldsymbol{\xi}) \
F_3(\mathbf{x}, \boldsymbol{\xi}) \
F_4(\mathbf{x}, \boldsymbol{\xi})
\end{pmatrix}
$$

donde $\boldsymbol{\xi} \in \Xi$ representa el vector de parámetros inciertos (sin distribución de probabilidad conocida).

# 2. CONJUNTOS Y PARÁMETROS

## 2.1 Conjuntos Fundamentales
$\mathcal{W} = {w_1, \ldots, w_{12}}$: Empresas de agua (12 provincias)

$\mathcal{M} = {m_1, \ldots, m_{|\mathcal{M}|}}$: Municipios (nodos de demanda, ~300-400)

$\mathcal{S} = \mathcal{S}_g \cup \mathcal{S}_s \cup \mathcal{S}_d$: Fuentes de agua

$\mathcal{S}_g$: Agua subterránea (groundwater)

$\mathcal{S}_s$: Agua superficial (surface water)

$\mathcal{S}_d$: Desalinización

$\mathcal{C}$: Conexiones (tuberías potenciales)

$\mathcal{P}$: Estaciones de bombeo

$\mathcal{Y} = {2025, 2026, \ldots, 2100}$: Horizonte temporal (75 años)

$\mathcal{T} = {1, 2, 3}$: Etapas de decisión (cada 25 años)


## 2.2 Opciones de Infraestructura

$\mathcal{O}_{\text{pipe}} = {\text{PI01}, \ldots, \text{PI10}}$: 

Opciones de tuberías

Diámetros: 200-2000 mm

Materiales: PVC, Acero soldado

Características: $(\phi_{pi}, k_{pi}, C_{pi}, E_{pi}, L_{pi}^{\min}, L_{pi}^{\max})$

$\mathcal{O}_{\text{pump}} = {\text{PU01}, \ldots, \text{PU04}}$: 

Opciones de bombas

Características: $(Q_{pu}^{\text{nom}}, H_{pu}, \eta_{pu}, L_{pu})$

## 2.3 Parámetros Ciertos

$B(y)$: Presupuesto nacional en año $y$ (€1B base)

$T = 75$ años: Horizonte de planificación

$P_{\min} = 30$ m: Presión mínima de servicio (restricción EPANET)

$\rho = 1000$ kg/m³: Densidad del agua

$g = 9.81$ m/s²: Aceleración gravitacional

## 2.4 Parámetros Inciertos $\boldsymbol{\xi}$
$$
\boldsymbol{\xi} = \begin{pmatrix}
\boldsymbol{\xi}{\text{pop}}(y, m) \
\boldsymbol{\xi}{\text{clim}}(y, d) \
\boldsymbol{\xi}{\text{energy}}(y, t) \
\boldsymbol{\xi}{\text{reg}}(y, s) \
\boldsymbol{\xi}_{\text{constr}}(s)
\end{pmatrix}
$$

donde:

$\boldsymbol{\xi}_{\text{pop}}(y, m)$: Población del municipio $m$ en año $y$

$\boldsymbol{\xi}_{\text{clim}}(y, d)$: Variables climáticas (temperatura, precipitación, evapotranspiración) día $d$ año $y$

$\boldsymbol{\xi}_{\text{energy}}(y, t)$: Precio electricidad (€/kWh) en hora $t$ año $y$

$\boldsymbol{\xi}_{\text{reg}}(y, s)$: Permisos de extracción para fuente $s$ en año $y$

$\boldsymbol{\xi}_{\text{constr}}(s)$: Tiempo de construcción de 
fuente $s$ (5-10 años para desalinización)


# 3. VARIABLES DE DECISIÓN

3.1 Políticas (Reglas Operacionales)

Asignación del Presupuesto Nacional:
$$
\boldsymbol{\alpha}(y) = (\alpha_1(y), \ldots, \alpha_{12}(y)) \quad \text{donde} \quad \sum_{w=1}^{12} \alpha_w(y) = 1, \quad \alpha_w(y) \geq 0
$$

Reducción de NRW por Empresa:
$$
\text{Budget}w^{\text{NRW}}(y) \in \mathbb{R}+, \quad \text{Strategy}_w^{\text{NRW}} \in {\text{BY_LEAK_CLASS}, \text{BY_POPULATION}, \text{CUSTOM}}
$$

Precios del Agua:
$$
P_w^{\text{fixed}}(y) \in \mathbb{R}+ \quad [\text{€/conexión/año}], \quad P_w^{\text{var}}(y) \in \mathbb{R}+ \quad [\text{€/m}^3]
$$

3.2 Intervenciones (Modificaciones Físicas)
Apertura de fuentes:
$$
x_s^{\text{open}}(y) \in {0, 1}, \quad Q_s^{\text{cap}}(y) \in \mathbb{R}_+ \quad [\text{m}^3/\text{año}]
$$
sujeto a:
$$
\begin{cases}
Q_s^{\text{cap}} \leq 1.3 \cdot \text{Permit}_s & \text{si } s \in \mathcal{S}_g \
8 \times 10^6 \leq Q_s^{\text{cap}} \leq 45 \times 10^6 & \text{si } s \in \mathcal{S}_s \
8 \times 10^6 \leq Q_s^{\text{cap}} \leq 50 \times 10^6 & \text{si } s \in \mathcal{S}_d
\end{cases}
$$

Instalación de tuberías:
$$
x_c^{\text{pipe}}(y) \in \mathcal{O}_{\text{pipe}} \cup {\text{NULL}}
$$

Instalación de bombas:
$$
x_p^{\text{pump}}(y) \in \mathcal{O}{\text{pump}}, \quad n_p^{\text{pump}}(y) \in \mathbb{Z}+
$$

Instalación de paneles solares:
$$
Q_s^{\text{solar}}(y) \in \mathbb{R}_+ \quad [\text{kW}]
$$

4. MODELO DE DEMANDA DE AGUA
4.1 Demanda Total
$$
D_m^{\text{total}}(y, d) = D_m^{\text{billable}}(y, d) + D_m^{\text{NRW}}(y, d)
$$

4.2 Demanda Facturable
$$
D_m^{\text{billable}}(y, d) = D_m^{\text{households}}(y, d) + D_m^{\text{business}}(y, d)
$$

Generada mediante proceso de tres fases:

Volumen anual: Basado en población y número de negocios
Perfil horario: Asignación de patrones normalizados
Modulación climática: Ajuste por temperatura máxima anual
4.3 Agua No Contabilizada (NRW)
Longitud de red interna:
$$
L_m^{\text{IDN}}(y) = 57.7 \times 10^{-4} \times \text{Pop}_m(y) \quad [\text{km}]
$$

Edad promedio de la red:
$$
\text{Age}_m^{\text{IDN}}(y) \in [0, \infty)
$$

Clase de NRW:
$$
\text{Class}_m(y) = \begin{cases}
A & \text{si Age}_m \in [0, 25) \
B & \text{si Age}_m \in [25, 43) \
C & \text{si Age}_m \in [43, 54) \
D & \text{si Age}_m \in [54, 60) \
E & \text{si Age}_m \geq 60
\end{cases}
$$

Demanda NRW:
$$
D_m^{\text{NRW}}(y, d) = \min\left(f_{\text{Class}_m(y), d}^{\text{NRW}} \times L_m^{\text{IDN}}(y), ; 2 \times D_m^{\text{billable}}(y, d)\right)
$$

donde $f_{\text{class}, d}^{\text{NRW}}$ es un factor estocástico diario específico de la clase.

5. MODELO DE COSTOS
5.1 Costos de Capital (CAPEX)
Fuentes:
$$
\text{CAPEX}s^{\text{source}}(y) = \begin{cases}
C{\text{size}}^{g} \times Q_s^{\text{cap}} & s \in \mathcal{S}g \
C{\text{size}}^{s}(y) \times Q_s^{\text{cap}} & s \in \mathcal{S}s \
C{\text{size}}^{d}(y) \times Q_s^{\text{cap}} & s \in \mathcal{S}_d
\end{cases}
$$

Tuberías:
$$
\text{CAPEX}c^{\text{pipe}}(y) = C{pi}(y) \times L_c \quad \text{donde } pi = x_c^{\text{pipe}}(y)
$$

Bombas:
$$
\text{CAPEX}p^{\text{pump}}(y) = C{pu}(y) \times n_p^{\text{pump}}(y) \quad \text{donde } pu = x_p^{\text{pump}}(y)
$$

Paneles solares:
$$
\text{CAPEX}s^{\text{solar}}(y) = C{\text{solar}}(y) \times Q_s^{\text{solar}}(y) \quad [\text{€/kW}]
$$

5.2 Costos Operativos (OPEX)
Producción de agua en fuente $s$:
$$
\text{OPEX}_s(y) = C_s^{\text{fixed}}(y) + c_s^{\text{energy}}(y) \cdot V_s(y) + c_s^{\text{non-energy}}(y) \cdot V_s(y) + c_s^{\text{extra}}(y) \cdot \max(0, V_s(y) - V_s^{\text{target}})
$$

donde:

$V_s(y) = \sum_{d \in y} \sum_{h=1}^{24} Q_s(y, d, h)$: Volumen 

producido anual

$V_s^{\text{target}} = Q_s^{\text{cap}} \times f_{\text{target}}$: 
Capacidad objetivo

$c_s^{\text{energy}}(y)$: Costo volumétrico energético [€/m³]

Energía de bombeo:
$$
E_p(y) = \sum_{d \in y} \sum_{h=1}^{24} \frac{\rho \cdot g \cdot Q_p(y, d, h) \cdot H_p(y, d, h)}{\eta_p} \quad [\text{kWh}]
$$

Costo energético con solar:
$$
\text{OPEX}p^{\text{energy}}(y) = \sum{h} \max(0, E_p(y, h) - E_p^{\text{solar}}(y, h)) \times P_{\text{elec}}(y, h)
$$


# 6. MODELO FINANCIERO

6.1 Balance Financiero por Empresa
$$
F_w(y+1) = F_w(y) + \underbrace{B(y) \cdot \alpha_w(y)}{\text{Presupuesto}} - \underbrace{\text{CAPEX}w(y)}{\text{Inversión}} - \underbrace{\text{OPEX}w(y)}{\text{Operación}} - \underbrace{I_w(y)}{\text{Intereses}} + \underbrace{\text{REV}w(y)}{\text{Ingresos}}
$$

6.2 Deuda Acumulada
$$
D_w(y+1) = D_w(y) \cdot (1 + r) + \max(0, -F_w(y))
$$

donde $r$ es la tasa de interés de bonos.

6.3 Ingresos por Tarifas
$$
\text{REV}w(y) = \sum{m \in w} \left[ P_w^{\text{fixed}}(y) \cdot N_m^{\text{conexiones}}(y) + P_w^{\text{var}}(y) \cdot D_m^{\text{billable}}(y) \right]
$$

# 7. MODELO DE EMISIONES GHG

7.1 Emisiones Totales
$$
\text{GHG}_w(y) = \text{GHG}_w^{\text{emb}}(y) + \text{GHG}_w^{\text{op}}(y)
$$

7.2 Emisiones Embebidas (Construcción)
$$
\text{GHG}w^{\text{emb}}(y) = \sum{c \in \mathcal{C}w} \mathbb{1}{c \text{ activada en } y} \cdot EF_{pi}(y) \cdot L_c \quad [\text{tCO}_2\text{eq}]
$$

7.3 Emisiones Operacionales
$$
\text{GHG}w^{\text{op}}(y) = \sum{h=1}^{8760} \left[ \sum_{s \in \mathcal{S}w} E_s(h) \cdot \text{EF}{\text{grid}}(y, h) + \sum_{p \in \mathcal{P}w} E_p(h) \cdot \text{EF}{\text{grid}}(y, h) \right]
$$

donde $\text{EF}_{\text{grid}}(y, h)$ es el factor de emisiones de la red eléctrica [tCO₂eq/kWh].

Reducción por solar:
$$
\text{GHG}w^{\text{op, net}}(y) = \text{GHG}w^{\text{op}}(y) - \sum{s} E_s^{\text{solar}}(y) \cdot \text{EF}{\text{grid}}(y)
$$

# 8. FUNCIONES OBJETIVO

8.1 Viabilidad Financiera
$$
F_1(\mathbf{x}, \boldsymbol{\xi}) = \sum_{w \in \mathcal{W}} D_w(T) \quad [\text{€}]
$$

Objetivo: Minimizar deuda acumulada al final del horizonte ($y = 2100$).

8.2 Emisiones de GHG
$$
F_2(\mathbf{x}, \boldsymbol{\xi}) = \sum_{y=2025}^{2100} \sum_{w \in \mathcal{W}} \text{GHG}_w(y) \quad [\text{tCO}_2\text{eq}]
$$

Objetivo: Minimizar emisiones totales acumuladas.

8.3 Confiabilidad del Servicio
$$
\text{Rel}_m(y) = 1 - \frac{U_m(y)}{D_m^{\text{billable}}(y)}
$$

donde $U_m(y)$ es la demanda no entregada (unmet demand).

$$
F_3(\mathbf{x}, \boldsymbol{\xi}) = -\min_{m \in \mathcal{M}, y \in \mathcal{Y}} \text{Rel}_m(y)
$$

Objetivo: Maximizar la mínima confiabilidad (criterio minimax).

8.4 Asequibilidad y Equidad
$$
AF_w(y) = \frac{P_w^{\text{fixed}}(y) + P_w^{\text{var}}(y) \cdot D^{\text{life}}}{DI_w^{p20}(y)}
$$

donde:

$D^{\text{life}}$: Volumen de subsistencia (mínimo necesario)
$DI_w^{p20}(y)$: Percentil 20 del ingreso disponible en provincia $w$
$$
F_4(\mathbf{x}, \boldsymbol{\xi}) = \max_{w \in \mathcal{W}, y \in \mathcal{Y}} AF_w(y)
$$

Objetivo: Minimizar la máxima inequidad (criterio minimax).

# 9. RESTRICCIONES

9.1 Restricciones Hidráulicas (EPANET PDA)
$$
g_{\text{hidráulica}}(\mathbf{x}, y, d, h) = \begin{cases}
P_m(y, d, h) \geq P_{\min} = 30 \text{ m} & \forall m \in \mathcal{M} \
V_m(y, d, h) \leq \gamma \cdot D_m(y, d, h) & \forall m \in \mathcal{M} \
Q_c(y, d, h) \leq Q_c^{\max}(\phi_c, \Delta P_c) & \forall c \in \mathcal{C}
\end{cases}
$$

Verificadas mediante simulación Pressure-Driven Analysis (PDA) en EPANET.

9.2 Restricciones de Capacidad de Fuentes
Agua subterránea:
$$
V_s(y) \leq \text{Permit}_s(y) \times 1.3 \quad \forall s \in \mathcal{S}_g
$$

Penalización por sobreextracción:
$$
\text{Penalty}s(y) = c{\text{penalty}} \times \max(0, V_s(y) - \text{Permit}_s(y))
$$

Agua superficial:
$$
\text{Availability}s(y, d) = f(\text{Flow}{\text{river}}(y, d), T_{\text{min}})
$$

La fuente se cierra temporalmente si el caudal del río cae bajo umbral ambiental.

9.3 Restricciones de Presupuesto
$$
\sum_{w \in \mathcal{W}} \text{CAPEX}w(y) \leq B(y) + \sum{w} \max(0, F_w(y-1))
$$

9.4 Restricciones de Vida Útil
Tuberías:
$$
\text{Age}c(y) \leq L{pi}^{\max} \implies \text{Reemplazo necesario}
$$

Bombas:
$$
\text{Age}p(y) \leq L{pu} \implies \text{Reemplazo necesario}
$$

9.5 Restricciones Lógicas
Una fuente cerrada no puede reabrirse:
$$
x_s^{\text{close}}(y) = 1 \implies x_s^{\text{open}}(y') = 0 \quad \forall y' > y
$$

Tiempo de construcción incierto:
$$
x_s^{\text{open}}(y) = 1 \implies s \text{ disponible en } y + \boldsymbol{\xi}_{\text{constr}}(s)
$$

# 10. ESTRUCTURA MULTI-ETAPA
10.1 Planificación Adaptativa
El problema se resuelve en 3 etapas de 25 años:

Etapa 1 (2025-2050):
$$
\mathbf{x}1^* = \argmin{\mathbf{x}_1 \in \mathcal{X}_1} \mathbf{F}(\mathbf{x}_1, \boldsymbol{\xi})
$$

Al final de la etapa 1, se revelan observaciones:
$$
\mathcal{O}_1 = {D_w(y), \text{GHG}_w(y), \text{Rel}m(y), \boldsymbol{\xi}{\text{realizado}}(y) : y \in [2025, 2050]}
$$

Etapa 2 (2050-2075):
$$
\mathbf{x}2^* = \argmin{\mathbf{x}_2 \in \mathcal{X}_2(\mathbf{x}_1^, \mathcal{O}_1)} \mathbf{F}(\mathbf{x}_1^ \cup \mathbf{x}_2, \boldsymbol{\xi})
$$

Etapa 3 (2075-2100):
$$
\mathbf{x}3^* = \argmin{\mathbf{x}_3 \in \mathcal{X}_3(\mathbf{x}_1^, \mathbf{x}_2^, \mathcal{O}_2)} \mathbf{F}(\mathbf{x}_1^* \cup \mathbf{x}_2^* \cup \mathbf{x}_3, \boldsymbol{\xi})
$$

10.2 Información Perfecta vs. Adaptativa
Benchmark (información perfecta):
$$
\mathbf{x}^{*,\text{perfect}} = \argmin_{\mathbf{x} \in \mathcal{X}} \mathbf{F}(\mathbf{x}, \boldsymbol{\xi}_{\text{conocido}})
$$

Enfoque adaptativo (realista):
$$
\mathbf{x}^{,\text{adapt}} = (\mathbf{x}_1^, \mathbf{x}_2^(\mathcal{O}_1), \mathbf{x}_3^(\mathcal{O}_1, \mathcal{O}_2))
$$

# 11. MANEJO DE INCERTIDUMBRE
11.1 Incertidumbre Profunda
El espacio de incertidumbre $\Xi$ NO tiene distribución de probabilidad conocida:
$$
\boldsymbol{\xi} \in \Xi, \quad P(\boldsymbol{\xi}) = \text{DESCONOCIDA}
$$

11.2 Métricas de Robustez
Peor caso (Wald):
$$
\text{Robustez}(\mathbf{x}) = \max_{\boldsymbol{\xi} \in \Xi} F_i(\mathbf{x}, \boldsymbol{\xi})
$$

Arrepentimiento (Regret):
$$
\text{Regret}(\mathbf{x}, \boldsymbol{\xi}) = F_i(\mathbf{x}, \boldsymbol{\xi}) - \min_{\mathbf{x}' \in \mathcal{X}} F_i(\mathbf{x}', \boldsymbol{\xi})
$$

Satisficing:
$$
\text{Satisficing}(\mathbf{x}) = \frac{1}{|\Xi|} \sum_{\boldsymbol{\xi} \in \Xi} \mathbb{1}_{F_i(\mathbf{x}, \boldsymbol{\xi}) \leq \tau_i}
$$

11.3 Generación de Escenarios
Conjunto de escenarios representativos:
$$
\Xi_{\text{sample}} = {\boldsymbol{\xi}_1, \ldots, \boldsymbol{\xi}_N}
$$

Técnicas:

* Latin Hypercube Sampling (LHS)
* Sobol sequences
* Scenario tree reduction


# 12. COMPLEJIDAD COMPUTACIONAL
12.1 Dimensionalidad
Variables de decisión:

Políticas: $O(12 \times 75) \approx 900$ variables continuas
Intervenciones: $O(|\mathcal{S}| + |\mathcal{C}| + |\mathcal{P}|) \times 75 \approx 50,000$ variables binarias/discretas
Espacio de estados:
$$
|\mathcal{X}| \approx 2^{50,000} \times \mathbb{R}^{900} \implies \text{Intratable para métodos exactos}
$$

12.2 Evaluación de Soluciones

Cada evaluación requiere:

Simulación EPANET (8760 horas/año × 75 años): $O(10^3)$ segundos
Cálculo de costos y emisiones: $O(10^1)$ segundos
Múltiples escenarios: $\times N_{\text{scenarios}}$
Tiempo estimado por evaluación: 15-30 minutos

12.3 Necesidad de Surrogate Models
Para algoritmos evolutivos (NSGA-III, MOEA/D) que requieren $10^4$-$10^5$ evaluaciones:
$$
\text{Tiempo total} \approx 10^4 \times 20 \text{ min} = 138 \text{ días} \implies \text{INVIABLE}
$$

Solución: Modelos Gaussian Process (GP) como surrogates con $<1$ segundo/evaluación.

# 13. RESUMEN DE LA FORMULACIÓN
El BWF es un problema de optimización multi-objetivo bajo incertidumbre profunda con:

Característica	Especificación
* Tipo	Multi-objetivo, multi-etapa, estocástico
* Objetivos	4 (minimizar)
* Variables	~50,000 (binarias/discretas/continuas)
* Restricciones	Hidráulicas (EPANET PDA), presupuestarias, lógicas
* Incertidumbres	Población, clima, energía, regulación, construcción
* Horizonte	75 años (3 etapas de 25 años)
* Escala	12 provincias, ~350 municipios, ~100 fuentes, ~500 conexiones
* Complejidad	NP-hard, espacio continuo-discreto mixto


Enfoque	Algoritmos metaheurísticos + simulación + surrogate models
Esta formulación requiere métodos híbridos que combinen:

Algoritmos evolutivos multi-objetivo (NSGA-III/MOEA/D)
Planificación adaptativa (DAPP)
Modelos surrogate (Gaussian Processes)
Aprendizaje por refuerzo (PPO multi-objetivo)
Análisis de robustez bajo incertidumbre profunda