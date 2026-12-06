"""Pressure-loss model of the rig water loop, built from piping_diagram.png.
Every fitting tag on the diagram appears once below. Loss = sum(K * rho v^2 / 2) + tube friction.
The two radiator branches are identical and in parallel: each carries Q/2, and the loop sees one branch's loss.
Loss coefficients K: typical values for small threaded / push-fit fittings (Crane TP-410, Idelchik); (lo, nom, hi)."""
import numpy as np
from scipy.optimize import brentq

RHO, MU, G = 992.0, 6.53e-4, 9.81          # water ~40 C

P = dict(
    L_total=0.50,         # m, all PU tube (variable)
    f_branch=0.40,        # share of L_total in the two radiator branches (split->rad->merge, both branches together)
    D=6.35e-3,            # tube inner diameter (team: 1/4")
    d_fit=6.35e-3,        # bore inside push-fit bodies (= tube ID here; 4.3 mm if tube is 1/4" OD)
    d_barb=4.5e-3,        # bore of brass / radiator hose barbs (assumed)
    d_fm=3.0e-3,          # flow-meter internal bore (assumed)
    D_wb=6.35e-3, L_leg=0.034, n_leg=4,                 # waterbath channel (team: 1/4" throughout)
    n_rtube=12, A_rtube=2.36e-5, Dh_rtube=2.7e-3, L_rtube=0.119,   # one radiator core (assumed)
    H0=3.0, Vmax=4.0,     # pump: 3 m shut-off head, 4 L/min free flow (240 L/h), straight-line curve (assumed)
    z_static=0.0,         # m, extra lift if the return discharges above the tank water level
)
# (lo, nom, hi) loss coefficients
K = dict(tee_run=(0.4, 0.6, 0.9), tee_branch=(1.3, 1.8, 2.2), elbow=(1.0, 1.5, 2.0), wye_split=(0.6, 0.9, 1.4),
         wye_merge=(0.5, 0.8, 1.2), adapter=(0.1, 0.3, 0.5), ubend=(1.0, 1.5, 2.2), fm=(2.0, 3.0, 5.0),
         rad_header=(0.4, 0.5, 0.7), exit=(1.0, 1.0, 1.0))

def fd(Re, D=None):
    if Re < 1: return 0.0
    if Re < 2300: return 64/Re
    return 0.316*Re**-0.25 if Re < 1e5 else 0.184*Re**-0.2
def dyn(Q, d): v = Q/(np.pi*d*d/4); return 0.5*RHO*v*v, v

def components(Q, p=P, k=None, which=1):
    """List of (tag, type, group, dP [Pa]) at total flow Q [m3/s]. which: 0 lo, 1 nom, 2 hi."""
    k = k or {n: v[which] for n, v in K.items()}
    out = []
    q_fit, _ = dyn(Q, p['d_fit']); q_t, v_t = dyn(Q, p['D'])
    Qb = Q/2; qb_fit, _ = dyn(Qb, p['d_fit']); qb_t, vb_t = dyn(Qb, p['D'])
    def barb(Qx, D_up, D_dn):   # step into a barb bore and back out: contraction + expansion, on barb velocity
        qb, _ = dyn(Qx, p['d_barb']); b2 = (p['d_barb']/D_up)**2; b2d = (p['d_barb']/D_dn)**2
        return (0.5*(1-b2) + (1-b2d)**2)*qb
    # --- series path
    Ls = p['L_total']*(1-p['f_branch'])
    Re = RHO*v_t*p['D']/MU; out.append(('Tube (series)', f'{Ls*1000:.0f} mm, ID {p["D"]*1000:.2f}', 'Tube friction', fd(Re)*Ls/p['D']*q_t))
    out.append(('TE-1', 'tee, flow through branch', 'Tees', k['tee_branch']*q_fit))
    out.append(('EL-1', '90 deg elbow', 'Elbows', k['elbow']*q_fit))
    out.append(('EL-2', '90 deg elbow', 'Elbows', k['elbow']*q_fit))
    out.append(('BB-1', 'barb + clear tube', 'Barbs', barb(Q, p['D'], p['D_wb'])))
    q_w, v_w = dyn(Q, p['D_wb']); Re_w = RHO*v_w*p['D_wb']/MU; Lw = p['n_leg']*p['L_leg'] + 3*0.008
    out.append(('WB', f'{p["n_leg"]}-leg serpentine', 'Waterbath', (fd(Re_w)*Lw/p['D_wb'] + 3*k['ubend'])*q_w))
    out.append(('BB-2', 'barb + clear tube', 'Barbs', barb(Q, p['D_wb'], p['D'])))
    out.append(('EL-3', '90 deg elbow', 'Elbows', k['elbow']*q_fit))
    out.append(('SU-1', 'straight adapter', 'Adapters', k['adapter']*q_fit))
    out.append(('TE-2', 'tee, flow through run', 'Tees', k['tee_run']*q_fit))
    out.append(('FA-1', 'flow-meter adapter', 'Adapters', k['adapter']*q_fit))
    q_m, _ = dyn(Q, p['d_fm']); out.append(('FM', f'flow meter (bore {p["d_fm"]*1000:.1f} mm)', 'Flow meter', k['fm']*q_m))
    out.append(('FA-2', 'flow-meter adapter', 'Adapters', k['adapter']*q_fit))
    out.append(('Y-1', 'Y split (on inlet velocity)', 'Y-fittings', k['wye_split']*q_fit))
    # --- one radiator branch at Q/2
    Lb = p['L_total']*p['f_branch']/2; Reb = RHO*vb_t*p['D']/MU
    out.append(('Tube (branch)', f'{Lb*1000:.0f} mm per branch', 'Tube friction', fd(Reb)*Lb/p['D']*qb_t))
    qbb, _ = dyn(Qb, p['d_barb'])
    out.append(('RP-x1', 'radiator inlet barb + header', 'Radiator ports', (0.5*(1-(p['d_barb']/p['D'])**2) + 1.0)*qbb))
    vr = Qb/(p['n_rtube']*p['A_rtube']); Rer = RHO*vr*p['Dh_rtube']/MU; qr = 0.5*RHO*vr*vr
    out.append(('RAD-x', '12 tubes, half flow', 'Radiator core', fd(Rer)*p['L_rtube']/p['Dh_rtube']*qr))
    out.append(('RP-x2', 'header -> outlet barb', 'Radiator ports', (k['rad_header'] + (1-(p['d_barb']/p['D'])**2)**2)*qbb))
    # --- back to series
    out.append(('Y-2', 'Y merge (on outlet velocity)', 'Y-fittings', k['wye_merge']*q_fit))
    out.append(('TE-3', 'tee, flow through branch', 'Tees', k['tee_branch']*q_fit))
    out.append(('Exit', 'discharge into tank', 'Tank exit', k['exit']*q_t))
    return out

def dp_total(Q, p=P, k=None, which=1):
    return sum(c[3] for c in components(Q, p, k, which)) + RHO*G*p['z_static']
def pump_dp(Vlpm, p=P): return p['H0']*(1 - Vlpm/p['Vmax'])*RHO*G
def operating(p=P, k=None, which=1):
    V = brentq(lambda V: pump_dp(V, p) - dp_total(V/60000, p, k, which), 1e-3, p['Vmax']-1e-6)
    return V, dp_total(V/60000, p, k, which)

if __name__ == '__main__':
    V, dp = operating()
    print(f"NOMINAL: flow {V:.2f} L/min, loop dP {dp/1000:.2f} kPa = {dp/RHO/G:.3f} m")
    comps = components(V/60000)
    grp = {}
    for t, ty, g, x in comps:
        print(f"  {t:14s} {ty:32s} {x:8.1f} Pa {x/dp*100:5.1f}%"); grp[g] = grp.get(g, 0) + x
    print('GROUPS:', {g: f'{x/dp*100:.1f}%' for g, x in sorted(grp.items(), key=lambda z: -z[1])})
    for w, nm in [(0, 'low K'), (2, 'high K')]:
        V2, dp2 = operating(which=w); print(f"{nm}: flow {V2:.2f} L/min, dP {dp2/1000:.2f} kPa")
    rng = np.random.default_rng(1); Vs = []
    for _ in range(2000):
        kk = {n: rng.uniform(v[0], v[2]) for n, v in K.items()}
        pp = dict(P, d_barb=rng.uniform(4.0e-3, 5.0e-3), d_fm=rng.uniform(2.5e-3, 4.0e-3))
        Vs.append(operating(pp, kk)[0])
    print('Monte Carlo flow 5/50/95 %:', np.round(np.percentile(Vs, [5, 50, 95]), 2))
    for L in [0.25, 0.5, 1.0, 2.0]:
        print(f"L_total {L} m: flow {operating(dict(P, L_total=L))[0]:.2f} L/min")
    pB = dict(P, D=4.3e-3, d_fit=4.3e-3); VB, dpB = operating(pB)
    print(f"Scenario B (1/4\" OD tube, ID 4.3 mm): flow {VB:.2f} L/min, dP {dpB/1000:.2f} kPa")
    print('no flow meter:', round(operating(dict(P), dict({n: v[1] for n, v in K.items()}, fm=0.0))[0], 2))
