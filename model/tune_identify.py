"""Identify constants and tune the PI for rig v2, using the controller logic from the team PDF."""
import numpy as np, json, sys
from rig2 import P, Rig2, steady, rpm_of
from controller_sim import Chain, Ctrl

U_MIN = 10.0                     # P12 Pro stops below 5 % PWM: keep a margin
XA, XB, XC = 0.080, 0.100, 0.0   # heights above chip face

def run2(ctrl, t_end, rig, U_open=None, events=(), dt=0.25, seed=0, est='pdf', noise=0.05, quant=0.25):
    pr = rig.probes()
    ch = {k: Chain(pr[k], seed=seed+i, noise=noise, q=(quant if k in ('Ta','Tb','Tamb') else 0.0))
          for i, k in enumerate(['Ta','Tb','T1','T2','T3','Tamb'])}
    slow = pr['Ta']-pr['Tb']; log=[]; U = U_open if U_open is not None else 50.0
    per = int(round(1/dt)); a_slow = 1/(120+1)
    for i in range(int(t_end/dt)):
        t = i*dt
        for (te, kind, val) in events:
            if abs(t-te) < dt/2:
                if kind=='P': rig.Q=val
                if kind=='Tamb': rig.Tamb=val
                if kind=='U': U_open=val
        pr = rig.probes(); sample = (i % per == 0)
        f = {k: ch[k].update(pr[k], dt, sample) for k in ch}
        if sample:
            if est == 'pdf':      # PDF: extrapolate with the 8 s-filtered Ta and Tb
                Tc = f['Ta'] + (f['Ta']-f['Tb'])*(XC-XA)/(XA-XB)
            else:                 # split filter: fast Ta, slow (120 s) gradient term
                slow += a_slow*((f['Ta']-f['Tb']) - slow); Tc = f['Ta'] + slow*(XC-XA)/(XA-XB)
            if U_open is not None: U = U_open
            else: U, _ = ctrl.update(Tc, rig.Q, f['Tamb'])
            log.append((t, pr['Tchip'], Tc, pr['T2'], pr['T1'], U, rig.Q, rig.Tamb, pr['Ta'], pr['Tb'], pr['Ttip']))
        rig.step(U, dt)
    return np.array(log)

def settled(U, **over):
    o, r = steady(U, **over); return r

if __name__ == '__main__':
    out = {}
    # 1. steady calibration runs (PDF procedure), T2-referenced K_rad
    rows = []
    for U in [10, 25, 50, 75, 100]:
        o, r = steady(U)
        Krad_T2 = P['Q']/(U*(o['T2']-P['T_amb'])); Krad_mean = P['Q']/(U*((o['T2']+o['T3'])/2-P['T_amb']))
        Rth = (o['Tchip']-o['T2'])/P['Q']
        rows.append(dict(U=U, Tchip=o['Tchip'], T1=o['T1'], T2=o['T2'], T3=o['T3'], Ta=o['Ta'], Tb=o['Tb'], Ttip=o['Ttip'],
                         Krad_T2=Krad_T2, Krad_mean=Krad_mean, Rth=Rth, rpm=o['rpm'], cfm=o['cfm'], V=o['V']))
        print(f"U={U:3d}% rpm={o['rpm']:4.0f} Tchip={o['Tchip']:5.1f} T2={o['T2']:5.1f} T3={o['T3']:5.1f} Ta={o['Ta']:5.1f} Tb={o['Tb']:5.1f} "
              f"K_rad(T2)={Krad_T2:.4f} K_rad(mean)={Krad_mean:.4f} R_th={Rth:.4f}")
    out['rows'] = rows
    # 2. step test 50 -> 80 %
    r = settled(50); lg = run2(None, 3600, r, U_open=50, events=[(60,'U',80)], est='split')
    t = lg[:,0]-60; y = lg[:,1]; y0 = y[t<0].mean(); y1 = y[-200:].mean(); dy = y1-y0
    tc = lambda f: t[np.argmax((t>0)&((y-y0)/dy>=f))]
    t28, t63 = tc(0.283), tc(0.632); tau = 1.5*(t63-t28); theta = max(t63-tau, 1.0)
    K = dy/30; print(f"step: K={K:.4f} C/%, tau={tau:.0f}s, theta={theta:.0f}s")
    gains = {}
    for a,b in [(10,25),(25,50),(50,75),(75,100)]:
        ra=[x for x in rows if x['U']==a][0]; rb=[x for x in rows if x['U']==b][0]
        gains[f'{a}-{b}'] = (rb['Tchip']-ra['Tchip'])/(b-a)
    print('local gains', {k: round(v,4) for k,v in gains.items()})
    out.update(K=K, tau=tau, theta=theta, gains=gains); np.save('v2_step.npy', lg)
    json.dump(out, open('v2_ident.json','w'), indent=1)
    # controllable window
    for Tamb in [28, 31]:
        hi = steady(U_MIN, T_amb=Tamb)[0]['Tchip']; lo = steady(100, T_amb=Tamb)[0]['Tchip']
        print(f"Tamb {Tamb}: Tchip {lo:.1f} (100%) .. {hi:.1f} ({U_MIN:.0f}%)")
