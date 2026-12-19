"""Check reference view images before using them as modelling or image-to-3D input.

    python tools/check_views.py <folder or image files> [--size 1024] [--min-fill 0.70] [--min-detail 6]

Per image:
  FAIL  not square, or shorter side < --size
  FAIL  subject too small: its bounding box covers < --min-fill of the image side
  FAIL  blurry: mean Laplacian inside the subject < --min-detail
        (typical when a small crop from a sheet was upscaled)
  WARN  background is not one flat colour (corner colours differ)
For a folder, also warns when front / back / left / right are not all present in the file names.

Exit code 1 if any image fails. Needs numpy and Pillow.

The default thresholds are rules of thumb from a handful of our own trials
(small, upscaled crops produced blobby results); tune them for your generator.
"""
import argparse, os, sys
import numpy as np
from PIL import Image

VIEWS = ("front", "back", "left", "right")
EXTS = (".png", ".jpg", ".jpeg", ".webp")


def check(path, min_fill=0.70, size=1024, min_detail=6.0):
    """Return (fill, detail, [(level, message), ...])."""
    im = Image.open(path).convert("RGB")
    w, h = im.size
    a = np.asarray(im).astype(int)
    corners = [a[2, 2], a[2, w - 3], a[h - 3, 2], a[h - 3, w - 3]]
    bg = np.median(np.array(corners), axis=0)
    spread = max(np.abs(c - bg).max() for c in corners)
    mask = np.abs(a - bg).max(axis=2) > 18          # pixels that differ from the background
    out = []
    if w != h:
        out.append(("FAIL", f"not square ({w}x{h})"))
    if min(w, h) < size:
        out.append(("FAIL", f"shorter side {min(w, h)} < {size}"))
    if spread >= 12:
        out.append(("WARN", f"background is not a flat colour (corner difference {spread:.0f})"))
    fill, detail = 0.0, 0.0
    if mask.any():
        ys, xs = np.where(mask)
        fill = max(ys.max() - ys.min() + 1, xs.max() - xs.min() + 1) / float(max(w, h))
        g = np.asarray(im.convert("L")).astype(float)
        lap = np.abs(g[1:-1, 1:-1] * 4 - g[:-2, 1:-1] - g[2:, 1:-1] - g[1:-1, :-2] - g[1:-1, 2:])
        inner = mask[1:-1, 1:-1]
        detail = float(lap[inner].mean()) if inner.any() else 0.0
        if detail < min_detail:
            out.append(("FAIL", f"blurry (detail {detail:.1f} < {min_detail}); redraw large instead of upscaling"))
    if fill < min_fill:
        out.append(("FAIL", f"subject fills {fill:.0%} < {min_fill:.0%}; crop tighter or redraw larger"))
    return fill, detail, out


def collect(paths):
    files = []
    for p in paths:
        if os.path.isdir(p):
            files += [os.path.join(p, f) for f in sorted(os.listdir(p)) if f.lower().endswith(EXTS)]
        else:
            files.append(p)
    return files


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("paths", nargs="+")
    ap.add_argument("--min-fill", type=float, default=0.70)
    ap.add_argument("--size", type=int, default=1024)
    ap.add_argument("--min-detail", type=float, default=6.0)
    o = ap.parse_args()
    files = collect(o.paths)
    if not files:
        print("ERROR: no images found")
        sys.exit(1)
    names = " ".join(os.path.basename(f).lower() for f in files)
    missing = [v for v in VIEWS if v not in names]
    if missing and any(os.path.isdir(p) for p in o.paths):
        print(f"WARN no file named: {', '.join(missing)} (front/back/left/right expected)")
    fails = 0
    for f in files:
        fill, detail, out = check(f, o.min_fill, o.size, o.min_detail)
        st = "FAIL" if any(k == "FAIL" for k, _ in out) else ("WARN" if out else "OK")
        fails += st == "FAIL"
        print(f"{st} {os.path.basename(f)} fill {fill:.0%} detail {detail:.1f}" + "".join(f"\n   - {k}: {m}" for k, m in out))
    print(f"== {len(files)} image(s), FAIL {fails}")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
