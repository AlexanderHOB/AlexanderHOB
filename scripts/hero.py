"""Generate the GitHub profile hero as two SVGs (light and dark).

All text is converted to paths so the typography renders identically everywhere.
Usage: python -I hero.py <font.ttf> <out_dir>
"""
import sys
from functools import lru_cache

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

FONT_PATH, OUT_DIR = sys.argv[1], sys.argv[2]
W, H = 1200, 440

THEMES = {
    "light": dict(bg="#E7ECF1", frame="#D3DCE4", ink="#14212E", muted="#56677A",
                  edge="#B4C1CD", node="#F6F8FA", nodeStroke="#C3CFDA",
                  bronze="#A5622A", silver="#6F7D8B", gold="#B08A14"),
    "dark": dict(bg="#0F1B26", frame="#1E2E3D", ink="#E4EBF2", muted="#8EA0B2",
                 edge="#2C4051", node="#152534", nodeStroke="#2C4051",
                 bronze="#D18A4E", silver="#AEBAC6", gold="#E3BA3E"),
}


@lru_cache(maxsize=None)
def font(wght, opsz, wdth):
    return instantiateVariableFont(
        TTFont(FONT_PATH), {"wght": wght, "opsz": opsz, "wdth": wdth}, inplace=False
    )


def text_width(text, size, wght=400, opsz=14, wdth=100, tracking=0):
    f = font(wght, opsz, wdth)
    cmap, hmtx, upm = f.getBestCmap(), f["hmtx"], f["head"].unitsPerEm
    units = sum(hmtx[cmap[ord(c)]][0] + tracking for c in text)
    return units * size / upm


def text_path(text, x, y, size, fill, wght=400, opsz=14, wdth=100, tracking=0, anchor="start"):
    f = font(wght, opsz, wdth)
    cmap, glyphs, hmtx = f.getBestCmap(), f.getGlyphSet(), f["hmtx"]
    scale = size / f["head"].unitsPerEm
    if anchor == "middle":
        x -= text_width(text, size, wght, opsz, wdth, tracking) / 2
    pen = SVGPathPen(glyphs, ntos=lambda v: f"{v:.1f}".rstrip("0").rstrip("."))
    cursor = 0
    for ch in text:
        name = cmap[ord(ch)]
        glyphs[name].draw(TransformPen(pen, (scale, 0, 0, -scale, x + cursor * scale, y)))
        cursor += hmtx[name][0] + tracking
    return f'<path fill="{fill}" d="{pen.getCommands()}"/>'


# --- Lineage graph -----------------------------------------------------------
NODE_H = 34
NODES = {
    # id: (label, x, y_center, layer)
    "mariadb": ("MariaDB", 610, 140, None),
    "mongodb": ("MongoDB", 610, 220, None),
    "s3": ("S3", 610, 300, None),
    "airflow": ("Airflow", 754, 220, None),
    "bronze": ("Bronze", 898, 140, "bronze"),
    "silver": ("Silver", 898, 220, "silver"),
    "gold": ("Gold", 898, 300, "gold"),
    "superset": ("Superset", 1042, 260, None),
    "catalog": ("Catalog", 1042, 340, None),
}
NODE_W = 104
EDGES = [
    ("mariadb", "airflow", None), ("mongodb", "airflow", None), ("s3", "airflow", None),
    ("airflow", "bronze", "bronze"), ("bronze", "silver", "silver"),
    ("silver", "gold", "gold"), ("gold", "superset", "gold"), ("gold", "catalog", "gold"),
]


def edge_path(a, b):
    _, ax, ay, _ = NODES[a]
    _, bx, by, _ = NODES[b]
    if ax == bx:  # vertical step inside the medallion column: straight drop
        cx = ax + NODE_W / 2
        return f"M{cx},{ay + NODE_H / 2} L{cx},{by - NODE_H / 2}"
    sx, ex = ax + NODE_W, bx
    mid = (sx + ex) / 2
    return f"M{sx},{ay} C{mid},{ay} {mid},{by} {ex},{by}"


def node_svg(nid, t):
    label, x, yc, layer = NODES[nid]
    y = yc - NODE_H / 2
    parts = [f'<rect x="{x}" y="{y}" width="{NODE_W}" height="{NODE_H}" rx="9" '
             f'fill="{t["node"]}" stroke="{t[layer] if layer else t["nodeStroke"]}" '
             f'stroke-width="{1.6 if layer else 1}"/>']
    tx = x + 16
    if layer:
        parts.append(f'<circle cx="{x + 18}" cy="{yc}" r="5" fill="{t[layer]}"/>')
        tx = x + 32
    parts.append(text_path(label, tx, yc + 5.2, 15, t["ink"], wght=520, opsz=14))
    return "".join(parts)


def build(theme):
    t = THEMES[theme]
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" '
           f'viewBox="0 0 {W} {H}" role="img" aria-labelledby="title desc">',
           '<title id="title">Alexander Obispo, Data Engineer Lead at Bsale</title>',
           '<desc id="desc">A data lineage graph: MariaDB, MongoDB and S3 flow through '
           'Airflow into bronze, silver and gold layers, then to Superset and a data catalog.</desc>',
           '<style>@media (prefers-reduced-motion: reduce){.pulse{display:none}}</style>',
           f'<rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" rx="22" '
           f'fill="{t["bg"]}" stroke="{t["frame"]}"/>']

    # Text block
    out.append(text_path("Data Engineer Lead at Bsale, Peru", 64, 104, 21, t["muted"], wght=500, opsz=18))
    out.append(text_path("Alexander", 60, 196, 88, t["ink"], wght=740, opsz=96, wdth=82, tracking=-12))
    out.append(text_path("Obispo", 60, 282, 88, t["ink"], wght=740, opsz=96, wdth=82, tracking=-12))
    out.append(text_path("I turn production databases into", 64, 340, 22, t["ink"], wght=400, opsz=18))
    out.append(text_path("data people can trust.", 64, 370, 22, t["ink"], wght=400, opsz=18))

    # Edges, then pulses, then nodes on top
    for i, (a, b, layer) in enumerate(EDGES):
        out.append(f'<path id="e{i}" d="{edge_path(a, b)}" fill="none" '
                   f'stroke="{t["edge"]}" stroke-width="1.5"/>')
    for i, (a, b, layer) in enumerate(EDGES):
        color = t[layer] if layer else t["muted"]
        begin = round((i % 3) * 0.7 + (i // 3) * 0.9, 2)
        out.append(f'<circle class="pulse" r="3.6" fill="{color}" opacity="0">'
                   f'<animateMotion dur="2.4s" begin="{begin}s" repeatCount="indefinite">'
                   f'<mpath href="#e{i}"/></animateMotion>'
                   f'<animate attributeName="opacity" values="0;1;1;0" keyTimes="0;0.15;0.85;1" '
                   f'dur="2.4s" begin="{begin}s" repeatCount="indefinite"/></circle>')
    for nid in NODES:
        out.append(node_svg(nid, t))

    out.append("</svg>")
    return "".join(out)


for name in THEMES:
    with open(f"{OUT_DIR}/hero-{name}.svg", "w") as fh:
        fh.write(build(name))
print("ok")
