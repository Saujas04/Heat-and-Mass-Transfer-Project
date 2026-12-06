# 8. Error analysis

## 1. Why the block shows 125 W instead of 160 W

The 160 W is the HMI setting, not a measurement. Heat is lost in three places before it reaches the probe section, and the measurement itself has uncertainty on top.

**Loss 1: heat lost to the surroundings.** The block is not perfectly insulated. Heat leaks through the wool and foil, and out of the top around the heater leads. Treat the 25 mm wool jacket (k ≈ 0.04 W/m·K) as a conduction resistance in series with outside convection: R_loss ≈ 19 K/W. The sides then lose about 2–3 W, and the model puts the total near **6–7 W**.

**Loss 2: the insulation itself is still heating up.** The wool has to warm through its whole thickness before it stops absorbing heat.

```
α_wool = k/(ρc) ≈ 0.04/(128 × 1070) ≈ 2.9×10⁻⁷ m²/s      t ~ L²/α ≈ 0.025² / 2.9×10⁻⁷ ≈ 2200 s ≈ 36 min
```

The heated part of the run lasted only 25 min, so **the insulation was still in its transient stage**. The aluminium above the probes (426 J/K) was also still storing heat: about 35 W at 8 min, 6 W on average over the window, and 4 W at the end.

**Loss 3: uninsulated clamping rods.** The two steel rods that press the block onto the waterbath stick out of the insulation at the hot end. Bare metal there behaves like fins. We did not measure this loss.

![Clamping rods](images/block_clamping_rods.jpg)

**Measurement uncertainty:**

| Cause | Effect on Q |
| --- | --- |
| Real heater power below 160 W: 0.1 Ω of wiring gives 12 A and 130 W; a supply sag to 11.4 V gives 144 W; heaters are ±10 % | likely the main cause |
| Aluminium k unknown: 6061 ≈ 167, 6063 ≈ 200, cast 100–150 W/m·K | ±15 % or more |
| Probe spacing 20 ± 1 mm; a 1 K mismatch between uncalibrated probes on a 9–10 K difference | ±10–15 % |
| Not 1-D (see section 5) | < 3 % |

The combined uncertainty is about ±20 %, the same size as the 22 % gap.

![Heat balance](figures/F3_heat_balance.png)

## 2. K-type channels read low

At power-on, TC1, TC2 and TC6 dropped 7–20 °C within 30 s. That is impossible: the water was at 24 °C, so the block could not cool below that. On the bench, with no block and no heaters, the same MAX6675 boards read 8–9 °C at room temperature and recovered once warm. So the heater current is not the cause. The likely causes are the converter boards (possibly counterfeit) or weak junctions. The heat-flow reading depends only on the *difference* TC1 − TC2.

## 3. TC3 is wired with reversed polarity

TC3 *fell* from 25.3 to 16.7 °C while the water was being heated. A reversed thermocouple reads about 2·T_cj − T, where T_cj is the cold-junction (board) temperature. Requiring the corrected TC3 to match TC5 gives T_cj = **22.9 ± 0.1 °C**, nearly constant across the whole window and plausible for the board. The HMI's "Q water 1205 W" is therefore invalid.

![TC3 polarity](figures/F7_tc3_polarity.png)

## 4. Flow rate

The meter read **0.26 L/min**. The value entered in the HMI was 1.26 L/min, and the model predicts 1.25.

| Check | At 0.26 L/min (meter) | At 1.26 L/min (entered) |
| --- | --- | --- |
| Radiator heat, ṁ c_p (TC4 − TC5) with ΔT = 5.4 K | ≈ 99 W: plausible | ≈ 476 W: three times the input, impossible |
| Water heat with the polarity-corrected TC3 | ≈ 92 W | ≈ 443 W |

**The energy balance favours the meter.** The logged block temperatures match the model at 1.26 L/min, but the K-type offsets make that weaker evidence. The meter was not calibrated by timed collection. If it uses the seller's default 5880 pulses/L (seller values range from 4380 to 5880), the true flow could be 0.26–0.35 L/min.

## 5. Is the conduction really 1-D? (post-review study)

Prof. Bhargav asked whether ANSYS would show temperature varying across the block as well as along it. Time was too short for ANSYS, so we prototyped a 2-D finite-difference check with the help of an AI assistant (Claude, by Anthropic). We specified the geometry, the boundary conditions and the cases; the assistant wrote and ran the solver; we reviewed the results. The code is `analysis/fd2d_check.py`.

**Method.** We solved the steady 2-D heat equation with heat generated in two heater strips in the top 20 mm:

```
∂²T/∂x² + ∂²T/∂z² + q'''/k = 0
```

- Sides and top: −k ∂T/∂n = h (T − T_ref), with h = 3 W/m²K to a 27 °C room.
- Bottom contact patch: h = 6250 W/m²K to 35 °C water.
- Rest of the bottom: adiabatic.
- Grid: second-order central differences on a uniform 1 mm grid (41 × 141), solved as a sparse linear system.

**Result.**

| Paste contact | Temperature spread across the block at 40 mm / 20 mm | 1-D estimate error |
| --- | --- | --- |
| 100 % | 0.01 / 0.01 K | 0.0 % |
| 60 % | 0.00 / 0.23 K | +1.2 % |
| 30 % | 0.01 / 0.41 K | +2.3 % |

![2-D check](figures/F5_2d_check.png)

The conduction is 1-D at the probes, so non-1-D heat flow does not explain the gap. A 3-D ANSYS model with the real rods, the probe holes and a measured contact map remains future work.
