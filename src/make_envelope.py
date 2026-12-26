"""To-scale beam-envelope / clear-aperture figure: the real beam width is drawn through every optic.
usage: python3 -I make_envelope.py <src_dir> <out.svg> [default|swapped] [NA]
"""
import sys, os, math
sys.path.insert(0, sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.abspath(__file__)))
import draw as D
import layout as LY
import optics_trace as O

OUT = sys.argv[2]
SW = (len(sys.argv) > 3 and sys.argv[3] == 'swapped')
NA = float(sys.argv[4]) if len(sys.argv) > 4 else O.DEFAULT_NA
res, a, L = O.full(SW, NA)
P, B = L['parts'], L['beams']
V = LY.VARIANT; C = LY.CUR


def profile(rows, step=1.5):
    """Sample (x, z, r_edge, r_corner) along the straight segments between the traced nodes."""
    out = []
    for i in range(len(rows) - 1):
        n0, n1 = rows[i], rows[i + 1]
        d = math.hypot(n1['x'] - n0['x'], n1['z'] - n0['z'])
        if d < 1e-9: continue
        k = max(2, int(d / step))
        al, be = n0.get('alpha_u', 0.0), n0.get('beta_u', 0.0)
        for j in range(k + 1):
            t = j / k; s = t * d
            A = n0['alpha'] + al * s; Bq = n0['beta'] + be * s
            out.append((n0['x'] + (n1['x'] - n0['x']) * t, n0['z'] + (n1['z'] - n0['z']) * t,
                        abs(A) * a + abs(Bq) * O.H_EDGE, abs(A) * a + abs(Bq) * O.H_CORNER))
    return out


# ---- frame -------------------------------------------------------------------------------------
S = 1.05
PAD, TOP = 70, 108
xs = [p['x'] for p in P]; zs = [p['z'] for p in P]
for p in P:
    if p['kind'] == 'camera':
        ln = 180 if p['model'] == 'qcmos' else 62
        xs.append(p['x'] + p['dx'] * ln); zs.append(p['z'] + p['dz'] * ln)
x0, x1, z0, z1 = min(xs) - 70, max(xs) + 70, min(zs) - 70, max(zs) + 70
PW, PH = (x1 - x0) * S, (z1 - z0) * S
PANEL_W = 470
W = PAD * 2 + PW + 24 + PANEL_W
H = TOP + PH + PAD
T = lambda x, z: (PAD + (x - x0) * S, TOP + (z - z0) * S)

svg = D.Svg(int(W), int(H))
svg.defs += D.gradients()
svg.el('bg', 'rect', x=PAD - 24, y=TOP - 24, width=f'{PW + 48:.0f}', height=f'{PH + 48:.0f}', rx='16', fill='#f4f6f8')

# ---- envelopes ---------------------------------------------------------------------------------
def band(rows, col):
    pr = profile(rows)
    for key, op in ((3, .26), (2, .40)):                    # corner bundle first, then the edge bundle on top
        pts_u, pts_d = [], []                               # offset each sample perpendicular to the local path
        for i, (x, z, re_, rc) in enumerate(pr):
            r = rc if key == 3 else re_
            j = min(i + 1, len(pr) - 1); k = max(i - 1, 0)
            dx, dz = pr[j][0] - pr[k][0], pr[j][1] - pr[k][1]
            m = math.hypot(dx, dz) or 1.0
            nx, nz = -dz / m, dx / m
            X, Y = T(x, z)
            pts_u.append((X + nx * r * S, Y + nz * r * S)); pts_d.append((X - nx * r * S, Y - nz * r * S))
        poly = pts_u + pts_d[::-1]
        svg.el('beam', 'polygon', points=' '.join(f'{p_[0]:.1f},{p_[1]:.1f}' for p_ in poly),
               fill=col, opacity=f'{op}', stroke='none')
    svg.el('beam', 'path', d='M ' + ' L '.join('%.1f,%.1f' % T(x, z) for (x, z, _e, _c) in pr),
           fill='none', stroke=col, stroke_width='1.1', opacity='.85')


band(res['common'], D.COL['both'])
for br in 'TR':
    rows = [res['common'][-1]] + res[br]
    band(rows, D.COL[852 if rows[-1].get('model') == 'qcmos' else 1030])
D.draw_parts(svg, P, T, S)

# ---- flag every element: footprint vs clear aperture --------------------------------------------
checks = []
for br in 'TR':
    for r in res['common'] + res[br]:
        if 'h_ok' not in r: continue
        if any(c[0] == r['name'] for c in checks): continue
        checks.append((r['name'], r.get('size', 1), 2 * abs(r['alpha']) * a, r['r_corner'], r['r_allow'], r['h_ok']))
items = []
for nm, sz, dia, rc, ra, hok in checks:
    p = [q for q in P if q['label'].split()[0] == nm or (nm == 'DM' and q['kind'] == 'dm')]
    if not p: continue
    p = p[0]; ax, ay = T(p['x'], p['z'])
    ok = hok >= O.H_CORNER
    flag = None if ok else ('#b4660a' if hok >= O.H_EDGE else '#b3271e')
    lines = ['%s  %.0f%%' % (nm, 100 * rc / ra), 'Ø%.1f of %.1f mm' % (2 * rc, 2 * ra)]
    w, h = D.measure(lines, 11.5)
    n = (-p['dz'], p['dx'])
    if p['kind'] in ('mirror', 'dm'):
        nn = (p['dout'][0] - p['din'][0], p['dout'][1] - p['din'][1]); m = math.hypot(*nn); n = (-nn[0] / m, -nn[1] / m)
    items.append(dict(ax=ax, ay=ay, tx=ax + n[0] * 58, ty=ay + n[1] * 58, w=w, h=h, lines=lines, flag=flag))
D.place_labels(items, W, H)
for it in items:
    D.label_box(svg, it, size=11.5)
    if it['flag']:
        svg.el('label', 'rect', x=f"{it['tx'] - it['w'] / 2:.1f}", y=f"{it['ty'] - it['h'] / 2:.1f}",
               width=f"{it['w']:.1f}", height=f"{it['h']:.1f}", rx='5', fill='none', stroke=it['flag'], stroke_width='2')

svg.text('ui', PAD - 24, 46, 'Beam size through every optic — clear-aperture check (plan view, to scale)', size=26,
         anchor='start', weight='bold')
svg.text('ui', PAD - 24, 72,
         'Rev. 2026-12-22 · variant %s · NA %g (Ø%.1f mm collimated) · FoV 1×1 mm · clear aperture = 90%% of the diameter (×cos45° for 45° mirrors) · %s'
         % (V, NA, 2 * a, 'ports swapped' if SW else 'qCMOS on T, Basler on R'), size=13.5, anchor='start', fill=D.GREY)
svg.text('ui', PAD - 24, 92, 'Dark band = the ±0.5 mm field edge, pale band = the ±0.71 mm corners.  Each label gives the corner footprint as a percentage of the clear aperture.',
         size=12.5, anchor='start', fill=D.GREY)
D.scalebar(svg, PAD + PW - 140, TOP + PH + 28, 100, S)

# ---- table -------------------------------------------------------------------------------------
px = PAD + PW + 24
rows = [('%-7s %7s %8s %8s' % ('optic', 'beam Ø', 'used Ø', 'CA Ø'), 'b')]
for nm, sz, dia, rc, ra, hok in checks:
    st = 'ok' if hok >= O.H_CORNER else ('warn' if hok >= O.H_EDGE else 'bad')
    rows.append(('%-7s %6.1f %8.1f %8.1f   %s' % (nm, dia, 2 * rc, 2 * ra, '%d″' % sz), st))
h1 = D.panel(svg, px, TOP, PANEL_W, rows, 'Footprint vs clear aperture (mm)', size=12.5)

lim = min(checks, key=lambda c: c[5])
note = [('Green: the full 1×1 mm field passes.', 'ok'),
        ('Amber: the ±0.5 mm edge passes, corners clip.', 'warn'),
        ('Red: the edge of the field clips.', 'bad'), ('', 'n'),
        ('Tightest element: %s, passes ±%.2f mm of field' % (lim[0], lim[5]), 'ok' if lim[5] >= O.H_CORNER else 'warn'),
        ('(need ±0.50 edge, ±0.71 corner)', 'g'), ('', 'n'),
        ('Paraxial trace, thin lenses, exit pupil at the', 'g'),
        ('objective back aperture (%g mm from the FoV).' % O.PUPIL_X, 'g'),
        ('Rebuild at another NA:  NA=0.4 ./build.sh envelope', 'g')]
D.panel(svg, px, TOP + h1 + 16, PANEL_W, note, 'Reading the figure')
svg.h = int(max(H, TOP + h1 + 16 + 230 + PAD))
open(OUT, 'w').write(svg.tostring())
print('wrote', OUT)
