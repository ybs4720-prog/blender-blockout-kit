"""Wrap a .glb in a single self-contained HTML viewer.

    python tools/make_viewer.py model.glb [viewer.html] [--title "My model"]

The GLB is embedded as base64, so the page also works when opened by double click
(browsers block loading a separate .glb over file://). The <model-viewer> web
component itself is loaded from a CDN, so the page needs internet the first time.
"""
import argparse, base64, html, os, sys

PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<script type="module" src="https://ajax.googleapis.com/ajax/libs/model-viewer/4.0.0/model-viewer.min.js"></script>
<style>
  html, body {{ margin: 0; height: 100%; background: #808080; font-family: system-ui, sans-serif; }}
  model-viewer {{ width: 100%; height: 100%; }}
  p {{ position: fixed; left: 12px; bottom: 8px; margin: 0; color: #fff; font-size: 13px; opacity: .8; }}
</style>
</head>
<body>
<model-viewer camera-controls auto-rotate shadow-intensity="0.6" alt="{title}"
  src="data:model/gltf-binary;base64,{data}"></model-viewer>
<p>{title} &middot; drag to rotate, scroll to zoom</p>
</body>
</html>
"""


def build(glb_path, out_path, title=None):
    with open(glb_path, "rb") as f:
        raw = f.read()
    if raw[:4] != b"glTF":
        raise ValueError(f"not a binary glTF file: {glb_path}")
    title = title or os.path.splitext(os.path.basename(glb_path))[0]
    page = PAGE.format(title=html.escape(title), data=base64.b64encode(raw).decode("ascii"))
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(page)
    return len(raw)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("glb")
    ap.add_argument("out", nargs="?")
    ap.add_argument("--title")
    a = ap.parse_args()
    out = a.out or os.path.join(os.path.dirname(os.path.abspath(a.glb)), "viewer.html")
    try:
        n = build(a.glb, out, a.title)
    except (OSError, ValueError) as e:
        print(f"ERROR: {e}")
        sys.exit(1)
    print(f"wrote {out} ({n // 1024} KB model embedded)")


if __name__ == "__main__":
    main()
