# Firmware

- `fan_constants_v3.h`: constants for the final rig (1/4" tube, two radiators in parallel). These come from `model/tune_identify.py` and `model/tune_compare.py`; see `docs/04_control_and_firmware.md`.
- `fan_constants_v2.h`: earlier constants (3.8 mm tube), kept for history.

Notes on v3:
- It was written for probes 80/100 mm above the chip face (Tchip = Ta + 4·grad). The block was drilled at 20/40 mm, so the factor becomes 1. The firmware that ran used 20/40 mm.
- The run firmware used a 35 % duty floor (supply-switched fans stall at 30–40 %), not 10 %.

**To do:** add the Arduino sketch `HMT_Control.ino` here.
