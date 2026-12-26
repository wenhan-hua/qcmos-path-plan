#!/bin/bash
# Rebuild everything, for every variant (or one):   ./build.sh [diagrams|envelope|html|renders|checks|all] [variant]
#   default target: diagrams + envelope + html + checks       variants: relay150-150, relay150-250 (default plan)
#   outputs go to variants/<variant>/{diagrams,3d}
# Needs: python3 (stdlib only) and Google Chrome (PNG/PDF rasterising and the 3D renders).  No Inkscape, no downloads.
#   NA=0.4 ./build.sh envelope       rebuild the beam-size check at another objective NA
#   QMIRROR=0 ./build.sh             the un-mirrored orientation (M1 turning toward +z)
set -e
cd "$(dirname "$0")"
what="${1:-default}"
VARIANTS="${2:-relay150-150 relay150-250}"
PY="python3 -I"

diagrams() {
  mkdir -p "$D"
  for v in default swapped; do
    $PY src/make_diagram.py "$PWD/src" "$D/beam_path_ports_$v.svg" $v
    $PY src/rasterize.py "$D/beam_path_ports_$v.svg" 2
  done
}
envelope() {
  mkdir -p "$D"
  for v in default swapped; do
    $PY src/make_envelope.py "$PWD/src" "$D/beam_envelope_$v.svg" $v ${NA:-0.55}
    $PY src/rasterize.py "$D/beam_envelope_$v.svg" 2
  done
}
html() { mkdir -p "$T"; $PY src/build_3d.py "$PWD/$T/layout3d_interactive.html"; }
renders() {
  mkdir -p "$T/renders"
  C="Imaging+path+%E2%80%93+3D+layout"
  Dd="qCMOS+on+T+port+%C2%B7+Basler+on+R+port+%C2%B7+$VAR"
  S="qCMOS+on+R+port+%C2%B7+Basler+on+T+port+%C2%B7+$VAR"
  H="$PWD/$T/layout3d_interactive.html"
  $PY src/shot.py "$H" "view=iso&variant=default&cap=$C&sub=$Dd"              "$T/renders/layout3d_default_iso.png"  1800 1190
  $PY src/shot.py "$H" "view=top&variant=default&cap=$C+%28top%29&sub=$Dd"    "$T/renders/layout3d_default_top.png"  1800 1190
  $PY src/shot.py "$H" "view=side&variant=default&labels=0&cap=$C+%28side%29&sub=$Dd" "$T/renders/layout3d_default_side.png" 1800 1190
  $PY src/shot.py "$H" "view=iso&variant=swapped&cap=$C&sub=$S"               "$T/renders/layout3d_swapped_iso.png"  1800 1190
  $PY src/shot.py "$H" "view=top&variant=swapped&cap=$C+%28top%29&sub=$S"     "$T/renders/layout3d_swapped_top.png"  1800 1190
}
checks() { $PY src/check_layout.py; }

for VAR in $VARIANTS; do
  export QVARIANT="$VAR"; D="variants/$VAR/diagrams"; T="variants/$VAR/3d"
  echo "== variant $VAR"
  case "$what" in
    diagrams) diagrams;; envelope) envelope;; html) html;; renders) renders;; checks) checks;;
    all) diagrams; envelope; html; renders; checks;;
    *) diagrams; envelope; html; checks;;
  esac
done
