# AcrylicTank.py  -  Fusion 360 script
# Finger-jointed ("jigsaw") acrylic tank for laser cutting.
# Outer size 150 x 150 x 150 mm, 3 mm sheet (as built). Panels: base, 4 walls, optional lid.
#
# HOW TO RUN
#   Fusion 360 > Utilities > Add-Ins > Scripts and Add-Ins > Scripts tab > "+" (Create)
#   > Python > name it AcrylicTank > Edit > replace the .py contents with this file > save
#   > back in Scripts and Add-Ins, select AcrylicTank > Run.
# OUTPUT
#   1. Sketch "CUT LAYOUT" on the XY plane: all panels laid flat, kerf-compensated.
#   2. DXF files in ~/Desktop/AcrylicTank_DXF/ (one per panel + one with everything).
#   3. Optional 3D preview (one component per panel, assembled) to check the joints.
#
# BEFORE CUTTING
#   * Measure the real sheet with calipers and set T. Nominal acrylic is often +-10 % off,
#     and the finger depth must equal the real thickness.
#   * Cut the test coupon first (TEST_COUPON = True) and adjust KERF until it presses together
#     firmly by hand. Then cut the tank.
#   * Make it watertight with acrylic solvent cement run into every joint, then a
#     silicone bead along the inside seams.

import math, os, traceback

# ---------------------------------------------------------------- PARAMETERS (mm)
X, Y, Z        = 150.0, 150.0, 150.0   # OUTER size: width, depth, height
T              = 3.0                   # sheet thickness: MEASURE IT (the built tank used 3 mm acrylic)
KERF           = 0.0                   # laser kerf compensation (full width); 0 = not compensated
CLEARANCE      = 0.10                  # total play per joint: fingers drawn 0.05 mm narrower,
                                       # slots 0.05 mm wider, so the joints slide together by hand
FINGER_TARGET  = 25.0                  # approx finger length; count is forced odd
ADD_LID        = True                  # finger-jointed lid (leave it unglued to lift off)
GAP            = 8.0                   # spacing between panels in the cut layout
BUILD_3D       = True                  # assembled 3D preview
TEST_COUPON    = True                  # two 60 x 40 mm pieces to test the fit
EXPORT_DXF     = True
DXF_FOLDER     = os.path.join(os.path.expanduser('~'), 'Desktop', 'AcrylicTank_DXF')

# Holes: panel name -> list of (u, v, diameter) in that panel's own coordinates (mm),
# origin at the panel's bottom-left outer corner as drawn in the layout.
# Lid holes below: pump outlet tube, return tube, pump cable, vent. Resize to your fittings.
HOLES = {
    'LID':   [(40.0, 40.0, 10.0), (110.0, 40.0, 10.0), (40.0, 110.0, 8.0), (110.0, 110.0, 6.0)],
    'BASE':  [],
    'FRONT': [], 'BACK': [], 'LEFT': [], 'RIGHT': [],
}

# ---------------------------------------------------------------- GEOMETRY (no Fusion API)
def cut_offset():
    """How far each panel outline is pushed outward: half the kerf, minus a quarter of the
    clearance (each mating edge gives up half of its share of the play)."""
    return KERF / 2.0 - CLEARANCE / 4.0


def n_fingers(L):
    n = max(3, int(round(L / FINGER_TARGET)))
    return n if n % 2 == 1 else n + 1

def edge_depths(L, mode):
    """mode: 'plain' (flat edge), 'out' (owns the end fingers), 'in' (slots at the ends)."""
    if mode == 'plain':
        return [0.0]
    n = n_fingers(L)
    return [0.0 if ((i % 2 == 0) == (mode == 'out')) else T for i in range(n)]

def panel_outline(W, H, modes):
    """Closed CCW rectilinear outline of a W x H panel.
    modes = (bottom, right, top, left), each 'plain' | 'out' | 'in'."""
    corners = [(0, 0), (W, 0), (W, H), (0, H)]
    dirs    = [(1, 0), (0, 1), (-1, 0), (0, -1)]
    lens    = [W, H, W, H]
    D = [edge_depths(lens[k], modes[k]) for k in range(4)]
    pts = []
    for k in range(4):
        L, d = lens[k], D[k]
        (cx, cy), (dx, dy) = corners[k], dirs[k]
        nx, ny = -dy, dx                       # inward normal (left of travel, CCW)
        n = len(d)
        s = [L * j / n for j in range(n + 1)]
        s[0] = D[(k - 1) % 4][-1]              # step in by the neighbour's corner depth
        s[-1] = L - D[(k + 1) % 4][0]
        for i in range(n):
            for sv in (s[i], s[i + 1]):
                p = (cx + dx * sv + nx * d[i], cy + dy * sv + ny * d[i])
                if not pts or abs(p[0] - pts[-1][0]) > 1e-9 or abs(p[1] - pts[-1][1]) > 1e-9:
                    pts.append(p)
    if abs(pts[0][0] - pts[-1][0]) < 1e-9 and abs(pts[0][1] - pts[-1][1]) < 1e-9:
        pts.pop()
    # drop collinear points
    out = []
    m = len(pts)
    for i in range(m):
        a, b, c = pts[i - 1], pts[i], pts[(i + 1) % m]
        if abs((b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0])) > 1e-9:
            out.append(b)
    return out

def kerf_offset(pts, h):
    """Grow a CCW rectilinear polygon outward by h (works at convex and concave corners)."""
    m = len(pts); res = []
    for i in range(m):
        a, b, c = pts[i - 1], pts[i], pts[(i + 1) % m]
        e1 = (b[0] - a[0], b[1] - a[1]); e2 = (c[0] - b[0], c[1] - b[1])
        n1 = (e1[1], -e1[0]); n2 = (e2[1], -e2[0])              # outward normals (right of travel)
        l1 = math.hypot(*n1); l2 = math.hypot(*n2)
        n1 = (n1[0] / l1, n1[1] / l1); n2 = (n2[0] / l2, n2[1] / l2)
        res.append((b[0] + h * (n1[0] + n2[0]), b[1] + h * (n1[1] + n2[1])))
    return res

def panels():
    """name -> (W, H, modes). Front/back own all corner cubes; base and lid take slots at ends."""
    top_wall = 'out' if ADD_LID else 'plain'
    P = {
        'BASE':  (X, Y, ('in', 'in', 'in', 'in')),
        'FRONT': (X, Z, ('out', 'out', top_wall, 'out')),
        'BACK':  (X, Z, ('out', 'out', top_wall, 'out')),
        'LEFT':  (Y, Z, ('out', 'in', top_wall, 'in')),
        'RIGHT': (Y, Z, ('out', 'in', top_wall, 'in')),
    }
    if ADD_LID:
        P['LID'] = (X, Y, ('in', 'in', 'in', 'in'))
    return P

def placement(name):
    """origin, xAxis, yAxis, zAxis (mm) mapping panel (u, v, w in 0..T) into the assembled box."""
    if name == 'BASE':  return (0, 0, 0),     (1, 0, 0), (0, 1, 0), (0, 0, 1)
    if name == 'LID':   return (0, 0, Z - T), (1, 0, 0), (0, 1, 0), (0, 0, 1)
    if name == 'FRONT': return (0, T, 0),     (1, 0, 0), (0, 0, 1), (0, -1, 0)
    if name == 'BACK':  return (0, Y, 0),     (1, 0, 0), (0, 0, 1), (0, -1, 0)
    if name == 'LEFT':  return (0, 0, 0),     (0, 1, 0), (0, 0, 1), (1, 0, 0)
    if name == 'RIGHT': return (X - T, 0, 0), (0, 1, 0), (0, 0, 1), (1, 0, 0)

def layout_positions():
    names = list(panels().keys())
    pos, col_x, row = {}, 0.0, 0
    order = ['BASE', 'LID', 'FRONT', 'BACK', 'LEFT', 'RIGHT']
    names = [n for n in order if n in names]
    rowH = max(Y, Z) + GAP
    for i, n in enumerate(names):
        r, c = divmod(i, 3)
        pos[n] = (c * (max(X, Y) + GAP), r * rowH)
    return pos

def coupon():
    """Two 60 x 40 pieces joined along their 60 mm edges: same finger rules as the tank."""
    W, H = 60.0, 40.0
    a = panel_outline(W, H, ('plain', 'plain', 'out', 'plain'))
    b = panel_outline(W, H, ('in', 'plain', 'plain', 'plain'))
    return {'TEST_A': (a, W, H), 'TEST_B': (b, W, H)}

# ---------------------------------------------------------------- FUSION PART
def run(context):
    import adsk.core, adsk.fusion
    app = adsk.core.Application.get(); ui = app.userInterface
    try:
        design = adsk.fusion.Design.cast(app.activeProduct)
        if not design:
            ui.messageBox('Open or create a design first.'); return
        root = design.rootComponent
        cm = lambda v: v / 10.0                         # Fusion API works in cm
        P3 = lambda x, y, z=0.0: adsk.core.Point3D.create(cm(x), cm(y), cm(z))

        def draw(sketch, pts, dx, dy, holes):
            lines = sketch.sketchCurves.sketchLines
            first = prev = None
            for i, (x, y) in enumerate(pts):
                nxt = pts[(i + 1) % len(pts)]
                a = prev.endSketchPoint if prev else P3(x + dx, y + dy)
                b = first.startSketchPoint if (i == len(pts) - 1 and first) else P3(nxt[0] + dx, nxt[1] + dy)
                ln = lines.addByTwoPoints(a, b)
                if first is None: first = ln
                prev = ln
            for (u, v, d) in holes:
                r = max(d / 2.0 - KERF / 2.0, 0.1)      # kerf makes holes bigger: draw them smaller
                sketch.sketchCurves.sketchCircles.addByCenterRadius(P3(u + dx, v + dy), cm(r))

        P = panels(); pos = layout_positions()
        cut = {n: kerf_offset(panel_outline(W, H, m), cut_offset()) for n, (W, H, m) in P.items()}

        # 1. cut layout (everything in one sketch) + one sketch per panel for DXF
        all_sk = root.sketches.add(root.xYConstructionPlane); all_sk.name = 'CUT LAYOUT'
        all_sk.isComputeDeferred = True
        per = {}
        for n in P:
            ox, oy = pos[n]
            draw(all_sk, cut[n], ox, oy, HOLES.get(n, []))
            sk = root.sketches.add(root.xYConstructionPlane); sk.name = 'DXF ' + n
            sk.isComputeDeferred = True; draw(sk, cut[n], 0, 0, HOLES.get(n, []))
            sk.isComputeDeferred = False; sk.isVisible = False; per[n] = sk
        if TEST_COUPON:
            cy = 2 * (max(Y, Z) + GAP) + (0 if len(P) > 3 else -(max(Y, Z) + GAP))
            for i, (n, (pts, W, H)) in enumerate(coupon().items()):
                pts = kerf_offset(pts, cut_offset())
                draw(all_sk, pts, i * (W + GAP), cy, [])
                sk = root.sketches.add(root.xYConstructionPlane); sk.name = 'DXF ' + n
                draw(sk, pts, 0, 0, []); sk.isVisible = False; per[n] = sk
        all_sk.isComputeDeferred = False

        # 2. DXF export
        msg = ''
        if EXPORT_DXF:
            os.makedirs(DXF_FOLDER, exist_ok=True)
            all_sk.saveAsDXF(os.path.join(DXF_FOLDER, 'AcrylicTank_ALL.dxf'))
            for n, sk in per.items():
                sk.saveAsDXF(os.path.join(DXF_FOLDER, 'AcrylicTank_%s.dxf' % n))
            msg = '\nDXF files saved to:\n' + DXF_FOLDER

        # 3. assembled 3D preview (nominal size, no kerf)
        if BUILD_3D:
            for n, (W, H, m) in P.items():
                o, xa, ya, za = placement(n)
                mtx = adsk.core.Matrix3D.create()
                mtx.setWithCoordinateSystem(P3(*o),
                    adsk.core.Vector3D.create(*xa), adsk.core.Vector3D.create(*ya), adsk.core.Vector3D.create(*za))
                occ = root.occurrences.addNewComponent(mtx); comp = occ.component; comp.name = n
                sk = comp.sketches.add(comp.xYConstructionPlane); sk.name = n
                draw(sk, panel_outline(W, H, m), 0, 0, [(u, v, d + KERF) for (u, v, d) in HOLES.get(n, [])])
                prof = max(sk.profiles, key=lambda p: p.areaProperties().area)
                comp.features.extrudeFeatures.addSimple(prof, adsk.core.ValueInput.createByReal(cm(T)),
                                                        adsk.fusion.FeatureOperations.NewBodyFeatureOperation)

        inner = (X - 2 * T) * (Y - 2 * T) * (Z - 2 * T) / 1e6
        ui.messageBox('Acrylic tank generated.\nOuter %g x %g x %g mm, sheet %g mm, kerf %g mm.\n'
                      'Inner volume %.2f L (full).%s' % (X, Y, Z, T, KERF, inner, msg))
    except:
        ui.messageBox('Failed:\n{}'.format(traceback.format_exc()))
