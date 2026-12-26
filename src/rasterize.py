"""SVG -> PNG / PDF with headless Chrome (so the repo needs no Inkscape).
usage: python3 -I rasterize.py <in.svg> [png_scale]      writes <in>.png and <in>.pdf next to it
"""
import re, os, sys, subprocess, tempfile

CHROME = os.environ.get('CHROME', '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome')
FLAGS = ['--headless=new', '--disable-gpu', '--hide-scrollbars', '--no-first-run', '--no-default-browser-check']


def size_of(svg_text):
    w = re.search(r'\bwidth="([\d.]+)"', svg_text); h = re.search(r'\bheight="([\d.]+)"', svg_text)
    if not (w and h):
        vb = re.search(r'viewBox="[\d.\-]+ [\d.\-]+ ([\d.]+) ([\d.]+)"', svg_text)
        return float(vb.group(1)), float(vb.group(2))
    return float(w.group(1)), float(h.group(1))


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
    return r


def convert(svg_path, scale=2.0):
    text = open(svg_path).read()
    W, H = size_of(text)
    base = os.path.splitext(svg_path)[0]
    png, pdf = base + '.png', base + '.pdf'

    run([CHROME] + FLAGS + [f'--force-device-scale-factor={scale}', f'--window-size={int(W)},{int(H)}',
                            f'--screenshot={png}', 'file://' + os.path.abspath(svg_path)])

    html = (f'<!doctype html><html><head><meta charset="utf-8"><style>'
            f'@page{{size:{W / 96:.4f}in {H / 96:.4f}in;margin:0}}'
            f'html,body{{margin:0;padding:0;width:{W}px;height:{H}px;overflow:hidden}}'
            f'svg{{display:block}}</style></head><body>'
            + re.sub(r'<\?xml[^>]*\?>', '', text) + '</body></html>')
    with tempfile.NamedTemporaryFile('w', suffix='.html', delete=False, dir=os.path.dirname(os.path.abspath(svg_path))) as f:
        f.write(html); tmp = f.name
    try:
        run([CHROME] + FLAGS + ['--no-pdf-header-footer', f'--print-to-pdf={pdf}', 'file://' + tmp])
    finally:
        os.unlink(tmp)
    ok = [p for p in (png, pdf) if os.path.exists(p) and os.path.getsize(p) > 1000]
    print('rasterized %s -> %s' % (os.path.basename(svg_path), ', '.join(os.path.basename(p) for p in ok)))
    if len(ok) < 2:
        print('  WARNING: missing output(s)', file=sys.stderr); return False
    return True


if __name__ == '__main__':
    sys.exit(0 if convert(sys.argv[1], float(sys.argv[2]) if len(sys.argv) > 2 else 2.0) else 1)
