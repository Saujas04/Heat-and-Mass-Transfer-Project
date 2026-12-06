# 9. Explaining the project (for teammates)

Use this page to explain the project to someone in 2 minutes, then handle the usual questions.

## The 2-minute version

1. **Goal.** Emulate a 160 W CPU and measure every step of the heat path, from heater to block to water to radiators to room, then control the chip temperature with fan speed.
2. **The "CPU"** is four 40 W heaters in an aluminium block. Two thermocouples 20 mm apart in the block turn it into a heat-flux meter (Fourier's law), and we extrapolate down to get the chip-face temperature.
3. **The cooling loop:** pump → waterbath (cold plate) → flow meter → two radiators in parallel with fans → reservoir.
4. **Why two radiators:** the resistance budget allowed the radiator only 0.08 K/W, and one radiator at full fan needs 0.107 K/W. That matches the industry rule of 120 mm of radiator per 80–100 W.
5. **We modelled before we built.** The model caught boiling water at 600 W, an undersized power supply, and the one-radiator problem.
6. **Control:** feedforward from a radiator table, plus PI with anti-windup. The tuning came from a step test on the model (τ ≈ 530 s).
7. **Result:** the model matched the block temperatures within 1 K. The measured heat flow was 125 W against 160 W nominal. We explain the gap with losses, insulation still warming up, unmeasured heater power and sensor issues.

## Likely questions and short answers

**Why is the measured heat lower than 160 W?**
The 160 W was never measured. Some heat leaks to the room, the insulation was still soaking up heat (it needs ~36 min to heat through and we ran 25 min), and the bare clamping rods act as fins. The measurement uncertainty is also about ±20 %.

**Is the conduction really 1-D?**
At the probe heights, yes. The 2-D finite-difference check shows the temperature varies by less than 0.4 K across the block, and the 1-D error is under 3 %.

**Why parallel and not series radiators?**
In parallel both radiators get the hottest water, and each carries half the flow, so its pressure drop is about a quarter. Effectiveness drops only a little (0.49 → 0.46).

**Why does a faster fan lower the effectiveness yet cool better?**
ε falls because the radiator looks smaller next to more air. But ε·C_min, the watts rejected per kelvin, rises, and that is what matters.

**What is the waterbath's Reynolds number?**
About 6 900 at 1.25 L/min, so turbulent; we used the Gnielinski correlation.

**Why did TC3 go down while the water heated?**
Its leads are reversed. Corrected, it matches TC5.

**Why didn't the fans change speed during the run?**
The set point (72.5 °C) was above what the rig reached, so the controller held the fans at their 35 % floor.

**What would you do with more time?**
Measure heater V and I, calibrate the probes and the flow meter, run for an hour to reach steady state, and test the controller with set-point steps.

## What we would do differently

| Team member | Lesson |
| --- | --- |
| Aawish | Design a setup that separates the electrical and mechanical sides |
| Dhruv | Buy parts from a shop in person rather than online, so they can be checked first |
| Parshva | Put the low-voltage circuit on a PCB instead of loose wiring |
| Pratham | Use better tools for more precision |
| Saujas | Simulate a range of candidate parts, then choose one |
| Tanushree | Fit the thermocouples permanently, and add a valve for a variable flow rate |
