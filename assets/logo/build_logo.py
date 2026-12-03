#!/usr/bin/env python3
"""Build the Kabre Orthopaedic, Spine and Dental Centre vector logo and raster exports.

Colors are limited to navy/royal blue, white, and red (plus transparency, and a
very light blue only on the og:image background).
"""
from __future__ import annotations

import math
import os
import shutil
import subprocess
from pathlib import Path

from fontTools.misc.transform import Transform
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

# --- palette (only these in logo artwork) ---
NAVY = "#21335F"
RED = "#D61D1A"
WHITE = "#FFFFFF"
STAR = "#0E1D3A"
# og:image background only — a very light blue, still in-family
OG_BG = "#EEF4FB"

ROOT = Path("/workspace/kabre-dental-site")
OUT = ROOT / "assets" / "logo"
PUBLIC = ROOT / "public"
WORK = Path("/tmp/logo-work")
WORK.mkdir(parents=True, exist_ok=True)
OUT.mkdir(parents=True, exist_ok=True)

BODONI_SRC = Path(
    "/usr/share/fonts/truetype/sand-box/google/Bodoni Moda/BodoniModa-VariableFont_opsz,wght.ttf"
)
MONTSERRAT_SRC = Path(
    "/usr/share/fonts/truetype/sand-box/google/Montserrat/Montserrat-VariableFont_wght.ttf"
)

RING_TEXT = "KABRE ORTHOPAEDIC SPINE & DENTAL CENTRE"
CLINIC_NAME = "Kabre Orthopaedic, Spine and Dental Centre"
CLINIC_PLACE = "Pimpri-Chinchwad, Pune"


def instantiate_fonts() -> tuple[Path, Path]:
    bodoni_path = WORK / "BodoniModa-Bold.ttf"
    mont_path = WORK / "Montserrat-Bold.ttf"
    bod = TTFont(str(BODONI_SRC))
    # Text optical size keeps solid bracketed serifs and a thick upper arm.
    # Display opsz (96) turns those into hairlines, which we do not want.
    instantiateVariableFont(bod, {"wght": 700, "opsz": 11}, overlap=True, inplace=True)
    bod.save(str(bodoni_path))
    mon = TTFont(str(MONTSERRAT_SRC))
    instantiateVariableFont(mon, {"wght": 700}, overlap=True, inplace=True)
    mon.save(str(mont_path))
    return bodoni_path, mont_path


def glyph_path(font: TTFont, ch: str, matrix: Transform) -> str:
    cmap = font.getBestCmap()
    if ord(ch) not in cmap:
        raise KeyError(f"Missing glyph for {ch!r}")
    name = cmap[ord(ch)]
    gs = font.getGlyphSet()
    pen = SVGPathPen(gs)
    tp = TransformPen(pen, matrix)
    gs[name].draw(tp)
    return pen.getCommands()


def glyph_width(font: TTFont, ch: str) -> float:
    cmap = font.getBestCmap()
    gs = font.getGlyphSet()
    return gs[cmap[ord(ch)]].width


def fmt_path(d: str) -> str:
    # tighten floats in path data a little by leaving fontTools output as-is
    return d.strip()


def path_el(d: str, fill: str) -> str:
    return f'<path fill="{fill}" fill-rule="nonzero" d="{fmt_path(d)}"/>'


# ---------------------------------------------------------------------------
# Swash: a calligraphic wave joined to the top of the unmodified Bodoni Bold
# K (font units, Y-up). The K glyph itself is left intact — stem, serifs,
# thick upper arm, and thick lower leg.
# ---------------------------------------------------------------------------

# Right end of the upper-arm slab serif on Bodoni Moda Bold, opsz 11:
# x=1446, y=1461–1500 (39-unit-tall solid serif).
SWASH_CENTER = [
    (1490, 1488),
    (1446, 1480.5),
    (1240, 1510),
    (960, 1580),
    (640, 1640),
    (340, 1630),
    (120, 1575),
    (-15, 1510),
    (-25, 1460),
    (30, 1435),
    (60, 1465),
]
SWASH_WIDTHS = [
    (0.00, 28),
    (0.06, 39),
    (0.16, 55),
    (0.32, 100),
    (0.50, 128),
    (0.66, 110),
    (0.80, 68),
    (0.90, 32),
    (0.96, 16),
    (1.00, 14),
]


def _catmull_rom_sample(pts, n_per=28):
    """Sample a Catmull-Rom through pts (list of (x,y))."""
    if len(pts) < 2:
        return list(pts)
    p = [pts[0]] + list(pts) + [pts[-1]]
    out = []
    for i in range(1, len(p) - 2):
        p0, p1, p2, p3 = p[i - 1], p[i], p[i + 1], p[i + 2]
        for t_i in range(n_per):
            t = t_i / n_per
            t2, t3 = t * t, t * t * t
            x = 0.5 * (
                (2 * p1[0])
                + (-p0[0] + p2[0]) * t
                + (2 * p0[0] - 5 * p1[0] + 4 * p2[0] - p3[0]) * t2
                + (-p0[0] + 3 * p1[0] - 3 * p2[0] + p3[0]) * t3
            )
            y = 0.5 * (
                (2 * p1[1])
                + (-p0[1] + p2[1]) * t
                + (2 * p0[1] - 5 * p1[1] + 4 * p2[1] - p3[1]) * t2
                + (-p0[1] + 3 * p1[1] - 3 * p2[1] + p3[1]) * t3
            )
            out.append((x, y))
    out.append(pts[-1])
    return out


def _polyline_lengths(pts):
    segs = [0.0]
    for a, b in zip(pts, pts[1:]):
        segs.append(segs[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
    return segs


def _width_at(s, widths):
    """widths: list of (s_norm, width) monotonic from 0 to 1."""
    if s <= 0:
        return widths[0][1]
    if s >= 1:
        return widths[-1][1]
    for (s0, w0), (s1, w1) in zip(widths, widths[1:]):
        if s0 <= s <= s1:
            t = 0 if s1 == s0 else (s - s0) / (s1 - s0)
            t = t * t * (3 - 2 * t)
            return w0 + t * (w1 - w0)
    return widths[-1][1]


def ribbon_polygon():
    """Outer/inner edge points of the K swash in font (Y-up) units."""
    samples = _catmull_rom_sample(SWASH_CENTER, n_per=28)
    lengths = _polyline_lengths(samples)
    total = lengths[-1] or 1.0
    left, right = [], []
    for i, (x, y) in enumerate(samples):
        if i == 0:
            dx, dy = samples[1][0] - x, samples[1][1] - y
        elif i == len(samples) - 1:
            dx, dy = x - samples[i - 1][0], y - samples[i - 1][1]
        else:
            dx, dy = samples[i + 1][0] - samples[i - 1][0], samples[i + 1][1] - samples[i - 1][1]
        hyp = math.hypot(dx, dy) or 1.0
        nx, ny = -dy / hyp, dx / hyp
        w = _width_at(lengths[i] / total, SWASH_WIDTHS) / 2.0
        left.append((x + nx * w, y + ny * w))
        right.append((x - nx * w, y - ny * w))
    return left, right


def _xform_point(matrix: Transform, x, y):
    xx, xy, yx, yy, dx, dy = matrix
    return xx * x + yx * y + dx, xy * x + yy * y + dy


def k_with_swash_path(font: TTFont, matrix: Transform) -> str:
    """Unmodified Bodoni Bold K plus a swash joined at the upper-arm tip."""
    k_d = glyph_path(font, "K", matrix)
    left, right = ribbon_polygon()
    pts = left + list(reversed(right))
    cmds = []
    for i, (x, y) in enumerate(pts):
        px, py = _xform_point(matrix, x, y)
        cmds.append(("M" if i == 0 else "L") + f"{px} {py}")
    cmds.append("Z")
    return f"{k_d} {' '.join(cmds)}"


def k_bounds_font_space():
    """Bounds of the unmodified K plus the swash, in font units (Y-up)."""
    left, right = ribbon_polygon()
    # Bodoni Moda Bold (wght 700, opsz 11) K bounds
    xs = [46, 1536] + [p[0] for p in left + right]
    ys = [0, 1500] + [p[1] for p in left + right]
    return min(xs), min(ys), max(xs), max(ys)


def star_d(cx, cy, outer_r, inner_r, points=8, rotation_deg=-90) -> str:
    """8-pointed asterisk/star, SVG Y-down."""
    cmds = []
    n = points * 2
    for i in range(n):
        r = outer_r if i % 2 == 0 else inner_r
        a = math.radians(rotation_deg + i * (360 / n))
        x = cx + r * math.cos(a)
        y = cy + r * math.sin(a)
        cmds.append(("M" if i == 0 else "L") + f"{x:.3f},{y:.3f}")
    cmds.append("Z")
    return " ".join(cmds)


def circular_text_paths(font: TTFont, text: str, cx, cy, radius, start_deg, end_deg, font_size):
    """Place uppercase text clockwise along an arc.

    Angles are standard math degrees (0 at 3 o'clock, CCW). Clockwise layout
    from start_deg (lower left) over the top to end_deg (lower right) is done
    by decreasing the angle, wrapping through 0 as needed.
    """
    upem = font["head"].unitsPerEm
    scale = font_size / upem
    widths = [glyph_width(font, ch) for ch in text]
    total_w = sum(widths)
    # Sweep going clockwise from start to end (decrease angle, wrap)
    sweep = (start_deg - end_deg) % 360
    # Convert advance widths to angles; tracking is implicit (widths only).
    # If we want the whole string to occupy `sweep`, angle per unit = sweep/total_w
    paths = []
    # Leading edge of the first glyph sits at start_deg, trailing of last at end_deg.
    cursor = 0.0
    for ch, w in zip(text, widths):
        mid = cursor + w / 2.0
        # angle at mid-width
        theta_deg = (start_deg - sweep * (mid / total_w)) % 360
        theta = math.radians(theta_deg)
        t = Transform(scale, 0, 0, -scale, 0, 0)
        t = Transform().translate(-w * scale / 2.0, 0).transform(t)
        rot = math.radians(90 - theta_deg)
        t = Transform().rotate(rot).transform(t)
        px = cx + radius * math.cos(theta)
        py = cy - radius * math.sin(theta)
        t = Transform().translate(px, py).transform(t)
        if ch != " ":
            paths.append(glyph_path(font, ch, t))
        cursor += w
    return paths


def k_matrix_in_circle(cx, cy, circle_r, fill_frac=0.68):
    """Scale the K+swash to fill ~65–70% of the navy circle's height and center it."""
    xmin, ymin, xmax, ymax = k_bounds_font_space()
    width = xmax - xmin
    height = ymax - ymin
    target_h = fill_frac * (2 * circle_r)
    scale = target_h / height
    # Keep a little clearance from the circle edge
    pad = circle_r * 0.10
    max_w = 2 * (circle_r - pad)
    max_h = 2 * (circle_r - pad)
    if width * scale > max_w:
        scale = max_w / width
    if height * scale > max_h:
        scale = max_h / height
    fx = (xmin + xmax) / 2.0
    fy = (ymin + ymax) / 2.0
    t = Transform(scale, 0, 0, -scale, cx - scale * fx, cy + scale * fy)
    return t, scale


def svg_wrap(body: str, view=1000, bg=None, width=None, height=None) -> str:
    w = width or view
    h = height or view
    vb = f"0 0 {view} {view}" if isinstance(view, (int, float)) else view
    bg_el = f'<rect width="100%" height="100%" fill="{bg}"/>' if bg else ""
    return (
        f'<?xml version="1.0" encoding="UTF-8"?>\n'
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{vb}" '
        f'width="{w}" height="{h}">\n'
        f"{bg_el}\n{body}\n</svg>\n"
    )


def build_emblem(bodoni: TTFont, mont: TTFont, simplified=False) -> str:
    """Full circular emblem (or simplified navy+K mark) as SVG body, viewBox 0 0 1000 1000."""
    cx, cy = 500.0, 500.0
    # Emblem diameter fills the viewBox with a little breathing room so
    # strokes/letters aren't clipped. Navy circle is ~70% of emblem diameter.
    emblem_r = 492.0
    navy_r = emblem_r * 0.70  # 344.4 — ~70% of emblem diameter
    parts = []

    if not simplified:
        # White circular field so ring text stays on white on any page background
        parts.append(f'<circle cx="{cx}" cy="{cy}" r="{emblem_r}" fill="{WHITE}"/>')

    parts.append(f'<circle cx="{cx}" cy="{cy}" r="{navy_r:.3f}" fill="{NAVY}"/>')

    # K + swash: visually centered, filling about 65–70% of the navy circle
    t, _ = k_matrix_in_circle(cx, cy, navy_r, fill_frac=0.68)
    parts.append(path_el(k_with_swash_path(bodoni, t), WHITE))

    if not simplified:
        # Ring text on a radius between navy and emblem edge.
        # Cap height of Montserrat is typically ~0.70 of em. Leave a gap
        # outside the navy circle and a little outer margin.
        # start 7:30 (225°) clockwise over the top to 4:30 (315°).
        start_deg = 226.0
        end_deg = 314.0
        # Font size chosen so letters fill the band without hitting the navy circle
        band = emblem_r - navy_r  # ~147.6
        font_size = 78.0
        # Baseline sits so the feet (baseline) are toward the center and
        # cap height uses most of the band with margins.
        # Montserrat cap height ~ 700/1000 em; typo ascent a bit more.
        cap = font_size * (mont["OS/2"].sCapHeight / mont["head"].unitsPerEm)
        gap_inner = 16.0
        baseline_r = navy_r + gap_inner + 4.0  # feet just outside navy + gap
        # Check outer: baseline_r + cap should be < emblem_r - margin
        outer_margin = emblem_r - (baseline_r + cap)
        if outer_margin < 10:
            # pull font size down
            font_size = font_size * (emblem_r - 12 - baseline_r) / cap
            cap = font_size * (mont["OS/2"].sCapHeight / mont["head"].unitsPerEm)
        paths = circular_text_paths(
            mont, RING_TEXT, cx, cy, baseline_r, start_deg, end_deg, font_size
        )
        for d in paths:
            parts.append(path_el(d, RED))

        # Star just below the navy circle, in the ring-text band, about cap-height tall
        star_r = cap / 2.0
        star_cy = cy + baseline_r + cap / 2.0
        parts.append(path_el(star_d(cx, star_cy, star_r, star_r * 0.40, points=8), STAR))

    return "\n".join(parts)


def og_image_svg(bodoni: TTFont, mont: TTFont, emblem_svg_body: str) -> str:
    """1200x630 share image: light blue field, emblem, navy name (outlined)."""
    W, H = 1200, 630
    # Place emblem on the left, name on the right — or a centered lockup.
    # Centered lockup is cleaner for sharing.
    emblem_size = 400
    emblem_x = (W - emblem_size) / 2
    emblem_y = 36
    # Scale emblem from 1000 viewBox
    scale = emblem_size / 1000.0

    # Clinic name below (or if emblem is left, text right). Let's do a
    # horizontal lockup: logo left, stacked name right — reads well at 1.91:1.
    emblem_size = 430
    emblem_x = 70
    emblem_y = (H - emblem_size) / 2
    scale = emblem_size / 1000.0

    text_x = emblem_x + emblem_size + 48
    # Wrap the official name onto two/three lines in navy Montserrat Bold
    lines = [
        "Kabre Orthopaedic,",
        "Spine and Dental",
        "Centre",
    ]
    place = CLINIC_PLACE
    font_size = 44
    place_size = 26
    upem = mont["head"].unitsPerEm
    # Vertical start
    text_top = emblem_y + 78

    parts = [f'<rect width="{W}" height="{H}" fill="{OG_BG}"/>']
    parts.append(
        f'<g transform="translate({emblem_x:.2f},{emblem_y:.2f}) scale({scale:.5f})">'
        f"{emblem_svg_body}</g>"
    )

    y = text_top
    for i, line in enumerate(lines):
        # Draw each letter from left, baseline at y
        s = font_size / upem
        cursor = text_x
        line_path = []
        for ch in line:
            w = glyph_width(mont, ch)
            if ch != " ":
                t = Transform(s, 0, 0, -s, cursor, y)
                line_path.append(glyph_path(mont, ch, t))
            cursor += w * s
        for d in line_path:
            parts.append(path_el(d, NAVY))
        y += font_size * 1.18

    y += 16
    s = place_size / upem
    cursor = text_x
    for ch in place:
        w = glyph_width(mont, ch)
        if ch != " ":
            t = Transform(s, 0, 0, -s, cursor, y)
            parts.append(path_el(glyph_path(mont, ch, t), NAVY))
        cursor += w * s * 1.02

    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" '
        f'width="{W}" height="{H}">\n' + "\n".join(parts) + "\n</svg>\n"
    )


def rsvg(svg_path: Path, png_path: Path, width: int, height: int | None = None):
    cmd = ["rsvg-convert", "-w", str(width)]
    if height:
        cmd += ["-h", str(height)]
    cmd += ["-o", str(png_path), str(svg_path)]
    subprocess.check_call(cmd)


def write(path: Path, text: str):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    print(f"wrote {path} ({path.stat().st_size} bytes)")


def main():
    bodoni_path, mont_path = instantiate_fonts()
    bodoni = TTFont(str(bodoni_path))
    mont = TTFont(str(mont_path))

    emblem_body = build_emblem(bodoni, mont, simplified=False)
    mark_body = build_emblem(bodoni, mont, simplified=True)

    # Full logo SVG (transparent outside the white disc)
    logo_svg = svg_wrap(emblem_body, view=1000, bg=None, width=1024, height=1024)
    write(OUT / "kabre-logo.svg", logo_svg)

    # Simplified mark
    mark_svg = svg_wrap(mark_body, view=1000, bg=None, width=512, height=512)
    write(OUT / "kabre-logo-mark.svg", mark_svg)

    # Favicon SVG (simplified mark)
    fav_svg = svg_wrap(mark_body, view=1000, bg=None, width=32, height=32)
    write(OUT / "favicon.svg", fav_svg)

    # Preview SVG with white background for visual QA (not a site asset that
    # introduces new colors into the logo itself — white is allowed)
    preview_svg = svg_wrap(emblem_body, view=1000, bg=WHITE, width=1024, height=1024)
    write(WORK / "preview.svg", preview_svg)

    # Also a construction-free large preview saved into assets
    write(OUT / "kabre-logo-preview.svg", preview_svg)

    og = og_image_svg(bodoni, mont, emblem_body)
    write(OUT / "og-image.svg", og)

    # Apple-touch: full emblem on white (opaque, no other colors)
    apple_svg = svg_wrap(emblem_body, view=1000, bg=WHITE, width=180, height=180)
    write(WORK / "apple-touch.svg", apple_svg)

    # Rasterize
    rsvg(OUT / "kabre-logo.svg", OUT / "kabre-logo-1024.png", 1024, 1024)
    rsvg(OUT / "kabre-logo.svg", OUT / "kabre-logo-512.png", 512, 512)
    rsvg(OUT / "kabre-logo-preview.svg", OUT / "kabre-logo-preview.png", 1024, 1024)
    rsvg(WORK / "apple-touch.svg", OUT / "apple-touch-icon.png", 180, 180)
    rsvg(OUT / "favicon.svg", OUT / "favicon-32.png", 32, 32)
    rsvg(OUT / "og-image.svg", OUT / "og-image.png", 1200, 630)

    # Isolated K preview for swash QA (navy circle + K only) on navy? already in mark
    rsvg(OUT / "kabre-logo-mark.svg", WORK / "mark-512.png", 512, 512)

    print("done rasters")
    for p in sorted(OUT.iterdir()):
        print(f"  {p.name:30s} {p.stat().st_size:8d}")


if __name__ == "__main__":
    main()
