"""Build site/learn/world-map.js: projected SVG paths for every country (run once; output is committed).

Input:  data/raw/geo/countries-50m.json  (world-atlas v2 TopoJSON, Natural Earth 1:50m, public domain)
Output: site/learn/world-map.js           window.WORLD_MAP = {w, h, k, ox, oy, countries: [{id, n, d, box}]}

Projection: Natural Earth I. The same formula (with k, ox, oy) is in wine-atlas.js to place region pins.
"""
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "data/raw/geo/countries-50m.json"
OUT = ROOT / "site/learn/world-map.js"
W = 1000.0
LAT_MIN = -58.0          # crop Antarctica / Southern Ocean
SKIP = {"010"}           # Antarctica
MIN_STEP = 0.3           # drop points closer than this (px at 1000 wide) to the last kept point


def ne1(lon, lat):
    lam, phi = math.radians(lon), math.radians(lat)
    p2 = phi * phi
    p4 = p2 * p2
    x = lam * (0.8707 - 0.131979 * p2 + p4 * (-0.013791 + p4 * (0.003971 * p2 - 0.001529 * p4)))
    y = phi * (1.007226 + p2 * (0.015085 + p4 * (-0.044475 + 0.028874 * p2 - 0.005916 * p4)))
    return x, y


def split_dateline(pts):
    """A ring that wraps across the date line jumps from one map edge to the other. Cut it at each jump and
    rejoin the pieces on each side into their own ring, so no fill or stroke crosses the whole map."""
    segs, cur = [], [pts[0]]
    for a, b in zip(pts, pts[1:]):
        if abs(b[0] - a[0]) > W / 2:
            segs.append(cur)
            cur = []
        cur.append(b)
    segs.append(cur)
    if len(segs) == 1:
        return [pts]

    def west(s):
        return sum(q[0] for q in s) / len(s) < W / 2

    if west(segs[0]) == west(segs[-1]):      # the ring started mid-piece: the last piece continues the first
        segs[0] = segs.pop() + segs[0]
    sides = ([q for s in segs if west(s) for q in s], [q for s in segs if not west(s) for q in s])
    return [r for r in sides if len(r) >= 3]


def frame_box(best, rings):
    """Main landmass plus sizeable islands right next to it (NZ North Island, Sicily, Tasmania, Hokkaido),
    but not far-off territories (Alaska, Hawaii, French Guiana, the Azores)."""
    area0, b = best
    near = 0.06 * max(b[2] - b[0], b[3] - b[1])          # max gap between bounding boxes
    f = list(b)
    for area, r in rings:
        gap = max(r[0] - b[2], b[0] - r[2], r[1] - b[3], b[1] - r[3], 0)
        if area >= 0.02 * area0 and gap <= near:
            f = [min(f[0], r[0]), min(f[1], r[1]), max(f[2], r[2]), max(f[3], r[3])]
    return [round(v, 1) for v in f]


def simplify(pts):
    kept = [pts[0]]
    for p in pts[1:]:
        if math.hypot(p[0] - kept[-1][0], p[1] - kept[-1][1]) >= MIN_STEP:
            kept.append(p)
    return kept


def main():
    topo = json.loads(SRC.read_text(encoding="utf-8"))
    sx, sy = topo["transform"]["scale"]
    tx, ty = topo["transform"]["translate"]
    arcs = []
    for arc in topo["arcs"]:
        x = y = 0
        pts = []
        for dx, dy in arc:
            x += dx
            y += dy
            pts.append((x * sx + tx, y * sy + ty))
        arcs.append(pts)

    xmax, _ = ne1(180, 0)
    _, ytop = ne1(0, 84)
    _, ybot = ne1(0, LAT_MIN)
    k = W / (2 * xmax)
    ox, oy = W / 2, ytop * k
    H = round((ytop - ybot) * k, 1)

    def proj(lon, lat):
        x, y = ne1(lon, max(lat, LAT_MIN - 2))
        return ox + x * k, oy - y * k

    def ring_pts(ring):
        pts = []
        for i in ring:
            a = arcs[i] if i >= 0 else arcs[~i][::-1]
            pts.extend(a if not pts else a[1:])
        return pts

    countries = []
    for g in topo["objects"]["countries"]["geometries"]:
        cid = g.get("id")
        if cid in SKIP or g.get("type") not in ("Polygon", "MultiPolygon"):
            continue
        polys = g["arcs"] if g["type"] == "MultiPolygon" else [g["arcs"]]
        parts, best, rings = [], (0, None), []
        for poly in polys:
            for ri, ring in enumerate(poly):
                for piece in split_dateline([proj(lon, lat) for lon, lat in ring_pts(ring)]):
                    kept = simplify(piece)
                    if len(kept) < 3:
                        continue
                    parts.append("M" + "L".join(f"{x:.1f},{y:.1f}" for x, y in kept) + "Z")
                    if ri == 0:
                        xs, ys = [p[0] for p in kept], [p[1] for p in kept]
                        rb = [min(xs), min(ys), max(xs), max(ys)]
                        area = (rb[2] - rb[0]) * (rb[3] - rb[1])
                        rings.append((area, rb))
                        if area > best[0]:
                            best = (area, rb)
        if parts:
            countries.append({"id": cid or g["properties"]["name"], "n": g["properties"]["name"], "d": "".join(parts),
                              "box": [round(v, 1) for v in best[1]], "frame": frame_box(best, rings)})

    data = {"w": W, "h": H, "k": round(k, 6), "ox": ox, "oy": round(oy, 6), "latMin": LAT_MIN, "countries": countries}
    OUT.write_text("/* Generated by pipeline/tools/build_world_map.py from Natural Earth 1:50m (public domain). */\n"
                   "window.WORLD_MAP = " + json.dumps(data, separators=(",", ":")) + ";\n", encoding="utf-8")
    print(f"{len(countries)} countries, {OUT.stat().st_size / 1024:.0f} KB, {W:.0f}x{H}")


if __name__ == "__main__":
    main()
