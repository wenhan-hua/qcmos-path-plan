# qCMOS path plan

Beam-path plan for imaging single atoms in optical tweezers (1 µm waist) onto a **Hamamatsu qCMOS (C15550-22UP)** and a **Basler acA4029-29um**, split by one dichroic mirror.
Contains 2D figures (to scale), a to-scale interactive 3D table layout, and the scripts that generate and check both.

**Current revision: 2026-12-22 — "DM in collimated space". This is a redesign, not a tweak: the whole layout after the objective changed.**

## What changed and why

The 2026-11-23 layout put the dichroic **45 mm after L1**, i.e. in the f/13.6 beam converging to the intermediate image. That is the one place a 45° plate must never go.

A tilted plane-parallel plate in a **converging** beam is not aberration free. It adds astigmatism (plus some coma and spherical) to whatever goes through it. For the real DMSP1000L substrate — Ø2″, 5 mm thick, UV fused silica, n = 1.4525 at 852 nm — an exact 3D ray trace of the old geometry gives:

| | old position (converging, f/13.6) | new position (collimated) |
|---|---|---|
| longitudinal astigmatism (tangential − sagittal) | **1.36 mm** | 0 |
| RMS spot radius at best focus | 18.2 µm (Airy radius 14.2 µm) | 0 |
| wavefront error | **0.23 λ RMS, 1.07 λ P–V** | < 10⁻⁸ λ |
| Strehl ratio at 852 nm | **0.13** | 1.000 |

The Maréchal criterion for "diffraction limited" is 0.071 λ RMS, so the old position missed it by more than 3×. Referred to the qCMOS at the old 4× magnification that is about 4.8 µm of RMS blur radius — roughly one pixel — smeared over a 4.0 µm image of the atom. The PSF was no longer diffraction limited, which is exactly the thing the NA 0.55 objective was bought for.

Three details worth keeping in mind:

- **Only the transmitted port was hurt.** Reflection happens at the front coated face, and a flat mirror does not care whether the beam converges. With the shortpass DMSP1000L the transmitted port is 852 nm — the qCMOS, the science camera. The 1030 nm Basler path was always fine.
- **It scales with substrate thickness**, linearly in the astigmatism: 1.1 mm → 0.050 λ RMS (just inside the limit), 3.2 mm → 0.147 λ, 5.0 mm → 0.229 λ. A thin 1″ dichroic would have been survivable; the 2″ one is not.
- **In a collimated beam the same plate is exactly aberration free** — a plane wave goes in, a plane wave comes out, displaced sideways but otherwise untouched, for any thickness, index, tilt and field angle. Tilting it only shifts the beam, it never aberrates it.

Reproduce all of the above with

```bash
python3 -I src/plate_aberration.py            # the comparison
python3 -I src/plate_aberration.py validate   # checks the tracer against cases with an exact answer
```

The validation confirms the tracer returns zero aberration at n = 1, reproduces the exact t(1 − 1/n) focus shift for an untilted plate, and gives an astigmatism independent of cone angle (as third-order astigmatism must be).

So the dichroic moved **behind the relay**, into the collimated space after L2. That is the only place in the system where (a) the beam is collimated, (b) both wavelengths are still together, and (c) there is room for a 2″ plate.

## The plan

```
FoV (1×1 mm) → static objective (EFL 10 mm, NA 0.55)   ── collimated, Ø11 mm, pupil = back aperture
   → M1 → M2 → L1 f=150 mm (2″)                        ── intermediate image f(L1) after L1, 15×
   → M3 → M4 → L2 (relay lens; L1 → L2 = f(L1) + f(L2))── re-collimated
   → DM  Thorlabs DMSP1000L (2″ shortpass, 1000 nm)     ── IN THE COLLIMATED SPACE
        T 852 nm:  → 852 nm line filters → M5 → M6 → L3 → qCMOS
        R 1030 nm: →                       M7 → M8 → L5 → Basler

   M = (f_L1 / f_obj) × (f_last / f_L2) = 15 × f_last / f_L2
```

Compared with the old plan this is also **one lens simpler**: there is a single shared relay instead of one relay per camera, so each arm needs only its last lens.

**Every lens has two steering mirrors in front of it** — M1/M2 before L1, M3/M4 before L2, M5/M6 before L3, M7/M8 before L5. The DM is deliberately *not* used as a steering element: its 1000 nm cut-on is only 30 nm from the 1030 nm line, so its angle has to stay at 45°.

Interference filters also want collimated light, so putting them in the collimated space after the DM (rather than near the last lens, as before) is a second, independent improvement.

## Variants

Only the relay lens L2 and the two last lenses differ. Pick with `QVARIANT=<variant>`; new ones are added in `src/layout.py` (`VARIANTS`).

| | `relay150-150` (in-hand) | `relay150-250` (**recommended**) |
|---|---|---|
| L1 / L2 | 150 / 150 mm (both in hand) | 150 / **250 mm (buy)** |
| last lens, qCMOS (T port) | 100 mm, 2″ (in hand) | 150 mm, 2″ (the spare achromat) |
| last lens, Basler (R port) | 40 mm, 1″ (in hand) | **75 mm, 2″ (buy)** |
| to buy | nothing | AC508-250 + AC508-075 (or equivalent) |
| collimated beam after L2 | Ø11.0 mm, field ±2.86° | Ø18.3 mm, field ±1.72° |
| qCMOS magnification | 10.0× — 1 µm waist → 10.0 µm = 2.17 px | 9.0× — 1 µm waist → 9.0 µm = 1.96 px |
| qCMOS field | 1 mm → 10.0 mm of a 10.6 mm sensor height (94 % — little room to misalign) | 1 mm → 9.0 mm of 10.6 mm |
| Basler magnification | 4.0× — 1 µm → 4.0 µm = 2.16 px | 4.5× — 1 µm → 4.5 µm = 2.43 px |
| Basler field | 1 mm → 4.0 mm of 5.6 mm: fits | 1 mm → 4.5 mm of 5.6 mm: fits |
| full 1×1 mm field through every optic | **almost**: tightest is L5 at ±0.70 mm vs the ±0.71 mm corners — the ±0.5 mm edge passes everywhere, the extreme corners of the square field clip by ~1 % | **yes**, with margin: tightest is M6 at ±0.80 mm |
| beam edge to the nearest foreign mount | 13.2 mm | 11.4 mm |
| table footprint (x × z, camera bodies included) | 920 × 407 mm | 1090 × 537 mm |
| trade | free, slightly cramped, no corner margin on the Basler arm | two lenses, 17 % longer table, comfortable margins everywhere |

Both variants fix the dichroic problem and both put the full 1 mm field on the Basler, which the old plan could not do (it overfilled the sensor height by 7 %). `relay150-250` is the recommendation: the wider collimated beam halves the field walk-off, which is what buys the margin.

### Sampling

Both variants sample the atom better than the old plan did. The diffraction-limited PSF at NA 0.55 and 852 nm has a FWHM of about 0.79 µm at the object, so:

| | old plan (4.0×) | `relay150-150` (10.0×) | `relay150-250` (9.0×) |
|---|---|---|---|
| qCMOS px per PSF FWHM (4.6 µm px) | 0.69 | 1.72 | 1.55 |

## Why the arms are short

In any collimated space the product (beam radius) × (field half-angle) is fixed by the Lagrange invariant, here f_obj · NA · h = 0.275 mm·rad for the ±0.5 mm field edge. The footprint therefore grows as r(d) = a + θ·d away from the pupil image, and no choice of beam size beats

| element | max distance from the pupil image |
|---|---|
| 1″ lens or filter | ≈ 84 mm |
| 2″ mirror at 45° | ≈ 168 mm |
| 2″ lens | ≈ 336 mm |

for NA 0.55 and a 1×1 mm field. That is a hard limit, not a property of this particular layout — it is why splitting in the objective's own infinity space (before L1) cannot work here: the back aperture, two steering mirrors, the DM, two more steering mirrors and a tube lens do not fit inside 168 mm. It is also why both arms **straddle** the pupil image (which sits ≈ 130 mm after L2 in `relay150-150` and ≈ 194 mm in `relay150-250`) rather than starting at it.

## Real spacings (beam path, mm; `src/layout.py`, verified by `src/check_layout.py`)

| segment | `relay150-150` | `relay150-250` | rule |
|---|---|---|---|
| objective back aperture → L1 (via M1, M2) | 170 | 170 | must be ≥ 150 |
| L1 → L2 (via M3, M4) | 300 | 400 | = f(L1) + f(L2) |
| L2 → DM | 55 | 110 | collimated; the DM only has to clear L2's mount |
| DM → last lens, T port (via filters, M5, M6) | 290 | 320 | collimated; set by the pupil budget above |
| DM → last lens, R port (via M7, M8) | 160 | 240 | collimated |
| last lens → sensor | 100 / 40 | 150 / 75 | = f of the last lens |

`check_layout.py` also confirms that each sensor sits exactly at its image plane (the marginal ray lands at zero height, and the magnifications come out at 10.0×/4.0× and 9.0×/4.5× as designed), and that nothing comes within 3 mm in plan view — for both port assignments of both variants.

The clearance test uses the **real beam envelope**, not its axis: at every point along every beam it compares the local footprint radius with the distance to each foreign mount. That matters here. An axis-only test passed an earlier version of `relay150-150` in which the T-arm beam edge actually ran 2.4 mm *inside* the M8 mount — the axis cleared it by 0.7 mm while the Ø25 mm beam did not. Both variants now keep at least 11 mm of air between the beam edge and the nearest mount that does not belong to that beam.

## Orientation on the table

The layout is mirrored across the objective axis so that **M1 turns toward −z** (the free side of the table); `QMIRROR=0` rebuilds the other handedness. Both camera arms fan away from each other at the DM, so swapping which camera sits on which port does not change the geometry.

## Figures

| Path | What |
|---|---|
| `variants/<variant>/diagrams/beam_path_ports_default.{svg,pdf,png}` | to-scale plan view, qCMOS on T, Basler on R, with the magnification and spacing panels |
| `variants/<variant>/diagrams/beam_path_ports_swapped.{svg,pdf,png}` | the same optics with the two cameras exchanged between the DM ports |
| `variants/<variant>/diagrams/beam_envelope_{default,swapped}.{svg,pdf,png}` | **to-scale beam width through every optic** plus the clear-aperture check, element by element |
| `variants/<variant>/3d/layout3d_interactive.html` | self-contained 3D viewer (open in a browser): orbit/zoom, flip T/R ports, iso/top/side, labels |
| `variants/<variant>/3d/renders/` | static PNG renders of the 3D layout |

The 2D figures are drawn directly from the to-scale model in `src/layout.py`, so a figure cannot disagree with the numbers.

## Open items

- Confirm the **DMSP1000L substrate** (thickness and material) against the Thorlabs datasheet. Third-party catalogues give Ø50.8 × 5 mm, UV fused silica; `src/plate_aberration.py` assumes that. It no longer matters for the design — a collimated beam does not care — but it is the number that justifies the move.
- Confirm the **objective's exit pupil position**. The aperture budget puts it at the rear of the body, 70 mm from the FoV. A pupil further back moves the pupil image after L2 and shifts the best place for the DM.
- **DMSP1000L at 1030 nm**: only 30 nm above the 1000 nm cut-on. Confirm the reflectance there from the Thorlabs curve. This is unchanged from the previous revision and is the main remaining risk to the Basler arm.
- The **ports-swapped** figures need a *longpass* DM, not the DMSP1000L. They are kept for layout comparison only.
- 3D camera bodies are approximate envelopes (qCMOS ≈ 100 × 100 × 160 mm, Basler 29 × 29 × 42 mm).
- `relay150-150` puts 10.0 mm of field on a 10.6 mm sensor height. That is tight for alignment; consider it a reason to prefer `relay150-250`.

## Rebuild

```bash
./build.sh            # both variants: 2D figures + 3D html + the spacing/collision check
./build.sh all        # also re-renders the 3D PNGs
./build.sh all relay150-250     # one variant
NA=0.4 ./build.sh envelope      # beam-size check at another objective NA
```

Requires **python3 (stdlib only)**, **Inkscape** and **Google Chrome**:

- Inkscape tidies each SVG and exports the PNG and a print-ready PDF with the text converted to paths, so the PDF prints identically on a machine without these fonts. `INKSCAPE=/path/to/inkscape` if it is not in `/Applications`.
- Chrome renders the 3D views to PNG, and also stands in for Inkscape if it is missing — then the PDFs keep embedded fonts instead of outlines, which is the only difference. `CHROME=/path/to/chrome` to override.

The downloaded ComponentLibrary glyph library is no longer needed: the figures are drawn by `src/draw.py`.

| script | what |
|---|---|
| `src/layout.py` | the to-scale model: every position, in mm. Edit this to change the layout. |
| `src/optics_trace.py` | paraxial (ABCD) trace through that model: beam size and field at every element |
| `src/check_layout.py` | spacings, focus, magnification, mount collisions |
| `src/plate_aberration.py` | the exact ray trace behind "the DM must sit in collimated light" |
| `src/make_diagram.py`, `src/make_envelope.py`, `src/draw.py` | the 2D figures (self-contained SVG) |
| `src/build_3d.py`, `src/template.html`, `src/shot.py` | the 3D viewer and its PNG renders |
| `src/rasterize.py` | SVG → PNG + print-ready PDF (Inkscape, falling back to headless Chrome) |

## History

`archive/` keeps the superseded revisions verbatim — figures, 3D models, scripts and their README:

- `archive/2026-11-23-dm-in-converging-beam/` — the previous plan (DM 45 mm after L1, one relay per camera, L4/L5 variants). Its generators need Inkscape and the ComponentLibrary glyphs, which this revision dropped.
- `archive/2026-11-20/` — the first diagrams.

## License

MIT (`LICENSE`), now covering the whole repository including the generated figures: the CC BY-NC ComponentLibrary glyphs were replaced by the self-contained drawing code in `src/draw.py`.
`src/vendor/` keeps three.js r147 and OrbitControls under their own MIT notice. The archived figures under `archive/` still embed ComponentLibrary glyphs by Alexander Franzen and stay **CC BY-NC 3.0** (<https://www.gwoptics.org/ComponentLibrary/>).

## Changelog

- **2026-12-22 — DM in collimated space (this revision).** Found that the dichroic sat in the converging beam, costing the transmitted 852 nm port 0.23 λ RMS of astigmatism (Strehl 0.13); verified with an exact ray trace (`src/plate_aberration.py`). Redesigned around a single shared relay with the DM in the collimated space behind it; added the Lagrange-invariant aperture budget that sets the arm lengths. New variants `relay150-150` and `relay150-250` replace `L4-100_L5-40` / `L4-250_L5-100`. Both now fit the full 1 mm field on the Basler and sample the atom better on the qCMOS. Figures redrawn from scratch without third-party glyphs, so the whole repo is MIT; Inkscape is now used only to export them (text-to-path PDFs), with headless Chrome as a fallback. Collision checking upgraded from the beam axis to the full beam envelope, which caught the T beam clipping M8's mount in `relay150-150`; that arm was retuned.
- **2026-11-23** and earlier: see `archive/2026-11-23-dm-in-converging-beam/README.md`.
