"""Run the thermal model with the real conditions of the 27 Nov run and compare.

Inputs taken from the log: power-on time, initial temperatures, the fan duty the
controller actually applied, and the room temperature (TC6, with its faulty
stretch 334-1125 s bridged by interpolation). Heater power and flow are inputs
you choose (default: 160 W nominal, 1.26 L/min as entered).

Run:  python analysis/sim_compare.py
"""
import numpy as np
import pandas as pd
from common import load, T_ON
import hmt_model_rig as m

d = load()
t = d.elapsed_s.values
ok = (t < 334) | (t > 1125)
amb = np.interp(t, t[ok], d.TC6_amb_C.values[ok])
duty = d.Duty_pct.values


def run(V=1.26, Q=160.0, V_water=2.0, dt=0.5):
    p = dict(m.P); p["Q"] = Q; p["V_water"] = V_water; p["T_amb"] = amb[0]
    pl = m.Plant(p, 27.5)
    pl.TW = 24.4                     # water temperature at power-on (TC3 before it drifted)
    pl.set_flow(V); pl.Q = Q
    out, tt = [], T_ON
    for k in range(np.searchsorted(t, T_ON), len(t)):
        while tt < t[k]:
            pl.Tamb = np.interp(tt, t, amb)
            pl.step(np.interp(tt, t, duty), dt)
            tt += dt
        ti, to, tr = pl.water()
        T1, T2 = pl.T_at(0.040), pl.T_at(0.020)
        out.append((t[k], T1, T2, ti, to, tr, pl.face(), (T1 - T2) * 180 * 0.0016 / 0.02))
    return pd.DataFrame(out, columns=["t", "TC1", "TC2", "TC3", "TC4", "TC5", "Tface", "Qcond"])


if __name__ == "__main__":
    meas = d.iloc[-4]
    print("measured at end:", {c: round(meas[c + "_C"], 2) for c in ["TC1", "TC2", "TC3", "TC4", "TC5"]},
          "Q_cond", round(meas.Q_cond_W, 1))
    for V, Q in [(1.26, 160), (0.26, 160), (0.26, 130)]:
        e = run(V, Q).iloc[-4]
        print(f"model {V} L/min, {Q} W:", {k: round(e[k], 2) for k in ["TC1", "TC2", "TC3", "TC4", "TC5", "Qcond"]})
