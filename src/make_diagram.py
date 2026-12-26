"""To-scale plan-view beam-path diagram, drawn straight from layout.py (no third-party glyphs, no Inkscape).
usage: python3 -I make_diagram.py <src_dir> <out.svg> [default|swapped]
"""
import sys, os, math
sys.path.insert(0, sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.abspath(__file__)))
import draw as D
import layout as LY
import check_layout as CK

OUT = sys.argv[2]
SW = (len(sys.argv) > 3 and sys.argv[3] == 'swapped')
L = LY.build(SW)
P, B = L['parts'], L['beams']
V = LY.VARIANT; C = LY.CUR
MAGT, MAGR = (LY.MAG['R'], LY.MAG['T']) if SW else (LY.MAG['T'], LY.MAG['R'])

# ---- frame -------------------------------------------------------------------------------------
S = 1.05                                             # px per mm
PAD, TOP = 70, 108
xs = [p['x'] for p in P]; zs = [p['z'] for p in P]
for p in P:                                          # camera bodies stick out along the heading
    if p['kind'] == 'camera':
        ln = 180 if p['model'] == 'qcmos' else 62
        xs.append(p['x'] + p['dx'] * ln); zs.append(p['z'] + p['dz'] * ln)
x0, x1, z0, z1 = min(xs) - 70, max(xs) + 70, min(zs) - 70, max(zs) + 70
PW, PH = (x1 - x0) * S, (z1 - z0) * S
PANEL_W = 430
W = PAD * 2 + PW + 24 + PANEL_W
H = TOP + PH + PAD          # grown below if the side panels are taller
T = lambda x, z: (PAD + (x - x0) * S, TOP + (z - z0) * S)

svg = D.Svg(int(W), int(H))
svg.defs += D.gradients()
svg.el('bg', 'rect', x=PAD - 24, y=TOP - 24, width=f'{PW + 48:.0f}', height=f'{PH + 48:.0f}', rx='16', fill='#f4f6f8')

# optical-table hole pattern, 25 mm grid
g = []
for i in range(int(x0 // 25) * 25, int(x1) + 25, 25):
    for j in range(int(z0 // 25) * 25, int(z1) + 25, 25):
        X, Y = T(i, j)
        if PAD - 20 < X < PAD + PW + 20 and TOP - 20 < Y < TOP + PH + 20:
            g.append(f'<circle cx="{X:.1f}" cy="{Y:.1f}" r="1.5"/>')
svg.add('bg', f'<g fill="#d3dae0">{"".join(g)}</g>')

D.draw_beams(svg, B, T)
D.draw_parts(svg, P, T, S)

# ---- labels ------------------------------------------------------------------------------------
cx = sum(p['x'] for p in P) / len(P); cz = sum(p['z'] for p in P) / len(P)
SUB = {'qcmos': '4.6 µm px · 18.8×10.6 mm', 'basler': '1.85 µm px · 7.5×5.6 mm'}
items = []
for p in P:
    lines = [p['label']]
    if p['kind'] == 'camera':
        lines = [p['label'].split()[0], SUB[p['model']], 'M = %.1f×' % (MAGT if p.get('chain') == 'T' else MAGR)]
    elif p['kind'] == 'dm':
        lines = [p['label'], 'T 852 nm · R 1030 nm' if not SW else 'R 852 nm · T 1030 nm', 'in COLLIMATED space']
    elif p['kind'] == 'fov':
        lines = ['FoV 1×1 mm', 'object plane']
    elif p['kind'] == 'lens':
        lines = [p['label'], '%d″ achromat' % p['size']]
    ax, ay = T(p['x'], p['z'])
    if p['kind'] in ('mirror', 'dm'):
        n = (p['dout'][0] - p['din'][0], p['dout'][1] - p['din'][1]); m = math.hypot(*n)
        ox, oy = -n[0] / m, -n[1] / m
    else:
        ox, oy = -p['dz'], p['dx']
        if (ox * (p['x'] - cx) + oy * (p['z'] - cz)) < 0: ox, oy = -ox, -oy
    w, h = D.measure(lines)
    r = 62 if p['kind'] != 'camera' else 92
    items.append(dict(ax=ax, ay=ay, tx=ax + ox * r, ty=ay + oy * r, w=w, h=h, lines=lines))
D.place_labels(items, W, H)
for it in items: D.label_box(svg, it)

# ---- title + legend ----------------------------------------------------------------------------
svg.text('ui', PAD - 24, 46, 'Single-atom tweezer imaging — beam path, to scale (plan view)', size=26,
         anchor='start', weight='bold')
svg.text('ui', PAD - 24, 72, 'Rev. 2026-12-22 · variant %s (%s) · %s · dichroic in the collimated space after L2 · all beams at the static-objective height'
         % (V, C['note'], 'ports swapped: qCMOS on R' if SW else 'qCMOS on T, Basler on R'), size=13.5, anchor='start', fill=D.GREY)
lx = PAD + PW - 150
for i, (wl, nm) in enumerate(((852, '852 nm → qCMOS'), (1030, '1030 nm → Basler'), ('both', 'both'))):
    svg.el('ui', 'line', x1=f'{lx:.0f}', y1=f'{TOP - 44 + i * 17}', x2=f'{lx + 22:.0f}', y2=f'{TOP - 44 + i * 17}',
           stroke=D.COL[wl], stroke_width='3')
    svg.text('ui', lx + 28, TOP - 40 + i * 17, nm, size=12, anchor='start', fill=D.GREY)
D.scalebar(svg, PAD + PW - 140, TOP + PH + 28, 100, S)

# ---- side panels -------------------------------------------------------------------------------
px = PAD + PW + 24
sp, res = CK.spacings(SW)
rows = [('M = (f(L1)/f(obj)) × (f(last)/f(L2))', 'b'), ('   = 15 × f(last) / %g' % LY.F_L2, 'g'), ('', 'n')]
for br, cam, px_, hgt in (('T', 'qCMOS', 4.6, 10.6), ('R', 'Basler', 1.85, 5.6)):
    r = res[br]; last = [q for q in r if q['kind'] == 'lens'][-1]; mg = abs(r[-1]['beta'])
    nm = 'qCMOS' if r[-1].get('model') == 'qcmos' else 'Basler'
    px_, hgt = (4.6, 10.6) if nm == 'qCMOS' else (1.85, 5.6)
    fld = mg * 1.0
    rows += [('%s port → %s,  last lens f = %g mm' % (br, nm, last['f']), 'b'),
             ('   M = %.1f×   ·   1 µm waist → %.1f µm = %.2f px' % (mg, mg, mg / px_), 'n'),
             ('   FoV 1 mm → %.1f mm on a %.1f mm sensor height: %s' % (fld, hgt, 'fits' if fld <= hgt else 'OVER'),
              'ok' if fld <= hgt else 'warn'), ('', 'n')]
h1 = D.panel(svg, px, TOP, PANEL_W, rows[:-1], 'Magnification')

kl = CK.summary_lines(SW)
h2 = D.panel(svg, px, TOP + h1 + 16, PANEL_W, [(k, 'n' if not k.startswith('full') else 'ok') for k in kl],
             'Key spacings (beam path, mm)')

lim = min((r for k in ('common', 'T', 'R') for r in res[k] if 'h_ok' in r), key=lambda r: r['h_ok'])
why = [('The 2026-11-23 layout put the DM 45 mm after L1,', 'n'),
       ('in the f/13.6 converging beam. A 45° plate there', 'n'),
       ('adds astigmatism to the TRANSMITTED port:', 'n'),
       ('1.36 mm of T–S focus split, 0.23 λ RMS,', 'bad'),
       ('Strehl 0.13 at 852 nm — the qCMOS port.', 'bad'),
       ('', 'n'),
       ('In collimated light a tilted plate is exactly', 'n'),
       ('aberration free, so the DM now sits after L2.', 'ok'),
       ('Reflection never cared (flat front face).', 'g'),
       ('', 'n'),
       ('Verify: python3 -I src/plate_aberration.py', 'g')]
h3 = D.panel(svg, px, TOP + h1 + h2 + 32, PANEL_W, why, 'Why the dichroic moved')

ap = [('Lagrange invariant a·θ = f(obj)·NA·h is fixed, so', 'n'),
      ('in any collimated space the footprint grows as', 'n'),
      ('r(d) = a + θ·d away from the pupil image.', 'n'),
      ('At NA 0.55 with a 1×1 mm field that allows', 'n'),
      ('≈ 84 mm for 1″ optics, 168 mm for 2″ 45° mirrors', 'n'),
      ('and 336 mm for 2″ lenses. The arms therefore', 'n'),
      ('straddle the pupil instead of starting at it.', 'n'),
      ('', 'n'),
      ('Tightest element here: %s, passes ±%.2f mm' % (lim['name'], lim['h_ok']),
       'ok' if lim['h_ok'] >= 0.707 else 'warn'),
      ('(need ±0.50 edge, ±0.71 corner)', 'g')]
h4 = D.panel(svg, px, TOP + h1 + h2 + h3 + 48, PANEL_W, ap, 'Why the arms are short')
svg.h = int(max(H, TOP + h1 + h2 + h3 + h4 + 48 + PAD))

open(OUT, 'w').write(svg.tostring())
print('wrote', OUT)
