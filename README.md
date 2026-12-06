# Liquid-Cooled Heat Exchanger for PC Cooling

**Design, modelling and experimental study of a water-cooling rig that emulates a 160 W CPU.**
Heat and Mass Transfer course project, Group 4, IIT Gandhinagar (Nov 2026).

![The finished rig](docs/images/rig_front.png)

| Team member | Roll no. |
| --- | --- |
| Aawish K Sudhish | 24110003 |
| Dhruv Gupta | 24110108 |
| Tanushree Deshmukh | 24110366 |
| Parshva Patel | 24110240 |
| Saujas Seth | 24110319 |
| Pratham Wala | 24110276 |

Course instructor: Prof. Atul Bhargav.

---

## What the rig is, in one paragraph

Four 40 W cartridge heaters sit in the top of a 40 × 40 × 140 mm aluminium block. That block is our "CPU". It rests on a **waterbath** (a cold plate), and a pump pushes water through the waterbath, a **flow meter** and **two radiators in parallel** (each with its own fan), then back to an acrylic **reservoir**. Six thermocouples and the flow meter are read by an **Arduino Uno**. A **feedforward + PI controller** changes the fan speed to hold the chip temperature, and a **Python HMI** shows everything live and logs it.

![Final P&ID](docs/images/pnid_final.png)

## Key results (final run, 27 Nov 2026)

| Quantity | Value |
| --- | --- |
| Heat measured through the block (1-D Fourier, analysis window mean) | **125 W** (22 % below the 160 W nominal) |
| Block temperatures at end of run, measured vs model | 73.8 / 64.4 °C vs 74.6 / 63.9 °C (**within 1 K**) |
| Steady state reached? | **No.** TC1 was still rising at 0.6 K/min; fitted final value 76.9 °C, τ = 516 s |
| Why one radiator was not enough | One radiator never reaches 62 °C even at 100 % fan; two reach it at ~25 % |
| 1-D conduction assumption at the probes | Holds within **3 %** (2-D finite-difference check) |

Main lessons: heater power should be measured (not assumed), the insulation needed longer to warm up than the run lasted, TC3 was wired with reversed polarity, and the energy balance supports the meter's lower flow (~0.26 L/min). See [docs/08_error_analysis.md](docs/08_error_analysis.md).

## Where to start

| If you want to… | Read / run |
| --- | --- |
| Understand the whole project quickly | [docs/09_explaining_the_project.md](docs/09_explaining_the_project.md) |
| See how the design evolved and why | [docs/01_design_journey.md](docs/01_design_journey.md) |
| Follow the heat-transfer calculations | [docs/02_heat_transfer_calculations.md](docs/02_heat_transfer_calculations.md) |
| Follow the pressure-loss calculation | [docs/03_hydraulics.md](docs/03_hydraulics.md) |
| Understand the controller and firmware constants | [docs/04_control_and_firmware.md](docs/04_control_and_firmware.md) |
| Wire it up | [docs/05_electronics.md](docs/05_electronics.md) |
| Run the HMI (real rig or simulated) | [docs/06_hmi.md](docs/06_hmi.md) |
| See the experiment and results | [docs/07_experiment_and_results.md](docs/07_experiment_and_results.md) |
| Read the final report | [report/Group4_HMT_IEEE_Report.pdf](report/Group4_HMT_IEEE_Report.pdf) |

## Repository layout

```
├── README.md                  ← you are here
├── docs/                      ← explanations, written to be read in order (01 → 09)
│   ├── images/                ← photos, P&ID, piping diagram, HMI screenshots
│   └── figures/               ← data figures, all rebuilt by analysis/make_figures.py
├── model/                     ← physics model of the rig + controller tuning (Python)
│   ├── rig2.py                ← thermal model: resistance chain, waterbath, radiators, 7-node block dynamics
│   ├── hydraulics.py          ← fitting-by-fitting pressure-loss model and pump operating point
│   ├── piping_diagram.py      ← draws docs/images/piping_diagram.png
│   ├── controller_sim.py      ← sensor signal chain + feedforward/PI controller
│   ├── tune_identify.py       ← steady runs, step test, FOPDT identification (τ, θ)
│   ├── tune_compare.py        ← compares controller gains on simulated disturbances
│   └── archive/               ← early version of the model (kept for the design history)
├── analysis/                  ← everything that turns the logged run into numbers and plots
│   ├── make_figures.py        ← rebuilds docs/figures/ and prints the report's numbers
│   ├── sim_compare.py         ← runs the model with the real run's conditions
│   └── fd2d_check.py          ← 2-D finite-difference check of the 1-D conduction assumption
├── data/run_2026-11-27.csv    ← the final run, 1 Hz, as logged by the HMI
├── hmi/                       ← Python HMI (Tkinter) + simulated rig for demos
├── firmware/                  ← fan-controller constants for the Arduino
├── cad/AcrylicTank.py         ← Fusion 360 script for the finger-jointed acrylic reservoir
├── bom/HMT_BOM.xlsx           ← bill of materials
├── report/                    ← final IEEE-style report (PDF + LaTeX) and supporting PDFs
├── presentation/              ← final presentation (.pptx) and the script that builds it
└── tools/rig_parameters_review.html  ← page used to review model assumptions with the team
```

## Quick start

```bash
pip install -r requirements.txt

# Rebuild all data figures and print the key numbers from the 27 Nov run
cd analysis && python make_figures.py

# Run the design model: steady temperatures at 25 % fan
cd ../model && python -c "import rig2; o,_ = rig2.steady(25); print({k: round(float(v),1) for k,v in o.items() if k in ('Tchip','T2','V')})"

# Identify the plant and reproduce the controller tuning (≈1 min, then ≈5 min)
python tune_identify.py && python tune_compare.py

# Pressure losses and flow rate
python hydraulics.py

# HMI with a simulated rig (no Arduino needed)
cd ../hmi && python hmt_hmi.py --model --speed 20 --scenario
```

## Tools used

Python (NumPy, SciPy, pandas, Matplotlib, Tkinter, pyserial), Arduino, Fusion 360 (Python API), LaTeX (IEEEtran). After the review discussion, the 2-D conduction check was prototyped with the help of an AI assistant (Claude, by Anthropic); this is stated in the report.

## References

1. F. P. Incropera, D. P. DeWitt, T. L. Bergman and A. S. Lavine, *Fundamentals of Heat and Mass Transfer*, 7th ed., Wiley, 2011.
2. V. Gnielinski, "New equations for heat and mass transfer in turbulent pipe and channel flow," *Int. Chem. Eng.*, 16(2), 359–368, 1976.
3. Crane Co., *Flow of Fluids Through Valves, Fittings, and Pipe*, Technical Paper No. 410, 2009.
4. CORSAIR, ["What size radiator do I need to cool my PC?"](https://www.corsair.com/explorer/diy-builder/cpu-coolers/what-size-radiator-do-i-need-to-cool-my-pc/)

## Acknowledgments

Prof. Atul Bhargav for his guidance through the course; Tarun Sir and Panchal Ji for their help in the lab; the teaching assistants; and the Heat and Mass Transfer course.

![Group 4 with Prof. Atul Bhargav](docs/images/team_with_prof_bhargav.png)
