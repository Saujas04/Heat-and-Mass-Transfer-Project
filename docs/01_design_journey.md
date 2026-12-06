# 1. Design journey: how the rig got its final shape

The rig changed four times on paper before anything was bought. Each change came from a calculation that showed the previous idea would fail. This page records that thought process, so anyone in the team can explain *why* the rig looks the way it does.

## The question we started from

A CPU sends its heat through a chain: die → spreader → paste → cold plate → water → radiator → room air. Each link has a thermal resistance, and each resistance costs a temperature drop. We wanted a rig where **every link of that chain is measurable**, so that the textbook resistance network could be checked against real hardware.

## Revision A: "an i7 with a 240 mm radiator"

The first concept emulated a ~200 W desktop chip cooled by one 240 mm radiator at an assumed 2 L/min. The early concept report (`report/supporting/early_concept_report.pdf`) used placeholder values for most parts. **Lesson:** a model is only as good as its inputs. We replaced the placeholders with real part data (pump curve, radiator size, fan curve, tube size) before trusting any number.

## Revision B: real parts, one 120 mm radiator

With real data, one 120 mm radiator and a small tube gave a chip temperature of about 78 °C and a flow under 1 L/min. The hand calculation (`report/supporting/radiator_sizing_calculations.pdf`) showed why. The temperature budget from interface to room was 0.275 K/W. Everything except the radiator already used 0.195 K/W, which left the radiator only 0.080 K/W. One radiator at full fan needs about 0.107 K/W. **One radiator cannot meet the limit**, and slowing the fan only makes it worse. See [02_heat_transfer_calculations.md](02_heat_transfer_calculations.md).

## Revision C: 600 W with two mains heaters (rejected)

Two 230 V, 300 W cartridge heaters were considered to make the effect large and easy to measure. The model showed the **water would approach ~99 °C**, past the limits of the PU tube and the pump. It was rejected before purchase.

## Revision D: what we built

- **4 × 40 W, 12 V cartridge heaters** (160 W total, 13.3 A). That needs a 12 V supply of **at least 15 A**. The first bill of materials listed a 12 V, 2 A adapter, which could never have run them.
- **Aluminium block 40 × 40 × 140 mm, flipped heaters-up** so its own weight presses the paste joint onto the waterbath. The long block doubles as a **heat-flux meter**: two thermocouples 20 mm apart give the heat flow by Fourier's law.
- **Two 120 mm radiators in parallel**, one fan each. This doubles the radiator conductance, and both radiators get the hottest water.
- **Flow meter moved** to after the waterbath and before the radiator split.
- **Reservoir:** a 150 mm cube of 3 mm acrylic with finger joints.

## Decisions made along the way (and why)

| Decision | Reason |
| --- | --- |
| Tube inner diameter 1/4" (6.35 mm) | A smaller bore starved the flow. At 6.35 mm the model gives ≈1.25 L/min. |
| Set point 62 °C | With the final tube, 72 °C was above what the rig could even reach. At 31 °C room the controllable window is 56.8–66.3 °C. |
| Fan duty floor 10 % in the model, 35 % in the firmware | The P12 Pro stops below 5 % PWM. In the build the fans' 12 V supply is switched, and supply-switched fans stall at ~30–40 %. |
| Slow filter on the temperature gradient | Extrapolating to the chip face multiplies probe noise by ≈2.2. |
| Probe heights | The design model put the block probes 80 and 100 mm above the face. The block was drilled at 20 and 40 mm, which needs much less extrapolation. The HMI and the analysis use 20 / 40 mm. |

## After the run

The final run (27 Nov 2026) and the review with Prof. Bhargav led to the error analysis in [08_error_analysis.md](08_error_analysis.md) and the 2-D conduction check. The team's own lessons are listed in [09_explaining_the_project.md](09_explaining_the_project.md#what-we-would-do-differently).

Earlier working notes are kept for the record in `docs/history_initial_context_summary.md` and `docs/history_report_review_corrections.txt`.
