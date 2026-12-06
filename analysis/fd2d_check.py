"""2-D steady conduction check of the 1-D heat-flux assumption in the Al block.

Governing equation (x across the 40 mm width, z up the 140 mm height):
    d2T/dx2 + d2T/dz2 + q'''/k = 0
q''' is non-zero only in two 6 mm wide heater strips in the top 20 mm, sized to
deliver Q over the 40 mm depth. Every surface has a Robin condition
    -k dT/dn = h (T - T_ref):
  sides and top:  h = 3 W/m2K to the room (27 C)       -> the insulation
  bottom contact: h = 6250 W/m2K to the water (35 C)   -> paste + base + convection (0.1 K/W over 40x40 mm)
  rest of bottom: adiabatic (models partial paste contact)
Discretised with second-order central differences on a uniform 1 mm grid, the
boundary conditions entering through ghost nodes; the sparse system is solved
directly. Compares the HMI's centre-line 1-D estimate (TC1 at 40 mm, TC2 at
20 mm) with the true heat flow through the section at z = 30 mm.

Run:  python analysis/fd2d_check.py
"""
import numpy as np
import scipy.sparse as sp
import scipy.sparse.linalg as spl

k = 180.0
W, L = 0.040, 0.140
nx, nz = 41, 141
dx, dz = W / (nx - 1), L / (nz - 1)


def solve(contact=1.0, h_side=3.0, h_bot=6250.0, Tw=35.0, Tamb=27.0, Q=136.0):
    N = nx * nz
    A = sp.lil_matrix((N, N)); b = np.zeros(N)
    idx = lambda i, j: j * nx + i
    x = np.linspace(0, W, nx); z = np.linspace(0, L, nz)
    src = np.zeros((nz, nx))
    for xc in (0.010, 0.030):                       # two heater rods in this section
        src[np.ix_(z >= L - 0.020, np.abs(x - xc) <= 0.003)] = 1
    src = src / (src.sum() * dx * dz) * (Q / 0.04)  # W/m3, per unit depth over 40 mm
    for j in range(nz):
        for i in range(nx):
            p = idx(i, j); diag = 0.0
            for di, dj, dd in ((1, 0, dx), (-1, 0, dx), (0, 1, dz), (0, -1, dz)):
                ii, jj = i + di, j + dj
                if 0 <= ii < nx and 0 <= jj < nz:
                    c = k / dd**2; A[p, idx(ii, jj)] = c; diag -= c
                else:                               # ghost node -> Robin boundary
                    if dj == -1:
                        hh = h_bot * (abs(x[i] - W / 2) <= contact * W / 2 + 1e-9); Tinf = Tw
                    else:
                        hh = h_side; Tinf = Tamb
                    c = 2 * hh / dd; diag -= c; b[p] -= c * Tinf
            A[p, p] = diag; b[p] -= src[j, i]
    T = spl.spsolve(A.tocsr(), b).reshape(nz, nx)
    return x, z, T


def probe_estimate(x, z, T):
    j1, j2 = np.argmin(abs(z - 0.040)), np.argmin(abs(z - 0.020)); ic = np.argmin(abs(x - 0.020))
    q1d = k * (T[j1, ic] - T[j2, ic]) / 0.020 * 0.040 * 0.040
    jm = np.argmin(abs(z - 0.030))
    qtrue = abs(k * np.trapezoid((T[jm + 1, :] - T[jm - 1, :]) / (2 * dz), x) * 0.040)
    return q1d, qtrue, np.ptp(T[j1, :]), np.ptp(T[j2, :])


if __name__ == "__main__":
    for c in (1.0, 0.6, 0.3):
        q1, qt, s1, s2 = probe_estimate(*solve(contact=c))
        print(f"contact {c:.0%}: 1-D estimate {q1:.1f} W, true {qt:.1f} W, error {100*(q1-qt)/qt:+.1f} %, "
              f"spread across block: {s1:.3f} K at 40 mm, {s2:.3f} K at 20 mm")
