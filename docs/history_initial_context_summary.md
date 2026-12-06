# Context Transfer Document: Liquid Cooling System Analysis & Sizing

## 1. Project Overview & Objective

* **Target Application:** Liquid cooling loop sizing and thermal analysis for a high-performance CPU system equivalent to an **Intel Core i7 13th Gen** operating at a continuous thermal load of **$Q = 200\text{ W}$** (PL1/PL2 nominal heavy load).
* **Control Strategy:** 
  * The system has **two primary controllable parameters**: Water Flow Rate ($\dot{V}_w$) and Radiator Fan Speed ($\text{RPM}$).
  * **Operational Constraint:** The pump flow rate will **not** be adjusted dynamically during operation; it is set to a single fixed rate during initial system configuration and left constant. Radiator fan speed can be adjusted or set statically.
* **Goal:** Size the system, estimate key thermal and fluid mechanics parameters (e.g., heat transfer coefficients $h$, thermal resistances $R_{\text{th}}$, fluid temperature deltas), and evaluate system performance using carpet plots and sensitivity curves to choose optimal fixed operational settings.

---

## 2. System Architecture & Components (BOM)

| Component | Description / Specifications | Key Assumptions & Modeling Values |
| :--- | :--- | :--- |
| **Heat Source (CPU)** | Intel Core i7 13th Gen (LGA1700 footprint) | Thermal load $Q = 200\text{ W}$, IHS footprint $35\text{ mm} \times 35\text{ mm}$ ($1.225 \times 10^{-3}\text{ m}^2$). |
| **Thermal Interface Material (TIM)** | Commercial thermal paste | Bond line thickness $\sim 50\ \mu\text{m}$, effective thermal resistance $R_{\text{TIM}} \approx 0.060\text{ K/W}$. |
| **CPU Water Block** | Robu-style Aluminum micro-channel block ($40\text{ mm} \times 40\text{ mm}$) | Base plate thickness $t_{\text{base}} = 2\text{ mm}$, 6 parallel rectangular channels ($2\text{ mm} \times 6\text{ mm} \times 35\text{ mm}$), hydraulic diameter $D_h = 3.0\text{ mm}$. |
| **Radiator** | 240mm Aluminum cross-flow heat exchanger | 12 flat aluminum tubes ($D_h \approx 2.7\text{ mm}$), 18 FPI louvered fins, air-side surface area $A_{\text{air}} \approx 0.85\text{ m}^2$, liquid-side wetted area $A_w \approx 0.101\text{ m}^2$. |
| **Fans** | Dual $120\text{ mm}$ axial fans | Airflow scales linearly with RPM ($\sim 70\text{ CFM}$ combined open airflow at $2000\text{ RPM}$). |
| **Coolant & Loop** | Pure water / glycol-inhibitor mix in flexible tubing ($1/4''$ ID) | Properties evaluated at $35^\circ\text{C}$: $\rho = 993\text{ kg/m}^3$, $c_p = 4178\text{ J/(kg}\cdot\text{K)}$, $k = 0.625\text{ W/(m}\cdot\text{K)}$, $\mu = 6.53 \times 10^{-4}\text{ Pa}\cdot\text{s}$. |

---

## 3. Key Calculations & Analytical Model

### 3.1 Thermal Resistance Formulation
$$\begin{aligned}
T_{\text{CPU}} &= T_{\text{amb}} + Q \cdot \left( R_{\text{TIM}} + R_{\text{cond, block}} + R_{\text{conv, block}} \right) + \Delta T_{\text{rad, ambient}} \\
R_{\text{cond, block}} &= \frac{t_{\text{base}}}{k_{\text{Al}} \cdot A_{\text{IHS}}} = \frac{0.002}{205 \times 1.225 \times 10^{-3}} = 0.008\text{ K/W} \\
R_{\text{conv, block}} &= \frac{1}{h_{\text{block}} \cdot A_{\text{wetted, block}}}
\end{aligned}$$

### 3.2 Water Block Convection Coeff. ($h_{\text{block}}$)
* **Hydraulic Diameter:** $D_h = \frac{4(0.002 \times 0.006)}{2(0.002 + 0.006)} = 0.003\text{ m } (3.0\text{ mm})$
* **Reynolds Number at 2.0 L/min:**
  $$\text{Re}_{\text{block}} = \frac{\rho_w v_w D_h}{\mu_w} \approx 2112 \quad (\text{Laminar duct flow})$$
* **Nusselt Number with Entrance Correction:** $\text{Nu}_{\text{block}} \approx 15.95$
* **Convection Coefficient:** $h_{\text{block}} = \frac{\text{Nu}_{\text{block}} \cdot k_w}{D_h} = \mathbf{3,320\text{ W/(m}^2\cdot\text{K)}}$
* **Convection Resistance:** $R_{\text{conv, block}} \approx 0.090\text{ K/W}$

### 3.3 Radiator Heat Exchanger ($\varepsilon\text{-NTU}$ Method)
* **Water-Side Coeff. ($h_{\text{rad, w}}$):** At $2.0\text{ L/min}$ across 12 tubes, $\text{Re} \approx 483$, $h_{\text{rad, w}} \approx \mathbf{1,185\text{ W/(m}^2\cdot\text{K)}}$.
* **Air-Side Coeff. ($h_{\text{rad, air}}$):** Dual fans at $1500\text{ RPM}$ push $\sim 52.5\text{ CFM}$, $h_{\text{rad, air}} \approx \mathbf{35.3\text{ W/(m}^2\cdot\text{K)}}$.
* **Overall Conductance ($UA_{\text{rad}}$):** $UA_{\text{rad}} = \left( \frac{1}{h_{\text{rad,w}} A_w} + \frac{1}{\eta_o h_{\text{rad,air}} A_{\text{air}}} \right)^{-1} \approx \mathbf{24.0\text{ W/K}}$.
* **Effectiveness ($\varepsilon$):** $\text{NTU} = \frac{UA_{\text{rad}}}{C_{\text{min}}} = 0.811 \implies \varepsilon \approx \mathbf{0.524} \quad (52.4\%)$.

---

## 4. Calculated Parameter Summary at Nominal Point

**Operating Conditions:** $Q = 200\text{ W}$, Flow Rate $= 2.0\text{ L/min}$, Fan Speed $= 1500\text{ RPM}$, $T_{\text{amb}} = 25^\circ\text{C}$.

| Parameter | Symbol | Nominal Value | Unit |
| :--- | :--- | :--- | :--- |
| Water Block Convection Coeff. | $h_{\text{block}}$ | **3,320** | $\text{W/(m}^2\cdot\text{K)}$ |
| Radiator Water-Side Coeff. | $h_{\text{rad, w}}$ | **1,185** | $\text{W/(m}^2\cdot\text{K)}$ |
| Radiator Air-Side Coeff. | $h_{\text{rad, air}}$ | **35.3** | $\text{W/(m}^2\cdot\text{K)}$ |
| Thermal Interface Resistance | $R_{\text{TIM}}$ | **0.060** | $\text{K/W}$ |
| Total Water Block Resistance | $R_{\text{block}}$ | **0.158** | $\text{K/W}$ |
| Radiator Conductance | $UA_{\text{rad}}$ | **24.0** | $\text{W/K}$ |
| Radiator Effectiveness | $\varepsilon$ | **0.524** | -- |
| Loop Coolant Temp Delta | $\Delta T_w$ | **1.45** | $^\circ\text{C}$ |
| Bulk Fluid Equilibrium Temp | $T_{w, \text{mean}}$ | **37.2** | $^\circ\text{C}$ |
| **CPU Junction Temperature** | $T_{\text{CPU}}$ | **68.7** | $^\circ\text{C}$ |

---

## 5. Main Conclusions & Sizing Recommendations

1. **Fixed Flow Rate Recommendation:** Set the pump to **$1.8 - 2.2\text{ L/min}$** ($\sim 0.5 - 0.6\text{ GPM}$).
   * *Reasoning:* Increasing flow rate above $2.5\text{ L/min}$ provides less than a $1.5^\circ\text{C}$ improvement in CPU temperature while significantly increasing pump acoustic noise and pressure head. Operating below $1.0\text{ L/min}$ causes steep rises in CPU temperature.
2. **Fan Speed Setting:** Operating fans at **$1400 - 1600\text{ RPM}$** maintains CPU junction temperature around **$68.7^\circ\text{C}$**, leaving $> 20^\circ\text{C}$ headroom below thermal throttling threshold ($95-100^\circ\text{C}$).
3. **Material & Chemical Compatibility Warning:** Because both the radiator and the Robu CPU block are **Aluminum**, the loop must use anti-corrosion coolant inhibitors (e.g., glycol with aluminum-safe additives) to prevent galvanic corrosion and oxidation over time.