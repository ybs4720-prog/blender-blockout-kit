"""Combine review renders into one labelled sheet (default 2 columns).

    python tools/contact_sheet.py render_front.png render_side.png render_top.png render_diag.png -o review_4view.png
    python tools/contact_sheet.py turnaround.png render_front.png -o compare.png --height 800

One image is easier to review (and to send to a reviewer or a vision model) than four.
Needs Pillow.
"""
import argparse, os
from PIL import Image, ImageDraw


def sheet(paths, out, cols=2, height=700, label=True):
    tiles = []
    for p in paths:
        im = Image.open(p).convert("RGB")
        im = im.resize((max(1, round(im.width * height / im.height)), height))
        if label:
            d = ImageDraw.Draw(im)
            name = os.path.splitext(os.path.basename(p))[0]
            box = d.textbbox((8, 6), name)
            d.rectangle((box[0] - 4, box[1] - 3, box[2] + 4, box[3] + 3), fill=(0, 0, 0))
            d.text((8, 6), name, fill=(255, 255, 255))
        tiles.append(im)
    cols = min(cols, len(tiles))
    rows = [tiles[i:i + cols] for i in range(0, len(tiles), cols)]
    w = max(sum(t.width for t in r) for r in rows)
    canvas = Image.new("RGB", (w, height * len(rows)), (128, 128, 128))
    for y, r in enumerate(rows):
        x = 0
        for t in r:
            canvas.paste(t, (x, y * height))
            x += t.width
    canvas.save(out)
    return canvas.size


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("images", nargs="+")
    ap.add_argument("-o", "--out", default="review_sheet.png")
    ap.add_argument("--cols", type=int, default=2)
    ap.add_argument("--height", type=int, default=700, help="tile height in pixels")
    ap.add_argument("--no-label", action="store_true")
    a = ap.parse_args()
    w, h = sheet(a.images, a.out, a.cols, a.height, not a.no_label)
    print(f"wrote {a.out} ({w}x{h}, {len(a.images)} images)")


if __name__ == "__main__":
    main()
