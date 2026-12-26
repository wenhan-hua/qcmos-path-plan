"""Self-contained SVG drawing kit for the plan-view figures: no Inkscape, no third-party glyph library.
Everything is drawn from the to-scale layout in layout.py, so a figure can never disagree with the model.

Coordinates: layout is (x, z) in mm with z 'south'.  Drawing is (X, Y) in px, Y down, X = x, Y = z (same sense).
"""
import math

FONT = 'Helvetica Neue, Helvetica, Arial, sans-serif'
INK = '#1d2430'
GREY = '#6b7682'
COL = {852: '#e2402b', 1030: '#8d44c8', 'both': '#f0832a'}
GLASS = '#bcd6e8'
GLASS_EDGE = '#5d8bab'
METAL = '#aeb7bf'
MOUNT = '#c9d0d6'


class Svg:
    """Tiny SVG writer: layers keep z-order without a DOM."""

    def __init__(self, w, h, bg='#ffffff'):
        self.w, self.h = w, h
        self.defs = []
        self.layers = {k: [] for k in ('bg', 'panel', 'beam', 'part', 'label', 'ui')}
        self.layers['bg'].append(f'<rect width="100%" height="100%" fill="{bg}"/>')

    def add(self, layer, s):
        self.layers[layer].append(s)

    def el(self, layer, tag, **kw):
        a = ' '.join(f'{k.replace("_", "-")}="{v}"' for k, v in kw.items() if v is not None)
        self.add(layer, f'<{tag} {a}/>')

    def text(self, layer, x, y, s, size=13, anchor='middle', fill=INK, weight='normal', ls=1.3, family=FONT):
        lines = s if isinstance(s, (list, tuple)) else [s]
        out = [f'<text x="{x:.1f}" y="{y:.1f}" font-family="{family}" font-size="{size}" '
               f'text-anchor="{anchor}" fill="{fill}" font-weight="{weight}" xml:space="preserve">']
        for i, ln in enumerate(lines):
            dy = 0 if i == 0 else size * ls
            out.append(f'<tspan x="{x:.1f}" dy="{dy:.1f}">{esc(ln)}</tspan>')
        out.append('</text>')
        self.add(layer, ''.join(out))

    def tostring(self):
        order = ('bg', 'panel', 'beam', 'part', 'label', 'ui')
        body = '\n'.join('\n'.join(self.layers[k]) for k in order)
        return (f'<?xml version="1.0" encoding="utf-8"?>\n'
                f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}" height="{self.h}" '
                f'viewBox="0 0 {self.w} {self.h}" version="1.1">\n'
                f'<defs>{"".join(self.defs)}</defs>\n{body}\n</svg>\n')


def esc(s):
    return (str(s).replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;'))


def gradients():
    return ['<linearGradient id="barrel" x1="0" y1="0" x2="0" y2="1">'
            '<stop offset="0" stop-color="#4a5159"/><stop offset=".45" stop-color="#cfd6dc"/>'
            '<stop offset="1" stop-color="#4a5159"/></linearGradient>',
            '<linearGradient id="fovg" x1="0" y1="0" x2="1" y2="0">'
            '<stop offset="0" stop-color="#7fa3bd"/><stop offset=".5" stop-color="#ffffff"/>'
            '<stop offset="1" stop-color="#7fa3bd"/></linearGradient>',
            '<linearGradient id="dmg" x1="0" y1="0" x2="1" y2="0">'
            '<stop offset="0" stop-color="#f3c6a0"/><stop offset="1" stop-color="#bcd6e8"/></linearGradient>']


# ---------------------------------------------------------------- glyphs (drawn around the origin, then placed)
def _g(svg, layer, x, y, ang, body, scale=1.0):
    svg.add(layer, f'<g transform="translate({x:.2f},{y:.2f}) rotate({ang:.2f}) scale({scale:.4f})">{body}</g>')


def mirror(svg, x, y, ang, size=2, dm=False, s=1.0):
    """Face in the local y direction, reflective side toward -x.  size = 1 or 2 inches."""
    h = (50.8 if size == 2 else 25.4) / 2
    th = 6 if size == 2 else 4
    mh = h * 1.22
    body = (f'<rect x="{-th - 11:.1f}" y="{-mh:.1f}" width="{11:.1f}" height="{2 * mh:.1f}" rx="2.5" fill="{MOUNT}" stroke="{GREY}" stroke-width=".8"/>'
            f'<rect x="{-th:.1f}" y="{-h:.1f}" width="{th:.1f}" height="{2 * h:.1f}" '
            f'fill="{"url(#dmg)" if dm else GLASS}" stroke="{GLASS_EDGE}" stroke-width="1"/>'
            f'<line x1="0" y1="{-h:.1f}" x2="0" y2="{h:.1f}" stroke="{"#c4682a" if dm else "#2b3a46"}" stroke-width="2.4"/>')
    _g(svg, 'part', x, y, ang, body, s)


def lens(svg, x, y, ang, size=2, s=1.0):
    """Biconvex achromat seen edge-on; optical axis along local x."""
    h = (50.8 if size == 2 else 25.4) / 2
    b = h * 0.30
    body = (f'<path d="M 0,{-h:.1f} Q {b:.1f},0 0,{h:.1f} Q {-b:.1f},0 0,{-h:.1f} Z" '
            f'fill="{GLASS}" stroke="{GLASS_EDGE}" stroke-width="1.2"/>'
            f'<path d="M 0,{-h:.1f} Q {b * .35:.1f},0 0,{h:.1f}" fill="none" stroke="{GLASS_EDGE}" stroke-width=".7" opacity=".7"/>'
            + ''.join(f'<rect x="-3.5" y="{yy:.1f}" width="7" height="8" fill="{MOUNT}" stroke="{GREY}" stroke-width=".7"/>'
                      for yy in (h - 1, -h - 7)))
    _g(svg, 'part', x, y, ang, body, s)


def filt(svg, x, y, ang, size=1, s=1.0):
    h = (50.8 if size == 2 else 25.4) / 2
    body = (f'<rect x="-2.2" y="{-h:.1f}" width="4.4" height="{2 * h:.1f}" fill="#d9524a" opacity=".55" stroke="#9b2f28" stroke-width="1"/>'
            + ''.join(f'<rect x="-3.5" y="{yy:.1f}" width="7" height="7" fill="{MOUNT}" stroke="{GREY}" stroke-width=".7"/>'
                      for yy in (h - 1, -h - 6)))
    _g(svg, 'part', x, y, ang, body, s)


def camera(svg, x, y, ang, model, s=1.0):
    """Sensor face at the origin, body extending along local +x."""
    if model == 'qcmos':
        L, W = 170, 104
        body = (f'<rect x="4" y="{-W / 2:.0f}" width="{L}" height="{W}" rx="5" fill="#8d969e" stroke="#4d565e" stroke-width="1.2"/>'
                + ''.join(f'<rect x="{30 + i * 13}" y="{-W / 2 - 9:.0f}" width="7" height="9" fill="#8d969e" stroke="#4d565e" stroke-width=".7"/>'
                          for i in range(8))
                + f'<rect x="-6" y="-26" width="10" height="52" fill="#39424a"/>'
                  f'<rect x="-7" y="-14" width="3" height="28" fill="#2a3138"/>')
    else:
        L, W = 54, 29
        body = (f'<rect x="4" y="{-W / 2:.0f}" width="{L}" height="{W}" rx="3" fill="#8d969e" stroke="#4d565e" stroke-width="1.2"/>'
                f'<rect x="-5" y="-11" width="9" height="22" fill="#39424a"/>'
                f'<rect x="-6" y="-6" width="2.5" height="12" fill="#2a3138"/>')
    _g(svg, 'part', x, y, ang, body, s)


def objective(svg, x, y, ang, s=1.0):
    body = ('<polygon points="0,-9 26,-17 62,-17 62,17 26,17 0,9" fill="url(#barrel)" stroke="#39424a" stroke-width="1.2"/>'
            '<rect x="58" y="-20" width="7" height="40" fill="#2f363d"/>'
            '<rect x="24" y="-19" width="4" height="38" fill="#2f363d"/>')
    _g(svg, 'part', x, y, ang, body, s)


def fov(svg, x, y, ang, s=1.0):
    body = '<rect x="-2.5" y="-18" width="5" height="36" fill="url(#fovg)" stroke="#39424a" stroke-width="1"/>'
    _g(svg, 'part', x, y, ang, body, s)


# ---------------------------------------------------------------- plan-view plumbing
def part_angle(p):
    """Rotation (deg) that puts the glyph's local +x along the beam, or along the face normal for mirrors."""
    if p['kind'] in ('mirror', 'dm'):
        nx, nz = p['dout'][0] - p['din'][0], p['dout'][1] - p['din'][1]
        return math.degrees(math.atan2(nz, nx))
    return math.degrees(math.atan2(p['dz'], p['dx']))


def draw_parts(svg, parts, T, s, skip=()):
    """T maps layout mm -> px; s is the glyph scale (px per mm)."""
    for p in parts:
        if p['kind'] in skip: continue
        X, Y = T(p['x'], p['z']); a = part_angle(p)
        k = p['kind']
        if k == 'mirror':     mirror(svg, X, Y, a, p.get('size', 2), False, s)
        elif k == 'dm':       mirror(svg, X, Y, a, p.get('size', 2), True, s)
        elif k == 'lens':     lens(svg, X, Y, a, p.get('size', 2), s)
        elif k == 'filter':   filt(svg, X, Y, a, p.get('size', 1), s)
        elif k == 'camera':   camera(svg, X, Y, a, p['model'], s)
        elif k == 'objective': objective(svg, X, Y, a, s)
        elif k == 'fov':      fov(svg, X, Y, a, s)


def draw_beams(svg, beams, T, width=2.4, arrows=True):
    for b in beams:
        c = COL[b['wl']]
        pts = [T(x, z) for x, z in b['pts']]
        d = 'M ' + ' L '.join(f'{x:.1f},{y:.1f}' for x, y in pts)
        svg.el('beam', 'path', d=d, fill='none', stroke=c, stroke_width=width, stroke_linejoin='round')
        if not arrows: continue
        for a, bb in zip(pts, pts[1:]):
            L = math.hypot(bb[0] - a[0], bb[1] - a[1])
            if L < 55: continue
            ux, uy = (bb[0] - a[0]) / L, (bb[1] - a[1]) / L
            mx, my = (a[0] + bb[0]) / 2, (a[1] + bb[1]) / 2
            P = [(mx + ux * 6, my + uy * 6), (mx - ux * 5 - uy * 5, my - uy * 5 + ux * 5),
                 (mx - ux * 5 + uy * 5, my - uy * 5 - ux * 5)]
            svg.el('beam', 'polygon', points=' '.join(f'{p_[0]:.1f},{p_[1]:.1f}' for p_ in P), fill=c)


def place_labels(items, w, h, iters=400):
    """items: list of dict(ax, ay, tx, ty, w, h).  Nudge (tx,ty) apart; anchors (ax,ay) stay put."""
    for _ in range(iters):
        moved = False
        for i in range(len(items)):
            for j in range(i + 1, len(items)):
                A, B = items[i], items[j]
                dx = B['tx'] - A['tx']; dy = B['ty'] - A['ty']
                ox = (A['w'] + B['w']) / 2 + 8 - abs(dx)
                oy = (A['h'] + B['h']) / 2 + 5 - abs(dy)
                if ox <= 0 or oy <= 0: continue
                moved = True
                if oy < ox:
                    sgn = 1 if dy >= 0 else -1
                    A['ty'] -= sgn * oy / 2; B['ty'] += sgn * oy / 2
                else:
                    sgn = 1 if dx >= 0 else -1
                    A['tx'] -= sgn * ox / 2; B['tx'] += sgn * ox / 2
        if not moved: break
    for it in items:
        it['tx'] = min(max(it['tx'], it['w'] / 2 + 6), w - it['w'] / 2 - 6)
        it['ty'] = min(max(it['ty'], it['h'] / 2 + 6), h - it['h'] / 2 - 6)
    return items


def label_box(svg, it, size=12.5):
    """Rounded label with a leader line back to the part."""
    x, y, w, h = it['tx'], it['ty'], it['w'], it['h']
    svg.el('label', 'line', x1=f"{x:.1f}", y1=f"{y:.1f}", x2=f"{it['ax']:.1f}", y2=f"{it['ay']:.1f}",
           stroke=GREY, stroke_width='1', opacity='.75')
    svg.el('label', 'circle', cx=f"{it['ax']:.1f}", cy=f"{it['ay']:.1f}", r='2', fill=GREY)
    svg.el('label', 'rect', x=f'{x - w / 2:.1f}', y=f'{y - h / 2:.1f}', width=f'{w:.1f}', height=f'{h:.1f}',
           rx='5', fill='#ffffff', stroke='#c6ccd2', stroke_width='1', opacity='.97')
    lines = it['lines']
    y0 = y - h / 2 + size * 1.05
    for i, ln in enumerate(lines):
        svg.text('label', x, y0 + i * size * 1.22, ln, size=size if i == 0 else size * .85,
                 fill=INK if i == 0 else GREY, weight='bold' if i == 0 else 'normal')


def measure(lines, size=12.5):
    w = max(len(l) for l in lines) * size * (0.56 if len(lines) == 1 else 0.54) + 16
    h = size * 1.22 * len(lines) + 9
    return w, h


def panel(svg, x, y, w, rows, title=None, size=12.5, pad=14):
    """A white info box.  rows: list of (text, style) with style in 'b' (bold), 'n', 'g' (grey), 'ok', 'warn'."""
    n = len(rows) + (1 if title else 0)
    h = pad * 2 + n * size * 1.5
    svg.el('panel', 'rect', x=f'{x:.1f}', y=f'{y:.1f}', width=f'{w:.1f}', height=f'{h:.1f}', rx='10',
           fill='#ffffff', stroke='#c6ccd2', stroke_width='1.2')
    yy = y + pad + size
    if title:
        svg.text('ui', x + pad, yy, title, size=size + 1.5, anchor='start', weight='bold')
        yy += size * 1.6
    C = {'b': INK, 'n': INK, 'g': GREY, 'ok': '#1d7a3a', 'warn': '#b4660a', 'bad': '#b3271e'}
    for t, st in rows:
        if t:
            svg.text('ui', x + pad, yy, t, size=size, anchor='start', fill=C.get(st, INK),
                     weight='bold' if st == 'b' else 'normal')
        yy += size * 1.5
    return h


def scalebar(svg, x, y, mm, px_per_mm, label=None):
    L = mm * px_per_mm
    svg.el('ui', 'line', x1=f'{x:.1f}', y1=f'{y:.1f}', x2=f'{x + L:.1f}', y2=f'{y:.1f}', stroke=INK, stroke_width='2')
    for xx in (x, x + L):
        svg.el('ui', 'line', x1=f'{xx:.1f}', y1=f'{y - 5:.1f}', x2=f'{xx:.1f}', y2=f'{y + 5:.1f}', stroke=INK, stroke_width='2')
    svg.text('ui', x + L / 2, y - 9, label or f'{mm:g} mm', size=12.5, fill=INK)
