"""SVG -> PNG + print-ready PDF.

Uses Inkscape when it is there (text converted to paths, so the PDF prints the same anywhere, and a
tidied SVG), and falls back to headless Chrome so the repo still builds on a machine without Inkscape.

usage: python3 -I rasterize.py <in.svg> [png_scale]      writes <in>.png and <in>.pdf next to it
       INKSCAPE=/path/to/inkscape   CHROME=/path/to/chrome   override the binaries
"""
import re, os, sys, subprocess, tempfile

INKSCAPE = os.environ.get('INKSCAPE', '/Applications/Inkscape.app/Contents/MacOS/inkscape')
CHROME = os.environ.get('CHROME', '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome')
CHROME_FLAGS = ['--headless=new', '--disable-gpu', '--hide-scrollbars', '--no-first-run', '--no-default-browser-check']


def have_inkscape():
    return os.path.exists(INKSCAPE) or bool(_which(INKSCAPE))


def _which(p):
    from shutil import which
    return which(os.path.basename(p))


def size_of(svg_text):
    w = re.search(r'\bwidth="([\d.]+)"', svg_text); h = re.search(r'\bheight="([\d.]+)"', svg_text)
    if not (w and h):
        vb = re.search(r'viewBox="[\d.\-]+ [\d.\-]+ ([\d.]+) ([\d.]+)"', svg_text)
        return float(vb.group(1)), float(vb.group(2))
    return float(w.group(1)), float(h.group(1))


def run(cmd, **kw):
    return subprocess.run(cmd, capture_output=True, text=True, timeout=600, **kw)


def via_inkscape(svg, png, pdf, W, scale):
    ink = INKSCAPE if os.path.exists(INKSCAPE) else _which(INKSCAPE)
    run([ink, '--vacuum-defs', f'--export-filename={svg}', svg])
    run([ink, '--export-type=png', f'--export-filename={png}', f'--export-width={int(round(W * scale))}',
         '--export-background=white', '--export-background-opacity=1', svg])
    run([ink, '--export-type=pdf', '--export-text-to-path', f'--export-filename={pdf}', svg])
    return 'inkscape'


def via_chrome(svg, png, pdf, W, H, scale):
    run([CHROME] + CHROME_FLAGS + [f'--force-device-scale-factor={scale}', f'--window-size={int(W)},{int(H)}',
                                   f'--screenshot={png}', 'file://' + os.path.abspath(svg)])
    text = open(svg).read()
    html = (f'<!doctype html><html><head><meta charset="utf-8"><style>'
            f'@page{{size:{W / 96:.4f}in {H / 96:.4f}in;margin:0}}'
            f'html,body{{margin:0;padding:0;width:{W}px;height:{H}px;overflow:hidden}}'
            f'svg{{display:block}}</style></head><body>'
            + re.sub(r'<\?xml[^>]*\?>', '', text) + '</body></html>')
    with tempfile.NamedTemporaryFile('w', suffix='.html', delete=False,
                                     dir=os.path.dirname(os.path.abspath(svg))) as f:
        f.write(html); tmp = f.name
    try:
        run([CHROME] + CHROME_FLAGS + ['--no-pdf-header-footer', f'--print-to-pdf={pdf}', 'file://' + tmp])
    finally:
        os.unlink(tmp)
    return 'chrome'


def convert(svg_path, scale=2.0):
    W, H = size_of(open(svg_path).read())
    base = os.path.splitext(svg_path)[0]
    png, pdf = base + '.png', base + '.pdf'
    for p in (png, pdf):
        if os.path.exists(p): os.unlink(p)
    how = via_inkscape(svg_path, png, pdf, W, scale) if have_inkscape() else via_chrome(svg_path, png, pdf, W, H, scale)
    missing = [p for p in (png, pdf) if not (os.path.exists(p) and os.path.getsize(p) > 1000)]
    if missing and how == 'inkscape':                      # one retry through the other backend
        how = via_chrome(svg_path, png, pdf, W, H, scale)
        missing = [p for p in (png, pdf) if not (os.path.exists(p) and os.path.getsize(p) > 1000)]
    print('rasterized %s via %s -> %s' % (os.path.basename(svg_path), how,
                                          ', '.join(os.path.basename(p) for p in (png, pdf) if p not in missing)))
    if missing:
        print('  ERROR: no output for ' + ', '.join(os.path.basename(p) for p in missing), file=sys.stderr)
    return not missing


if __name__ == '__main__':
    sys.exit(0 if convert(sys.argv[1], float(sys.argv[2]) if len(sys.argv) > 2 else 2.0) else 1)
