"""Why the dichroic moved: exact 3-D ray trace of a 45-degree plane-parallel plate (the DM substrate).

A tilted plate in a CONVERGING beam adds astigmatism (plus coma and spherical) to the transmitted port.
In a COLLIMATED beam it is exactly aberration free: a plane wave goes in and a plane wave comes out,
displaced sideways but otherwise untouched, for any thickness, index and tilt.
Reflection off the front face is aberration free in both cases -- only the transmitted port is at risk,
and with the shortpass DMSP1000L that port is 852 nm, i.e. the qCMOS.

    python3 -I plate_aberration.py            # the comparison table
    python3 -I plate_aberration.py validate   # checks against cases with a known answer

Model: ideal spherical wave in, exact Snell's law in 3-D at both faces, best focus found numerically,
wavefront referenced to a sphere through the best-focus centroid.  Geometric optics; no coating model.
"""
import math, sys

# ---- DMSP1000L (Thorlabs Ø2" shortpass, 1000 nm cut-on).  CONFIRM the substrate against the datasheet:
# third-party catalogues give Ø50.8 x 5 mm; Thorlabs' shortpass line uses UV fused silica (n = 1.4525 at 852 nm).
T_PLATE, N_PLATE = 5.0, 1.4525
LAM = 852e-6                                   # mm; the transmitted port of the shortpass DM
F_OBJ, NA = 10.0, 0.55                         # static objective -> pupil radius a = 5.5 mm
A_PUPIL = F_OBJ * NA
F_L1 = 150.0                                   # old layout: DM sat 45 mm after L1, inside the f/13.6 cone
DM_AFTER_L1 = 45.0


def _n(v):
    m = math.sqrt(sum(c * c for c in v)); return tuple(c / m for c in v)
def _dot(a, b): return sum(x * y for x, y in zip(a, b))
def _sub(a, b): return tuple(x - y for x, y in zip(a, b))
def _add(a, b): return tuple(x + y for x, y in zip(a, b))
def _mul(a, s): return tuple(x * s for x in a)


def refract(d, nv, n1, n2):
    """Vector Snell's law.  d, nv unit vectors; nv is the surface normal (either orientation)."""
    c = -_dot(nv, d)
    if c < 0: nv = _mul(nv, -1); c = -_dot(nv, d)
    r = n1 / n2; k = 1 - r * r * (1 - c * c)
    if k < 0: raise ValueError('total internal reflection')
    return _n(_add(_mul(d, r), _mul(nv, r * c - math.sqrt(k))))


def hit(p, d, p0, nv):
    t = _dot(_sub(p0, p), nv) / _dot(d, nv); return _add(p, _mul(d, t)), t


def pupil_points(a, nrings=16, nspokes=32):
    pts = [(0.0, 0.0)]
    for i in range(1, nrings + 1):
        rr = a * math.sqrt(i / nrings)                      # equal-area rings
        for j in range(nspokes):
            ph = 2 * math.pi * j / nspokes + (i % 2) * math.pi / nspokes
            pts.append((rr * math.cos(ph), rr * math.sin(ph)))
    return pts


def trace(a_start, D, t, n, tilt, z_plate, field_deg=0.0):
    """Rays start on a disk of radius a_start at z=0 and converge to (0,0,D) -- or run parallel if D is None,
    tilted by field_deg in the plane of incidence.  The plate's front face is at z=z_plate, normal tilted
    by `tilt` about x, thickness t along that normal.  Returns (exit point, exit direction, OPL, pupil xy)."""
    th = math.radians(tilt); nf = (0.0, -math.sin(th), -math.cos(th))
    P0f = (0.0, 0.0, z_plate); P0b = _add(P0f, _mul(_mul(nf, -1), t))
    fa = math.radians(field_deg); d_par = _n((0.0, math.sin(fa), math.cos(fa)))
    out = []
    for (x0, y0) in pupil_points(a_start):
        p = (x0, y0, 0.0)
        if D:
            d = _n((-x0, -y0, D)); opl = -math.dist(p, (0.0, 0.0, D))     # reference: perfect converging sphere
        else:
            d = d_par; opl = _dot(p, d)                                   # reference: plane normal to the bundle
        q, t1 = hit(p, d, P0f, nf); opl += t1
        d2 = refract(d, nf, 1.0, n)
        q2, t2 = hit(q, d2, P0b, nf); opl += n * t2
        d3 = refract(d2, nf, n, 1.0)
        out.append((q2, d3, opl, (x0, y0)))
    return out


def spot(rays, zc):
    P = [(q[0] + d[0] * (zc - q[2]) / d[2], q[1] + d[1] * (zc - q[2]) / d[2]) for (q, d, o, p0) in rays]
    cx = sum(p[0] for p in P) / len(P); cy = sum(p[1] for p in P) / len(P)
    return math.sqrt(sum((p[0] - cx) ** 2 + (p[1] - cy) ** 2 for p in P) / len(P)), cx, cy


def _golden(f, z0, span, it=300):
    lo, hi = z0 - span, z0 + span
    for _ in range(it):
        m1 = lo + (hi - lo) / 3; m2 = hi - (hi - lo) / 3
        if f(m1) < f(m2): hi = m2
        else: lo = m1
    return (lo + hi) / 2


def line_focus(rays, z0, which, span=40.0):
    """Best focus of the tangential (which=1, the plane of incidence) or sagittal (which=0) fan."""
    sel = [r for r in rays if abs(r[3][1 - which]) < 1e-9]
    def w(zc):
        v = [q[which] + d[which] * (zc - q[2]) / d[2] for (q, d, o, p0) in sel]
        m = sum(v) / len(v); return math.sqrt(sum((x - m) ** 2 for x in v) / len(v))
    return _golden(w, z0, span)


def wavefront(rays, zc, cx, cy, lam):
    C = (cx, cy, zc); v = [o + math.dist(q, C) for (q, d, o, p0) in rays]
    m = sum(v) / len(v)
    return math.sqrt(sum((x - m) ** 2 for x in v) / len(v)) / lam, (max(v) - min(v)) / lam


def converging(t=T_PLATE, n=N_PLATE, tilt=45.0, lam=LAM, a=A_PUPIL, f=F_L1, z_plate=DM_AFTER_L1):
    rays = trace(a, f, t, n, tilt, z_plate)
    z0 = f + t * (1 - 1 / n)
    zb = _golden(lambda z: spot(rays, z)[0], z0, 40)
    zt, zs = line_focus(rays, z0, 1), line_focus(rays, z0, 0)
    rms, cx, cy = spot(rays, zb); wr, wp = wavefront(rays, zb, cx, cy, lam)
    u = a * (1 - z_plate / f) / (f - z_plate)
    return dict(fno=1 / (2 * u), beam=2 * a * (1 - z_plate / f), ast=zt - zs, rms_um=rms * 1000,
                airy_um=1.22 * lam * 1000 / (2 * u), wrms=wr, wpv=wp, strehl=math.exp(-(2 * math.pi * wr) ** 2))


def collimated(t=T_PLATE, n=N_PLATE, tilt=45.0, lam=LAM, a=A_PUPIL, field_deg=0.0):
    rays = trace(a, None, t, n, tilt, 0.0, field_deg)
    d0 = rays[0][1]
    ang = max(math.degrees(math.acos(min(1.0, _dot(d0, r[1])))) for r in rays)
    v = [o + _dot(_sub((0, 0, 500.0), q), d0) for (q, d, o, p0) in rays]
    m = sum(v) / len(v)
    return dict(ang_spread_deg=ang, wrms=math.sqrt(sum((x - m) ** 2 for x in v) / len(v)) / lam)


def validate():
    print('validation (each case has an exact known answer)')
    r = trace(A_PUPIL, F_L1, T_PLATE, 1.0, 45.0, DM_AFTER_L1)          # index 1 = no plate at all
    z = _golden(lambda z: spot(r, z)[0], F_L1, 40); s, cx, cy = spot(r, z)
    print(f"  n = 1 (no plate)        focus {z:.6f} mm (exact {F_L1})   RMS spot {s * 1e6:.3f} nm   "
          f"wavefront {wavefront(r, z, cx, cy, LAM)[0]:.2e} lambda")
    r = trace(A_PUPIL, F_L1, T_PLATE, N_PLATE, 0.0, DM_AFTER_L1)       # untilted plate: focus shift only
    z = _golden(lambda z: spot(r, z)[0], F_L1 + 1, 40)
    zt, zs = line_focus(r, F_L1 + 1, 1), line_focus(r, F_L1 + 1, 0)
    print(f"  tilt = 0                focus shift {z - F_L1:.4f} mm (exact t(1-1/n) = {T_PLATE * (1 - 1 / N_PLATE):.4f})"
          f"   astigmatism {zt - zs:.1e} mm (exact 0)")
    print('  astigmatism is third order, so it must not depend on the cone angle:')
    for frac in (0.05, 0.25, 1.0):
        r = trace(A_PUPIL * frac, F_L1, T_PLATE, N_PLATE, 45.0, DM_AFTER_L1)
        z0 = F_L1 + T_PLATE * (1 - 1 / N_PLATE)
        print(f"     cone x{frac:<5g}  T-S = {line_focus(r, z0, 1) - line_focus(r, z0, 0):+.4f} mm")


if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == 'validate':
        validate(); sys.exit()
    print(f"DM substrate: t = {T_PLATE} mm, n = {N_PLATE} (UV fused silica @ {LAM * 1e6:.0f} nm), 45 degrees\n")
    print('[A]  OLD layout: DM in the beam converging to the intermediate image (45 mm after L1, f = 150)')
    c = converging()
    print(f"     beam at the DM {c['beam']:.1f} mm, f/{c['fno']:.1f}")
    print(f"     longitudinal astigmatism (tangential - sagittal) = {c['ast']:+.3f} mm")
    print(f"     RMS spot radius at best focus = {c['rms_um']:.2f} um   (Airy radius {c['airy_um']:.2f} um)")
    print(f"     wavefront RMS = {c['wrms']:.3f} lambda, P-V = {c['wpv']:.3f} lambda   ->  Strehl = {c['strehl']:.3f}"
          f"   [diffraction limit: RMS <= 0.071]")
    print(f"     that blur, referred to the qCMOS at 4x, is {c['rms_um'] * 4 / 15:.2f} um RMS radius"
          f" = {c['rms_um'] * 4 / 15 / 4.6:.2f} px, on top of a 4.0 um image of the 1 um waist")
    print('\n     thickness sensitivity (astigmatism is linear in t):')
    for t in (1.1, 2.0, 3.2, 5.0):
        cc = converging(t=t)
        print(f"       t = {t:4.1f} mm  ->  astigmatism {cc['ast']:+.3f} mm, wavefront RMS {cc['wrms']:.3f} lambda,"
              f" Strehl {cc['strehl']:.3f}")
    print('\n[B]  NEW layout: DM in the collimated space after the relay lens L2')
    for fd in (0.0, 2.86):
        k = collimated(field_deg=fd)
        print(f"     field {fd:+.2f} deg : exit rays spread by {k['ang_spread_deg']:.1e} deg,"
              f" wavefront RMS {k['wrms']:.1e} lambda   ->  aberration free")
    print('     (+-2.86 deg is the +-0.5 mm edge of the 1 mm field through the EFL 10 mm objective)')
    print('\n     Reflection is aberration free either way: it happens at the front face, and a flat mirror')
    print('     does not care whether the beam converges.  Only the TRANSMITTED port (852 nm, qCMOS) was hurt.')
