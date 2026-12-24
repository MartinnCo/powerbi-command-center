"""Print the main colours of a screenshot, to start a Power BI theme from a sample dashboard.

Usage:  python tools/extract_palette.py sample.png --colors 8
Needs:  pip install pillow
Output: hex colour, share of the image, and a role hint (background / panel / accent / text).
"""
from __future__ import annotations

import argparse
import colorsys

from PIL import Image


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("image")
    ap.add_argument("--colors", type=int, default=8)
    args = ap.parse_args()

    im = Image.open(args.image).convert("RGB")
    im.thumbnail((400, 400))
    q = im.quantize(colors=args.colors, method=Image.Quantize.MEDIANCUT)
    palette = q.getpalette()[: args.colors * 3]
    counts = sorted(q.getcolors(), reverse=True)
    total = sum(c for c, _ in counts)

    print(f"{'hex':8}  {'share':>6}  role hint")
    for count, idx in counts:
        r, g, b = palette[idx * 3: idx * 3 + 3]
        h, l, s = colorsys.rgb_to_hls(r / 255, g / 255, b / 255)
        if count / total > 0.25:
            hint = "canvas background"
        elif l < 0.25 or l > 0.9 and s < 0.2:
            hint = "panel / surface"
        elif s > 0.45 and 0.3 < l < 0.75:
            hint = "accent / data colour"
        elif l > 0.6:
            hint = "text"
        else:
            hint = "border / muted"
        print(f"#{r:02X}{g:02X}{b:02X}  {count / total:6.1%}  {hint}")

    # Accent colours are small areas, so look at saturated pixels on their own
    pixels = im.get_flattened_data() if hasattr(im, "get_flattened_data") else im.getdata()
    vivid = [px for px in pixels
             if colorsys.rgb_to_hls(*(c / 255 for c in px))[2] > 0.45
             and 0.25 < colorsys.rgb_to_hls(*(c / 255 for c in px))[1] < 0.8]
    if vivid:
        acc = Image.new("RGB", (len(vivid), 1))
        acc.putdata(vivid)
        n = min(args.colors, len(set(vivid)))
        qa = acc.quantize(colors=n, method=Image.Quantize.MEDIANCUT)
        pal = qa.getpalette()[: n * 3]
        print("\nAccent / data colour candidates (saturated pixels only):")
        for count, idx in sorted(qa.getcolors(), reverse=True):
            r, g, b = pal[idx * 3: idx * 3 + 3]
            print(f"#{r:02X}{g:02X}{b:02X}  {count / len(vivid):6.1%}")


if __name__ == "__main__":
    main()
