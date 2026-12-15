"""Generate the HK site icon (favicon / bookmark / home-screen icons).

    py tools/make_icons.py

Black rounded square, white geometric "HK" built from straight strokes (no font
dependency, so it looks identical everywhere). Writes into site/:
    favicon.ico (16/32/48), assets/icons/favicon.svg, apple-touch-icon.png (180),
    icon-192.png, icon-512.png, site.webmanifest
"""
from __future__ import annotations

import json
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site"
ICONS = SITE / "assets" / "icons"

# ---- geometry on a 64-unit grid --------------------------------------------
GRID = 64
RADIUS = 13           # corner radius of the black square
W = 7.0               # stroke width
TOP, BOT = 17, 47     # letter cap height band
BG, FG = "#000000", "#ffffff"

# Each stroke: (x1, y1, x2, y2). Diagonals extend past the band and are clipped to it.
STROKES = [
    (12.5, TOP, 12.5, BOT),     # H left stem
    (26.5, TOP, 26.5, BOT),     # H right stem
    (12.5, 32, 26.5, 32),       # H crossbar
    (36.5, TOP, 36.5, BOT),     # K stem
    (36.0, 37.5, 55.0, 12.5),   # K upper arm
    (42.5, 29.0, 56.5, 52.0),   # K lower leg
]


def stroke_polygon(x1, y1, x2, y2, w=W):
    import math
    dx, dy = x2 - x1, y2 - y1
    L = math.hypot(dx, dy)
    nx, ny = -dy / L * w / 2, dx / L * w / 2
    if dx == 0 or dy == 0:  # axis-aligned: extend horizontals by half-width so joins are square
        ex, ey = (dx / L * w / 2, dy / L * w / 2) if dy == 0 else (0, 0)
        x1, y1, x2, y2 = x1 - ex, y1 - ey, x2 + ex, y2 + ey
    return [(x1 + nx, y1 + ny), (x2 + nx, y2 + ny), (x2 - nx, y2 - ny), (x1 - nx, y1 - ny)]


# ---- SVG ---------------------------------------------------------------------
def make_svg() -> str:
    polys = "".join(
        f'<polygon points="{" ".join(f"{x:.2f},{y:.2f}" for x, y in stroke_polygon(*s))}"/>' for s in STROKES
    )
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {GRID} {GRID}">'
        f'<defs><clipPath id="band"><rect x="0" y="{TOP}" width="{GRID}" height="{BOT - TOP}"/></clipPath></defs>'
        f'<rect width="{GRID}" height="{GRID}" rx="{RADIUS}" fill="{BG}"/>'
        f'<g fill="{FG}" clip-path="url(#band)">{polys}</g></svg>\n'
    )


# ---- raster (16x supersampled, then downscaled) --------------------------------
def render(size: int, rounded: bool = True) -> Image.Image:
    S = 16
    big = GRID * S
    img = Image.new("RGBA", (big, big), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    if rounded:
        d.rounded_rectangle([0, 0, big - 1, big - 1], radius=RADIUS * S, fill=BG)
    else:  # iOS/Android apply their own mask; give them a full square
        d.rectangle([0, 0, big - 1, big - 1], fill=BG)
    letters = Image.new("L", (big, big), 0)
    ld = ImageDraw.Draw(letters)
    for s in STROKES:
        ld.polygon([(x * S, y * S) for x, y in stroke_polygon(*s)], fill=255)
    band = Image.new("L", (big, big), 0)
    ImageDraw.Draw(band).rectangle([0, TOP * S, big, BOT * S], fill=255)
    letters = Image.composite(letters, Image.new("L", (big, big), 0), band)
    img.paste(Image.new("RGBA", (big, big), FG), (0, 0), letters)
    return img.resize((size, size), Image.LANCZOS)


def main():
    ICONS.mkdir(parents=True, exist_ok=True)
    (ICONS / "favicon.svg").write_text(make_svg(), encoding="utf-8", newline="\n")
    render(48).save(SITE / "favicon.ico", sizes=[(16, 16), (32, 32), (48, 48)])
    render(180, rounded=False).save(ICONS / "apple-touch-icon.png")
    render(192).save(ICONS / "icon-192.png")
    render(512).save(ICONS / "icon-512.png")
    manifest = {
        "name": "Hayden Kuhn",
        "short_name": "HK",
        "icons": [
            {"src": "assets/icons/icon-192.png", "sizes": "192x192", "type": "image/png"},
            {"src": "assets/icons/icon-512.png", "sizes": "512x512", "type": "image/png"},
        ],
        "theme_color": "#000000",
        "background_color": "#ffffff",
        "display": "browser",
    }
    (SITE / "site.webmanifest").write_text(json.dumps(manifest, indent=1) + "\n", encoding="utf-8", newline="\n")
    # contact sheet for review (not deployed)
    sheet = Image.new("RGBA", (16 + 32 + 48 + 180 + 5 * 20, 200), (240, 240, 240, 255))
    x = 20
    for sz in (16, 32, 48, 180):
        sheet.paste(render(sz), (x, 10), render(sz))
        x += sz + 20
    return sheet


if __name__ == "__main__":
    import sys
    sheet = main()
    if len(sys.argv) > 1:
        sheet.save(sys.argv[1])
    print("icons written to", SITE)
