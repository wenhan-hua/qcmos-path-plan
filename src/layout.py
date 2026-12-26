"""To-scale table layout (mm) for the FoV -> objective -> relay -> DM -> {qCMOS, Basler} imaging path.
REV 2026-12-22 "DM in collimated space".

Top view: x to the right, z 'south' (down the page).  Beam height above the table is set in the 3D viewer.

Why this revision exists
------------------------
In the 2026-11-23 layout the dichroic sat 45 mm after L1, i.e. in the f/13.6 beam converging to the
intermediate image.  A 45-degree plane-parallel plate in a converging beam is NOT aberration free: it adds
astigmatism (and some coma/spherical) to the TRANSMITTED port.  For the real DMSP1000L substrate
(5 mm, UV fused silica) that is 1.36 mm of longitudinal astigmatism, 0.23 lambda RMS wavefront error and a
Strehl ratio of 0.13 at 852 nm -- i.e. the qCMOS, which sits on the transmitted port, loses its
diffraction-limited PSF.  See src/plate_aberration.py for the ray trace.
In a COLLIMATED beam a tilted plate is exactly aberration free (plane wave in, plane wave out), so the DM
now sits in the collimated space after the relay lens L2.  The reflected port never cared: reflection off
the front face of a flat is aberration free either way.

Architecture
------------
    FoV -> objective (EFL 10, NA 0.55; collimated, pupil = back aperture)
        -> M1 -> M2 -> L1            (tube lens; intermediate image f(L1) after L1, 15x)
        -> M3 -> M4 -> L2            (relay lens, L1 -> L2 = f(L1) + f(L2); re-collimates)
        -> COLLIMATED SPACE: DM (DMSP1000L, 45 deg) -- aberration free
             T 852 nm  -> line filters -> M5 -> M6 -> L3 -> qCMOS
             R 1030 nm ->                 M7 -> M8 -> L5 -> Basler
    Total magnification  M = (f_L1 / f_obj) * (f_last / f_L2) = 15 * f_last / f_L2.
    Every lens has two steering mirrors in front of it; the DM is never used as a steering element
    (its 1000 nm cut-on is only 30 nm from the 1030 nm line, so its angle must stay at 45 deg).

Aperture budget (why the arms are short)
----------------------------------------
In any collimated space the footprint radius is r(d) = a_c + theta_c * d, with a_c * theta_edge = f_obj * NA * h
fixed by the Lagrange invariant (0.275 mm*rad here) and d measured from the pupil image.  For NA 0.55 and a
1x1 mm field that means, at best, 1" optics within ~84 mm of a pupil, 2" 45-degree mirrors within ~168 mm and
2" lenses within ~336 mm.  The arms therefore straddle the pupil image instead of starting at it.
"""
import json, math, os

# ---- front end, identical in both variants (beam path, mm) -------------------------------------
OBJ_BACK = 70                                   # objective body spans x = 8 .. 70 mm (FoV at x = 0); back aperture = exit pupil
OBJ_TO_M1, M1_TO_M2, M2_TO_L1 = 55, 60, 55      # 55 + 60 + 55 = 170 mm of beam path from the back aperture to L1 (>= 150 required)
F_L1 = 150                                      # tube lens: 2" achromat, in hand

VARIANTS = {
    # ---------------------------------------------------------------------------------------------
    # In-hand build: nothing to buy.  Relay 150/150 -> collimated space is only 11 mm wide, so the
    # field walks off fast and the arms must stay short; the Basler's 1" last lens is the tight one.
    'relay150-150': dict(
        f_L2=150, L2_size=2,
        T=dict(f_last=100, last_size=2, label_last='L3  f=100 mm'),      # 2" achromat, in hand -> qCMOS at 10.0x
        R=dict(f_last=40,  last_size=1, label_last='L5  f=40 mm'),       # 1" achromat, in hand -> Basler at 4.0x
        MID=dict(L1_M3=90, JOG=130, M4_L2=80),                           # 90 + 130 + 80 = 300 = f_L1 + f_L2
        L2_DM=60,
        T_TAIL=dict(DM_F1=90, F1_F2=20, F2_M5=45, JOG=55, M6_L=80),
        R_TAIL=dict(DM_M7=60, JOG=55, M8_L=40),
        note='in-hand optics only'),
    # ---------------------------------------------------------------------------------------------
    # Recommended: buy one 2" f=250 (relay L2) and one 2" f=75 (Basler last lens).  The wider collimated
    # space (18.3 mm) halves the field walk-off, so every element has comfortable margin, the spare
    # 150 mm achromat becomes the qCMOS last lens (9x) and the full 1 mm field fits BOTH sensors.
    'relay150-250': dict(
        f_L2=250, L2_size=2,
        T=dict(f_last=150, last_size=2, label_last='L3  f=150 mm'),      # 2" achromat, in hand -> qCMOS at 9.0x
        R=dict(f_last=75,  last_size=2, label_last='L5  f=75 mm'),       # 2" achromat, to buy  -> Basler at 4.5x
        MID=dict(L1_M3=100, JOG=180, M4_L2=120),                         # 100 + 180 + 120 = 400 = f_L1 + f_L2
        L2_DM=110,
        T_TAIL=dict(DM_F1=80, F1_F2=25, F2_M5=55, JOG=70, M6_L=90),
        R_TAIL=dict(DM_M7=80, JOG=80, M8_L=80),
        note='buy 2" f=250 (L2) and 2" f=75 (L5)'),
}

MIRROR = os.environ.get('QMIRROR', '1') == '1'   # mirror the whole layout across the objective axis (M1 turns toward -z)
DEFAULT_VARIANT = 'relay150-250'
VARIANT = os.environ.get('QVARIANT', DEFAULT_VARIANT)
CUR = VARIANTS[VARIANT]
F_L2 = CUR['f_L2']
MAG = {k: 15.0 * CUR[k]['f_last'] / F_L2 for k in 'TR'}      # (f_L1/f_obj) * (f_last/f_L2)
assert sum(CUR['MID'].values()) == F_L1 + F_L2, (VARIANT, CUR['MID'])

RIGHT, DOWN, UP = (1, 0), (0, 1), (0, -1)


def build(swapped):
    """swapped=False: qCMOS on the transmitted port (852 nm, DMSP1000L).  True: the two cameras exchange ports."""
    parts, beams = [], []

    def add(kind, p, d, **kw):
        parts.append(dict(kind=kind, x=round(p[0], 2), z=round(p[1], 2), dx=d[0], dz=d[1], **kw))

    def step(p, h, d):
        return (p[0] + h[0] * d, p[1] + h[1] * d)

    # ---- common path: FoV -> objective -> M1 -> M2 -> L1 -> M3 -> M4 -> L2 -> DM -----------------
    M = CUR['MID']
    FOV = (0, 0)
    add('fov', FOV, RIGHT, label='FoV 1×1 mm')
    add('objective', (8, 0), RIGHT, label='Static objective EFL 10 mm', length=62)
    M1 = (OBJ_BACK + OBJ_TO_M1, 0);           add('mirror', M1, RIGHT, din=RIGHT, dout=DOWN, size=2, label='M1 2″')
    M2 = step(M1, DOWN, M1_TO_M2);            add('mirror', M2, RIGHT, din=DOWN, dout=RIGHT, size=2, label='M2 2″')
    L1 = step(M2, RIGHT, M2_TO_L1);           add('lens', L1, RIGHT, size=2, f=F_L1, label='L1  f=150 mm')
    M3 = step(L1, RIGHT, M['L1_M3']);         add('mirror', M3, RIGHT, din=RIGHT, dout=DOWN, size=2, label='M3 2″')
    M4 = step(M3, DOWN, M['JOG']);            add('mirror', M4, RIGHT, din=DOWN, dout=RIGHT, size=2, label='M4 2″')
    L2 = step(M4, RIGHT, M['M4_L2']);         add('lens', L2, RIGHT, size=2, f=F_L2, label='L2  f=%g mm' % F_L2)
    DM = step(L2, RIGHT, CUR['L2_DM'])
    add('dm', DM, RIGHT, din=RIGHT, dout=DOWN, size=2,
        label=('Longpass DM 2″ (hypothetical)' if swapped else 'DMSP1000L 2″'),
        kindDM='longpass' if swapped else 'shortpass')
    common = [FOV, M1, M2, M3, M4, DM]

    # ---- the two arms, described in a local frame (u along the port heading, v to the left of it) --
    def arm_T(cfg):
        """qCMOS-style arm: DM -> 2 line filters -> M5 -> M6 (jog) -> last lens -> camera."""
        t = CUR['T_TAIL']
        u_f1 = t['DM_F1']; u_f2 = u_f1 + t['F1_F2']; u_m5 = u_f2 + t['F2_M5']
        v_m6 = -t['JOG']; u_l = u_m5 + t['M6_L']
        return [('filter', u_f1, 0, 1, '852 nm line filter'), ('filter', u_f2, 0, 1, '852 nm line filter'),
                ('mirror', u_m5, 0, RIGHT, UP, 2, 'M5 2″'), ('mirror', u_m5, v_m6, UP, RIGHT, 2, 'M6 2″'),
                ('lens', u_l, v_m6, cfg['last_size'], cfg['f_last'], cfg['label_last']),
                ('camera', u_l + cfg['f_last'], v_m6, cfg['cam'], cfg['cam_label'])]

    def arm_R(cfg):
        """Basler-style arm: DM -> M7 -> M8 (jog) -> last lens -> camera.  Both arms jog toward local -v,
        so the two ports always fan apart -- which port carries which camera does not change the geometry."""
        t = CUR['R_TAIL']
        u_m7 = t['DM_M7']; v_m8 = -t['JOG']; u_l = u_m7 + t['M8_L']
        return [('mirror', u_m7, 0, RIGHT, UP, 2, 'M7 2″'), ('mirror', u_m7, v_m8, UP, RIGHT, 2, 'M8 2″'),
                ('lens', u_l, v_m8, cfg['last_size'], cfg['f_last'], cfg['label_last']),
                ('camera', u_l + cfg['f_last'], v_m8, cfg['cam'], cfg['cam_label'])]

    QC = dict(cam='qcmos', cam_label='qCMOS C15550-22UP')
    BA = dict(cam='basler', cam_label='Basler acA4029-29um')

    def chain(spec, heading, tag):
        h = heading; l = (-h[1], h[0])
        G = lambda u, v: (DM[0] + u * h[0] + v * l[0], DM[1] + u * h[1] + v * l[1])
        Dd = lambda d: (d[0] * h[0] + d[1] * l[0], d[0] * h[1] + d[1] * l[1])
        pts = [DM]
        for e in spec:
            k = e[0]; p = G(e[1], e[2])
            if k == 'mirror':
                add('mirror', p, h, din=Dd(e[3]), dout=Dd(e[4]), size=e[5], label=e[6], chain=tag); pts.append(p)
            elif k == 'lens':   add('lens', p, h, size=e[3], f=e[4], label=e[5], chain=tag)
            elif k == 'filter': add('filter', p, h, size=e[3], label=e[4], chain=tag)
            elif k == 'camera': add('camera', p, h, model=e[3], label=e[4], chain=tag); pts.append(p)
        return pts

    # T port keeps the DM heading (+x); R port leaves at 90 degrees (+z).
    cT, cR = ('R', 'T') if swapped else ('T', 'R')          # which config feeds which port
    camT, camR = (BA, QC) if swapped else (QC, BA)
    specT = (arm_R if swapped else arm_T)(dict(CUR[cT], **camT))
    specR = (arm_T if swapped else arm_R)(dict(CUR[cR], **camR))
    pt = chain(specT, RIGHT, 'T')
    pr = chain(specR, DOWN, 'R')
    beams.append(dict(pts=common, wl='both'))
    beams.append(dict(pts=pt, wl=1030 if swapped else 852))
    beams.append(dict(pts=pr, wl=852 if swapped else 1030))

    if MIRROR:                                  # mirror across the objective axis: z -> -z (positions and directions)
        for p in parts:
            p['z'] = -p['z'] + 0.0; p['dz'] = -p['dz'] + 0.0
            for k in ('din', 'dout'):
                if k in p: p[k] = (p[k][0], -p[k][1] + 0.0)
        for b in beams: b['pts'] = [(x, -z + 0.0) for x, z in b['pts']]

    xs = [p['x'] for p in parts]; zs = [p['z'] for p in parts]
    ext = dict(minx=min(xs), maxx=max(xs) + 160, minz=min(zs), maxz=max(zs) + 160)
    return dict(parts=parts, beams=beams, ext=ext, swapped=swapped, variant=VARIANT)


if __name__ == '__main__':
    import sys
    out = dict(default=build(False), swapped=build(True))
    if len(sys.argv) > 1: json.dump(out, open(sys.argv[1], 'w'))
    print(VARIANT, 'magnification T=%.1fx R=%.1fx' % (MAG['T'], MAG['R']))
    for k, v in out.items(): print(k, v['ext'])
