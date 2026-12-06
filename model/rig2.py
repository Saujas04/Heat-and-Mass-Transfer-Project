"""Rig model v2 (confirmed setup, 24 Nov 2026).
Loop: reservoir+pump -> T1 -> waterbath -> flow meter -> T2 -> split -> 2 x Al 120 mm radiators
(parallel, one ARCTIC P12 Pro each) -> merge -> T3 -> reservoir.
Block: Al 40x40x140 mm resting (gravity) on the 40x40 waterbath; 4 x 6x20 mm 12 V cartridge heaters
inserted from the top; Ta / Tb at 80 / 100 mm above the chip face (the face on the waterbath).
Values marked (A) are assumptions."""
import numpy as np
from scipy.optimize import brentq

P = dict(
    Q=160.0,                 # W: 4 x 40 W @ 12 V (A: wattage not stated)
    T_amb=31.0,              # C: 28-31 (team)
    # block
    a=0.040, L=0.140, k_al=180.0,        # (A) alloy unknown
    heat_len=0.020,                      # heaters occupy top 20 mm
    zTa=0.080, zTb=0.100,                # probe heights above chip face
    k_tim=2.65, t_tim=100e-6,            # paste 2.55-2.74 W/mK (team); 50-150 um under gravity (A)
    t_ins=0.0254, k_ins=0.04, h_out=8.0, # ceramic blanket (team-confirmed), outer convection (A)
    # waterbath: 40x40, round 1/4" channel, 4-leg serpentine (A: leg length, base)
    D_ch=0.00635, L_leg=0.034, n_leg=4, t_base=0.002, eta_ch=0.90,
    # loop
    ID=0.00635, L_tube=2.0, n_fit=10, K_fit=1.5,  # 1/4" (6.35 mm) PU tube ID (team); length, fittings (A)
    d_meter=0.003, K_meter=3.0,                   # flow meter bore (A)
    H0=3.0, Vmax=4.0,                             # pump: 3 m, 240 L/h
    V_water=2.0,                                  # L in tank+loop (A: tank 2.74 L full)
    # radiators: 2 x Al 155x119x27 in parallel (A: core data)
    n_rad=2, n_tubes=12, A_tube=2.36e-5, Dh_tube=0.0027, L_tube_rad=0.119,
    A_air=0.42, A_w=0.05, t_fin=8e-5, fin_half=0.0041, k_fin=205.0, m_rad=0.25,
    rad_dp_ref=15.0, rad_v_ref=1.5, h_air_ref=35.3, v_air_ref=26.25*4.719e-4/0.0144,
    # fans: ARCTIC P12 Pro PST (spec): 600-3000 rpm, 77 CFM, 6.9 mmH2O, 0 rpm below 5 % PWM
    rpm_min=600, rpm_max=3000, cfm_max=77.0, p_max=6.9*9.81, U_zero=5.0,
)
rho, cp, kw, mu = 990.0, 4180.0, 0.630, 6.0e-4     # water ~40 C
Pr = cp*mu/kw; rho_a, cp_a = 1.15, 1007.0; CFM = 4.719e-4

def fric(Re): return 64/Re if Re < 2300 else 0.316*Re**-0.25
def nu_dev(Re, D, L):            # Hausen (laminar, developing) / Gnielinski (turbulent), blended
    lam = 3.66 + 0.0668*(D/L*Re*Pr)/(1 + 0.04*(D/L*Re*Pr)**(2/3))
    def turb(R): f = (0.79*np.log(R)-1.64)**-2; return (f/8)*(R-1000)*Pr/(1+12.7*np.sqrt(f/8)*(Pr**(2/3)-1))
    if Re < 2300: return lam
    if Re > 3000: return turb(Re)
    x = (Re-2300)/700; return (1-x)*lam + x*turb(3000)

def waterbath(V, p):
    Q = V/60000; A = np.pi*p['D_ch']**2/4; v = Q/A; Re = rho*v*p['D_ch']/mu
    h = nu_dev(Re, p['D_ch'], p['L_leg'])*kw/p['D_ch']
    Aw = p['eta_ch']*np.pi*p['D_ch']*p['n_leg']*p['L_leg']
    return dict(Re=Re, h=h, R=1/(h*Aw), v=v)

def loop_dp(V, p):
    Q = V/60000; A = np.pi*p['ID']**2/4; v = Q/A; Re = rho*v*p['ID']/mu
    dp = (fric(Re)*p['L_tube']/p['ID'] + p['n_fit']*p['K_fit'])*0.5*rho*v**2
    wb = waterbath(V, p); Lp = p['n_leg']*p['L_leg'] + 3*0.008
    dp += (fric(wb['Re'])*Lp/p['D_ch'] + 3*1.5 + 2*1.0)*0.5*rho*wb['v']**2
    vm = Q/(np.pi*p['d_meter']**2/4); dp += p['K_meter']*0.5*rho*vm**2
    Qr = Q/p['n_rad']; vr = Qr/(p['n_tubes']*p['A_tube']); Rer = rho*vr*p['Dh_tube']/mu   # one radiator branch
    dp += (fric(Rer)*p['L_tube_rad']/p['Dh_tube'] + 1.5)*0.5*rho*vr**2
    return dp

def flow(p):
    return brentq(lambda V: p['H0']*(1-V/p['Vmax'])*rho*9.81 - loop_dp(V, p), 1e-3, p['Vmax']-1e-6)

def rpm_of(U, p):
    if U < p['U_zero']: return 0.0
    return p['rpm_min'] + (p['rpm_max']-p['rpm_min'])*(U-p['U_zero'])/(100-p['U_zero'])

def fan_cfm(rpm, p):
    if rpm <= 0: return 0.0
    s = rpm/p['rpm_max']; Qm = p['cfm_max']*CFM*s; K = p['rad_dp_ref']/(p['rad_v_ref']*0.0144)**2
    return brentq(lambda q: p['p_max']*s**2*(1-q/Qm) - K*q**2, 0, Qm)/CFM

def eps_cf(N, Cr): return 1-np.exp(N**0.22/Cr*(np.exp(-Cr*N**0.78)-1))

def rad_G(U, V, p):
    """Total radiator conductance G = sum(eps*Cmin) [W/K]: Q_rad = G*(T2 - Tamb)."""
    cfm = fan_cfm(rpm_of(U, p), p)
    mw = V/60000*rho/p['n_rad']; Cw = mw*cp
    vr = (V/60000/p['n_rad'])/(p['n_tubes']*p['A_tube']); Rer = rho*vr*p['Dh_tube']/mu
    hw = nu_dev(Rer, p['Dh_tube'], p['L_tube_rad'])*kw/p['Dh_tube']
    if cfm <= 0:      # fans stopped: natural convection only (~5 W/m2K on fins)
        UA = 1/(1/(hw*p['A_w']) + 1/(5.0*p['A_air'])); Ca = 1e9
    else:
        va = cfm*CFM/0.0144; ha = p['h_air_ref']*(va/p['v_air_ref'])**0.6
        m = np.sqrt(2*ha/(p['k_fin']*p['t_fin'])); eta = np.tanh(m*p['fin_half'])/(m*p['fin_half'])
        UA = 1/(1/(hw*p['A_w']) + 1/(eta*ha*p['A_air'])); Ca = cfm*CFM*rho_a*cp_a
    Cmin, Cmax = min(Ca, Cw), max(Ca, Cw)
    return p['n_rad']*eps_cf(UA/Cmin, Cmin/Cmax)*Cmin, cfm, hw

# ---------------- dynamic plant: block in 7 nodes (heater zone + 6 x 20 mm), water node ----------------
class Rig2:
    def __init__(s, p=None, T0=None, U=50.0):
        s.p = dict(P if p is None else p); p = s.p
        s.V = flow(p); s.mcp = s.V/60000*rho*cp
        A = p['a']**2; s.A = A
        zc = p['L'] - p['heat_len']                    # conduction length 120 mm
        s.nz = 6; s.dz = zc/s.nz
        s.zc = np.array([s.dz*(i+0.5) for i in range(s.nz)])   # node centres above chip face
        rho_al, c_al = 2700, 896
        s.C_n = A*s.dz*rho_al*c_al; s.C_H = A*p['heat_len']*rho_al*c_al + 4*8e-3*500
        s.R_seg = s.dz/(p['k_al']*A); s.R_HT = (s.dz/2 + p['heat_len']/2)/(p['k_al']*A)
        wb = waterbath(s.V, p); s.R_conv = wb['R']; s.h_wb = wb['h']
        s.R_base = p['t_base']/(205*A); s.R_tim = p['t_tim']/(p['k_tim']*A)
        s.R_wc = s.R_conv + s.R_base + s.R_tim                  # chip face -> water
        per_mid = 4*(p['a']+p['t_ins']); per_out = 4*(p['a']+2*p['t_ins'])
        gl = lambda Lz: 1/(p['t_ins']/(p['k_ins']*per_mid*Lz) + 1/(p['h_out']*per_out*Lz))
        s.G_n = gl(s.dz); s.G_H = gl(p['heat_len']) + 1/(p['t_ins']/(p['k_ins']*(p['a']+p['t_ins'])**2) + 1/(p['h_out']*(p['a']+2*p['t_ins'])**2))
        s.C_W = p['V_water']*4150 + p['n_rad']*p['m_rad']*900 + 45
        T0 = p['T_amb'] if T0 is None else T0
        s.TH = T0; s.T = np.full(s.nz, T0); s.TW = T0; s.Q = p['Q']; s.Tamb = p['T_amb']
        s.Ufan = U; s._Gcache = {}
    def G(s, U):
        k = round(U, 1)
        if k not in s._Gcache: s._Gcache[k] = rad_G(k, s.V, s.p)[0]
        return s._Gcache[k]
    def q_face(s): return (s.T[0] - s.TW)/(s.R_seg/2 + s.R_wc)
    def face(s): return s.TW + s.q_face()*s.R_wc
    def probes(s):
        q = s.q_face(); Tf = s.face()
        zs = np.r_[0.0, s.zc, s.p['L']-s.p['heat_len']]; ts = np.r_[Tf, s.T, s.TH - 0.0]
        T_at = lambda z: float(np.interp(z, zs, ts))
        T2 = s.TW + 0.5*q/s.mcp; T1 = s.TW - 0.5*q/s.mcp
        Qr = s.G(s.Ufan)*(T2 - s.Tamb); T3 = T2 - Qr/s.mcp
        return dict(Ta=T_at(s.p['zTa']), Tb=T_at(s.p['zTb']), T1=T1, T2=T2, T3=T3, Tchip=Tf, Tamb=s.Tamb, Ttip=s.TH, q=q)
    def step(s, U_cmd, dt):
        s.Ufan += (U_cmd - s.Ufan)*min(dt/2.0, 1.0)
        T = s.T; q_up = (s.TH - T[-1])/s.R_HT
        qs = (T[1:] - T[:-1])/s.R_seg                 # flow from node i+1 down to node i
        qf = s.q_face()
        dT = np.zeros(s.nz)
        dT[-1] += q_up; dT[:-1] += qs; dT[1:] -= qs; dT[0] -= qf
        dT -= s.G_n*(T - s.Tamb)
        s.T = T + dt*dT/s.C_n
        s.TH += dt*(s.Q - q_up - s.G_H*(s.TH - s.Tamb))/s.C_H
        T2 = s.TW + 0.5*qf/s.mcp
        s.TW += dt*(qf - s.G(s.Ufan)*(T2 - s.Tamb) + 3.6)/s.C_W

def steady(U, p=None, **over):
    pp = dict(P if p is None else p); pp.update(over)
    r = Rig2(pp, T0=pp['T_amb']+30, U=U)
    # direct steady solve: iterate the dynamic model with a large stable step on the water node
    for _ in range(60000):
        r.step(U, 0.5)
    out = r.probes(); out.update(V=r.V, Re_wb=waterbath(r.V, pp)['Re'], h_wb=r.h_wb, R_wc=r.R_wc, R_conv=r.R_conv, R_tim=r.R_tim,
                               G=r.G(U), cfm=rad_G(U, r.V, pp)[1], rpm=rpm_of(U, pp), loss=pp['Q']-out['q'])
    return out, r
