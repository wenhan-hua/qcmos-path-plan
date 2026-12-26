"""Spacing + collision check of the to-scale layout (plan view).  usage: python3 -I check_layout.py"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import layout, optics_trace as O

def rect(p):
    """(cx, cz, ax, az, half_len_along_axis_a, half_len_along_axis_b): oriented plan-view footprint of an element."""
    k = p['kind']; dx, dz = p['dx'], p['dz']; sz = p.get('size') or 1
    if k in ('mirror', 'dm'):
        nx, nz = p['dout'][0] - p['din'][0], p['dout'][1] - p['din'][1]; m = math.hypot(nx, nz)
        n = (nx / m, nz / m); t = (-n[1], n[0])           # face normal from the reflection geometry
        w, back = (78, 47) if sz == 2 else (43, 33)      # ring width, mount depth behind the face
        c = (p['x'] - n[0] * (back / 2 - 2), p['z'] - n[1] * (back / 2 - 2))
        return (c[0], c[1], n, t, back / 2, w / 2)
    t = (-dz, dx); n = (dx, dz)
    if k == 'lens':   a_, b_, off = (17, 66, 0) if sz == 2 else (12, 38, 0)
    elif k == 'filter': a_, b_, off = 12, 38, 0
    elif k == 'objective': a_, b_, off = 62, 34, 31
    elif k == 'camera':
        a_, b_, off = (187, 104, 66) if p['model'] == 'qcmos' else (62, 29, 4)
    else: return None
    if k in ('lens', 'filter'): off = 0
    return (p['x'] + n[0] * off, p['z'] + n[1] * off, n, t, a_ / 2, b_ / 2)

def corners(r):
    cx, cz, n, t, ha, hb = r
    return [(cx + n[0] * sa * ha + t[0] * sb * hb, cz + n[1] * sa * ha + t[1] * sb * hb) for sa, sb in ((1, 1), (1, -1), (-1, -1), (-1, 1))]

def overlap(r1, r2, margin=0.0):
    for r in (r1, r2):
        for ax in (r[2], r[3]):
            pr = lambda R: [c[0] * ax[0] + c[1] * ax[1] for c in corners(R)]
            a, b = pr(r1), pr(r2)
            if max(a) + margin < min(b) or max(b) + margin < min(a): return False
    return True

def clearance(r, x, z):
    """Signed distance from (x, z) to the oriented rectangle r; negative inside."""
    cx, cz, n, t, ha, hb = r
    du = abs((x - cx) * n[0] + (z - cz) * n[1]) - ha
    dv = abs((x - cx) * t[0] + (z - cz) * t[1]) - hb
    if du <= 0 and dv <= 0: return max(du, dv)
    return math.hypot(max(du, 0.0), max(dv, 0.0))


MARGIN = 3.0            # mm of air we insist on, both between mounts and between a beam and a foreign mount


def check(swapped, NA=None):
    """Mount-vs-mount overlap, and the real BEAM ENVELOPE (not just its axis) vs every foreign mount."""
    NA = O.DEFAULT_NA if NA is None else NA
    brs, res, L = O.branches(swapped, NA)
    P = [p for p in L['parts'] if rect(p)]
    R = {i: rect(p) for i, p in enumerate(P)}
    bad = []
    for i in R:
        for j in R:
            if j <= i: continue
            if overlap(R[i], R[j], margin=-MARGIN):
                bad.append(f"mounts closer than {MARGIN:g} mm: {P[i]['label']}  x  {P[j]['label']}")
    for name, rows in brs:
        pr = O.profile(rows)
        own = set()                                     # optics this beam legitimately goes through
        for i, p in enumerate(P):
            if any(math.hypot(p['x'] - x, p['z'] - z) < 1.0 for (x, z, _e, _c) in pr): own.add(i)
        for i, p in enumerate(P):
            if i in own or p['kind'] == 'fov': continue
            worst = min(((clearance(R[i], x, z) - rc), x, z) for (x, z, _e, rc) in pr)
            if worst[0] < MARGIN:
                bad.append(f"beam {name} passes {worst[0] + MARGIN:.1f} mm from the mount of {p['label']} "
                           f"(need the beam edge {MARGIN:g} mm clear)")
    return bad


def spacings(swapped):
    res, a, L = O.full(swapped, O.DEFAULT_NA)
    def s_of(rows, nm): return [r['s'] for r in rows if r['name'] == nm][0]
    out = {}
    c = res['common']; s_pupil = [r['s'] for r in c if r['kind'] == 'pupil'][0]
    out['back aperture -> L1 (beam path)'] = s_of(c, 'L1') - s_pupil
    out['L1 -> L2 (relay, = f(L1) + f(L2))'] = s_of(c, 'L2') - s_of(c, 'L1')
    out['L2 -> DM (collimated space)'] = s_of(c, 'DM') - s_of(c, 'L2')
    for br in 'TR':
        rows = res[br]; last = [r for r in rows if r['kind'] == 'lens'][-1]; sens = rows[-1]
        out[f"{br}: DM -> {last['name']} (last lens, collimated)"] = last['s'] - s_of(c, 'DM')
        out[f"{br}: {last['name']} -> sensor (f={last['f']:g})"] = sens['s'] - last['s']
        out[f"{br}: sensor focus  alpha / magnification"] = (round(sens['alpha'], 3), round(abs(sens['beta']), 2))
    return out, res

def summary_lines(swapped):
    """Text lines for the key-spacing box in the 2D schematic (computed from the layout, never typed by hand)."""
    sp, res = spacings(swapped)
    import layout as LY
    L = []
    L.append(f"obj back aperture → L1:  {sp['back aperture -> L1 (beam path)']:.0f}  (must be ≥ 150)")
    L.append(f"L1 → L2:  {sp['L1 -> L2 (relay, = f(L1) + f(L2))']:.0f}  (= 150 + {LY.F_L2:g})   ·   L2 → DM:  {sp['L2 -> DM (collimated space)']:.0f}  (collimated)")
    for br in 'TR':
        rows = res[br]; last = [r for r in rows if r['kind'] == 'lens'][-1]
        cam = 'qCMOS' if rows[-1].get('model') == 'qcmos' else 'Basler'
        dm = [r['s'] for r in res['common'] if r['name'] == 'DM'][0]
        L.append(f"{cam}:  DM → {last['name']} f={last['f']:g}: {last['s'] - dm:.0f}  (collimated)   ·   → sensor: {rows[-1]['s'] - last['s']:.0f}  ( = f)   ·   M = {abs(rows[-1]['beta']):.1f}×")
    lim = min((r for k in ('common', 'T', 'R') for r in res[k] if 'h_ok' in r), key=lambda r: r['h_ok'])
    if lim['h_ok'] >= O.H_CORNER: L.append(f"full 1×1 mm field passes all optics (NA {O.DEFAULT_NA:g}); tightest: {lim['name']} ±{lim['h_ok']:.2f} mm")
    else: L.append(f"field edge ±0.5 mm passes everywhere (NA {O.DEFAULT_NA:g}); {lim['name']}: corners marginal (±{lim['h_ok']:.2f} vs 0.71)")
    return L

if __name__ == '__main__':
    for sw in (False, True):
        print('\n== ' + ('swapped' if sw else 'default') + ' ==')
        sp, res = spacings(sw)
        for k, v in sp.items(): print(f"  {k:50s} {v if isinstance(v, tuple) else round(v, 1)}")
        lim = {c: min((r for r in res['common'] + res[c] if 'h_ok' in r), key=lambda r: r['h_ok']) for c in 'TR'}
        print('  limiting element for the 1x1 mm field:', {c: (r['name'], round(r['h_ok'], 2)) for c, r in lim.items()}, '(need >= 0.50 edge / 0.71 corner)')
        bad = check(sw)
        print('  clearances:', 'ok' if not bad else '')
        for b in bad: print('   -', b)
