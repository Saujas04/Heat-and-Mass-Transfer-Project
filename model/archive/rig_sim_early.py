"""Time-domain simulation of the heat-transfer rig + the fan controller from
'Fan Control Logic - Heat-Transfer Rig' (Nov 8, 2026).
Rig: 2 x 230 V 300 W cartridges (series -> 150 W), Al block 35x35x200 mm,
40x40 waterbath, 2 x 120 mm Cu radiators in series, 2 x TL-C12C on one PWM.
Steady-state radiator data come from hmt_model.solve (same model as the earlier reports)."""
import numpy as np
from hmt_model import solve

# ---------------- plant parameters (assumed values marked A) ----------------
P_NOM   = 150.0      # W, heaters in series (A: wiring)
T_AMB   = 31.0       # C, Gandhinagar Nov mean
K_AL    = 180.0      # W/mK (A: alloy unknown)
A_C     = 0.035**2   # m2
V_RES_L = 1.0        # L of water in reservoir + loop (A)
X_A, X_B, X_TOP = 0.190, 0.115, 0.200   # probe heights from block bottom (recommended)
U_STALL = 35.0       # % (A: measure)

rho_al, c_al = 2700, 896
C_blk = A_C*0.200*rho_al*c_al                  # ~593 J/K
C_H   = C_blk*0.475 + 80                        # heater zone + 2 cartridges
C_M   = C_blk*0.2625                            # each half of the 105 mm conduction zone
C_W   = V_RES_L*4150 + 2*0.40*385 + 36          # water + 2 Cu radiators + waterbath
Rseg  = lambda L: L/(K_AL*A_C)
R_HM1, R_M1M2, R_M2T = Rseg(0.02625), Rseg(0.0525), Rseg(0.01625)
G_LOSS = 0.07                                   # W/K from heater zone through blanket

# radiator conductance G(U) = Q/(T2 - Tamb) from the steady-state model, 2 radiators
U_tab = np.array([20, 30, 35, 40, 50, 60, 75, 100], float)
G_tab, R_wc_tab = [], []
for U in U_tab:
    r = solve(Q=P_NOM, a_Al=0.035, L_Al=0.200, n_sec=2, rpm=1550*U/100, k_Al=K_AL)
    G_tab.append(r['Q_w']/(r['TC5']-T_AMB))
    R_wc_tab.append((r['T_top']-0.5*(r['TC4']+r['TC5']))/r['Q_w'])
G_tab = np.array(G_tab); R_WC = float(np.mean(R_wc_tab))
mdot = solve(Q=P_NOM, a_Al=0.035, L_Al=0.200, n_sec=2)['V']/60*0.993
def G_rad(U_eff): return np.interp(U_eff, U_tab, G_tab, left=0.6*G_tab[0])

# ---------------- plant ----------------
class Rig:
    def __init__(s, T0=T_AMB, P=P_NOM, Tamb=T_AMB):
        s.TH=s.TM1=s.TM2=s.TW=T0; s.P=P; s.Tamb=Tamb; s.Ufan=0.0
    def chip(s):                       # top-surface temperature between M2 node and water
        q = (s.TM2 - s.TW)/(R_M2T + R_WC); return s.TW + q*R_WC
    def probes(s):
        Tt = s.chip()
        def T_at(x):                   # piecewise-linear profile through node temps
            xs=[0.105, 0.105+0.02625, 0.105+0.07875, X_TOP]; ts=[s.TH, s.TM1, s.TM2, Tt]
            return np.interp(x, xs, ts)
        q = (s.TM2 - s.TW)/(R_M2T + R_WC)
        T2 = s.TW + 0.5*q/(mdot*4178); T1 = s.TW - 0.5*q/(mdot*4178)
        Grad = G_rad(s.Ufan); Qr = Grad*(T2 - s.Tamb); T3 = T2 - Qr/(mdot*4178)
        return dict(Ta=T_at(X_A), Tb=T_at(X_B), T1=T1, T2=T2, T3=T3, Tchip=Tt, Tamb=s.Tamb)
    def step(s, U_cmd, dt):
        U_cmd = 0.0 if U_cmd < U_STALL - 1e-9 else U_cmd
        s.Ufan += (U_cmd - s.Ufan)*dt/2.0            # fan spin-up ~2 s
        q1=(s.TH-s.TM1)/R_HM1; q2=(s.TM1-s.TM2)/R_M1M2; q3=(s.TM2-s.TW)/(R_M2T+R_WC)
        Uf = s.Ufan if s.Ufan >= U_STALL*0.9 else 0.0
        Qr = G_rad(Uf)*(s.TW - s.Tamb) if Uf > 0 else 0.25*G_tab[0]*(s.TW - s.Tamb)  # fans off: natural conv.
        s.TH  += dt*(s.P - q1 - G_LOSS*(s.TH-s.Tamb))/C_H
        s.TM1 += dt*(q1-q2)/C_M
        s.TM2 += dt*(q2-q3)/C_M
        s.TW  += dt*(q3 - Qr + 3.6)/C_W               # +3.6 W pump heat

# ---------------- signal chain: probe lag + median5 + EMA(tau=8 s) ----------------
class Chain:
    def __init__(s, T0, tau_probe=3.0, tau_ema=8.0, noise=0.05, seed=0):
        s.p=T0; s.buf=[T0]*5; s.f=T0; s.tp=tau_probe; s.te=tau_ema; s.n=noise
        s.rng=np.random.default_rng(seed)
    def update(s, T_true, dt_fast, sample):
        s.p += (T_true - s.p)*dt_fast/s.tp
        if sample:
            s.buf=s.buf[1:]+[s.p + s.rng.normal(0, s.n)]
            a = 1.0/(s.te+1.0); s.f += a*(np.median(s.buf)-s.f)
        return s.f

# ---------------- controller (exactly the PDF logic) ----------------
class Ctrl:
    def __init__(s, Tset, Kp, Ki, Rth, Utab, Ktab, Umin=U_STALL, dead=1.0):
        s.Tset=Tset; s.Kp=Kp; s.Ki=Ki; s.Rth=Rth; s.Utab=Utab; s.Ktab=Ktab
        s.Umin=Umin; s.I=0.0; s.Uapp=100.0; s.dead=dead; s.flag=False
    def ff(s, P, Tamb):
        Twt = s.Tset - P*s.Rth
        if Twt <= Tamb + 2: s.flag=True; return 100.0
        s.flag=False
        # invert the K_rad(U) table: find U with K_rad(U)*U*(Twt-Tamb) = P
        Uc = np.linspace(s.Utab[0], 100, 400); Qc = np.interp(Uc, s.Utab, s.Ktab)*Uc*(Twt-Tamb)
        return float(Uc[np.argmax(Qc >= P)]) if (Qc >= P).any() else 100.0
    def update(s, Tchip, P, Tamb, dt=1.0):
        Uff = s.ff(P, Tamb)
        if s.flag: s.Uapp = 100.0; return 100.0, Uff
        e = Tchip - s.Tset
        Uraw = Uff + s.Kp*e + s.Ki*s.I
        U = min(max(Uraw, s.Umin), 100.0)
        if U == Uraw or np.sign(e) != np.sign(Uraw - U): s.I += e*dt
        if abs(U - s.Uapp) > s.dead: s.Uapp = U
        return s.Uapp, Uff

def run(ctrl, t_end, rig=None, U_open=None, events=(), dt=0.1, seed=0):
    rig = rig or Rig()
    pr = rig.probes(); ch = {k: Chain(pr[k], seed=seed+i) for i, k in enumerate(['Ta','Tb','T1','T2','T3','Tamb'])}
    log=[]; U=U_open if U_open is not None else 100.0; Uff=np.nan
    n=int(t_end/dt); per=int(round(1/dt))
    for i in range(n):
        t=i*dt
        for (te, kind, val) in events:
            if abs(t-te) < dt/2:
                if kind=='P': rig.P=val
                if kind=='Tamb': rig.Tamb=val
                if kind=='U': U_open=val
        pr = rig.probes(); sample = (i % per == 0)
        f = {k: ch[k].update(pr[k], dt, sample) for k in ch}
        if sample:
            Tchip_est = f['Ta'] + (f['Ta']-f['Tb'])*(X_TOP-X_A)/(X_A-X_B)
            if U_open is not None: U = U_open
            else: U, Uff = ctrl.update(Tchip_est, rig.P, f['Tamb'])
            log.append((t, pr['Tchip'], Tchip_est, f['T2'], f['T3'], f['Ta'], f['Tb'], U, Uff, rig.P, rig.Tamb, pr['T2']))
        rig.step(U, dt)
    return np.array(log)

def settle(U, P=P_NOM, Tamb=T_AMB, T0=None):
    """Run open loop to steady state; return rig."""
    rig = Rig(T0=T0 or T_AMB+20, P=P, Tamb=Tamb)
    for _ in range(int(20000/0.5)): rig.step(U, 0.5)
    return rig
