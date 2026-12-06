"""Rebuild every data figure in the report from the logged run and the models.

Writes PNGs to docs/figures/ and prints the numbers quoted in the report
(window statistics, fitted time constants, energy balance).

Run:  python analysis/make_figures.py        (takes about a minute)
"""
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy.optimize import curve_fit
from common import load, style, FIG, T_ON, T_FLOW073, W0, W1, METER_FLOW, HOT, COLD, AMB, GREY, INK
from sim_compare import run
import fd2d_check as fd

style(plt)
d = load(); t = d.elapsed_s / 60
w = d[(d.elapsed_s >= W0) & (d.elapsed_s <= W1)]
CP, RHO = 4180.0, 0.997


def shade(ax):
    ax.axvspan(W0 / 60, W1 / 60, color="#FFE9A8", alpha=.45, lw=0)
    for x in (T_ON, T_FLOW073, W0):
        ax.axvline(x / 60, color=GREY, lw=.8, ls=":")


# ---------------- numbers quoted in the report ----------------
end = w[w.elapsed_s >= W1 - 120]
print(f"window {W0/60:.1f}-{W1/60:.1f} min, {len(w)} samples")
print("Q through block: mean %.1f W, range %.0f-%.0f W, last 2 min %.1f W"
      % (w.Q_cond_W.mean(), w.Q_cond_W.min(), w.Q_cond_W.max(), end.Q_cond_W.mean()))
for c in ["TC1_C", "TC2_C", "TC4_C", "TC5_C"]:
    last5 = w[w.elapsed_s >= W1 - 300]
    print(f"{c}: end {end[c].mean():.2f} C, rate {np.polyfit(last5.elapsed_s, last5[c], 1)[0]*60:+.2f} K/min")
dT45 = (end.TC4_C - end.TC5_C).mean()
print(f"radiator dT {dT45:.2f} K -> {dT45*METER_FLOW/60*RHO*CP:.0f} W at meter flow, "
      f"{dT45*1.26/60*RHO*CP:.0f} W at 1.26 L/min")
tcj = ((w.TC3_C + w.TC5_C) / 2)
print(f"TC3 reversed-polarity check: implied cold junction {tcj.mean():.1f} +/- {tcj.std():.2f} C")

# ---------------- F1 timeline ----------------
fig, ax = plt.subplots(3, 1, figsize=(9, 8.2), sharex=True, gridspec_kw={"height_ratios": [3, 2.2, 1.4]})
a = ax[0]; shade(a)
a.plot(t, d.TC1_C, color=HOT, lw=1.6, label="TC1 block, 40 mm")
a.plot(t, d.TC2_C, color=HOT, lw=1.6, alpha=.55, label="TC2 block, 20 mm")
a.plot(t, d.Tsurf_ctrl_C, color=INK, lw=1.2, ls="--", label="T surface (estimated)")
a.set_ylabel("°C"); a.set_ylim(14, 80); a.set_title("Block temperatures rose for the whole run: steady state was not reached")
a.legend(loc="lower right", bbox_to_anchor=(.98, .12), frameon=False, fontsize=9)
for x, s in ((T_ON, "pump + heaters ON"), (T_FLOW073, "flow set 0.73"), (W0, "flow set 1.26 L/min")):
    a.text(x / 60 + .15, 78, s, fontsize=8, color="#555", va="top")
b = ax[1]; shade(b)
b.plot(t, d.TC4_C.where(d.elapsed_s > 334), color=HOT, lw=1.4, label="TC4 waterbath outlet")
b.plot(t, d.TC5_C.where(d.elapsed_s > 334), color=COLD, lw=1.4, label="TC5 after radiators")
b.plot(t, d.TC3_C, color=COLD, lw=1.4, ls="--", label="TC3 waterbath inlet (reversed polarity)")
b.plot(t, d.TC6_amb_C, color=AMB, lw=1.2, label="TC6 ambient")
b.set_ylabel("°C"); b.set_ylim(0, 42); b.set_title("Water and ambient")
b.legend(loc="upper left", frameon=False, fontsize=8.5, ncol=2)
c = ax[2]; shade(c)
c.plot(t, d.Flow_Lmin.where(d.Flow_source == "METER"), color=COLD, lw=1.6, label="flow meter reading")
c.plot(t, d.Flow_Lmin.where(d.Flow_source == "MANUAL"), color=COLD, lw=1.6, ls="--", label="flow entered manually")
c.set_ylabel("L/min"); c.set_ylim(0, 1.45)
c2 = c.twinx(); c2.plot(t, d.Duty_pct, color=GREY, lw=1.2); c2.set_ylabel("fan duty %", color=GREY); c2.set_ylim(0, 110)
c.legend(loc="center left", bbox_to_anchor=(0, .55), frameon=False, fontsize=8.5)
c.set_title("Flow and fan duty (LOW FLOW alarm forced fans to 100 % until 12.8 min)")
c.set_xlabel("time since logging started [min]")
fig.tight_layout(); fig.savefig(FIG / "F1_timeline.png", dpi=170); plt.close()

# ---------------- F2 measured vs model ----------------
s = run(1.26, 160.0); ts = s.t / 60
fig, ax = plt.subplots(1, 2, figsize=(10, 4.2))
a = ax[0]; a.axvspan(W0 / 60, W1 / 60, color="#FFE9A8", alpha=.45, lw=0)
for col, al, lab in (("TC1", 1, "TC1 (40 mm)"), ("TC2", .55, "TC2 (20 mm)")):
    a.plot(t, d[col + "_C"].where(d.elapsed_s >= T_ON), color=HOT, alpha=al, lw=1.8, label=lab + " measured")
    a.plot(ts, s[col], color=INK, alpha=al, lw=1.3, ls="--", label=lab + " model")
a.set_title("Block: model within ~1 K at the end of the run"); a.set_xlabel("time [min]"); a.set_ylabel("°C")
a.legend(frameon=False, fontsize=8, loc="lower right"); a.set_ylim(15, 82)
b = ax[1]; b.axvspan(W0 / 60, W1 / 60, color="#FFE9A8", alpha=.45, lw=0)
for col, cc in (("TC4", HOT), ("TC5", COLD), ("TC3", GREY)):
    b.plot(t, d[col + "_C"].where(d.elapsed_s >= T_ON + 30), color=cc, lw=1.8, label=f"{col} measured")
    b.plot(ts, s[col], color=cc, lw=1.2, ls="--", label=f"{col} model")
b.set_title("Water"); b.set_xlabel("time [min]"); b.legend(frameon=False, fontsize=7.5, loc="upper left", ncol=2); b.set_ylim(10, 45)
fig.suptitle("Measured (solid) vs simulation (dashed): 160 W, 1.26 L/min, real fan duty and ambient", fontsize=10, x=.01, ha="left")
fig.tight_layout(); fig.savefig(FIG / "F2_model_vs_measured.png", dpi=170); plt.close()

# ---------------- F3 heat balance ----------------
e = d[d.elapsed_s >= T_ON + 60]
fig, a = plt.subplots(figsize=(9, 3.9)); a.axvspan(W0 / 60, W1 / 60, color="#FFE9A8", alpha=.45, lw=0)
a.axhline(160, color=INK, lw=1.2); a.text(t.iloc[-1], 162, "160 W supplied (nominal, not measured)", ha="right", va="bottom", fontsize=8.5)
a.plot(e.elapsed_s / 60, e.Q_cond_W, color=HOT, lw=1.6, label="Q through block, 1-D from TC1-TC2 (measured)")
a.plot(ts, s.Qcond, color=INK, lw=1.2, ls="--", label="Q through block, model")
a.plot(e.elapsed_s / 60, (e.TC4_C - e.TC5_C) * METER_FLOW / 60 * RHO * CP, color=COLD, lw=1.4, label="Q radiators at meter flow 0.26 L/min")
a.plot(w.elapsed_s / 60, w.Q_rad_W, color=COLD, lw=1.4, ls=":", label="Q radiators at entered 1.26 L/min")
a.set_ylim(0, 520); a.set_ylabel("W"); a.set_xlabel("time [min]")
a.set_title("Heat reaching the waterbath averaged 125 W in the window, 22 % below 160 W")
a.legend(frameon=False, fontsize=8, loc="upper left"); fig.tight_layout(); fig.savefig(FIG / "F3_heat_balance.png", dpi=170); plt.close()

# ---------------- F4 transient fit ----------------
f = lambda tt, Ti, A, tau: Ti - A * np.exp(-tt / tau)
tt = w.elapsed_s.values - W0
fig, a = plt.subplots(figsize=(9, 3.6))
for col, al in (("TC1_C", 1), ("TC2_C", .55)):
    p, _ = curve_fit(f, tt, w[col].values, p0=(w[col].iloc[-1] + 5, 10, 600), maxfev=20000)
    print(f"{col[:3]} fit: T_inf {p[0]:.1f} C, tau {p[2]:.0f} s")
    a.plot(w.elapsed_s / 60, w[col], color=HOT, alpha=al, lw=1.8, label=f"{col[:3]} measured")
    tf = np.linspace(0, 4000, 300)
    a.plot((tf + W0) / 60, f(tf, *p), color=INK, alpha=al, lw=1, ls="--", label=f"{col[:3]} fit: {p[0]:.1f} °C, τ = {p[2]:.0f} s")
a.axvline(W1 / 60, color=GREY, lw=.8); a.set_xlabel("time [min]"); a.set_ylabel("°C")
a.set_title("Still rising when the run stopped"); a.legend(frameon=False, fontsize=8.5, loc="lower right")
fig.tight_layout(); fig.savefig(FIG / "F4_transient_fit.png", dpi=170); plt.close()

# ---------------- F5 2-D conduction check ----------------
fig, ax = plt.subplots(1, 3, figsize=(10, 4.8), gridspec_kw={"width_ratios": [0.55, 0.75, 2.2]})
for a, cfrac, lab in ((ax[0], 1.0, "full contact"), (ax[1], 0.3, "30 % contact")):
    x, z, T = fd.solve(contact=cfrac)
    cs = a.contourf(x * 1000, z * 1000, T, levels=20, cmap="inferno")
    for zz in (20, 40):
        a.plot([20], [zz], "o", ms=6, mfc="w", mec="k")
    a.set_aspect("equal"); a.set_xlabel("x [mm]"); a.set_title(lab, fontsize=10); a.set_xticks([0, 20, 40])
ax[0].set_ylabel("height above waterbath z [mm]"); fig.colorbar(cs, ax=ax[1], fraction=.08, label="°C")
b = ax[2]
for cfrac, ls in ((1.0, "-"), (0.6, "--"), (0.3, ":")):
    x, z, T = fd.solve(contact=cfrac)
    for zz, col in ((40, HOT), (20, "#E39A93")):
        j = np.argmin(abs(z - zz / 1000)); b.plot(x * 1000, T[j] - T[j].mean(), color=col, ls=ls, lw=1.6,
                                                   label=f"z = {zz} mm, contact {int(cfrac*100)} %")
b.set_xlabel("x across the block [mm]"); b.set_ylabel("T − mean at that height [K]"); b.set_ylim(-.4, .4)
b.set_title("Profile across the block"); b.legend(frameon=False, fontsize=7.5)
fig.suptitle("2-D conduction check: isotherms flat at the probes, 1-D flux error < 3 %", x=.01, ha="left", fontsize=10.5, fontweight="bold")
fig.tight_layout(); fig.savefig(FIG / "F5_2d_check.png", dpi=170); plt.close()

# ---------------- F6 slow gradient filter ----------------
e = d[d.elapsed_s >= T_ON]
fig, a = plt.subplots(figsize=(9, 3.3))
a.plot(e.elapsed_s / 60, e.Tsurf_1D_C, color=GREY, lw=1, label="instantaneous gradient")
a.plot(e.elapsed_s / 60, e.Tsurf_ctrl_C, color=HOT, lw=1.8, label="filtered gradient (used by controller)")
a.set_xlabel("time [min]"); a.set_ylabel("chip-face estimate [°C]")
a.set_title("Slow gradient filter: smoother, but lags during warm-up"); a.legend(frameon=False, fontsize=8.5)
fig.tight_layout(); fig.savefig(FIG / "F6_filter.png", dpi=170); plt.close()

# ---------------- F7 TC3 reversed polarity ----------------
e = d[d.elapsed_s >= 400]
fig, a = plt.subplots(figsize=(7, 3.6)); a.axvspan(W0 / 60, W1 / 60, color="#FFE9A8", alpha=.45, lw=0)
a.plot(e.elapsed_s / 60, e.TC3_C, color=GREY, label="TC3 as logged")
a.plot(e.elapsed_s / 60, e.TC5_C, color=COLD, alpha=.45, lw=2, label="TC5 after radiators")
a.plot(e.elapsed_s / 60, 2 * 22.9 - e.TC3_C, color=COLD, ls="--", label="TC3 corrected, 2·T_cj − T (T_cj = 22.9 °C)")
a.set_xlabel("time [min]"); a.set_ylabel("°C"); a.set_ylim(14, 34)
a.set_title("TC3 reads as a reversed-polarity thermocouple"); a.legend(frameon=False, fontsize=8.5, loc="upper left")
fig.tight_layout(); fig.savefig(FIG / "F7_tc3_polarity.png", dpi=170); plt.close()

# ---------------- F8 one vs two radiators (design model) ----------------
import rig2
fig, a = plt.subplots(figsize=(8.5, 3.8))
for n, col, lab in ((1, GREY, "1 radiator"), (2, COLD, "2 radiators in parallel (built)")):
    p = dict(rig2.P); p["n_rad"] = n
    U = [10, 25, 50, 75, 100]; res = [rig2.steady(u, p)[0] for u in U]
    a.plot(U, [r["Tchip"] for r in res], "-o", color=col, lw=2, label=f"chip face, {lab}")
    a.plot(U, [r["T2"] for r in res], "--", color=col, lw=1.3, label=f"water out, {lab}")
a.axhline(62, color=HOT, lw=1); a.text(99, 62.6, "set point 62 °C", ha="right", fontsize=8.5, color=HOT)
a.axhline(60, color=AMB, lw=.8, ls=":"); a.text(99, 58.6, "water limit 60 °C", ha="right", fontsize=8.5, color=AMB)
a.set_xlabel("fan duty [%]"); a.set_ylabel("°C (steady, 160 W, 31 °C room)")
a.set_title("Two radiators reach 62 °C at ~25 % fan; one never does"); a.legend(frameon=False, fontsize=8, ncol=2)
fig.tight_layout(); fig.savefig(FIG / "F8_one_vs_two_radiators.png", dpi=170); plt.close()
print("figures written to", FIG)
