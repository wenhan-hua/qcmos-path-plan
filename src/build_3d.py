import json, sys, subprocess, os
here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, here)
import layout
data = dict(default=layout.build(False), swapped=layout.build(True))
t = open(os.path.join(here, 'template.html')).read()
three = open(os.path.join(here, 'vendor/three.min.js')).read()
orbit = open(os.path.join(here, 'vendor/OrbitControls.js')).read()
assert '</script' not in three.lower() and '</script' not in orbit.lower()
c = layout.CUR
rev = (f"<b>Rev. 2026-12-22, variant {layout.VARIANT} ({c['note']}).</b> "
       "The dichroic now sits in the <b>collimated</b> space after the relay lens L2 — in the old layout it stood in the "
       "converging beam after L1, which cost the transmitted (852 nm, qCMOS) port 0.23&#955; RMS of astigmatism. "
       f"Back aperture &#8594; L1 = 170 mm; L1 &#8594; L2 = 150 + {c['f_L2']:g} mm. "
       f"T port: last lens {c['T']['f_last']:g} mm (M = {layout.MAG['T']:.1f}&#215;). "
       f"R port: last lens {c['R']['f_last']:g} mm (M = {layout.MAG['R']:.1f}&#215;). "
       "Beam-size check at NA 0.55: the full 1&#215;1 mm field clears every optic.")
t = t.replace('/*REVTEXT*/', rev)
t = t.replace('/*THREE*/', three).replace('/*ORBIT*/', orbit).replace('/*LAYOUTS*/', json.dumps(data))
open(sys.argv[1], 'w').write(t); print('wrote', sys.argv[1], len(t))
