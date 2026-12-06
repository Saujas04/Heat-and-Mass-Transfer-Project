# 3. Hydraulics: pressure losses and flow rate

Code: `model/hydraulics.py` (losses, operating point, Monte Carlo) and `model/piping_diagram.py` (the diagram below). A detailed write-up is in `report/supporting/water_loop_pressure_losses.pdf`.

![Piping diagram](images/piping_diagram.png)

## Method

1. **List every fitting** from photos of the plumbing (see `images/plumbing_annotated_top.jpg` and `images/plumbing_annotated_side.jpg`). Each one gets a tag on the diagram.
2. **Add up the losses** at a trial flow: tube friction plus a loss coefficient K for each fitting.

   ```
   Δp = Σ [ f (L/D) + Σ K ] · ρ v² / 2         f = 64/Re (laminar) or 0.316 Re^−0.25 (Blasius)
   ```

   K values are typical small-fitting values (Crane TP-410), each with a low / nominal / high range. Barbs are modelled as a contraction into the barb bore and an expansion out of it. The two radiator branches are identical and in parallel, so each carries Q/2 and the loop sees one branch's loss.
3. **Find the operating point** where the pump curve (3 m shut-off head, 240 L/h free flow, assumed straight) meets the loss curve:

   ```
   ρ g H₀ (1 − V̇/V̇_max) = Δp(V̇)
   ```

## Result

| Case | Flow |
| --- | --- |
| Nominal K values | **1.29 L/min**, 19.7 kPa |
| All K low / all K high | 1.49 / 1.08 L/min |
| Monte Carlo over K, barb bore and meter bore (5–95 %) | 0.97–1.65 L/min |
| Tube length 0.25 → 2 m | 1.30 → 1.26 L/min (tube length barely matters) |

**The flow meter dominates: its ~3 mm bore takes about 70 % of the pump head** (13.9 of 19.7 kPa). Next come the waterbath (6 %), the elbows, the tees and the barbs.

## What the experiment said

During the run, the meter itself read **0.26 L/min**, about five times lower than predicted. The water-side energy balance agrees with the meter (see [08_error_analysis.md](08_error_analysis.md#4-flow-rate)). The model probably over-predicts the flow. Likely causes are air trapped in the loop, a smaller real meter bore, or underestimated fitting losses. The pump curve is also only assumed to be straight. Next time, measure the flow by timing how long it takes to fill a measuring jug.
