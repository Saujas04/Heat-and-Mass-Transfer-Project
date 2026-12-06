"""Signal chain and fan controller used by the tuning scripts.

Chain : what one thermocouple channel does to the true temperature before the
        controller sees it (probe lag -> noise -> converter quantisation ->
        median-of-5 spike filter -> EMA filter), sampled at 1 Hz.
Ctrl  : feedforward + PI fan controller with conditional-integration
        anti-windup, an output deadband and a duty floor. This is the logic in
        report/supporting/fan_control_logic.pdf.
"""
import numpy as np


class Chain:
    def __init__(s, T0, tau_probe=3.0, tau_ema=8.0, noise=0.05, q=0.0, seed=0):
        s.p = T0                    # probe tip temperature (first-order lag)
        s.buf = [T0] * 5            # last 5 samples for the median filter
        s.f = T0                    # filtered output
        s.tp, s.te, s.n, s.q = tau_probe, tau_ema, noise, q
        s.rng = np.random.default_rng(seed)

    def update(s, T_true, dt_fast, sample):
        s.p += (T_true - s.p) * dt_fast / s.tp
        if sample:
            x = s.p + s.rng.normal(0, s.n)
            if s.q > 0:             # e.g. 0.25 C steps of a K-type converter
                x = round(x / s.q) * s.q
            s.buf = s.buf[1:] + [x]
            a = 1.0 / (s.te + 1.0)
            s.f += a * (np.median(s.buf) - s.f)
        return s.f


class Ctrl:
    def __init__(s, Tset, Kp, Ki, Rth, Utab, Ktab, Umin=10.0, dead=1.0):
        s.Tset, s.Kp, s.Ki, s.Rth = Tset, Kp, Ki, Rth
        s.Utab, s.Ktab = np.asarray(Utab, float), np.asarray(Ktab, float)
        s.Umin, s.I, s.Uapp, s.dead, s.flag = Umin, 0.0, 100.0, dead, False

    def ff(s, P, Tamb):
        """Feedforward: the duty whose radiator capacity K_rad(U)*U*(Tw - Tamb) carries P."""
        Twt = s.Tset - P * s.Rth
        if Twt <= Tamb + 2:
            s.flag = True
            return 100.0
        s.flag = False
        Uc = np.linspace(s.Utab[0], 100, 400)
        Qc = np.interp(Uc, s.Utab, s.Ktab) * Uc * (Twt - Tamb)
        return float(Uc[np.argmax(Qc >= P)]) if (Qc >= P).any() else 100.0

    def update(s, Tchip, P, Tamb, dt=1.0):
        Uff = s.ff(P, Tamb)
        if s.flag:                  # set point unreachable: full cooling
            s.Uapp = 100.0
            return 100.0, Uff
        e = Tchip - s.Tset
        Uraw = Uff + s.Kp * e + s.Ki * s.I
        U = min(max(Uraw, s.Umin), 100.0)
        if U == Uraw or np.sign(e) != np.sign(Uraw - U):   # anti-windup
            s.I += e * dt
        if abs(U - s.Uapp) > s.dead:                       # deadband
            s.Uapp = U
        return s.Uapp, Uff
