# 6. HMI (Human-Machine Interface)

Code: `hmi/hmt_hmi.py`. It needs Python with `pyserial` and `matplotlib` (`pip install -r hmi/requirements.txt`).

![HMI during the final run](images/hmi_final_run.png)

## What it shows

- **Live P&ID** with every probe value, the heat flux, the flow, the fan duty and the estimated fan speed.
- **KPI strip:** surface temperature, set point, fan duty, fan power, inlet, outlet, ΔT, flow and ambient.
- **Trends** of surface temperature vs set point, and of fan duty vs feedforward.
- **Operator controls:** AUTO / MANUAL, set point, heater power value, fallback ambient, flow override, integrator reset.
- **Alarm banner** with acknowledge, and an event log.
- **CSV logging**, one row per second, with every raw and derived value.

The HMI shows the firmware's filtered values. On top of those, it computes the derived quantities: Q through the block, ṁ, Q_water, Q_radiators and estimated fan power.

## Running it

```bash
cd hmi
python hmt_hmi.py                      # real rig: auto-detects the Arduino's COM port
python hmt_hmi.py --port COM5          # or name the port
python hmt_hmi.py --demo               # simple built-in simulator
python hmt_hmi.py --model --speed 20 --scenario --lag TC1=30
```

On Windows, double-click `run_hmi.bat` for the real rig or `run_demo.bat` for the simulated one.

## The simulated rig (`--model`)

`hmi/hmt_model_rig.py` stands in for the Arduino. It runs our thermal model and prints the same serial lines the firmware sends, so the HMI cannot tell the difference. It adds realistic sensor behaviour:

- 0.25 °C steps on the K-type channels;
- noise and rare interference spikes on the T-type channels;
- flow-meter pulse counting with pump ripple;
- one slow probe (`--lag TC1=30` sets a 30 s time constant);
- a slow drift in room temperature.

With `--scenario` it plays a scripted test, shown in rig time:

| Time | Event |
| --- | --- |
| 0 min | Warm-up at 160 W |
| 40 min | Set point stepped to 58 °C |
| 60 min | Set point back to 62 °C |
| 75 min | Heater cut to 120 W |
| 90 min | Heater back to 160 W |
| 105 min | Pump fault (LOW FLOW alarm, fans forced to 100 %) |
| 109 min | Pump recovers |

At `--speed 20`, the whole scenario takes about 6 minutes, which suits a screen recording.

![Simulated demo](images/hmi_simulated_demo.png)
