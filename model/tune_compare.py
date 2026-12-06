import numpy as np, json
from rig2 import P, steady
from controller_sim import Ctrl
from tune_identify import run2, settled, U_MIN

idn = json.load(open('v2_ident.json')); rows = idn['rows']
Ut = np.array([r['U'] for r in rows], float)
Kt = np.array([r['Krad_T2'] for r in rows]); Gt = Kt*Ut          # G(U) = K_rad*U  [W/K]
RTH = float(np.mean([r['Rth'] for r in rows])); tau, theta = idn['tau'], idn['theta']
TSET = 62.0   # final set point (fan_constants_v3.h); reachable window at 31 C is 56.8-66.3 C

class CtrlG(Ctrl):
    """Same PDF loop, but feedforward interpolates G(U) = P/(T2 - Tamb) directly (monotonic)."""
    def ff(s, P_, Tamb):
        Twt = s.Tset - P_*s.Rth
        if Twt <= Tamb + 2: s.flag = True; return 100.0
        s.flag = False; Greq = P_/(Twt - Tamb)
        if Greq <= Gt[0]: return float(Ut[0])
        if Greq >= Gt[-1]: return 100.0
        return float(np.interp(Greq, Gt, Ut))

def mk(kp, ki, tset=TSET, ff='G', scale=1.0):
    if ff == 'G': c = CtrlG(tset, kp, ki, RTH, Ut, Kt*scale, Umin=U_MIN)
    else: c = Ctrl(tset, kp, ki, RTH, Ut, Kt*scale, Umin=U_MIN)
    return c

def metrics(lg, tset, t0):
    m = lg[:,0] >= t0; e = lg[m,1]-tset; U = lg[m,5]
    return dict(maxdev=float(np.abs(e).max()), over=float(max(0, e.max())), chg_h=float((np.abs(np.diff(U))>0).sum()*3600/(lg[m,0][-1]-lg[m,0][0]+1)),
                stdU=float(U.std()), stdT=float(e.std()))

C = {'A  gentle (Kp/tau rule)':(12, 12/tau), 'B  SIMC worst-gain':(19, 0.04), 'C  2x B':(38, 0.08), 'FF only':(0, 0)}
res = {}
print(f"tau={tau:.0f} theta={theta:.0f} RTH={RTH:.4f}  G table={np.round(Gt,2)}")
for est in ['pdf', 'split']:
    for name, (kp, ki) in C.items():
        cold = run2(mk(kp,ki), 7200, settled(U_MIN, T_amb=31) if False else __import__('rig2').Rig2(T0=31.0, U=U_MIN), est=est)
        hold = run2(mk(kp,ki), 3600, settled(30), est=est)
        amb = run2(mk(kp,ki), 5400, settled(30), events=[(600,'Tamb',28.0)], est=est)
        pst = run2(mk(kp,ki), 5400, settled(45), events=[(600,'P',150.0),(3000,'P',160.0)], est=est)
        ffx = run2(mk(kp,ki,scale=0.7), 7200, settled(30), est=est)
        mc, mh, ma, mp, mf = metrics(cold,TSET,2400), metrics(hold,TSET,300), metrics(amb,TSET,600), metrics(pst,TSET,600), metrics(ffx,TSET,300)
        res[f'{est}|{name}'] = dict(kp=kp, ki=ki, cold_over=max(0,cold[:,1].max()-TSET), hold=mh, amb=ma, pstep=mp, ffx=mf)
        print(f"{est:5s} {name:26s} Kp={kp:5.1f} Ki={ki:.3f} | cold over {max(0,cold[:,1].max()-TSET):.2f} | hold: stdT {mh['stdT']:.2f} chg/h {mh['chg_h']:.0f} stdU {mh['stdU']:.1f} "
              f"| amb31->28 dev {ma['maxdev']:.2f} | P160->150 dev {mp['maxdev']:.2f} | FFx0.7 dev {mf['maxdev']:.2f}")
json.dump(res, open('v2_tune.json','w'), indent=1, default=float)
