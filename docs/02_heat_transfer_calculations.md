# 2. Heat-transfer calculations

All numbers here can be reproduced with `model/rig2.py` (design model) unless marked as the hand calculation. Design point: **160 W, 1.25 L/min, 31 °C room**.

## 2.1 The heat path as an electrical circuit

At steady state the same heat `Q` crosses every stage in series, like current through resistors. Temperature plays the role of voltage:

```
ΔT = Q · R      R_cond = L / (k A)      R_paste = t / (k_p A)      R_conv = 1 / (h A)
```

```
 Q = 160 W        R_blk 0.42      R_TIM 0.024  R_base 0.006  R_conv 0.091     R_rad 0.085
  (heaters) ──●──/\/\/\──●──/\/\/\──/\/\/\──/\/\/\──●──/\/\/\──┐
           T_h=134°C    T_s=62°C                    T_w=44°C          │
              │                                                       │
              └──── R_loss (insulation, rods, leak to room) ──────────┴── T∞ = 31 °C (room)
```

| Stage | Model | R [K/W] | Drop at 160 W |
| --- | --- | --- | --- |
| Al block, 120 mm of conduction | L/(kA), k = 180 W/m·K (alloy unknown) | 0.42 | 134 → 62 °C |
| Paste (100 µm, 2.65 W/m·K) + base + convection | t/(kA) + t/(kA) + 1/(hA) | 0.12 | 62 → 44 °C |
| Two radiators at 23 % fan | ε-NTU, G = 11.7 W/K | ≈ 0.085 | 44 → 31 °C |

The block is long on purpose. Two probes 20 mm apart turn it into a **heat-flux meter**:

```
Q_blk = k A (T1 − T2) / Δx        T_surface = T2 + (Δx_s / Δx)(T2 − T1)
```

with Δx = Δx_s = 20 mm, so the chip face is extrapolated one probe spacing below TC2.

## 2.2 Convection inside the waterbath

The waterbath is a 40 × 40 mm aluminium serpentine with a 6.35 mm channel. At 1.25 L/min, v = 0.66 m/s and **Re ≈ 6 900**, which is turbulent. We used the **Gnielinski** correlation, blended with **Hausen** (laminar, developing flow) near transition:

```
Nu = (f/8)(Re − 1000) Pr / [1 + 12.7 √(f/8) (Pr^(2/3) − 1)],    f = (0.79 ln Re − 1.64)^−2,    h = Nu k_w / D
```

The model gives **h ≈ 4 500 W/m²K**, so R_conv ≈ 0.09 K/W.

## 2.3 Why two radiators: the hand calculation

This is the core sizing argument, from `report/supporting/radiator_sizing_calculations.pdf`. Its assumptions are earlier than the final model's (1 L/min, one 120 mm radiator, fan at 1550 rpm), so its numbers differ slightly. The conclusion is the same.

**Step 1: rule of thumb.** Radiator makers size loops at roughly **120 mm of radiator per 80–100 W** (CORSAIR guide). For 160 W that means 1.6–2.0 radiators of 120 mm, so **one is too small and two are enough**.

**Step 2: temperature budget.** We wanted the block–waterbath interface at or below 75 °C with a 31 °C room. The whole chain from interface to room may therefore have at most:

```
R_tot ≤ (75 − 31) / 160 = 0.275 K/W
```

The waterbath side (convection 0.18, base 0.007, paste 0.008) already uses **0.195 K/W**, and the fan cannot change any of it. That leaves the radiator **at most 0.080 K/W**.

**Step 3: the radiator as a heat exchanger.** Each stream has a heat-capacity rate C = ṁ c_p, the watts it absorbs per kelvin of warming.

- Water at 1 L/min: C_w = 69 W/K, so it warms only 160/69 = 2.3 K.
- Air at full fan (33 CFM through the core): C_a = 18 W/K, so it warms 8.9 K.

The smaller C (the air) limits the exchanger: C_min = C_a and C_r = C_min / C_max = 0.26. The best any radiator could do is q_max = C_min (T_w,in − T∞). The effectiveness ε = q / q_max says how close a real one gets. For crossflow with both fluids unmixed:

```
ε = 1 − exp[ (NTU^0.22 / C_r) · (exp(−C_r NTU^0.78) − 1) ],     NTU = UA / C_min
1/UA = 1/(h_w A_w) + 1/(h_air A_air) = 0.017 + 0.059  →  UA = 13.3 W/K
```

The air side is 78 % of the resistance, which is why the **fan is the right control knob**. At full fan, NTU = 0.74 and ε = 0.49, so the radiator rejects ε C_min = 8.8 W per kelvin. The water must then enter at 31 + 160/8.8 = 49.3 °C. As a resistance from the mean water temperature:

```
R_rad = 1/(ε C_min) − 1/(2 C_w) = 1/8.8 − 1/138 ≈ 0.107 K/W
```

| Fan rpm | C_min (W/K) | C_r | NTU | ε | ε C_min (W/K) |
| --- | --- | --- | --- | --- | --- |
| 400 | 4.7 | 0.07 | 1.45 | 0.75 | 3.5 |
| 800 | 9.3 | 0.13 | 1.03 | 0.62 | 5.8 |
| 1200 | 14.0 | 0.20 | 0.84 | 0.54 | 7.5 |
| 1550 | 18.0 | 0.26 | 0.74 | 0.49 | 8.8 |

A faster fan **lowers ε** (the radiator looks smaller next to more air) but **raises ε C_min**, the watts rejected per kelvin. The second one is what cools the loop.

**Step 4: one radiator fails.** It needs 0.107 K/W against a budget of 0.080 K/W. R_tot comes to ≈ 0.30 K/W and T_int ≈ 79 °C, above the 75 °C limit. One radiator can hold 75 °C only up to ≈ 147 W, and the controller would have nothing left to adjust.

**Step 5: two radiators pass, with room to control.** The rejection conductance roughly doubles to ≈ 17.6 W/K, giving R_rad ≈ 0.050 K/W and T_int ≈ 70 °C at full fan. The 75 °C limit is still met at ≈ 815 rpm, so the fan has a real working range. Fan power scales with rpm³, so two fans at 815 rpm use about 0.29 of one fan's full-speed power.

**Step 6: why parallel.** The hand calculation assumed the water flowed through the radiators in series. We built them in **parallel**:
- both radiators see the hottest water, so each works across the full water-to-air ΔT;
- each branch carries half the flow, so each radiator's pressure drop falls to about a quarter (Δp ∝ v²);
- C_w per radiator halves to 34.5 W/K, which is still well above C_a, so ε only falls from 0.49 to ≈ 0.46.

**Step 7: check with the full model.**

![One vs two radiators](figures/F8_one_vs_two_radiators.png)

With the final parts, one radiator never reaches a 62 °C chip face even at 100 % fan, while two reach it at about 25 %. Two radiators also keep the water under its 60 °C limit at every fan speed.

## 2.4 Dynamics

For transients, the block is split into 7 lumped-capacitance nodes (heater zone + 6 × 20 mm slices) plus one water node (`Rig2` in `model/rig2.py`). A step in fan duty gives a first-order-plus-dead-time response with **τ = 531 s and θ = 38 s**. The block measured on the rig settled with τ = 516 s, which agrees.
