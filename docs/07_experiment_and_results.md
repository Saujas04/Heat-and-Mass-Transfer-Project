# 7. Experiment and results

Data: `data/run_2026-11-27.csv`, 1858 rows at 1 Hz (31 min), logged by the HMI. Every number and figure here is rebuilt by `analysis/make_figures.py`. Model curves are always labelled as simulation.

## Procedure

1. Fill the reservoir, prime the pump and bleed air from the radiators.
2. Start HMI logging.
3. Switch on the 12 V SMPS. This starts the pump, the fans and the heaters (160 W nominal).
4. Let the rig warm up with the controller in AUTO.
5. Hold until every channel changes by less than about 0.1 K/min. **This run did not get there.**
6. Compute the block heat flow, the chip-face temperature and the radiator heat, and compare them with the model.

## Timeline of the run

| Time [min] | What happened |
| --- | --- |
| 0–5.5 | Logging only; pump and heaters off |
| **5.5** | Pump and heaters on. The meter reads 0.25–0.26 L/min, which raises the LOW FLOW alarm (< 0.3) and forces the fans to 100 %. |
| 12.8 | Flow override set to 0.73 L/min. The alarm clears and the fans drop to the 35 % floor. |
| **16.8** | Flow override set to 1.26 L/min. **The analysis window starts here.** |
| 18.5 | TC6 (ambient) recovers from its offset fault |
| **30.9** | Pump stops; the run ends |

![Timeline](figures/F1_timeline.png)

## Readings in the analysis window (16.8–30.9 min)

| Quantity | Start | End (last 2 min) | Rate at end |
| --- | --- | --- | --- |
| TC1, block 40 mm | 62.1 °C | 73.8 °C | +0.63 K/min |
| TC2, block 20 mm | 53.0 °C | 64.4 °C | +0.13 K/min |
| Chip face (estimated) | 45.8 °C | 55.8 °C | |
| TC4, waterbath outlet | 29.4 °C | 34.0 °C | +0.35 K/min |
| TC5, after radiators | 24.9 °C | 28.6 °C | +0.18 K/min |
| TC3, inlet (reversed polarity) | 21.3 °C | 17.1 °C (≈ 28.9 °C true) | |
| Heat through block (1-D) | 132 W | 136 W | **window mean 125 W** |

## Steady state was not reached

Fitting `T(t) = T∞ − A e^(−t/τ)` to the window gives:

- **TC1 → 76.9 °C, τ = 516 s**
- **TC2 → 65.6 °C, τ = 326 s**

TC1 ended about 3 K short of its final value. The fitted τ agrees with the model's 531 s.

![Transient fit](figures/F4_transient_fit.png)

## Measured vs simulation

The model (`analysis/sim_compare.py`) was given the run's real fan duty, room temperature and starting temperatures, with 160 W and 1.26 L/min.

| At 30.9 min | Measured | Model |
| --- | --- | --- |
| TC1 | 74.4 °C | 74.6 °C |
| TC2 | 64.5 °C | 63.9 °C |
| TC4 | 34.2 °C | 35.7 °C |
| TC5 | 29.0 °C | 34.3 °C |
| Q through block | 143 W | 154 W |

![Model vs measured](figures/F2_model_vs_measured.png)

The block temperatures agree within 1 K. The model warms up faster in the first 10 minutes, which fits heat soaking into the insulation (the model leaves this out) and a lower real heater power. TC5 is 5 K off. That points to the real flow being lower than 1.26 L/min; see [08_error_analysis.md](08_error_analysis.md).
