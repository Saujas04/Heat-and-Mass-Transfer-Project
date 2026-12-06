#!/usr/bin/env python3
"""
HMT RIG - Human Machine Interface
=================================
Live P&ID of the heat-removal water loop, fed by the Arduino Uno
running HMT_Control.ino over USB serial (115200 baud).

  * P&ID with live values for TC1..TC5, surface temperature (1-D conduction),
    heat flux, flow rate, fan duty / estimated speed, ambient
  * Two trends: surface temperature (+ set-point) and fan duty (+ feedforward)
  * KPI strip: surface temp, set-point, fan duty, fan power, inlet/outlet, dT, flow, ambient (TC6)
  * Operator controls: AUTO / MANUAL, set-point, heater power, assumed ambient, manual duty
  * Alarm banner with acknowledge, event log
  * One CSV per run (every value, once per second)

Run from a terminal:
    python hmt_hmi.py                 auto-detect the Arduino port
    python hmt_hmi.py --port COM5     use a given port
    python hmt_hmi.py --demo          no hardware: simulated rig
    python hmt_hmi.py --demo --speed 20   simulated rig, 20x faster
    python hmt_hmi.py --model --speed 20 --scenario --lag TC1=30
                                      the group's thermal model as the rig, with sensor
                                      noise, one slow probe and a scripted test sequence

Needs:  pip install pyserial matplotlib
"""

import argparse
import csv
import math
import os
import queue
import random
import sys
import threading
import time
from collections import deque
from datetime import datetime

import tkinter as tk
from tkinter import ttk, messagebox

import matplotlib
matplotlib.use("TkAgg")
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

SERIAL_ERR = ""
try:
    import serial
    import serial.tools.list_ports
    if not hasattr(serial, "Serial"):
        raise ImportError("the installed 'serial' package is not pyserial")
except ImportError as _e:      # demo mode still works without pyserial
    serial = None
    SERIAL_ERR = str(_e)

# =====================================================================
#  Configuration
# =====================================================================
WINDOWS_OUTDIR = os.path.join(os.path.expanduser("~"), "Documents", "HMT", "Project")   # run logs on Windows
BAUD = 115200

# Physical constants for the HMI-side calculations
K_AL = 180.0                 # W/(m K), aluminium block (model assumption)
A_BLOCK = 0.040 * 0.040      # m^2, block / waterbath contact area
DX_TC = 0.020                # m, TC1 -> TC2 spacing
DX_SURF = 0.020              # m, TC2 -> surface
CP_W = 4180.0                # J/(kg K)
RHO_W = 0.997                # kg/L
FAN_MAX_RPM = (2100, 3000)   # fan 1, fan 2 (estimate only: no tach)
# Fan electrical power estimate: P = 12 V x rated A x (duty)^3  (fan affinity law)
# EDIT the rated currents from the stickers on your two fans.
FAN_V = 12.0
FAN_RATED_A = (0.15, 0.25)   # fan 1, fan 2 [A] at full speed

# Field order sent by HMT_Control.ino (overridden by its 'H,' header line)
FIELDS_DEFAULT = ["t_s", "TC1", "TC2", "TC3", "TC4", "TC5", "TC6", "Tamb", "Tsurf",
                  "Flow_Lmin", "Duty", "Uff", "Ufb", "Tset", "P_W", "Mode", "Alarm", "FlowSrc"]

# Alarm bits (same as the sketch): bit, text, priority
ALARM_BITS = [
    (1,  "TC1 HIGH  (> 145 C)",                         "HIGH"),
    (2,  "TC2 HIGH  (> 135 C)",                         "HIGH"),
    (4,  "SURFACE TEMPERATURE HIGH  (> 85 C)",          "HIGH"),
    (8,  "WATER TEMPERATURE HIGH  (> 60 C)",            "HIGH"),
    (16, "LOW FLOW  (< 0.3 L/min) - CHECK PUMP",        "HIGH"),
    (32, "SENSOR FAULT - A THERMOCOUPLE IS NOT READING", "HIGH"),
    (64, "SET-POINT NOT REACHABLE AT THIS POWER",       "LOW"),
    (128, "TC6 AMBIENT FAULT - USING FALLBACK AMBIENT",  "LOW"),
]
# HMI-side limits for value-box colouring
LIMITS_HI = {"TC1": 145, "TC2": 135, "TC3": 60, "TC4": 60, "TC5": 60, "Tsurf": 85}

CSV_COLUMNS = [
    "pc_time", "elapsed_s", "arduino_t_s",
    "TC1_C", "TC2_C", "TC3_C", "TC4_C", "TC5_C", "TC6_amb_C", "Tamb_used_C",
    "Tsurf_ctrl_C", "Tsurf_1D_C", "q_kW_m2", "Q_cond_W",
    "Flow_Lmin", "Flow_source", "mdot_kg_s", "Q_water_W", "Q_rad_W",
    "Duty_pct", "Fan1_rpm_est", "Fan2_rpm_est", "Fan_power_W_est", "Uff_pct", "Ufb_pct",
    "Tset_C", "P_heater_W", "Mode", "Alarm_code", "Alarm_text", "Event",
]

# ISA-101 style palette: grey process graphics, colour only for state/alarms
C_BG = "#D4D4D4"
C_PANEL = "#E4E4E4"
C_LINE = "#4D5A66"          # process piping
C_EQUIP = "#C3C7CB"         # equipment fill
C_EDGE = "#2F2F2F"
C_TEXT = "#1A1A1A"
C_VALBG = "#F7F7F7"
C_ALARM = "#D20000"
C_WARN = "#E8A200"
C_BAD = "#B000B0"
C_RUN = "#3E7D3E"
C_HEAT = "#B34A1F"
C_SETPT = "#1F4E9E"
C_HOT = "#E8590C"           # hot water: waterbath outlet -> radiators
C_COLD = "#1C7ED6"          # cooled water: radiators -> waterbath inlet
K_SURF = "#E8590C"          # KPI accents
K_DUTY = "#1971C2"
K_FANP = "#7048E8"
K_IN = "#1098AD"
K_OUT = "#E03131"
K_DT = "#2F9E44"
K_FLOW = "#0C8599"
K_SET = "#495057"
K_AMB = "#5C940D"

FONT_UI = ("Segoe UI", 10)
FONT_UI_B = ("Segoe UI", 10, "bold")
FONT_TITLE = ("Segoe UI", 13, "bold")
FONT_MONO = ("Consolas", 11, "bold")


def nanf(s):
    try:
        v = float(s)
        return v
    except (TypeError, ValueError):
        return float("nan")


def isnum(v):
    return v is not None and not (isinstance(v, float) and math.isnan(v))


def fmt(v, dec=1):
    return f"{v:.{dec}f}" if isnum(v) else "BAD"


# =====================================================================
#  Serial worker
# =====================================================================
class SerialWorker(threading.Thread):
    def __init__(self, port, outq):
        super().__init__(daemon=True)
        self.port = port
        self.q = outq
        self.ser = None
        self.lock = threading.Lock()
        self.running = True

    def run(self):
        try:
            self.ser = serial.Serial(self.port, BAUD, timeout=1)
        except Exception as e:
            self.q.put(("disconnected", f"cannot open {self.port}: {e}"))
            return
        self.q.put(("connected", self.port))
        time.sleep(2.5)                        # Uno resets when the port opens
        self.write("?")
        buf = b""
        while self.running:
            try:
                chunk = self.ser.read(256)
            except Exception as e:
                self.q.put(("disconnected", str(e)))
                break
            if not chunk:
                continue
            buf += chunk
            while b"\n" in buf:
                raw, buf = buf.split(b"\n", 1)
                line = raw.decode("ascii", errors="replace").strip()
                if line:
                    self.q.put(("line", line))
        try:
            self.ser.close()
        except Exception:
            pass

    def write(self, cmd):
        with self.lock:
            try:
                if self.ser and self.ser.is_open:
                    self.ser.write((cmd.strip() + "\n").encode("ascii"))
                    return True
            except Exception as e:
                self.q.put(("disconnected", str(e)))
        return False

    def stop(self):
        self.running = False


# =====================================================================
#  Demo: simulated rig + the same control law as the sketch
# =====================================================================
class DemoRig(threading.Thread):
    U_TAB = [10, 25, 50, 75, 100]
    G_TAB = [8.87, 11.44, 14.50, 16.66, 18.52]

    def __init__(self, outq, speed=1.0):
        super().__init__(daemon=True)
        self.q = outq
        self.speed = max(1.0, speed)
        self.cmdq = queue.Queue()
        self.running = True
        self.t = 0.0
        self.tamb = 24.0
        self.tw = 24.0           # water (waterbath outlet) temperature
        self.tblk = 0.0          # lagged block offset state
        self.P = 160.0
        self.tset = 60.0
        self.flow_ovr = None
        self.manual = False
        self.mduty = 50.0
        self.u = 100.0
        self.integ = 0.0
        self.grad_slow = None
        self.ema = {}

    def G(self, u):
        if u <= 0:
            return 2.0
        tab_u, tab_g = self.U_TAB, self.G_TAB
        if u <= tab_u[0]:
            return 2.0 + (tab_g[0] - 2.0) * u / tab_u[0]
        for i in range(4):
            if u <= tab_u[i + 1]:
                return tab_g[i] + (u - tab_u[i]) * (tab_g[i + 1] - tab_g[i]) / (tab_u[i + 1] - tab_u[i])
        return tab_g[-1]

    def ff(self):
        tw_t = self.tset - self.P * 0.173
        den = tw_t - self.tamb
        if self.P <= 0:
            return 35.0, False
        if den < 2:
            return 100.0, True
        g = self.P / den
        if g <= self.G_TAB[0]:
            return float(self.U_TAB[0]), False
        if g >= self.G_TAB[-1]:
            return 100.0, g > 1.05 * self.G_TAB[-1]
        for i in range(4):
            if g <= self.G_TAB[i + 1]:
                return (self.U_TAB[i] + (g - self.G_TAB[i]) * (self.U_TAB[i + 1] - self.U_TAB[i])
                        / (self.G_TAB[i + 1] - self.G_TAB[i])), False
        return 100.0, False

    def handle(self, cmd):
        k, v = cmd[:1].upper(), cmd[1:]
        if k == "T":
            self.tset = nanf(v)
            self.q.put(("line", f"I,Tset={self.tset:.1f}"))
        elif k == "P":
            self.P = nanf(v)
            self.q.put(("line", f"I,P={self.P:.0f}"))
        elif k == "B":
            self.tamb = nanf(v)
            self.q.put(("line", f"I,Tamb={self.tamb:.1f}"))
        elif k == "F":
            v = nanf(v)
            self.flow_ovr = v if isnum(v) and v > 0 else None
            self.q.put(("line", "I,FLOW from meter" if self.flow_ovr is None else f"I,FLOW OVERRIDE={v:.3f}"))
        elif k == "M":
            self.manual, self.mduty = True, max(0.0, min(100.0, nanf(v)))
            self.q.put(("line", f"I,MANUAL duty={self.mduty:.0f}"))
        elif k == "A":
            self.manual = False
            self.q.put(("line", "I,AUTO"))
        elif k == "R":
            self.integ = 0.0
            self.q.put(("line", "I,integrator reset"))
        elif k == "?":
            self.q.put(("line", "H," + ",".join(FIELDS_DEFAULT)))

    def run(self):
        self.q.put(("connected", "DEMO (simulated rig)"))
        self.q.put(("line", "H," + ",".join(FIELDS_DEFAULT)))
        self.q.put(("line", "I,demo mode - simulated plant, same control law"))
        mcp = 0.73 / 60 * RHO_W * CP_W                       # W/K
        k_blk = self.P / A_BLOCK * DX_TC / K_AL              # C per 20 mm at P
        while self.running:
            time.sleep(1.0)
            while not self.cmdq.empty():
                self.handle(self.cmdq.get())
            for _ in range(int(self.speed)):
                dt = 1.0
                self.t += dt
                g = self.G(self.u)
                # water: C dTw/dt = P - G(U) (Tw - Tamb) - loss
                self.tw += dt * (self.P - g * (self.tw - self.tamb) - 0.3 * (self.tw - self.tamb)) / 8700.0
                # block: surface offset lags P*R_th; probe gradient follows it
                self.tblk += dt * ((self.P * 0.173) - self.tblk) / 60.0
                frac = self.tblk / (self.P * 0.173) if self.P > 1 else 0.0
                k_blk = self.P / A_BLOCK * DX_TC / K_AL * frac      # C per 20 mm
                tsurf_true = self.tw + self.tblk
                tc2 = tsurf_true + k_blk
                tc1 = tc2 + k_blk
                dtw = self.P / mcp
                tc4 = self.tw
                tc3 = self.tw - dtw
                tc5 = tc3 + 0.1
                raw = {
                    "TC1": round((tc1 + random.gauss(0, 0.1)) * 4) / 4,
                    "TC2": round((tc2 + random.gauss(0, 0.1)) * 4) / 4,
                    "TC3": tc3 + random.gauss(0, 0.03),
                    "TC4": tc4 + random.gauss(0, 0.05),
                    "TC5": tc5 + random.gauss(0, 0.05),
                    "TC6": round((self.tamb + random.gauss(0, 0.1)) * 4) / 4,
                    "Flow": 0.73 + random.gauss(0, 0.01),
                }
                for k, v in raw.items():
                    self.ema[k] = v if k not in self.ema else self.ema[k] + (v - self.ema[k]) / 9.0
                e = self.ema
                grad = e["TC2"] - e["TC1"]
                self.grad_slow = grad if self.grad_slow is None else self.grad_slow + (grad - self.grad_slow) / 301.0
                tsurf = e["TC2"] + 1.0 * self.grad_slow
                uff, unreach = self.ff()
                if self.manual:
                    u, ufb = self.mduty, 0.0
                else:
                    err = tsurf - self.tset
                    uraw = uff + 19.0 * err + 0.04 * self.integ
                    u = min(100.0, max(35.0, uraw))
                    sat_hi, sat_lo = uraw > 100, uraw < 35
                    if (not sat_hi and not sat_lo) or (sat_hi and err < 0) or (sat_lo and err > 0):
                        self.integ += err * dt
                    ufb = 19.0 * err + 0.04 * self.integ
                if abs(u - self.u) >= 2 or u in (100.0, 35.0):
                    self.u = u
                alarm = 64 if unreach else 0
                if tsurf > 85:
                    alarm |= 4
            vals = [self.t, e["TC1"], e["TC2"], e["TC3"], e["TC4"], e["TC5"], e["TC6"], e["TC6"], tsurf,
                    (self.flow_ovr if self.flow_ovr else e["Flow"]), self.u, uff, ufb, self.tset, self.P,
                    1 if self.manual else 0, alarm, 1 if self.flow_ovr else 0]
            self.q.put(("line", "D," + ",".join(f"{v:.3f}" for v in vals)))

    def write(self, cmd):
        self.cmdq.put(cmd.strip())
        return True

    def stop(self):
        self.running = False


# =====================================================================
#  P&ID canvas (drawn in logical 1000 x 600 units, scaled to fit)
# =====================================================================
class PIDCanvas(tk.Canvas):
    W0, H0 = 1000.0, 600.0

    def __init__(self, master, **kw):
        super().__init__(master, bg=C_BG, highlightthickness=0, **kw)
        self.vals = {}          # name -> (text, state)
        self.vbox = {}          # name -> (rect, text)
        self.status = {}        # equipment name -> running bool
        self.bind("<Configure>", lambda e: self.redraw())

    # ---- coordinate helpers ----
    def _geom(self):
        w, h = max(self.winfo_width(), 100), max(self.winfo_height(), 100)
        self.s = min(w / self.W0, h / self.H0)
        self.ox = (w - self.W0 * self.s) / 2
        self.oy = (h - self.H0 * self.s) / 2

    def P(self, x, y):
        return self.ox + x * self.s, self.oy + y * self.s

    def pts(self, *xy):
        out = []
        for i in range(0, len(xy), 2):
            out.extend(self.P(xy[i], xy[i + 1]))
        return out

    def fs(self, size):
        return max(6, int(round(size * self.s)))

    # ---- primitives ----
    def pipe(self, *xy, color=C_LINE):
        self.create_line(*self.pts(*xy), fill=color, width=max(2, 3 * self.s), capstyle="round", joinstyle="round")

    def arrow(self, x, y, d, color=C_LINE):
        a = 7
        tri = {"r": (x + a, y, x - a, y - a, x - a, y + a), "l": (x - a, y, x + a, y - a, x + a, y + a),
               "u": (x, y - a, x - a, y + a, x + a, y + a), "d": (x, y + a, x - a, y - a, x + a, y - a)}[d]
        self.create_polygon(*self.pts(*tri), fill=color, outline=color)

    def label(self, x, y, text, size=10, bold=False, anchor="center", color=C_TEXT):
        self.create_text(*self.P(x, y), text=text, anchor=anchor, fill=color,
                         font=("Segoe UI", self.fs(size), "bold" if bold else "normal"))

    def instrument(self, x, y, tag, tx, ty, anchor="w"):
        r = 15
        self.create_oval(*self.pts(x - r, y - r, x + r, y + r), fill="white", outline=C_EDGE, width=max(1, 1.5 * self.s))
        self.create_line(*self.pts(x - r, y, x + r, y), fill=C_EDGE, width=max(1, 1.2 * self.s))
        self.label(tx, ty, tag, 11, True, anchor)

    def valbox(self, name, x, y, unit, w=92, h=24, title=None, accent=None):
        if title:
            self.label(x, y - 8, title, 8.5, bool(accent), "sw", accent or "#444")
        r = self.create_rectangle(*self.pts(x, y, x + w, y + h), fill=C_VALBG, outline=accent or "#7A7A7A",
                                  width=max(1, (3 if accent else 1.5) * self.s))
        t = self.create_text(*self.P(x + w - 5, y + h / 2), text="----", anchor="e", fill=C_TEXT,
                             font=("Consolas", self.fs(12), "bold"))
        self.label(x + w + 4, y + h / 2, unit, 9, False, "w", "#333")
        self.vbox[name] = (r, t, accent)

    # ---- full drawing ----
    def redraw(self):
        self.delete("all")
        self.vbox.clear()
        self._geom()
        L = self.label

        # frame title
        L(990, 14, "P&ID  -  HEAT REMOVAL WATER LOOP", 10, True, "e", "#555")

        # ---------- water lines ----------
        H, Cc = C_HOT, C_COLD
        self.pipe(60, 555, 60, 250, 150, 250, color=Cc)           # pump -> waterbath inlet (cool)
        self.pipe(280, 250, 520, 250, color=H)                    # waterbath -> flow meter (hot)
        self.pipe(620, 250, 845, 250, 845, 300, color=H)          # flow meter -> split
        self.pipe(760, 300, 935, 300, color=H)                    # top header
        self.pipe(760, 300, 760, 330, color=H); self.pipe(935, 300, 935, 330, color=H)
        self.pipe(760, 430, 760, 455, color=Cc); self.pipe(935, 430, 935, 455, color=Cc)
        self.pipe(760, 455, 935, 455, color=Cc)                   # bottom header
        self.pipe(845, 455, 845, 490, 470, 490, 470, 520, color=Cc)   # merge -> reservoir
        self.pipe(330, 555, 60, 555, color=Cc)                    # pump discharge
        for (x, y, d, c) in [(110, 250, "r", Cc), (330, 250, "r", H), (720, 250, "r", H), (845, 275, "d", H),
                             (760, 445, "d", Cc), (935, 445, "d", Cc), (720, 490, "l", Cc), (200, 555, "l", Cc),
                             (60, 300, "u", Cc)]:
            self.arrow(x, y, d, c)
        for (x, y, c) in [(845, 300, H), (845, 455, Cc)]:
            self.create_oval(*self.pts(x - 4, y - 4, x + 4, y + 4), fill=c, outline=c)
        # legend for the line colours
        self.create_line(*self.pts(640, 30, 670, 30), fill=H, width=max(2, 3 * self.s))
        L(676, 30, "hot water", 8, False, "w", "#444")
        self.create_line(*self.pts(640, 46, 670, 46), fill=Cc, width=max(2, 3 * self.s))
        L(676, 46, "cooled water", 8, False, "w", "#444")

        # ---------- Al block + heaters ----------
        self.create_rectangle(*self.pts(170, 70, 260, 215), fill="#F5D0B0", outline=C_EDGE, width=max(1, 2 * self.s))
        L(205, 148, "Al BLOCK", 8.5, True)
        for hx in (182, 202, 228, 248):
            self.create_rectangle(*self.pts(hx - 5, 62, hx + 5, 72), fill="white", outline=C_EDGE)
            self.create_line(*self.pts(hx - 2, 44, hx - 2, 62), fill=C_EDGE)
            self.create_line(*self.pts(hx + 2, 44, hx + 2, 62), fill=C_EDGE)
            self.create_rectangle(*self.pts(hx - 4, 72, hx + 4, 112), fill="#F08C5A", outline=C_HEAT, dash=(3, 2),
                                  width=max(1, 1.5 * self.s))
        L(215, 34, "H-101..104  CARTRIDGE HEATERS  4 x 40 W", 8.5, True, "center", "#333")

        # TC1 / TC2 in the block (heights above the surface)
        for tag, y, mm in [("TC1", 125, "40 mm"), ("TC2", 178, "20 mm")]:
            self.create_oval(*self.pts(236, y - 3, 242, y + 3), fill=C_EDGE)
            self.create_line(*self.pts(239, y, 300, y), fill=C_EDGE, width=max(1, 1.2 * self.s))
            L(270, y - 8, mm, 7.5, False, "center", "#555")
            self.instrument(315, y, tag, 335, y - 21)
            self.valbox(tag, 334, y - 7, "°C", w=78)

        # left column: heater setting + 1-D conduction results
        self.valbox("P_W", 18, 62, "W", w=70, title="HEATER POWER (set)")
        self.valbox("q", 18, 112, "kW/m²", w=70, title="HEAT FLUX q (1-D)")
        self.valbox("Qcond", 18, 162, "W", w=70, title="Q THROUGH BLOCK")
        # surface (interface) line + its value
        self.create_line(*self.pts(150, 215, 280, 215), fill="#C77700", width=max(2, 3 * self.s), dash=(6, 3))
        self.create_line(*self.pts(150, 215, 140, 215, 140, 226, 134, 226), fill="#C77700", width=max(1, 1.2 * self.s))
        self.valbox("Tsurf", 18, 214, "°C", w=92, title="T SURFACE (1-D est.)", accent=K_SURF)

        # waterbath
        self.create_rectangle(*self.pts(150, 215, 280, 280), fill="#A5D8FF", outline=C_EDGE, width=max(1, 2 * self.s))
        L(215, 256, "WATERBATH", 9, True)

        # TC3 on the return leg (waterbath inlet)
        self.create_line(*self.pts(60, 390, 80, 390), fill=C_EDGE, width=max(1, 1.2 * self.s))
        self.instrument(95, 390, "TC3", 115, 368)
        self.valbox("TC3", 114, 384, "°C", w=78, accent=K_IN)
        L(114, 420, "WATERBATH INLET", 8, True, "w", K_IN)

        # TC4 (waterbath outlet)
        self.create_line(*self.pts(400, 250, 400, 225), fill=C_EDGE, width=max(1, 1.2 * self.s))
        self.instrument(400, 210, "TC4", 381, 210, "e")
        self.valbox("TC4", 418, 198, "°C", w=78, accent=K_OUT)
        L(418, 232, "WATERBATH OUTLET", 8, True, "w", K_OUT)

        # flow meter
        self.create_rectangle(*self.pts(520, 235, 620, 265), fill="#C5F6FA", outline=C_EDGE, width=max(1, 2 * self.s))
        for cx in (548, 592):
            self.create_oval(*self.pts(cx - 10, 240, cx + 10, 260), fill="white", outline=C_EDGE)
        L(570, 280, "FT-101  FLOW METER", 8.5, True)
        self.valbox("Flow", 528, 293, "L/min", w=78, accent=K_FLOW)

        # radiators + fans
        run = self.status.get("fans", False)
        fill = "#12B886" if run else "white"
        for i, (rx, fx) in enumerate([(760, 715), (935, 890)]):
            self.create_rectangle(*self.pts(rx - 14, 330, rx + 14, 430), fill="#DEE2E6", outline=C_EDGE, width=max(1, 2 * self.s))
            for yy in range(340, 430, 10):
                self.create_line(*self.pts(rx - 14, yy, rx + 14, yy), fill="#8E9499")
            L(rx, 318, f"RADIATOR {i + 1}", 8.5, True)
            self.create_line(*self.pts(fx + 10, 346, rx - 14, 346), fill="#777", dash=(2, 2))
            self.create_line(*self.pts(fx + 10, 414, rx - 14, 414), fill="#777", dash=(2, 2))
            self.create_oval(*self.pts(fx - 9, 342, fx + 9, 380), fill=fill, outline=C_EDGE, width=max(1, 1.5 * self.s))
            self.create_oval(*self.pts(fx - 9, 380, fx + 9, 418), fill=fill, outline=C_EDGE, width=max(1, 1.5 * self.s))
            L(fx, 432, f"FAN-{i + 1}", 8.5, True)
            self.valbox(f"Fan{i + 1}", fx - 92, 368, "rpm", w=56, title=f"max {FAN_MAX_RPM[i]}")
        self.valbox("Duty", 772, 520, "%", w=66, title="FAN DUTY", accent=K_DUTY)
        self.valbox("FanP", 895, 520, "W", w=58, title="FAN POWER", accent=K_FANP)
        L(772, 562, "rpm & power estimated from duty (no tach)", 7.5, False, "w", "#555")

        # TC5 (after radiators, below the return line)
        self.create_line(*self.pts(600, 490, 600, 497), fill=C_EDGE, width=max(1, 1.2 * self.s))
        self.instrument(600, 512, "TC5", 582, 512, "e")
        self.valbox("TC5", 618, 500, "°C", w=78)
        L(618, 538, "after radiators", 8, False, "w", "#555")

        # reservoir + pump
        self.create_rectangle(*self.pts(300, 520, 520, 592), fill="#D0EBFF", outline=C_EDGE, width=max(1, 2 * self.s))
        self.create_line(*self.pts(306, 532, 514, 532), fill="#5C7A99", dash=(6, 4))
        prun = self.status.get("pump", False)
        self.create_oval(*self.pts(338, 540, 368, 570), fill="#12B886" if prun else "white", outline=C_EDGE, width=max(1, 1.5 * self.s))
        self.create_line(*self.pts(342, 544, 364, 566), fill=C_EDGE)
        self.create_line(*self.pts(342, 566, 364, 544), fill=C_EDGE)
        L(380, 555, "P-101 PUMP", 8.5, True, "w")
        L(410, 584, "RESERVOIR", 8.5, True)

        # ambient
        self.instrument(880, 86, "TC6", 880, 62, "center")
        L(880, 112, "(Ambient)", 8.5, False, "center", K_AMB)
        self.valbox("TC6", 900, 74, "°C", w=66, accent=K_AMB)

        # restore values
        for name, (text, state) in self.vals.items():
            self._paint(name, text, state)

    def _paint(self, name, text, state):
        if name not in self.vbox:
            return
        r, t, accent = self.vbox[name]
        edge, fg, bg = (accent or "#7A7A7A"), (accent or C_TEXT), C_VALBG
        if state == "alarm":
            edge, fg, bg = C_ALARM, "white", C_ALARM
        elif state == "warn":
            edge, fg, bg = C_WARN, C_TEXT, "#FFE9A8"
        elif state == "bad":
            edge, fg = C_BAD, C_BAD
        elif state == "stale":
            fg = "#8A8A8A"
        self.itemconfigure(r, outline=edge, fill=bg)
        self.itemconfigure(t, text=text, fill=fg)

    def set_value(self, name, text, state="normal"):
        self.vals[name] = (text, state)
        self._paint(name, text, state)

    def set_status(self, name, running):
        if self.status.get(name) != running:
            self.status[name] = running
            self.redraw()


# =====================================================================
#  Main application
# =====================================================================
class HMIApp:
    def __init__(self, root, args):
        self.root = root
        self.args = args
        self.q = queue.Queue()
        self.worker = None
        self.fields = list(FIELDS_DEFAULT)
        self.latest = {}
        self.last_rx = 0.0
        self.hist = {k: deque(maxlen=200000) for k in ("t", "Tsurf", "Tset", "Duty", "Uff", "FanP", "TC1", "TC2", "TC4")}
        self.run_t0 = None
        self.csv_file = None
        self.csv_writer = None
        self.pending_event = ""
        self.alarm_acked = True
        self.prev_alarm = 0
        self.flash = False
        self.outdir = self._resolve_outdir(args.outdir)

        root.title("HMT RIG - HMI")
        root.configure(bg=C_BG)
        self._build_ui()
        self.new_run_file()
        self.connect()
        self.root.after(100, self.poll)
        self.root.after(500, self.blink)

    # ---------------- setup ----------------
    def _resolve_outdir(self, override):
        cands = [override] if override else []
        if os.name == "nt":
            cands.append(WINDOWS_OUTDIR)
        cands.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "HMT_runs"))
        for d in cands:
            try:
                os.makedirs(d, exist_ok=True)
                return d
            except OSError:
                continue
        return os.getcwd()

    def _build_ui(self):
        root = self.root
        style = ttk.Style()
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure(".", background=C_PANEL, font=FONT_UI)
        style.configure("TLabelframe", background=C_PANEL)
        style.configure("TLabelframe.Label", background=C_PANEL, font=FONT_UI_B)
        style.configure("TButton", padding=4)

        root.columnconfigure(0, weight=1)
        root.rowconfigure(3, weight=1)          # P&ID takes the spare height
        root.rowconfigure(4, weight=0)          # trends: fixed share of the screen

        # header
        hdr = tk.Frame(root, bg="#3A3F44")
        hdr.grid(row=0, column=0, columnspan=2, sticky="ew")
        tk.Label(hdr, text="HMT RIG  |  CHIP COOLING WATER LOOP  |  HMI", bg="#3A3F44", fg="white",
                 font=FONT_TITLE).pack(side="left", padx=10, pady=4)
        self.lbl_clock = tk.Label(hdr, text="", bg="#3A3F44", fg="white", font=FONT_UI)
        self.lbl_clock.pack(side="right", padx=10)
        self.lbl_mode = tk.Label(hdr, text=" MODE: ---- ", bg="#5A6066", fg="white", font=FONT_UI_B)
        self.lbl_mode.pack(side="right", padx=6)
        self.lbl_comm = tk.Label(hdr, text=" COMM: --- ", bg="#5A6066", fg="white", font=FONT_UI_B)
        self.lbl_comm.pack(side="right", padx=6)

        # alarm banner
        ab = tk.Frame(root, bg=C_BG)
        ab.grid(row=1, column=0, columnspan=2, sticky="ew", padx=6, pady=(4, 0))
        ab.columnconfigure(0, weight=1)
        self.lbl_alarm = tk.Label(ab, text="NO ACTIVE ALARMS", anchor="w", bg="#BFBFBF", fg="#333",
                                  font=FONT_UI_B, padx=8, pady=3)
        self.lbl_alarm.grid(row=0, column=0, sticky="ew")
        ttk.Button(ab, text="ACK", width=6, command=self.ack).grid(row=0, column=1, padx=(4, 0))

        # KPI strip: the values that matter most, big and colour-coded
        kpi = tk.Frame(root, bg=C_BG)
        kpi.grid(row=2, column=0, columnspan=2, sticky="ew", padx=6, pady=(4, 0))
        self.kpi = {}
        tiles = [("Tsurf", "SURFACE TEMP", "°C", K_SURF), ("Tset", "SET-POINT", "°C", K_SET),
                 ("Duty", "FAN DUTY", "%", K_DUTY), ("FanP", "FAN POWER (est.)", "W", K_FANP),
                 ("TC3", "INLET  TC3", "°C", K_IN), ("TC4", "OUTLET  TC4", "°C", K_OUT),
                 ("dT", "ΔT WATER  TC4-TC3", "K", K_DT), ("Flow", "FLOW", "L/min", K_FLOW),
                 ("TC6", "AMBIENT  TC6", "°C", K_AMB)]
        for i, (k, title, unit, col) in enumerate(tiles):
            kpi.columnconfigure(i, weight=1)
            f = tk.Frame(kpi, bg="white", highlightbackground=col, highlightthickness=2)
            f.grid(row=0, column=i, sticky="ew", padx=3)
            tk.Frame(f, bg=col, height=5).pack(fill="x")
            tl = tk.Label(f, text=title, bg="white", fg=col, font=("Segoe UI", 9, "bold"))
            tl.pack(anchor="w", padx=6)
            row = tk.Frame(f, bg="white")
            row.pack(anchor="e", padx=6, pady=(0, 3))
            v = tk.Label(row, text="----", bg="white", fg=col, font=("Consolas", 22, "bold"))
            v.pack(side="left")
            tk.Label(row, text=unit, bg="white", fg="#555", font=("Segoe UI", 10)).pack(side="left", padx=(3, 0), anchor="s", pady=(0, 6))
            self.kpi[k] = (v, f, col, tl, title)

        # main row: P&ID + side panel
        main = tk.Frame(root, bg=C_BG)
        main.grid(row=3, column=0, sticky="nsew", padx=6, pady=4)
        main.columnconfigure(0, weight=1)
        main.rowconfigure(0, weight=1)
        self.pid = PIDCanvas(main, width=700, height=300)
        self.pid.grid(row=0, column=0, sticky="nsew")

        side = tk.Frame(root, bg=C_PANEL, width=300, bd=1, relief="solid")
        side.grid(row=3, column=1, rowspan=2, sticky="ns", padx=(0, 6), pady=4)
        self._build_side(side)

        # trends
        tr = tk.Frame(root, bg=C_PANEL, bd=1, relief="solid")
        tr.grid(row=4, column=0, sticky="nsew", padx=6, pady=(0, 6))
        tr.columnconfigure(0, weight=1)
        tr.rowconfigure(1, weight=1)
        bar = tk.Frame(tr, bg=C_PANEL)
        bar.grid(row=0, column=0, sticky="ew")
        tk.Label(bar, text="TRENDS", bg=C_PANEL, font=FONT_UI_B).pack(side="left", padx=6)
        tk.Label(bar, text="span:", bg=C_PANEL).pack(side="left")
        self.span = tk.StringVar(value="15 min")
        cb = ttk.Combobox(bar, textvariable=self.span, width=8, state="readonly",
                          values=["5 min", "15 min", "30 min", "60 min", "All"])
        cb.pack(side="left", padx=4)
        cb.bind("<<ComboboxSelected>>", lambda e: self.update_trends())

        trend_px = max(190, min(270, int(0.26 * root.winfo_screenheight())))
        self.fig = Figure(figsize=(10, trend_px / 96), dpi=96, facecolor=C_PANEL, layout="constrained")
        self.ax1 = self.fig.add_subplot(1, 2, 1)
        self.ax2 = self.fig.add_subplot(1, 2, 2)
        for ax, title, yl in [(self.ax1, "Surface temperature", "°C"), (self.ax2, "Fan duty & fan power", "duty  %")]:
            ax.set_facecolor("#FAFAFA")
            ax.set_title(title, fontsize=10, loc="left")
            ax.set_ylabel(yl, fontsize=9)
            ax.set_xlabel("time [min]", fontsize=9)
            ax.grid(True, color="#D0D0D0", linewidth=0.6)
            ax.tick_params(labelsize=8)
        (self.l_ts,) = self.ax1.plot([], [], color=K_SURF, lw=2.0, label="T surface")
        (self.l_set,) = self.ax1.plot([], [], color=C_SETPT, lw=1.2, ls="--", label="set-point")
        (self.l_du,) = self.ax2.plot([], [], color=K_DUTY, lw=2.0, label="duty applied")
        (self.l_ff,) = self.ax2.plot([], [], color="#74C0FC", lw=1.0, ls="--", label="feedforward")
        self.ax2b = self.ax2.twinx()
        (self.l_fp,) = self.ax2b.plot([], [], color=K_FANP, lw=1.6, label="fan power")
        self.ax2b.set_ylabel("fan power  W", fontsize=9, color=K_FANP)
        self.ax2b.tick_params(labelsize=8, colors=K_FANP)
        self.ax1.legend(fontsize=8, loc="best")
        h1, l1 = self.ax2.get_legend_handles_labels(); h2, l2 = self.ax2b.get_legend_handles_labels()
        self.ax2.legend(h1 + h2, l1 + l2, fontsize=8, loc="upper left")
        self.ax2.set_ylim(0, 105)
        self.fcanvas = FigureCanvasTkAgg(self.fig, master=tr)
        self.fcanvas.get_tk_widget().grid(row=1, column=0, sticky="nsew")

        # status bar
        sb = tk.Frame(root, bg="#BDBDBD")
        sb.grid(row=5, column=0, columnspan=2, sticky="ew")
        self.lbl_log = tk.Label(sb, text="", bg="#BDBDBD", anchor="w", font=("Segoe UI", 9))
        self.lbl_log.pack(side="left", padx=6)
        self.lbl_run = tk.Label(sb, text="", bg="#BDBDBD", anchor="e", font=("Segoe UI", 9))
        self.lbl_run.pack(side="right", padx=6)

    def _build_side(self, side):
        pad = {"padx": 6, "pady": 3}
        # connection
        fc = ttk.LabelFrame(side, text="CONNECTION")
        fc.pack(fill="x", **pad)
        self.port_var = tk.StringVar(value=self.args.port or "")
        self.cb_port = ttk.Combobox(fc, textvariable=self.port_var, width=14, values=self.list_ports())
        self.cb_port.grid(row=0, column=0, padx=4, pady=3)
        ttk.Button(fc, text="Connect", command=self.manual_connect).grid(row=0, column=1, padx=2)
        ttk.Button(fc, text="↻", width=3, command=lambda: self.cb_port.configure(values=self.list_ports())).grid(row=0, column=2)

        # control
        fk = ttk.LabelFrame(side, text="FAN CONTROL")
        fk.pack(fill="x", **pad)
        ttk.Button(fk, text="AUTO", command=lambda: self.send("A", "AUTO mode")).grid(row=0, column=0, sticky="ew", padx=3, pady=3)
        ttk.Button(fk, text="MANUAL", command=self.cmd_manual).grid(row=0, column=1, sticky="ew", padx=3, pady=3)
        ttk.Label(fk, text="Manual duty [%]").grid(row=1, column=0, sticky="w", padx=3)
        self.man_var = tk.IntVar(value=50)
        tk.Scale(fk, from_=0, to=100, orient="horizontal", variable=self.man_var, length=130,
                 bg=C_PANEL, highlightthickness=0).grid(row=1, column=1, padx=3)
        ttk.Label(fk, text="Set-point T surf [°C]").grid(row=2, column=0, sticky="w", padx=3)
        self.sp_var = tk.StringVar(value="62.0" if getattr(self.args, "model", False) else "60.0")
        e1 = ttk.Entry(fk, textvariable=self.sp_var, width=7)
        e1.grid(row=2, column=1, sticky="w", padx=3, pady=2)
        ttk.Button(fk, text="SET", width=5, command=self.cmd_sp).grid(row=2, column=1, sticky="e", padx=3)
        ttk.Label(fk, text="Heater power [W]").grid(row=3, column=0, sticky="w", padx=3)
        self.p_var = tk.StringVar(value="160")
        ttk.Entry(fk, textvariable=self.p_var, width=7).grid(row=3, column=1, sticky="w", padx=3, pady=2)
        ttk.Button(fk, text="SET", width=5, command=self.cmd_p).grid(row=3, column=1, sticky="e", padx=3)
        ttk.Label(fk, text="Ambient fallback [°C]").grid(row=4, column=0, sticky="w", padx=3)
        self.amb_var = tk.StringVar(value=f"{self.args.tamb:.1f}" if getattr(self.args, "model", False) else "24.0")
        ttk.Entry(fk, textvariable=self.amb_var, width=7).grid(row=4, column=1, sticky="w", padx=3, pady=2)
        ttk.Button(fk, text="SET", width=5, command=self.cmd_amb).grid(row=4, column=1, sticky="e", padx=3)
        ttk.Label(fk, text="Flow override [L/min]").grid(row=5, column=0, sticky="w", padx=3)
        self.flow_var = tk.StringVar(value="1.25" if getattr(self.args, "model", False) else "0.73")
        ttk.Entry(fk, textvariable=self.flow_var, width=7).grid(row=5, column=1, sticky="w", padx=3, pady=2)
        ttk.Button(fk, text="SET", width=5, command=self.cmd_flow).grid(row=5, column=1, sticky="e", padx=3)
        ttk.Button(fk, text="USE FLOW METER", command=lambda: self.send("F0", "flow from meter")).grid(
            row=6, column=0, columnspan=2, sticky="ew", padx=3, pady=(2, 0))
        ttk.Button(fk, text="RESET INTEGRATOR", command=lambda: self.send("R", "integrator reset")).grid(
            row=7, column=0, columnspan=2, sticky="ew", padx=3, pady=3)

        # process values
        fp = ttk.LabelFrame(side, text="ENERGY BALANCE / CONTROLLER")
        fp.pack(fill="x", **pad)
        self.side_vals = {}
        rows = [("Duty", "Fan duty", "%"), ("Uff", "  feedforward", "%"),
                ("Ufb", "  PI feedback", "%"), ("FanP", "Fan power (est.)", "W"), ("mdot", "Mass flow", "g/s"), ("Qwater", "Q water (TC4-TC3)", "W"),
                ("Qrad", "Q radiators (TC4-TC5)", "W"), ("Qcond", "Q block (1-D)", "W")]
        for i, (k, lbl, unit) in enumerate(rows):
            ttk.Label(fp, text=lbl).grid(row=i, column=0, sticky="w", padx=4)
            v = tk.Label(fp, text="----", font=FONT_MONO, bg=C_VALBG, width=8, anchor="e", relief="solid", bd=1)
            v.grid(row=i, column=1, padx=2, pady=1)
            ttk.Label(fp, text=unit).grid(row=i, column=2, sticky="w")
            self.side_vals[k] = v

        # run / events
        fr = ttk.LabelFrame(side, text="RUN LOG")
        fr.pack(fill="both", expand=True, **pad)
        ttk.Button(fr, text="NEW RUN FILE", command=self.new_run_file).pack(fill="x", padx=3, pady=3)
        self.ev = tk.Listbox(fr, height=5, font=("Consolas", 9), bg="#FAFAFA", activestyle="none")
        self.ev.pack(fill="both", expand=True, padx=3, pady=3)

    # ---------------- connection ----------------
    def list_ports(self):
        if serial is None:
            return []
        return [p.device for p in serial.tools.list_ports.comports()]

    def autodetect(self):
        if serial is None:
            return None
        hits = []
        for p in serial.tools.list_ports.comports():
            txt = f"{p.description} {p.manufacturer or ''}".lower()
            if (p.vid in (0x2341, 0x2A03, 0x1A86, 0x0403, 0x10C4)) or any(
                    k in txt for k in ("arduino", "ch340", "usb-serial", "usb serial", "ch910")):
                hits.append(p.device)
        return hits[0] if len(hits) == 1 else None

    def connect(self):
        if self.args.demo and getattr(self.args, "model", False):
            from hmt_model_rig import ModelRig, parse_lag
            self.worker = ModelRig(self.q, self.args.speed, fields=FIELDS_DEFAULT, lag=parse_lag(self.args.lag),
                                   scenario=self.args.scenario, tamb=self.args.tamb)
            self.worker.start()
            return
        if self.args.demo:
            self.worker = DemoRig(self.q, self.args.speed)
            self.worker.start()
            return
        if serial is None:
            fix = f'"{sys.executable}" -m pip install pyserial'
            self.set_comm("NO PYSERIAL", C_ALARM)
            self.event(f"pyserial not usable ({SERIAL_ERR})")
            self.event(f"FIX: {fix}")
            print("\n*** pyserial is not installed for this Python ***")
            print("    reason :", SERIAL_ERR)
            print("    run    :", fix)
            print("    (if you installed the wrong package 'serial', first run:")
            print(f'             "{sys.executable}" -m pip uninstall -y serial )\n')
            messagebox.showerror(
                "pyserial missing",
                "The HMI cannot open serial ports because pyserial is not installed "
                "for the Python running it.\n\nClose the HMI and run in a terminal:\n\n"
                f"{fix}\n\nIf you earlier installed the package named 'serial', remove it first:\n"
                f'"{sys.executable}" -m pip uninstall -y serial')
            return
        port = self.port_var.get().strip() or self.autodetect()
        if not port:
            self.set_comm("NO PORT", C_WARN)
            self.event("Arduino not auto-detected: pick a COM port and press Connect")
            return
        self.port_var.set(port)
        self.worker = SerialWorker(port, self.q)
        self.worker.start()
        self.set_comm(f"OPENING {port}", C_WARN)

    def manual_connect(self):
        if self.worker:
            self.worker.stop()
        self.args.demo = False
        self.connect()

    def set_comm(self, text, color):
        self.lbl_comm.configure(text=f" COMM: {text} ", bg=color)

    def send(self, cmd, desc=None):
        if self.worker and self.worker.write(cmd):
            self.event(f"CMD {cmd}" + (f"  ({desc})" if desc else ""))
            self.pending_event += f"CMD {cmd}; "
        else:
            messagebox.showwarning("Not connected", "No connection to the Arduino.")

    def cmd_manual(self):
        self.send(f"M{int(self.man_var.get())}", f"MANUAL {int(self.man_var.get())} %")

    def cmd_sp(self):
        v = nanf(self.sp_var.get())
        if not isnum(v) or not (30 <= v <= 85):
            messagebox.showerror("Set-point", "Enter a value between 30 and 85 °C.")
            return
        self.send(f"T{v:.1f}", f"set-point {v:.1f} C")

    def cmd_amb(self):
        v = nanf(self.amb_var.get())
        if not isnum(v) or not (10 <= v <= 40):
            messagebox.showerror("Ambient", "Enter a value between 10 and 40 °C.")
            return
        self.send(f"B{v:.1f}", f"fallback ambient {v:.1f} C (used only if TC6 fails)")

    def cmd_flow(self):
        v = nanf(self.flow_var.get())
        if not isnum(v) or not (0 < v <= 10):
            messagebox.showerror("Flow override", "Enter a flow between 0.01 and 10 L/min.")
            return
        self.send(f"F{v:.3f}", f"flow OVERRIDE {v:.3f} L/min (meter ignored)")

    def cmd_p(self):
        v = nanf(self.p_var.get())
        if not isnum(v) or not (0 <= v <= 250):
            messagebox.showerror("Heater power", "Enter a value between 0 and 250 W.")
            return
        self.send(f"P{v:.0f}", f"heater power {v:.0f} W")

    # ---------------- logging ----------------
    def new_run_file(self):
        if self.csv_file:
            self.csv_file.close()
        stamp = datetime.now().strftime("%Y-%m-%d_%H%M%S")
        name = f"HMT_run_{stamp}{'_DEMO' if self.args.demo else ''}.csv"
        path = os.path.join(self.outdir, name)
        self.csv_file = open(path, "w", newline="", encoding="utf-8")
        self.csv_writer = csv.writer(self.csv_file)
        self.csv_writer.writerow(CSV_COLUMNS)
        self.csv_file.flush()
        self.csv_path = path
        self.run_t0 = None
        for d in self.hist.values():
            d.clear()
        self.lbl_log.configure(text=f"LOGGING  →  {path}")
        self.event(f"New run file: {name}")

    def event(self, text):
        ts = datetime.now().strftime("%H:%M:%S")
        self.ev.insert(0, f"{ts}  {text}")
        if self.ev.size() > 300:
            self.ev.delete(300, "end")

    # ---------------- data handling ----------------
    def poll(self):
        try:
            while True:
                kind, payload = self.q.get_nowait()
                if kind == "line":
                    self.on_line(payload)
                elif kind == "connected":
                    self.set_comm(f"OK {payload}", C_RUN)
                    self.event(f"Connected: {payload}")
                elif kind == "disconnected":
                    self.set_comm("LOST", C_ALARM)
                    self.event(f"Disconnected: {payload}")
                    self.worker = None
                    self.root.after(3000, self.reconnect)
        except queue.Empty:
            pass
        if self.last_rx and time.time() - self.last_rx > 5:
            self.set_comm("NO DATA", C_ALARM)
            for k in list(self.pid.vals):
                txt, _ = self.pid.vals[k]
                self.pid.set_value(k, txt, "stale")
        self.lbl_clock.configure(text=datetime.now().strftime("%d-%b-%Y  %H:%M:%S"))
        self.root.after(100, self.poll)

    def reconnect(self):
        if self.worker is None and not self.args.demo:
            self.connect()

    def on_line(self, line):
        tag, _, rest = line.partition(",")
        if tag == "H":
            self.fields = rest.split(",")
            return
        if tag == "I":
            self.event(f"ARDUINO: {rest}")
            return
        if tag != "D":
            return
        parts = rest.split(",")
        if len(parts) != len(self.fields):
            return
        d = {k: nanf(v) for k, v in zip(self.fields, parts)}
        self.latest = d
        self.last_rx = time.time()
        if self.run_t0 is None:
            self.run_t0 = time.time()
        el = time.time() - self.run_t0
        if self.args.demo:
            el *= self.args.speed
        self.process(d, el)

    def process(self, d, el):
        tc1, tc2, tc3, tc4, tc5, tc6 = (d.get(k) for k in ("TC1", "TC2", "TC3", "TC4", "TC5", "TC6"))
        flow, duty = d.get("Flow_Lmin"), d.get("Duty")
        flow_manual = d.get("FlowSrc") == 1
        # 1-D conduction through the block
        if isnum(tc1) and isnum(tc2):
            q = K_AL * (tc1 - tc2) / DX_TC                  # W/m^2
            qcond = q * A_BLOCK
            ts1d = tc2 - (tc1 - tc2) * (DX_SURF / DX_TC)
        else:
            q = qcond = ts1d = float("nan")
        mdot = flow / 60.0 * RHO_W if isnum(flow) else float("nan")   # kg/s
        qw = mdot * CP_W * (tc4 - tc3) if isnum(mdot) and isnum(tc3) and isnum(tc4) else float("nan")
        qr = mdot * CP_W * (tc4 - tc5) if isnum(mdot) and isnum(tc4) and isnum(tc5) else float("nan")
        rpm = [duty / 100.0 * m if isnum(duty) and duty >= 1 else 0.0 for m in FAN_MAX_RPM]
        fanp = (FAN_V * sum(FAN_RATED_A) * (duty / 100.0) ** 3) if isnum(duty) and duty >= 1 else 0.0
        tsurf = d.get("Tsurf")

        # ---- P&ID values ----
        for k in ("TC1", "TC2", "TC3", "TC4", "TC5"):
            v = d.get(k)
            st = "bad" if not isnum(v) else ("alarm" if v > LIMITS_HI[k] else ("warn" if v > LIMITS_HI[k] - 5 else "normal"))
            self.pid.set_value(k, fmt(v, 2), st)
        st = "bad" if not isnum(tsurf) else ("alarm" if tsurf > LIMITS_HI["Tsurf"] else
                                             ("warn" if isnum(d.get("Tset")) and tsurf > d["Tset"] + 3 else "normal"))
        self.pid.set_value("Tsurf", fmt(tsurf, 2), st)
        self.pid.set_value("TC6", fmt(tc6, 2), "normal" if isnum(tc6) else "bad")
        self.pid.set_value("q", fmt(q / 1000.0 if isnum(q) else q, 1))
        self.pid.set_value("Qcond", fmt(qcond, 0))
        self.pid.set_value("Flow", fmt(flow, 3), "bad" if not isnum(flow) else
                           ("alarm" if flow < 0.3 else ("warn" if flow_manual else "normal")))
        self.pid.set_status("pump", isnum(flow) and flow >= 0.3)
        self.pid.set_value("Duty", fmt(duty, 1))
        self.pid.set_value("FanP", f"{fanp:.2f}")
        self.pid.set_value("Fan1", f"{rpm[0]:.0f}")
        self.pid.set_value("Fan2", f"{rpm[1]:.0f}")
        self.pid.set_value("P_W", fmt(d.get("P_W"), 0))
        self.pid.set_status("fans", isnum(duty) and duty >= 1)
        self.pid.set_status("pump", isnum(flow) and flow >= 0.3)

        # ---- side panel ----
        sv = self.side_vals
        sv["FanP"].configure(text=f"{fanp:.2f}")
        sv["Duty"].configure(text=fmt(duty, 1))
        sv["Uff"].configure(text=fmt(d.get("Uff"), 1))
        sv["Ufb"].configure(text=fmt(d.get("Ufb"), 1))
        sv["mdot"].configure(text=fmt(mdot * 1000 if isnum(mdot) else mdot, 2))
        sv["Qwater"].configure(text=fmt(qw, 1))
        sv["Qrad"].configure(text=fmt(qr, 1))
        sv["Qcond"].configure(text=fmt(qcond, 1))
        # KPI tiles
        dtw = tc4 - tc3 if isnum(tc3) and isnum(tc4) else float("nan")
        kv = {"Tsurf": fmt(tsurf, 2), "Tset": fmt(d.get("Tset"), 1), "Duty": fmt(duty, 1),
              "FanP": f"{fanp:.2f}", "TC3": fmt(tc3, 2), "TC4": fmt(tc4, 2), "dT": fmt(dtw, 2),
              "Flow": fmt(flow, 3), "TC6": fmt(tc6, 2)}
        for k, txt in kv.items():
            lab, frame, col, tl, title = self.kpi[k]
            if k == "Flow":
                tl.configure(text="FLOW  (MANUAL SET)" if flow_manual else title, fg=(C_WARN if flow_manual else col))
            alarm = (k == "Tsurf" and isnum(tsurf) and tsurf > LIMITS_HI["Tsurf"]) or \
                    (k == "Flow" and isnum(flow) and flow < 0.3) or txt == "BAD"
            lab.configure(text=txt, fg=(C_ALARM if alarm else col))
            frame.configure(highlightbackground=(C_ALARM if alarm else col))
        manual = d.get("Mode") == 1
        self.lbl_mode.configure(text=" MODE: MANUAL " if manual else " MODE: AUTO ",
                                bg=C_WARN if manual else C_RUN)

        # ---- alarms ----
        code = int(d.get("Alarm")) if isnum(d.get("Alarm")) else 0
        texts = [t for b, t, _ in ALARM_BITS if code & b]
        if code != self.prev_alarm:
            new = code & ~self.prev_alarm
            for b, t, _ in ALARM_BITS:
                if new & b:
                    self.event(f"ALARM  {t}")
            cleared = self.prev_alarm & ~code
            for b, t, _ in ALARM_BITS:
                if cleared & b:
                    self.event(f"cleared {t}")
            if new:
                self.alarm_acked = False
            self.prev_alarm = code
        self.alarm_texts = texts
        self.paint_alarm()

        # ---- history + trends ----
        tmin = el / 60.0
        h = self.hist
        h["t"].append(tmin); h["Tsurf"].append(tsurf); h["Tset"].append(d.get("Tset"))
        h["Duty"].append(duty); h["Uff"].append(d.get("Uff")); h["FanP"].append(fanp)
        self.update_trends()

        # ---- CSV ----
        row = [datetime.now().isoformat(timespec="seconds"), f"{el:.1f}", d.get("t_s"),
               tc1, tc2, tc3, tc4, tc5, tc6, d.get("Tamb"), tsurf, ts1d,
               q / 1000.0 if isnum(q) else q, qcond, flow, "MANUAL" if flow_manual else "METER", mdot, qw, qr,
               duty, rpm[0], rpm[1], fanp, d.get("Uff"), d.get("Ufb"), d.get("Tset"), d.get("P_W"),
               "MANUAL" if manual else "AUTO", code, " | ".join(texts), self.pending_event.strip()]
        self.csv_writer.writerow([("" if (isinstance(v, float) and math.isnan(v)) else
                                   (round(v, 4) if isinstance(v, float) else v)) for v in row])
        self.csv_file.flush()
        self.pending_event = ""
        hh, rem = divmod(int(el), 3600)
        self.lbl_run.configure(text=f"run time {hh:02d}:{rem // 60:02d}:{rem % 60:02d}   |   rows logged: {len(h['t'])}")

    def paint_alarm(self):
        texts = getattr(self, "alarm_texts", [])
        if not texts:
            self.lbl_alarm.configure(text="NO ACTIVE ALARMS", bg="#BFBFBF", fg="#333")
            return
        high = any(p == "HIGH" for b, t, p in ALARM_BITS if t in texts)
        base = C_ALARM if high else C_WARN
        msg = "  ●  ".join(texts)
        if high:
            msg += "     →  FANS FORCED 100 %.  SWITCH OFF HEATER SUPPLY IF IT PERSISTS"
        flashing = not self.alarm_acked and self.flash
        self.lbl_alarm.configure(text=("⚠  " + msg), bg=("#FFFFFF" if flashing else base),
                                 fg=(base if flashing else "white"))

    def blink(self):
        self.flash = not self.flash
        self.paint_alarm()
        self.root.after(500, self.blink)

    def ack(self):
        self.alarm_acked = True
        self.event("Alarms acknowledged")
        self.paint_alarm()

    def update_trends(self):
        h = self.hist
        if not h["t"]:
            return
        t = list(h["t"])
        span = self.span.get()
        tmax = t[-1]
        tmin = tmax - float(span.split()[0]) if span != "All" else t[0]
        i0 = 0
        while i0 < len(t) - 1 and t[i0] < tmin:
            i0 += 1
        tt = t[i0:]

        def ser(k):
            return [v if isnum(v) else float("nan") for v in list(h[k])[i0:]]

        ts, sp, du, ff, fp = ser("Tsurf"), ser("Tset"), ser("Duty"), ser("Uff"), ser("FanP")
        self.l_ts.set_data(tt, ts); self.l_set.set_data(tt, sp)
        self.l_du.set_data(tt, du); self.l_ff.set_data(tt, ff); self.l_fp.set_data(tt, fp)
        pmax = FAN_V * sum(FAN_RATED_A)
        self.ax2b.set_ylim(0, pmax * 1.05)
        x0, x1 = (tt[0], tt[-1]) if tt[-1] > tt[0] else (tt[0], tt[0] + 1)
        for ax in (self.ax1, self.ax2):
            ax.set_xlim(x0, x1)
        vals = [v for v in ts + sp if isnum(v)]
        if vals:
            lo, hi = min(vals), max(vals)
            pad = max(1.0, 0.1 * (hi - lo))
            self.ax1.set_ylim(lo - pad, hi + pad)
        self.fcanvas.draw_idle()

    def close(self):
        if self.worker:
            self.worker.stop()
        if self.csv_file:
            self.csv_file.close()
        self.root.destroy()


def main():
    ap = argparse.ArgumentParser(description="HMT rig HMI")
    ap.add_argument("--port", help="serial port, e.g. COM5 (default: auto-detect)")
    ap.add_argument("--demo", action="store_true", help="run with a simulated rig (no Arduino)")
    ap.add_argument("--speed", type=float, default=1.0, help="demo time acceleration factor")
    ap.add_argument("--outdir", help="folder for the CSV run logs")
    ap.add_argument("--model", action="store_true", help="simulated rig from the group's thermal model (hmt_model_rig.py)")
    ap.add_argument("--scenario", action="store_true", help="with --model: scripted set-point / power / pump-fault sequence")
    ap.add_argument("--lag", default="TC1=30", help="with --model: slow probe(s) and time constant [s], e.g. TC1=30 or TC4=20 or none")
    ap.add_argument("--tamb", type=float, default=30.0, help="with --model: room temperature [C]")
    args = ap.parse_args()
    if args.model:
        args.demo = True

    if os.name == "nt":                       # crisp rendering on high-DPI laptops
        try:
            import ctypes
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except Exception:
            pass

    root = tk.Tk()
    try:
        root.state("zoomed")                  # maximised on Windows
    except tk.TclError:
        root.geometry("1500x930")
    root.minsize(1100, 720)
    app = HMIApp(root, args)
    root.protocol("WM_DELETE_WINDOW", app.close)
    root.mainloop()


if __name__ == "__main__":
    main()
