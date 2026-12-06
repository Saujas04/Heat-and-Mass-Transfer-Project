"""Report-quality piping diagram of the HMT rig water loop (P&ID style)."""
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle, Polygon, FancyBboxPatch

INK = '#1a1a1a'; WATER = '#1f5fa8'; RET = '#b03a2e'; TC = '#c47f00'; GREY = '#666666'
fig, ax = plt.subplots(figsize=(15, 9.2))
ax.set_xlim(0, 150); ax.set_ylim(0, 92); ax.set_aspect('equal'); ax.axis('off')
LW = 2.4

def pipe(pts, col=WATER, arrow_at=None):
    xs, ys = zip(*pts); ax.plot(xs, ys, color=col, lw=LW, solid_capstyle='butt', zorder=1)
    if arrow_at is not None:
        i, f = arrow_at; (x0, y0), (x1, y1) = pts[i], pts[i+1]
        xm, ym = x0+(x1-x0)*f, y0+(y1-y0)*f; dx, dy = (x1-x0), (y1-y0); n = (dx**2+dy**2)**.5
        ax.annotate('', xy=(xm+dx/n*1.6, ym+dy/n*1.6), xytext=(xm-dx/n*1.0, ym-dy/n*1.0),
                    arrowprops=dict(arrowstyle='-|>', color=col, lw=1.8, mutation_scale=16), zorder=4)
def tag(x, y, t, dx=0, dy=2.8, col=INK, fs=9.5, ha='center'):
    ax.text(x+dx, y+dy, t, ha=ha, va='center', fontsize=fs, color=col, weight='bold', zorder=6)
def elbow(x, y, t, dx=0, dy=2.8):
    ax.add_patch(Rectangle((x-1.1, y-1.1), 2.2, 2.2, fc='white', ec=INK, lw=1.4, zorder=5)); tag(x, y, t, dx, dy)
def tee(x, y, t, probe, side='down', dx=0, dy=3.0):
    ax.add_patch(Rectangle((x-1.3, y-1.3), 2.6, 2.6, fc='white', ec=INK, lw=1.6, zorder=5))
    ax.plot([x-1.3, x+1.3], [y, y], color=INK, lw=1, zorder=6) if side in ('down', 'up') else ax.plot([x, x], [y-1.3, y+1.3], color=INK, lw=1, zorder=6)
    sx, sy = {'down': (0, -1), 'up': (0, 1), 'left': (-1, 0), 'right': (1, 0)}[side]
    ax.plot([x+sx*1.3, x+sx*4.2], [y+sy*1.3, y+sy*4.2], color=TC, lw=1.6, zorder=4)
    ax.add_patch(Circle((x+sx*5.6, y+sy*5.6), 1.4, fc='white', ec=TC, lw=1.6, zorder=5))
    ax.text(x+sx*5.6, y+sy*5.6, probe, ha='center', va='center', fontsize=7.5, color=TC, weight='bold', zorder=6)
    tag(x, y, t, dx, dy)
def barb(x, y, t, dx=0, dy=-2.9, horiz=True):
    if horiz: ax.add_patch(Polygon([(x-1.2, y-0.9), (x+1.2, y-0.5), (x+1.2, y+0.5), (x-1.2, y+0.9)], closed=True, fc='#d9b44a', ec=INK, lw=1.1, zorder=5))
    else:     ax.add_patch(Polygon([(x-0.9, y-1.2), (x-0.5, y+1.2), (x+0.5, y+1.2), (x+0.9, y-1.2)], closed=True, fc='#d9b44a', ec=INK, lw=1.1, zorder=5))
    tag(x, y, t, dx, dy, fs=8.5)
def wye(x, y, t, split=True, dx=0, dy=3.2):
    ax.add_patch(Polygon([(x-1.4, y-1.4), (x+1.4, y-1.4), (x+1.4, y+1.4), (x-1.4, y+1.4)], closed=True, fc='white', ec=INK, lw=1.6, zorder=5))
    ax.text(x, y, 'Y', ha='center', va='center', fontsize=8, weight='bold', zorder=6); tag(x, y, t, dx, dy)
def union(x, y, t, dx=0, dy=-2.8):
    ax.add_patch(Rectangle((x-0.6, y-1.0), 1.2, 2.0, fc=INK, ec=INK, zorder=5)); tag(x, y, t, dx, dy, fs=8.5)
def box(x, y, w, h, title, sub='', fc='white', ec=INK, lw=1.6, fs=11):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle='round,pad=0.25', fc=fc, ec=ec, lw=lw, zorder=3))
    ax.text(x+w/2, y+h/2+(1.4 if sub else 0), title, ha='center', va='center', fontsize=fs, weight='bold', zorder=6)
    if sub: ax.text(x+w/2, y+h/2-1.6, sub, ha='center', va='center', fontsize=8.3, color=GREY, zorder=6)

ax.text(2, 89, 'Water loop piping diagram: HMT liquid-cooling rig', fontsize=15, weight='bold')
ax.text(2, 85.6, 'Tube: PU, ID 6.35 mm (1/4"), total length L = 0.50 m (variable)   |   Fittings: 1/4" push-fit   |   Flow left to right on top, back along the bottom',
        fontsize=9.5, color=GREY)

# ---- tank + pump
box(3, 8, 18, 22, 'TANK', 'acrylic 150 x 150 x 150', fc='#eef4fb', ec=WATER)
ax.plot([4, 20], [24, 24], color=WATER, lw=1, ls='--', zorder=4); ax.text(19.6, 25, 'water level', fontsize=7.5, color=WATER, ha='right')
ax.add_patch(Circle((9, 13), 2.6, fc='white', ec=INK, lw=1.6, zorder=5)); ax.add_patch(Polygon([(7.6, 11.6), (7.6, 14.4), (10.8, 13)], closed=True, fc=INK, zorder=6))
tag(9, 13, 'P-1', dy=-4.3); ax.text(9, 6.3, '12 V, 3 m head, 4 L/min max', fontsize=7.5, color=GREY, ha='center')
# supply: pump -> TE-1
pipe([(9, 15.6), (9, 40), (26, 40)], arrow_at=(0, 0.6))
tee(30, 40, 'TE-1', 'T1', side='down', dy=3.1)
pipe([(31.3, 40), (37, 40)])
elbow(38.3, 40, 'EL-1')
pipe([(39.4, 40), (39.4, 62), (44.2, 62)], arrow_at=(0, 0.5))
ax.text(36.2, 53, 'U-tube', fontsize=8, color=GREY, rotation=90, va='center')
elbow(45.4, 62, 'EL-2')
pipe([(46.5, 62), (48.6, 62)]); barb(50, 62, 'BB-1', dy=-2.8); pipe([(51.2, 62), (53.4, 62)])
# waterbath + block
box(54, 57.5, 20, 9, 'WATERBATH', '40x40, 1/4" serpentine (WB)', ec=WATER)
ax.add_patch(Rectangle((58, 66.9), 12, 13.5, fc='#e6e6e6', ec=INK, lw=1.3, zorder=3))
ax.text(64, 73.5, 'Al block\n40x40x140\n4 x 40 W', ha='center', va='center', fontsize=8, zorder=6)
for k in range(3): ax.plot([55.5+6.3*k, 55.5+6.3*k], [59, 65], color=WATER, lw=0.6, alpha=.5, zorder=4)
pipe([(74.4, 62), (76.6, 62)]); barb(78, 62, 'BB-2', dy=-2.8); pipe([(79.2, 62), (81.4, 62)])
elbow(82.6, 62, 'EL-3')
pipe([(83.7, 62), (83.7, 70.5)])
union(83.7, 72, 'SU-1', dx=4.2, dy=0)
pipe([(83.7, 73.1), (83.7, 78), (90.2, 78)], arrow_at=(1, 0.4))
tee(91.5, 78, 'TE-2', 'T2', side='down', dy=3.1)
pipe([(92.8, 78), (96.4, 78)])
union(97, 78, 'FA-1', dy=2.8)
box(99, 74.5, 10, 7, 'FM', 'flow meter', ec=INK, fs=10)
pipe([(109.3, 78), (110.4, 78)]); union(111, 78, 'FA-2', dy=2.8)
pipe([(111.6, 78), (115, 78)], arrow_at=(0, 0.5))
wye(116.4, 78, 'Y-1', dy=3.2)
ax.text(116.4, 83.2, 'split', fontsize=8, color=GREY, ha='center')
# parallel branches
pipe([(117.8, 78), (121, 78), (121, 70), (124.5, 70)]); pipe([(116.4, 76.6), (116.4, 48), (124.5, 48)], arrow_at=(0, 0.5))
for yy, nm in [(70, 'A'), (48, 'B')]:
    barb(125.8, yy, f'RP-{nm}1', dy=2.8)
    box(127.5, yy-5, 12, 10, f'RAD-{nm}', 'Al 120 mm', ec=INK, fs=10)
    ax.add_patch(Rectangle((141, yy-4.5), 3.2, 9, fc='#f2f2f2', ec=GREY, lw=1, zorder=3)); ax.text(142.6, yy, f'FAN\n{nm}', ha='center', va='center', fontsize=6.5, color=GREY, zorder=6)
    pipe([(133.5, yy-5.3), (133.5, yy-9)], col=RET)
    barb(133.5, yy-10.3, f'RP-{nm}2', dx=4.2, dy=0, horiz=False)
pipe([(133.5, 70-11.6), (133.5, 56.8), (122, 56.8), (122, 30)], col=RET, arrow_at=(1, 0.5))
pipe([(133.5, 48-11.6), (133.5, 30), (123.4, 30)], col=RET)
wye(122, 30, 'Y-2', dy=-3.2)
ax.text(122, 23.6, 'merge', fontsize=8, color=GREY, ha='center')
# return
pipe([(120.6, 30), (31.3, 30)], col=RET, arrow_at=(0, 0.45))
tee(30, 30, 'TE-3', 'T3', side='up', dy=-3.1)
pipe([(28.7, 30), (21.4, 30), (21.4, 26), (18.5, 26)], col=RET, arrow_at=(0, 0.5))
ax.text(19.0, 27.6, 'outlet', fontsize=7.5, color=RET, ha='right')

# ---- legend
lx, ly = 2, 76
ax.add_patch(FancyBboxPatch((lx, ly-30), 27, 33, boxstyle='round,pad=0.4', fc='white', ec='#bbbbbb', lw=1, zorder=2))
ax.text(lx+1, ly+1.5, 'Legend', fontsize=10, weight='bold')
items = [('tee', 'TE  tee, probe in side branch'), ('elbow', 'EL  90 deg push-fit elbow'), ('wye', 'Y   Y-fitting (split / merge)'),
         ('barb', 'BB / RP  hose barb + clamp'), ('union', 'SU / FA  straight adapter'), ('tc', 'T1-T3  water thermocouple'),
         ('sup', 'supply (to radiators)'), ('ret', 'return (to tank)')]
for i, (k, txt) in enumerate(items):
    yy = ly-3-i*3.4; xx = lx+2.4
    if k == 'tee': ax.add_patch(Rectangle((xx-1, yy-1), 2, 2, fc='white', ec=INK, lw=1.4))
    if k == 'elbow': ax.add_patch(Rectangle((xx-0.9, yy-0.9), 1.8, 1.8, fc='white', ec=INK, lw=1.2))
    if k == 'wye': ax.add_patch(Rectangle((xx-1, yy-1), 2, 2, fc='white', ec=INK, lw=1.4)); ax.text(xx, yy, 'Y', ha='center', va='center', fontsize=6.5, weight='bold')
    if k == 'barb': ax.add_patch(Polygon([(xx-1, yy-0.8), (xx+1, yy-0.45), (xx+1, yy+0.45), (xx-1, yy+0.8)], closed=True, fc='#d9b44a', ec=INK, lw=1))
    if k == 'union': ax.add_patch(Rectangle((xx-0.5, yy-0.9), 1, 1.8, fc=INK))
    if k == 'tc': ax.add_patch(Circle((xx, yy), 1.1, fc='white', ec=TC, lw=1.4))
    if k == 'sup': ax.plot([xx-1.4, xx+1.4], [yy, yy], color=WATER, lw=LW)
    if k == 'ret': ax.plot([xx-1.4, xx+1.4], [yy, yy], color=RET, lw=LW)
    ax.text(xx+2.6, yy, txt, va='center', fontsize=8.3)
ax.text(lx+1, ly-30.5+1.6, 'Probes T1-T3 enter tee branches\nfrom below the deck', fontsize=7.6, color=GREY, va='bottom')

# fitting count box
cx, cy = 44, 8
ax.add_patch(FancyBboxPatch((cx, cy), 70, 13.5, boxstyle='round,pad=0.4', fc='#fafafa', ec='#bbbbbb', lw=1, zorder=2))
ax.text(cx+1, cy+11.8, 'Fitting count (series path / each radiator branch)', fontsize=9.5, weight='bold')
ax.text(cx+1, cy+5.8, 'Tees 3 (TE-1 flow through branch, TE-2 run, TE-3 branch)   |   Elbows 3 (EL-1..3)   |   Y 2 (Y-1, Y-2)\n'
        'Barbs 2 at waterbath (BB-1, BB-2) + 2 per radiator (RP-x1, RP-x2)   |   Straight adapters 3 (SU-1, FA-1, FA-2)\n'
        'Inline: waterbath (WB), flow meter (FM), radiators A and B in parallel, exit into tank', fontsize=8.6, va='center', linespacing=1.6)
plt.savefig('piping_diagram.png', dpi=220, bbox_inches='tight'); plt.savefig('piping_diagram.svg', bbox_inches='tight')
print('saved')
