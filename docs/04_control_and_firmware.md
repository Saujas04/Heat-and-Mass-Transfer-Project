# 4. Control system and firmware constants

The controller changes **one** variable, the fan duty. Its job is to hold the chip-face temperature at a set point. Heater power and set point are chosen for each test, and the flow is fixed by the pump.

Code: `model/controller_sim.py` (controller and signal chain), `model/tune_identify.py`, `model/tune_compare.py`. Constants: `firmware/fan_constants_v3.h`. The team's original logic: `report/supporting/fan_control_logic.pdf`.

## Controller structure

```
U = U_ff + Kp·e + Ki·∫e dt          e = T_chip,est − T_set
```

- **Feedforward U_ff:** the duty the radiators need to carry the heater power. It first finds the required conductance `G = P / (T_set − P·R_th − T_amb)`, then looks up the duty in a `G(U)` table measured in steady runs. With this term, the PI only has to correct small errors.
- **PI:** Kp = 19 %/K, Ki = 0.04 %/(K·s), from SIMC tuning on the identified plant.
- **Anti-windup:** the integrator stops while the output is clamped and the error pushes it further.
- **Deadband:** the duty only changes if the new value differs by at least 2 %. This stops the fans hunting.
- **Clamp:** a floor of 10 % in the model and 35 % in the firmware (supply-switched fans stall at 30–40 %), and a ceiling of 100 %.
- **Alarms:** any high alarm forces the fans to 100 %. These are TC1 > 145 °C, TC2 > 135 °C, surface > 85 °C, water > 60 °C, flow < 0.3 L/min, or a sensor fault.

## How the constants were found (all in simulation)

1. **Steady runs** at 10/25/50/75/100 % duty give the `G(U)` table: 9.22, 12.11, 15.72, 18.43, 20.57 W/K. They also give R_th = 0.112 K/W.
2. **Step test** from 50 → 80 % duty. Fitting a first-order-plus-dead-time model gives **τ = 531 s, θ = 38 s**.
3. **SIMC tuning** on the worst-case gain gives Kp = 19, Ki = 0.04.
4. **Disturbance tests** in `tune_compare.py`: a cold start, a hold, a room-temperature drop from 31 to 28 °C, a heater step from 160 to 150 W, and a feedforward table that is 30 % wrong. With the split filter below, gains B stay within about 0.5 K of the set point.

Set point: **62 °C**. At a 31 °C room, the controllable window is 56.8 °C (100 % fan) to 66.3 °C (10 % fan).

## Signal chain (firmware, 1 Hz)

| Step | What it does |
| --- | --- |
| Converter | K-type on MAX6675 (0.25 °C steps), T-type on MCP9600 / ISM-12 |
| Median-of-5 | Removes single-sample spikes |
| EMA, α = 1/9 | Smooths noise (time constant ≈ 8.5 s) |
| Slow EMA on (T2 − T1), α = 1/301 | Used only for the chip-face extrapolation (≈ 300 s) |
| 3-strike fault logic | A channel is declared faulty after 3 bad readings in a row |
| TC6 fallback | Uses an assumed room temperature if the ambient probe fails |
| Flow override | The operator can type a flow; the log records whether the meter or the override was used |

**Why the gradient gets its own slow filter.** The chip-face estimate is `T_s = T2 + r (T2 − T1)` with r = 1. Its noise is `σ = √((1+r)² σ₂² + r² σ₁²) ≈ 2.2 σ`. Filtering only the gradient term removes most of that noise. The level T2 still follows real changes quickly. The cost is lag: during warm-up the filtered estimate read up to 5.4 K high.

![Filter effect](figures/F6_filter.png)

## In the actual run

The run firmware still had a 72.5 °C set point. The chip face never passed 57 °C, so the fans sat at their 35 % floor and **the closed loop was never exercised**. The HMI's "PI feedback −355.6 %" is just the proportional term (19 × −18.7 K) while the output was clamped; it is not windup. The next test should step the set point inside the reachable range.

Note: the `G(U)` table was derived for fans driven through their PWM input. With supply-switched fans of different models, it should be re-measured on the rig.

**The Arduino sketch** (`HMT_Control.ino`) is not in this repo yet. Add it to `firmware/` so the repo holds the code that actually ran.
