"""
HMT rig - model-based simulated rig for the HMI  (python hmt_hmi.py --model)
============================================================================
Runs the group's thermal model of the rig (7-node Al block + water loop + 2 radiators
in parallel with ARCTIC P12 Pro fans) in place of the Arduino, and prints the same
'H,' / 'D,' / 'I,' serial lines that HMT_Control.ino sends, so the HMI cannot tell
the difference.

What makes it look like real hardware:
  * K-type block/ambient probes: 0.25 C steps (MAX6675-style) + noise
  * T-type water probes: noise + rare EMI spikes from the fan PWM
  * flow meter: Hall-pulse counting in a 1 s gate (quantised) + pump ripple
  * one probe with a slow response (first-order lag), set with --lag TC1=30
  * the same EMA filter as the sketch, then feedforward + PI fan control
  * slow drift in room temperature

Optional scripted scenario (--scenario) so a recording runs hands-free:
  0 min heaters on 160 W, AUTO, set-point 62 C
 40 min set-point 62 -> 58 C        (fans speed up)
 60 min set-point 58 -> 62 C        (fans slow down)
 75 min heater power 160 -> 120 W   (disturbance; feedforward reacts)
 90 min heater power back to 160 W
105 min pump fault: flow drops      (LOW FLOW alarm, fans forced to 100 %)
109 min pump restored
"""
import math
import queue
import random
import threading
import time

# ------------------------------------------------------------------ model parameters
P = dict(
    Q=160.0, T_amb=30.0,
    a=0.040, L=0.140, k_al=180.0, heat_len=0.020,
    k_tim=2.65, t_tim=100e-6,
    t_ins=0.0254, k_ins=0.04, h_out=8.0,
    D_ch=0.00635, L_leg=0.034, n_leg=4, t_base=0.002, eta_ch=0.90,
    ID=0.00635, L_tube=2.0, n_fit=10, K_fit=1.5, d_meter=0.003, K_meter=3.0,
    H0=3.0, Vmax=4.0, V_water=2.0,
    n_rad=2, n_tubes=12, A_tube=2.36e-5, Dh_tube=0.0027, L_tube_rad=0.119,
    A_air=0.42, A_w=0.05, t_fin=8e-5, fin_half=0.0041, k_fin=205.0, m_rad=0.25,
    rad_dp_ref=15.0, rad_v_ref=1.5, h_air_ref=35.3, v_air_ref=26.25 * 4.719e-4 / 0.0144,
    rpm_min=600, rpm_max=3000, cfm_max=77.0, p_max=6.9 * 9.81, U_zero=5.0,
)
# probe heights above the chip face, matching the HMI's 1-D estimate (DX_TC = DX_SURF = 20 mm)
Z_TC1, Z_TC2 = 0.040, 0.020

RHO, CP, KW, MU = 990.0, 4180.0, 0.630, 6.0e-4
PR = CP * MU / KW
RHO_A, CP_A, CFM = 1.15, 1007.0, 4.719e-4


def _root(f, a, b, n=80):
    fa = f(a)
    for _ in range(n):
        m = 0.5 * (a + b)
        fm = f(m)
        if (fm > 0) == (fa > 0):
            a, fa = m, fm
        else:
            b = m
    return 0.5 * (a + b)


def fric(re):
    return 64 / re if re < 2300 else 0.316 * re ** -0.25


def nu_dev(re, d, l):
    lam = 3.66 + 0.0668 * (d / l * re * PR) / (1 + 0.04 * (d / l * re * PR) ** (2 / 3))

    def turb(r):
        f = (0.79 * math.log(r) - 1.64) ** -2
        return (f / 8) * (r - 1000) * PR / (1 + 12.7 * math.sqrt(f / 8) * (PR ** (2 / 3) - 1))
    if re < 2300:
        return lam
    if re > 3000:
        return turb(re)
    x = (re - 2300) / 700
    return (1 - x) * lam + x * turb(3000)


def waterbath_R(v_lmin, p):
    q = v_lmin / 60000
    a = math.pi * p['D_ch'] ** 2 / 4
    re = RHO * (q / a) * p['D_ch'] / MU
    h = nu_dev(re, p['D_ch'], p['L_leg']) * KW / p['D_ch']
    aw = p['eta_ch'] * math.pi * p['D_ch'] * p['n_leg'] * p['L_leg']
    return 1 / (h * aw), re, q / a


def loop_dp(v, p):
    q = v / 60000
    vel = q / (math.pi * p['ID'] ** 2 / 4)
    re = RHO * vel * p['ID'] / MU
    dp = (fric(re) * p['L_tube'] / p['ID'] + p['n_fit'] * p['K_fit']) * 0.5 * RHO * vel ** 2
    _, rewb, vwb = waterbath_R(v, p)
    lp = p['n_leg'] * p['L_leg'] + 3 * 0.008
    dp += (fric(rewb) * lp / p['D_ch'] + 3 * 1.5 + 2 * 1.0) * 0.5 * RHO * vwb ** 2
    vm = q / (math.pi * p['d_meter'] ** 2 / 4)
    dp += p['K_meter'] * 0.5 * RHO * vm ** 2
    vr = (q / p['n_rad']) / (p['n_tubes'] * p['A_tube'])
    rer = RHO * vr * p['Dh_tube'] / MU
    dp += (fric(rer) * p['L_tube_rad'] / p['Dh_tube'] + 1.5) * 0.5 * RHO * vr ** 2
    return dp


def pump_flow(p, head_scale=1.0):
    return _root(lambda v: head_scale * p['H0'] * (1 - v / p['Vmax']) * RHO * 9.81 - loop_dp(v, p),
                 1e-3, p['Vmax'] - 1e-6)


def rpm_of(u, p):
    if u < p['U_zero']:
        return 0.0
    return p['rpm_min'] + (p['rpm_max'] - p['rpm_min']) * (u - p['U_zero']) / (100 - p['U_zero'])


def fan_cfm(rpm, p):
    if rpm <= 0:
        return 0.0
    s = rpm / p['rpm_max']
    qm = p['cfm_max'] * CFM * s
    k = p['rad_dp_ref'] / (p['rad_v_ref'] * 0.0144) ** 2
    return _root(lambda q: p['p_max'] * s ** 2 * (1 - q / qm) - k * q ** 2, 0, qm) / CFM


def eps_cf(n, cr):
    return 1 - math.exp(n ** 0.22 / cr * (math.exp(-cr * n ** 0.78) - 1))


def rad_G(u, v, p):
    """Total radiator conductance [W/K]: Q_rad = G (T_hot - T_amb)."""
    cfm = fan_cfm(rpm_of(u, p), p)
    cw = v / 60000 * RHO / p['n_rad'] * CP
    vr = (v / 60000 / p['n_rad']) / (p['n_tubes'] * p['A_tube'])
    rer = RHO * vr * p['Dh_tube'] / MU
    hw = nu_dev(rer, p['Dh_tube'], p['L_tube_rad']) * KW / p['Dh_tube']
    if cfm <= 0:
        ua = 1 / (1 / (hw * p['A_w']) + 1 / (5.0 * p['A_air']))
        ca = 1e9
    else:
        va = cfm * CFM / 0.0144
        ha = p['h_air_ref'] * (va / p['v_air_ref']) ** 0.6
        m = math.sqrt(2 * ha / (p['k_fin'] * p['t_fin']))
        eta = math.tanh(m * p['fin_half']) / (m * p['fin_half'])
        ua = 1 / (1 / (hw * p['A_w']) + 1 / (eta * ha * p['A_air']))
        ca = cfm * CFM * RHO_A * CP_A
    cmin, cmax = min(ca, cw), max(ca, cw)
    return p['n_rad'] * eps_cf(ua / cmin, cmin / cmax) * cmin


class Plant:
    """Al block in 7 nodes (heater zone + 6 x 20 mm) + one water node."""

    def __init__(self, p, t0):
        self.p = p
        a2 = p['a'] ** 2
        zc = p['L'] - p['heat_len']
        self.nz, self.dz = 6, zc / 6
        self.zc = [self.dz * (i + 0.5) for i in range(self.nz)]
        self.C_n = a2 * self.dz * 2700 * 896
        self.C_H = a2 * p['heat_len'] * 2700 * 896 + 4 * 8e-3 * 500
        self.R_seg = self.dz / (p['k_al'] * a2)
        self.R_HT = (self.dz / 2 + p['heat_len'] / 2) / (p['k_al'] * a2)
        self.R_fix = p['t_base'] / (205 * a2) + p['t_tim'] / (p['k_tim'] * a2)
        per_mid = 4 * (p['a'] + p['t_ins'])
        per_out = 4 * (p['a'] + 2 * p['t_ins'])
        gl = lambda lz: 1 / (p['t_ins'] / (p['k_ins'] * per_mid * lz) + 1 / (p['h_out'] * per_out * lz))
        self.G_n = gl(self.dz)
        self.G_H = gl(p['heat_len']) + 1 / (p['t_ins'] / (p['k_ins'] * (p['a'] + p['t_ins']) ** 2)
                                            + 1 / (p['h_out'] * (p['a'] + 2 * p['t_ins']) ** 2))
        self.C_W = p['V_water'] * 4150 + p['n_rad'] * p['m_rad'] * 900 + 45
        self.TH, self.T, self.TW = t0, [t0] * self.nz, t0
        self.Q, self.Tamb, self.Ufan = p['Q'], p['T_amb'], 50.0
        self.V_nom = pump_flow(p)
        self.set_flow(self.V_nom)

    def set_flow(self, v):
        self.V = max(v, 0.02)
        self.mcp = self.V / 60000 * RHO * CP
        self.R_wc = waterbath_R(self.V, self.p)[0] + self.R_fix
        self._G = {}

    def G(self, u):
        k = round(u)
        if k not in self._G:
            self._G[k] = rad_G(k, self.V, self.p)
        return self._G[k]

    def q_face(self):
        return (self.T[0] - self.TW) / (self.R_seg / 2 + self.R_wc)

    def face(self):
        return self.TW + self.q_face() * self.R_wc

    def T_at(self, z):
        zs = [0.0] + self.zc + [self.p['L'] - self.p['heat_len']]
        ts = [self.face()] + self.T + [self.TH]
        for i in range(len(zs) - 1):
            if z <= zs[i + 1]:
                return ts[i] + (ts[i + 1] - ts[i]) * (z - zs[i]) / (zs[i + 1] - zs[i])
        return ts[-1]

    def water(self):
        q = self.q_face()
        t_out = self.TW + 0.5 * q / self.mcp          # waterbath outlet  (TC4)
        t_in = self.TW - 0.5 * q / self.mcp           # waterbath inlet   (TC3)
        q_rad = self.G(self.Ufan) * (t_out - self.Tamb)
        t_rad = t_out - q_rad / self.mcp              # after radiators   (TC5)
        return t_in, t_out, t_rad

    def step(self, u_cmd, dt):
        self.Ufan += (u_cmd - self.Ufan) * min(dt / 2.0, 1.0)     # fan spin-up
        T = self.T
        q_up = (self.TH - T[-1]) / self.R_HT
        qf = self.q_face()
        new = []
        for i in range(self.nz):
            d = -self.G_n * (T[i] - self.Tamb)
            if i + 1 < self.nz:
                d += (T[i + 1] - T[i]) / self.R_seg
            else:
                d += q_up
            if i > 0:
                d -= (T[i] - T[i - 1]) / self.R_seg
            else:
                d -= qf
            new.append(T[i] + dt * d / self.C_n)
        self.T = new
        self.TH += dt * (self.Q - q_up - self.G_H * (self.TH - self.Tamb)) / self.C_H
        t_out = self.TW + 0.5 * qf / self.mcp
        self.TW += dt * (qf - self.G(self.Ufan) * (t_out - self.Tamb) + 3.6) / self.C_W


# ------------------------------------------------------------------ simulated Arduino
class ModelRig(threading.Thread):
    # controller constants from the tuning for this model (fan_constants_v3.h)
    U_TAB = [10, 25, 50, 75, 100]
    G_TAB = [9.22, 12.11, 15.72, 18.43, 20.57]
    R_TH = 0.112          # K/W  chip face -> water
    KP, KI = 19.0, 0.04
    U_MIN, DEADBAND = 10.0, 2.0

    SCENARIO = [(40, "T58.0", "scenario: set-point step down to 58 C"),
                (60, "T62.0", "scenario: set-point back to 62 C"),
                (75, "P120", "scenario: heater power cut to 120 W"),
                (90, "P160", "scenario: heater power back to 160 W"),
                (105, "!PUMPFAULT", "scenario: PUMP FAULT - flow collapses"),
                (109, "!PUMPOK", "scenario: pump restored")]

    def __init__(self, outq, speed=1.0, fields=None, lag=None, scenario=False, tamb=30.0, seed=None):
        super().__init__(daemon=True)
        self.q = outq
        self.speed = max(1.0, speed)
        self.fields = fields
        self.cmdq = queue.Queue()
        self.running = True
        self.rng = random.Random(seed)
        p = dict(P)
        p['T_amb'] = tamb
        self.p = p
        self.plant = Plant(p, tamb)
        self.tamb0 = tamb
        self.t = 0.0
        self.tset = 62.0
        self.flow_ovr = None
        self.manual, self.mduty = False, 50.0
        self.u, self.integ = 100.0, 0.0
        self.grad_slow = None
        self.ema = {}
        self.lag = dict(lag or {})           # probe -> tau [s]
        self.lagged = {}
        self.scenario = list(self.SCENARIO) if scenario else []
        self.pump_fault = False
        self.pulses_per_L = 5880.0           # Hall flow sensor K-factor (YF-S401 class)

    # --- controller pieces (same structure as the sketch) ---
    def Gtab(self, u):
        if u <= self.U_TAB[0]:
            return self.G_TAB[0]
        for i in range(4):
            if u <= self.U_TAB[i + 1]:
                return self.G_TAB[i] + (u - self.U_TAB[i]) * (self.G_TAB[i + 1] - self.G_TAB[i]) / (self.U_TAB[i + 1] - self.U_TAB[i])
        return self.G_TAB[-1]

    def ff(self, tamb):
        P_ = self.plant.Q
        if P_ <= 0:
            return self.U_MIN, False
        den = self.tset - P_ * self.R_TH - tamb
        if den < 2:
            return 100.0, True
        g = P_ / den
        if g <= self.G_TAB[0]:
            return float(self.U_TAB[0]), False
        if g >= self.G_TAB[-1]:
            return 100.0, g > 1.05 * self.G_TAB[-1]
        for i in range(4):
            if g <= self.G_TAB[i + 1]:
                return (self.U_TAB[i] + (g - self.G_TAB[i]) * (self.U_TAB[i + 1] - self.U_TAB[i])
                        / (self.G_TAB[i + 1] - self.G_TAB[i])), False
        return 100.0, False

    def info(self, text):
        self.q.put(("line", "I," + text))

    def handle(self, cmd):
        k, v = cmd[:1].upper(), cmd[1:]
        if cmd == "!PUMPFAULT":
            self.pump_fault = True
            self.plant.set_flow(pump_flow(self.p, head_scale=0.03))
            return
        if cmd == "!PUMPOK":
            self.pump_fault = False
            self.plant.set_flow(self.plant.V_nom)
            return
        try:
            x = float(v) if v else float("nan")
        except ValueError:
            x = float("nan")
        if k == "T" and x == x:
            self.tset = x
            self.info(f"Tset={x:.1f}")
        elif k == "P" and x == x:
            self.plant.Q = max(0.0, x)
            self.info(f"P={x:.0f}")
        elif k == "B" and x == x:
            self.info(f"fallback Tamb={x:.1f} (TC6 healthy, not used)")
        elif k == "F":
            self.flow_ovr = x if x == x and x > 0 else None
            self.info("FLOW from meter" if self.flow_ovr is None else f"FLOW OVERRIDE={x:.3f}")
        elif k == "M" and x == x:
            self.manual, self.mduty = True, max(0.0, min(100.0, x))
            self.info(f"MANUAL duty={self.mduty:.0f}")
        elif k == "A":
            self.manual = False
            self.info("AUTO")
        elif k == "R":
            self.integ = 0.0
            self.info("integrator reset")
        elif k == "?":
            self.q.put(("line", "H," + ",".join(self.fields)))

    # --- sensors ---
    def sense(self, dt):
        pl, r = self.plant, self.rng
        t_in, t_out, t_rad = pl.water()
        true = {"TC1": pl.T_at(Z_TC1), "TC2": pl.T_at(Z_TC2), "TC3": t_in, "TC4": t_out,
                "TC5": t_rad, "TC6": pl.Tamb}
        for k, tau in self.lag.items():                 # slow probe: first-order lag
            if k in true:
                y = self.lagged.get(k, true[k])
                y += (true[k] - y) * min(dt / tau, 1.0)
                self.lagged[k] = y
                true[k] = y
        raw = {}
        for k in ("TC1", "TC2", "TC6"):                 # K-type, 0.25 C converter steps
            raw[k] = round((true[k] + r.gauss(0, 0.18)) * 4) / 4
        for k in ("TC3", "TC4", "TC5"):                 # T-type through amplifier
            v = true[k] + r.gauss(0, 0.07)
            if r.random() < 1 / 500:                    # EMI spike from the fan PWM
                v += r.choice((-1, 1)) * r.uniform(0.8, 2.0)
            raw[k] = v
        lpm = pl.V * (1 + r.gauss(0, 0.012))            # pump ripple
        pulses = int(lpm / 60 * self.pulses_per_L * dt + r.random())
        raw["Flow"] = pulses / self.pulses_per_L * 60 / dt
        return raw, true

    def run(self):
        self.q.put(("connected", "MODEL (simulated rig)"))
        self.q.put(("line", "H," + ",".join(self.fields)))
        self.info(f"model rig: flow {self.plant.V:.2f} L/min, ambient {self.tamb0:.1f} C, "
                  f"lagged probe(s): {', '.join(f'{k} tau {v:.0f} s' for k, v in self.lag.items()) or 'none'}")
        self.info("heaters ON 160 W, AUTO, set-point 62 C")
        while self.running:
            time.sleep(1.0)
            while not self.cmdq.empty():
                self.handle(self.cmdq.get())
            for _ in range(int(self.speed)):
                dt = 1.0
                self.t += dt
                while self.scenario and self.t >= self.scenario[0][0] * 60:
                    _, cmd, txt = self.scenario.pop(0)
                    self.info(txt)
                    self.handle(cmd)
                pl = self.plant
                pl.Tamb = self.tamb0 + 0.4 * math.sin(2 * math.pi * self.t / 2700.0)
                for _ in range(2):
                    pl.step(self.u, dt / 2)
                raw, true = self.sense(dt)
                for k, v in raw.items():
                    self.ema[k] = v if k not in self.ema else self.ema[k] + (v - self.ema[k]) / 9.0
                e = self.ema
                grad = e["TC2"] - e["TC1"]
                self.grad_slow = grad if self.grad_slow is None else self.grad_slow + (grad - self.grad_slow) / 301.0
                tsurf = e["TC2"] + (Z_TC2 / (Z_TC1 - Z_TC2)) * self.grad_slow
                flow = self.flow_ovr if self.flow_ovr else e["Flow"]
                uff, unreach = self.ff(e["TC6"])
                alarm = 0
                if e["TC1"] > 145: alarm |= 1
                if e["TC2"] > 135: alarm |= 2
                if tsurf > 85: alarm |= 4
                if max(e["TC4"], e["TC5"]) > 60: alarm |= 8
                if e["Flow"] < 0.3: alarm |= 16
                if unreach: alarm |= 64
                if self.manual:
                    u, ufb = self.mduty, 0.0
                elif alarm & 0x3F:                           # any HIGH alarm: fans forced 100 %
                    u, ufb = 100.0, 100.0 - uff
                else:
                    err = tsurf - self.tset
                    uraw = uff + self.KP * err + self.KI * self.integ
                    u = min(100.0, max(self.U_MIN, uraw))
                    sat_hi, sat_lo = uraw > 100, uraw < self.U_MIN
                    if (not sat_hi and not sat_lo) or (sat_hi and err < 0) or (sat_lo and err > 0):
                        self.integ += err * dt
                    ufb = self.KP * err + self.KI * self.integ
                if abs(u - self.u) >= self.DEADBAND or u in (100.0, self.U_MIN):
                    self.u = u
            vals = {"t_s": self.t, "TC1": e["TC1"], "TC2": e["TC2"], "TC3": e["TC3"], "TC4": e["TC4"],
                    "TC5": e["TC5"], "TC6": e["TC6"], "Tamb": e["TC6"], "Tsurf": tsurf, "Flow_Lmin": flow,
                    "Duty": self.u, "Uff": uff, "Ufb": ufb, "Tset": self.tset, "P_W": self.plant.Q,
                    "Mode": 1 if self.manual else 0, "Alarm": alarm, "FlowSrc": 1 if self.flow_ovr else 0}
            self.q.put(("line", "D," + ",".join(f"{vals.get(k, float('nan')):.3f}" for k in self.fields)))

    def write(self, cmd):
        self.cmdq.put(cmd.strip())
        return True

    def stop(self):
        self.running = False


def parse_lag(text):
    """'TC1=30' or 'TC1=30,TC4=20' -> {'TC1': 30.0, ...};  'none' -> {}"""
    out = {}
    if not text or text.lower() == "none":
        return out
    for part in text.split(","):
        k, _, v = part.partition("=")
        out[k.strip().upper()] = max(1.0, float(v or 30))
    return out
