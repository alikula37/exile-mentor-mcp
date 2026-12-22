"""Generate the original ExileMentor atmosphere SVG motifs (no game assets).

Run from the repository root::

    python tools/build_motifs.py

Writes the SVGs to ``site/assets/motifs/``. The artwork is hand-authored
original linework (astrolabe/atlas, invented rune seal, gem sockets, generic
round-bottom flask, waypoint corners, grain) and contains no Grinding Gear
Games assets, logos, screenshots or fonts.
"""

import math
import random
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "site" / "assets" / "motifs"


def n(v):
    s = f"{v:.2f}".rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


def pt(cx, cy, r, deg):
    a = math.radians(deg)
    return cx + r * math.cos(a), cy + r * math.sin(a)


# --------------------------------------------------------------------------
# 1. ATLAS - original constellation / astrolabe linework
# --------------------------------------------------------------------------
def build_atlas():
    CX, CY = 1035, 322
    p = []
    p.append('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1440 900" width="1440" height="900" fill="none">')
    p.append('''  <defs>
    <linearGradient id="aGold" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="#ffe8b6"/>
      <stop offset=".48" stop-color="#e0aa4a"/>
      <stop offset="1" stop-color="#996020"/>
    </linearGradient>
    <linearGradient id="aGoldH" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="#ffe8b6"/>
      <stop offset="1" stop-color="#c88a32"/>
    </linearGradient>
    <linearGradient id="aBlue" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="#cfe0ff"/>
      <stop offset=".5" stop-color="#6ea8ff"/>
      <stop offset="1" stop-color="#3a5894"/>
    </linearGradient>
    <radialGradient id="aCore" cx="50%" cy="42%" r="60%">
      <stop offset="0" stop-color="#1d2638"/>
      <stop offset=".7" stop-color="#0e121a"/>
      <stop offset="1" stop-color="#0a0c11"/>
    </radialGradient>
    <radialGradient id="aHalo" cx="50%" cy="50%" r="50%">
      <stop offset="0" stop-color="#f2c36b" stop-opacity=".22"/>
      <stop offset=".55" stop-color="#6ea8ff" stop-opacity=".07"/>
      <stop offset="1" stop-color="#6ea8ff" stop-opacity="0"/>
    </radialGradient>
    <filter id="aGlow" x="-150%" y="-150%" width="400%" height="400%">
      <feGaussianBlur stdDeviation="4"/>
    </filter>
    <filter id="aBlur" x="-100%" y="-100%" width="300%" height="300%">
      <feGaussianBlur stdDeviation="18"/>
    </filter>
  </defs>''')

    # soft halo behind instrument
    p.append(f'  <circle cx="{CX}" cy="{CY}" r="380" fill="url(#aHalo)"/>')

    # ---------- measuring rings ----------
    p.append('  <g>')
    p.append(f'    <circle cx="{CX}" cy="{CY}" r="352" stroke="url(#aGold)" stroke-opacity=".26" stroke-width="1.3"/>')
    p.append(f'    <circle cx="{CX}" cy="{CY}" r="328" stroke="#6ea8ff" stroke-opacity=".26" stroke-width="1.1"/>')
    p.append(f'    <circle cx="{CX}" cy="{CY}" r="282" stroke="url(#aGold)" stroke-opacity=".20" stroke-width="1.2" stroke-dasharray="42 16 4 16"/>')
    p.append(f'    <circle cx="{CX}" cy="{CY}" r="264" stroke="#6ea8ff" stroke-opacity=".22" stroke-width="1" stroke-dasharray="2 10" stroke-linecap="round"/>')
    p.append(f'    <circle cx="{CX}" cy="{CY}" r="196" stroke="url(#aGold)" stroke-opacity=".32" stroke-width="1.4"/>')
    p.append(f'    <circle cx="{CX}" cy="{CY}" r="184" stroke="url(#aGold)" stroke-opacity=".30" stroke-width="1.1" stroke-dasharray="74 20 10 20"/>')
    p.append(f'    <circle cx="{CX}" cy="{CY}" r="132" stroke="url(#aGold)" stroke-opacity=".24" stroke-width="1.1"/>')
    p.append('  </g>')

    # radial ticks around the main ring
    ticks = []
    for deg in range(0, 360, 5):
        major = deg % 45 == 0
        mid = deg % 15 == 0
        r1 = 334 if major else (340 if mid else 344)
        r2 = 360 if major else (355 if mid else 351)
        x1, y1 = pt(CX, CY, r1, deg)
        x2, y2 = pt(CX, CY, r2, deg)
        op = ".50" if major else (".34" if mid else ".22")
        ticks.append(f'M{n(x1)} {n(y1)}L{n(x2)} {n(y2)}')
    p.append(f'  <path d="{" ".join(ticks)}" stroke="url(#aGold)" stroke-opacity=".30" stroke-width="1.15" stroke-linecap="round"/>')

    # longer broken arcs around the instrument
    def arc(r, a0, a1, sweep=1, large=0):
        x0, y0 = pt(CX, CY, r, a0)
        x1, y1 = pt(CX, CY, r, a1)
        return f'M{n(x0)} {n(y0)} A{r} {r} 0 {large} {sweep} {n(x1)} {n(y1)}'

    p.append(f'  <path d="{arc(398, 198, 338)}" stroke="url(#aGold)" stroke-opacity=".30" stroke-width="1.2" stroke-dasharray="2 9" stroke-linecap="round"/>')
    p.append(f'  <path d="{arc(420, 62, 164)}" stroke="url(#aBlue)" stroke-opacity=".24" stroke-width="1.2" stroke-dasharray="28 11 3 11" stroke-linecap="round"/>')
    p.append(f'  <path d="{arc(382, 20, 68)}" stroke="url(#aGold)" stroke-opacity=".22" stroke-width="1.1"/>')

    # armillary / orbit ellipses
    p.append(f'  <g transform="rotate(-22 {CX} {CY})">')
    p.append(f'    <ellipse cx="{CX}" cy="{CY}" rx="432" ry="164" stroke="url(#aBlue)" stroke-opacity=".25" stroke-width="1.2" stroke-dasharray="3 9" stroke-linecap="round"/>')
    p.append(f'    <ellipse cx="{CX}" cy="{CY}" rx="362" ry="112" stroke="url(#aGold)" stroke-opacity=".20" stroke-width="1.1"/>')
    p.append('  </g>')
    p.append(f'  <g transform="rotate(28 {CX} {CY})">')
    p.append(f'    <ellipse cx="{CX}" cy="{CY}" rx="388" ry="128" stroke="url(#aGold)" stroke-opacity=".17" stroke-width="1.1" stroke-dasharray="22 12"/>')
    p.append('  </g>')

    # orbit nodes (diamonds sitting on the tilted ellipse)
    for deg in (180, 90, 270):
        ex, ey = 432 * math.cos(math.radians(deg)), 164 * math.sin(math.radians(deg))
        ang = math.radians(-22)
        rx = CX + ex * math.cos(ang) - ey * math.sin(ang)
        ry = CY + ex * math.sin(ang) + ey * math.cos(ang)
        col = "#6ea8ff" if deg == 180 else "#f2c36b"
        op = ".75" if deg == 180 else ".55"
        p.append(f'  <path d="M{n(rx)} {n(ry-5)} L{n(rx+5)} {n(ry)} L{n(rx)} {n(ry+5)} L{n(rx-5)} {n(ry)}Z" fill="{col}" fill-opacity="{op}"/>')

    # ---------- compass star ----------
    p.append(f'  <g transform="rotate(45 {CX} {CY})">')
    # short diagonal points, canonical up
    p.append(f'    <path d="M{CX} {CY-150} L{CX-11} {CY-34} L{CX} {CY}Z" fill="url(#aBlue)" fill-opacity=".26"/>')
    p.append(f'    <path d="M{CX} {CY-150} L{CX+11} {CY-34} L{CX} {CY}Z" fill="url(#aBlue)" fill-opacity=".08"/>')
    p.append(f'    <path d="M{CX} {CY-150} L{CX-11} {CY-34} L{CX} {CY} L{CX+11} {CY-34}Z" stroke="url(#aBlue)" stroke-opacity=".58" stroke-width="1.2" stroke-linejoin="round"/>')
    p.append('  </g>')
    for rot in (0, 90, 180, 270):
        p.append(f'  <g transform="rotate({rot} {CX} {CY})">')
        # cardinal point, canonical up
        p.append(f'    <path d="M{CX} {CY-240} L{CX-19} {CY-40} L{CX} {CY}Z" fill="url(#aGoldH)" fill-opacity=".34"/>')
        p.append(f'    <path d="M{CX} {CY-240} L{CX+19} {CY-40} L{CX} {CY}Z" fill="url(#aGoldH)" fill-opacity=".09"/>')
        p.append(f'    <path d="M{CX} {CY-240} L{CX-19} {CY-40} L{CX} {CY} L{CX+19} {CY-40}Z" stroke="url(#aGold)" stroke-opacity=".80" stroke-width="1.35" stroke-linejoin="round"/>')
        p.append(f'    <path d="M{CX} {CY-240} V{CY-40}" stroke="#0c0e13" stroke-opacity=".55" stroke-width="1"/>')
        p.append(f'    <path d="M{CX} {CY-252} L{CX+5} {CY-244} L{CX} {CY-236} L{CX-5} {CY-244}Z" fill="#ffe8b6" fill-opacity=".9"/>')
        p.append('  </g>')

    # centre
    p.append(f'  <circle cx="{CX}" cy="{CY}" r="41" fill="url(#aCore)" stroke="url(#aGold)" stroke-opacity=".65" stroke-width="1.4"/>')
    p.append(f'  <circle cx="{CX}" cy="{CY}" r="30" stroke="#6ea8ff" stroke-opacity=".35" stroke-width="1"/>')
    p.append(f'  <circle cx="{CX}" cy="{CY}" r="22" stroke="url(#aGold)" stroke-opacity=".30" stroke-width="1" stroke-dasharray="2 5" stroke-linecap="round"/>')
    for rot in (0, 90, 180, 270):
        p.append(f'  <g transform="rotate({rot} {CX} {CY})"><circle cx="{CX}" cy="{CY-30}" r="1.9" fill="#6ea8ff" fill-opacity=".8"/></g>')
    p.append(f'  <path d="M{CX} {CY-15} L{CX+15} {CY} L{CX} {CY+15} L{CX-15} {CY}Z" fill="url(#aGold)" stroke="#ffe8b6" stroke-opacity=".5" stroke-width="1"/>')
    p.append(f'  <path d="M{CX} {CY-7} L{CX+7} {CY} L{CX} {CY+7} L{CX-7} {CY}Z" fill="#0d1119" fill-opacity=".72"/>')
    p.append(f'  <circle cx="{CX}" cy="{CY}" r="2.8" fill="#ffe8b6"/>')

    # ---------- constellations ----------
    chain_a = [(64, 238), (158, 158), (276, 182), (348, 95), (444, 168), (540, 128), (612, 224), (724, 206), (806, 292)]
    extra_a = [((158, 158), (116, 92)), ((276, 182), (238, 282)), ((238, 282), (350, 344)), ((350, 344), (420, 430)),
               ((444, 168), (468, 304)), ((468, 304), (612, 224)), ((724, 206), (770, 126)), ((806, 292), (856, 372))]
    chain_b = [(88, 640), (196, 574), (300, 636), (394, 570), (492, 654), (606, 594), (694, 680), (804, 618), (862, 712)]
    extra_b = [((300, 636), (302, 742)), ((492, 654), (560, 756)), ((492, 654), (420, 560))]

    def polyline(points):
        return "M" + " L".join(f"{x} {y}" for x, y in points)

    p.append('  <g stroke-linecap="round" stroke-linejoin="round">')
    p.append(f'    <path d="{polyline(chain_a)}" stroke="url(#aGold)" stroke-opacity=".46" stroke-width="1.35"/>')
    p.append('    <path d="' + " ".join(f"M{a[0]} {a[1]}L{b[0]} {b[1]}" for a, b in extra_a) + '" stroke="url(#aGold)" stroke-opacity=".28" stroke-width="1.1"/>')
    p.append(f'    <path d="{polyline(chain_b)}" stroke="url(#aGold)" stroke-opacity=".34" stroke-width="1.25"/>')
    p.append('    <path d="' + " ".join(f"M{a[0]} {a[1]}L{b[0]} {b[1]}" for a, b in extra_b) + '" stroke="url(#aBlue)" stroke-opacity=".26" stroke-width="1.1" stroke-dasharray="3 6"/>')
    p.append('  </g>')

    major_gold = {(158, 158), (444, 168), (612, 224), (492, 654)}
    major_blue = {(806, 292), (238, 282), (694, 680), (196, 574)}
    diamond_blue = {(348, 95), (540, 128), (394, 570), (804, 618)}
    skip = {(64, 238), (724, 206), (88, 640), (862, 712)}

    # glows first
    for x, y in list(major_gold) + list(diamond_blue):
        col = "#f2c36b" if (x, y) in major_gold else "#6ea8ff"
        p.append(f'  <circle cx="{x}" cy="{y}" r="14" fill="{col}" fill-opacity=".20" filter="url(#aGlow)"/>')
    for x, y in major_gold:
        p.append(f'  <circle cx="{x}" cy="{y}" r="11" stroke="url(#aGold)" stroke-opacity=".65" stroke-width="1.2"/>')
        p.append(f'  <circle cx="{x}" cy="{y}" r="4.2" fill="#ffe8b6"/>')
        p.append(f'  <circle cx="{x}" cy="{y}" r="1.7" fill="#8f5b1f"/>')
    for x, y in major_blue:
        p.append(f'  <circle cx="{x}" cy="{y}" r="8" fill="#0d1119" stroke="url(#aBlue)" stroke-opacity=".7" stroke-width="1.2"/>')
        p.append(f'  <circle cx="{x}" cy="{y}" r="3" fill="#a9c8ff"/>')
    for x, y in diamond_blue:
        p.append(f'  <path d="M{x} {y-8} L{x+8} {y} L{x} {y+8} L{x-8} {y}Z" fill="#0d1119" stroke="url(#aBlue)" stroke-opacity=".85" stroke-width="1.2"/>')
        p.append(f'  <path d="M{x} {y-3} L{x+3} {y} L{x} {y+3} L{x-3} {y}Z" fill="#bfd5ff"/>')

    all_nodes = set(chain_a) | set(chain_b) | {p for pair in extra_a + extra_b for p in pair}
    for x, y in sorted(all_nodes):
        if (x, y) in major_gold or (x, y) in major_blue or (x, y) in diamond_blue or (x, y) in skip:
            continue
        node_col = "#f2c36b" if (x, y) not in {(420, 430), (560, 756)} else "#6ea8ff"
        p.append(f'  <circle cx="{x}" cy="{y}" r="2.6" fill="{node_col}" fill-opacity=".82"/>')
        p.append(f'  <circle cx="{x}" cy="{y}" r="6" stroke="{node_col}" stroke-opacity=".22" stroke-width="1"/>')

    # four-point sparkle stars
    def sparkle(x, y, s, col, op):
        q = s * .2
        return (f'<path d="M{x} {n(y-s)} Q{n(x+q)} {n(y-q)} {x+s} {y} Q{n(x+q)} {n(y+q)} {x} {y+s} '
                f'Q{n(x-q)} {n(y+q)} {x-s} {y} Q{n(x-q)} {n(y-q)} {x} {n(y-s)}Z" fill="{col}" fill-opacity="{op}"/>')

    for x, y, s, col, op in [(72, 84, 6, "#f2c36b", .72), (252, 62, 4, "#6ea8ff", .6), (536, 76, 5, "#f2c36b", .55),
                              (906, 88, 5, "#ffe8b6", .65), (1298, 102, 7, "#f2c36b", .75), (1258, 566, 5, "#6ea8ff", .6),
                              (900, 704, 5, "#f2c36b", .55), (722, 810, 4, "#f2c36b", .5), (330, 808, 5, "#6ea8ff", .55),
                              (64, 498, 4, "#f2c36b", .5), (1352, 780, 5, "#f2c36b", .55), (129, 342, 3, "#6ea8ff", .55)]:
        p.append('  ' + sparkle(x, y, s, col, op))
    for x, y, s, col, op in [(950, 118, 3, "#6ea8ff", .55), (760, 250, 3, "#f2c36b", .6), (1166, 462, 3, "#6ea8ff", .55),
                              (602, 486, 3, "#f2c36b", .45)]:
        p.append('  ' + sparkle(x, y, s, col, op))

    # distant dust
    rng = random.Random(37)
    dust = []
    for _ in range(46):
        x = rng.uniform(34, 1406)
        y = rng.uniform(30, 870)
        if math.hypot(x - CX, y - CY) < 265:
            continue
        r = rng.uniform(0.9, 2.0)
        col = "#f2c36b" if rng.random() < .68 else "#6ea8ff"
        op = rng.uniform(.22, .55)
        dust.append(f'<circle cx="{n(x)}" cy="{n(y)}" r="{n(r)}" fill="{col}" fill-opacity="{n(op)}"/>')
    p.append('  <g>' + "".join(dust) + '</g>')

    p.append('</svg>')
    (OUT / "motif-atlas.svg").write_text("\n".join(p) + "\n", encoding="utf-8")


# --------------------------------------------------------------------------
# 2. WAYFINDER SIGIL - original order seal (invented glyphs, not game runes)
# --------------------------------------------------------------------------
def build_sigil():
    glyphs = [
        # spire
        '<path d="M0 10V-10M-7 2L0-5L7 2M-4 7H4"/>',
        # forked way
        '<path d="M0 10V-1M0-1L-7-9M0-1L7-9M-5 10H5"/>',
        # gate
        '<path d="M-7 10V-5L0-10L7-5V10M-4 10V1H4V10"/>',
        # ember
        '<path d="M0-10C7-3 7 4 0 10C-7 4-7-3 0-10ZM0-1V6"/>',
        # split stone
        '<path d="M0-10L7 0L0 10L-7 0ZM0-4V4"/>',
        # hook / compass
        '<path d="M-7 9V-8H7M-7 1H3M-3 9L4 2"/>',
        # twin peaks
        '<path d="M-8 9L-3-8L2 3L5-3L8 9"/>',
        # orbit
        '<circle r="7.2"/><path d="M-8 8L8-8"/><circle r="1.6" fill="#ffe8b6" stroke="none"/>',
    ]
    p = []
    p.append('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 320 320" width="320" height="320" fill="none">')
    p.append('''  <defs>
    <linearGradient id="sGold" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="#ffe8b6"/>
      <stop offset=".48" stop-color="#e0aa4a"/>
      <stop offset="1" stop-color="#9a6222"/>
    </linearGradient>
    <linearGradient id="sBlue" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="#cfe0ff"/>
      <stop offset=".5" stop-color="#6ea8ff"/>
      <stop offset="1" stop-color="#3a5894"/>
    </linearGradient>
    <radialGradient id="sHalo" cx="50%" cy="50%" r="50%">
      <stop offset="0" stop-color="#f2c36b" stop-opacity=".18"/>
      <stop offset=".6" stop-color="#6ea8ff" stop-opacity=".06"/>
      <stop offset="1" stop-color="#6ea8ff" stop-opacity="0"/>
    </radialGradient>
    <filter id="sGlow" x="-80%" y="-80%" width="260%" height="260%">
      <feGaussianBlur stdDeviation="5"/>
    </filter>
  </defs>''')
    p.append('  <circle cx="160" cy="160" r="156" fill="url(#sHalo)"/>')

    # ring work
    p.append('  <g>')
    p.append('    <circle cx="160" cy="160" r="153" stroke="url(#sGold)" stroke-opacity=".36" stroke-width="1" stroke-dasharray="58 18 8 18"/>')
    p.append('    <circle cx="160" cy="160" r="147" stroke="url(#sGold)" stroke-opacity=".68" stroke-width="1.7"/>')
    p.append('    <circle cx="160" cy="160" r="141" stroke="url(#sGold)" stroke-opacity=".28" stroke-width="1"/>')
    # dotted ring
    p.append('    <circle cx="160" cy="160" r="136" stroke="#e0aa4a" stroke-opacity=".45" stroke-width="2.8" stroke-linecap="round" stroke-dasharray="0.1 9.55"/>')
    p.append('    <circle cx="160" cy="160" r="88" stroke="url(#sGold)" stroke-opacity=".28" stroke-width="1.1"/>')
    p.append('    <circle cx="160" cy="160" r="52" stroke="url(#sGold)" stroke-opacity=".25" stroke-width="1" stroke-dasharray="2 5" stroke-linecap="round"/>')
    p.append('  </g>')

    # outer cardinal takes: small blue ticks crossing the rim
    for deg in range(0, 360, 45):
        p.append(f'  <g transform="rotate({deg} 160 160)"><path d="M160 4V13" stroke="#6ea8ff" stroke-opacity=".55" stroke-width="1.4" stroke-linecap="round"/></g>')
    for deg in range(0, 360, 90):
        x, y = pt(160, 160, 156, deg)
        p.append(f'  <g transform="rotate({deg} 160 160)"><path d="M160 0L165 5L160 10L155 5Z" fill="url(#sGold)"/></g>')

    # invented rune glyphs, one per spoke
    for i, g in enumerate(glyphs):
        deg = i * 45
        p.append(f'  <g transform="rotate({deg} 160 160) translate(160 54)" stroke="url(#sGold)" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round" fill="none">{g}</g>')
        # blue diamonds between glyphs
        bd = deg + 22.5
        x, y = pt(160, 160, 106, bd)
        p.append(f'  <path d="M{n(x)} {n(y-3.6)} L{n(x+3.6)} {n(y)} L{n(x)} {n(y+3.6)} L{n(x-3.6)} {n(y)}Z" fill="url(#sBlue)" fill-opacity=".85"/>')

    # geometry inside the glyph ring: octagram frame
    p.append('  <g>')
    p.append('    <rect x="99.2" y="99.2" width="121.6" height="121.6" transform="rotate(45 160 160)" stroke="url(#sBlue)" stroke-opacity=".36" stroke-width="1.2"/>')
    p.append('    <rect x="99.2" y="99.2" width="121.6" height="121.6" stroke="url(#sGold)" stroke-opacity=".24" stroke-width="1.1"/>')
    p.append('  </g>')
    # intersection dots
    for deg in range(0, 360, 45):
        x, y = pt(160, 160, 86, deg)
        p.append(f'  <circle cx="{n(x)}" cy="{n(y)}" r="2.2" fill="#f2c36b" fill-opacity=".85"/>')
        x, y = pt(160, 160, 86, deg + 22.5)
        p.append(f'  <circle cx="{n(x)}" cy="{n(y)}" r="1.8" fill="#6ea8ff" fill-opacity=".8"/>')

    # compass rose - diagonals first
    p.append('  <g transform="rotate(45 160 160)">')
    p.append('    <path d="M160 112 L154 154 L160 160 Z" fill="url(#sBlue)" fill-opacity=".42"/>')
    p.append('    <path d="M160 112 L166 154 L160 160 Z" fill="url(#sBlue)" fill-opacity=".10"/>')
    p.append('    <path d="M160 112 L154 154 L160 160 L166 154Z" stroke="url(#sBlue)" stroke-opacity=".7" stroke-width="1.1" stroke-linejoin="round"/>')
    p.append('  </g>')
    p.append('  <g transform="rotate(90 160 160)">')
    p.append('    <path d="M160 96 L153 156 L160 160 Z" fill="url(#sGold)" fill-opacity=".36"/>')
    p.append('    <path d="M160 96 L167 156 L160 160 Z" fill="url(#sGold)" fill-opacity=".08"/>')
    p.append('    <path d="M160 96 L153 156 L160 160 L167 156Z" stroke="url(#sGold)" stroke-opacity=".8" stroke-width="1.2" stroke-linejoin="round"/>')
    p.append('  </g>')
    # vertical needle (slightly longer)
    p.append('  <g>')
    p.append('    <path d="M160 92 L152 156 L160 160 Z" fill="url(#sGold)" fill-opacity=".5"/>')
    p.append('    <path d="M160 92 L168 156 L160 160 Z" fill="url(#sGold)" fill-opacity=".12"/>')
    p.append('    <path d="M160 92 L152 156 L160 160 L168 156Z" stroke="url(#sGold)" stroke-opacity=".9" stroke-width="1.25" stroke-linejoin="round"/>')
    p.append('    <path d="M160 85 L164.5 92 L160 99 L155.5 92Z" fill="#ffe8b6" fill-opacity=".92"/>')
    p.append('  </g>')

    # centre boss
    p.append('  <circle cx="160" cy="160" r="31" fill="#0d1119" fill-opacity=".94" stroke="url(#sGold)" stroke-opacity=".72" stroke-width="1.5"/>')
    p.append('  <circle cx="160" cy="160" r="24" stroke="url(#sBlue)" stroke-opacity=".45" stroke-width="1"/>')
    p.append('  <circle cx="160" cy="160" r="43" fill="#f2b84a" fill-opacity=".10" filter="url(#sGlow)"/>')
    p.append('  <path d="M160 139 L177 160 L160 181 L143 160Z" fill="url(#sGold)" stroke="#ffe8b6" stroke-opacity=".55" stroke-width="1"/>')
    p.append('  <path d="M160 148 L169 160 L160 172 L151 160Z" fill="#0d1119" fill-opacity=".76" stroke="#ffe8b6" stroke-opacity=".4" stroke-width="1"/>')
    p.append('  <path d="M160 154 L165 160 L160 166 L155 160Z" fill="#ffe8b6"/>')

    p.append('</svg>')
    (OUT / "motif-sigil.svg").write_text("\n".join(p) + "\n", encoding="utf-8")


# --------------------------------------------------------------------------
# 3. GEM SOCKETS - original three linked socket medallions
# --------------------------------------------------------------------------
GEMS = {
    "amber": dict(hi="#fff6dd", light="#ffd58a", mid="#e0aa4a", deep="#7a4212", table="#ffe3a8", glow="#f2b84a", accent="#ffe8b6"),
    "azure": dict(hi="#f2f8ff", light="#a8c9ff", mid="#6ea8ff", deep="#234a99", table="#c0d9ff", glow="#6ea8ff", accent="#d7e5ff"),
    "jade": dict(hi="#f0fff5", light="#93e4a6", mid="#4cc26a", deep="#1d6a3c", table="#b4efc1", glow="#4cc26a", accent="#d3f6dd"),
}


def socket_defs(name, g, prefix=""):
    return f'''  <defs>
    <radialGradient id="{prefix}glow{name}" cx="50%" cy="50%" r="50%">
      <stop offset="0" stop-color="{g['glow']}" stop-opacity=".55"/>
      <stop offset=".62" stop-color="{g['glow']}" stop-opacity=".16"/>
      <stop offset="1" stop-color="{g['glow']}" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="{prefix}bezel{name}" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="#fff0c4"/>
      <stop offset=".45" stop-color="#e0aa4a"/>
      <stop offset="1" stop-color="#96601f"/>
    </linearGradient>
    <radialGradient id="{prefix}gem{name}" cx="36%" cy="28%" r="82%">
      <stop offset="0" stop-color="{g['hi']}"/>
      <stop offset=".28" stop-color="{g['light']}"/>
      <stop offset=".64" stop-color="{g['mid']}"/>
      <stop offset="1" stop-color="{g['deep']}"/>
    </radialGradient>
    <linearGradient id="{prefix}table{name}" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="{g['hi']}" stop-opacity=".9"/>
      <stop offset="1" stop-color="{g['table']}" stop-opacity=".42"/>
    </linearGradient>
  </defs>'''


def socket_markup(name, g, prefix=""):
    cx = cy = 48
    r_outer = 27.5
    outer = [pt(cx, cy, r_outer, 22.5 + 45 * k) for k in range(8)]
    inner = [pt(cx, cy, 15.5, 22.5 + 45 * k) for k in range(8)]
    poly_out = " ".join(f"{n(x)},{n(y)}" for x, y in outer)
    poly_in = " ".join(f"{n(x)},{n(y)}" for x, y in inner)
    parts = ['  <g>']
    # glow + dark collar
    parts.append(f'    <circle cx="48" cy="48" r="47" fill="url(#{prefix}glow{name})"/>')
    parts.append('    <circle cx="48" cy="48" r="41.5" fill="#0a0d13" fill-opacity=".9"/>')
    parts.append(f'    <circle cx="48" cy="48" r="40" stroke="url(#{prefix}bezel{name})" stroke-width="2.4"/>')
    parts.append('    <circle cx="48" cy="48" r="35.6" stroke="#05070b" stroke-opacity=".8" stroke-width="1.8"/>')
    parts.append('    <circle cx="48" cy="48" r="44" stroke="#e0aa4a" stroke-opacity=".28" stroke-width="1" stroke-dasharray="2 6" stroke-linecap="round"/>')
    # four bezel studs
    for deg in (0, 90, 180, 270):
        x, y = pt(48, 48, 40, deg)
        parts.append(f'    <circle cx="{n(x)}" cy="{n(y)}" r="1.9" fill="#ffe8b6"/>')
    # gem base
    parts.append(f'    <polygon points="{poly_out}" fill="url(#{prefix}gem{name})" stroke="{g["accent"]}" stroke-opacity=".55" stroke-width="1.2" stroke-linejoin="round"/>')
    # facet sectors
    for k in range(8):
        a, b = outer[k], outer[(k + 1) % 8]
        fill = "#ffffff" if k % 2 == 0 else "#000000"
        op = ".10" if k % 2 == 0 else ".16"
        parts.append(f'    <path d="M48 48 L{n(a[0])} {n(a[1])} L{n(b[0])} {n(b[1])}Z" fill="{fill}" fill-opacity="{op}"/>')
        parts.append(f'    <path d="M48 48 L{n(a[0])} {n(a[1])}" stroke="#ffffff" stroke-opacity=".18" stroke-width=".8"/>')
    # crown facets between outer and inner octagon
    for k in range(8):
        a, b = outer[k], outer[(k + 1) % 8]
        ia, ib = inner[k], inner[(k + 1) % 8]
        parts.append(f'    <path d="M{n(a[0])} {n(a[1])} L{n(ia[0])} {n(ia[1])} L{n(ib[0])} {n(ib[1])} L{n(b[0])} {n(b[1])}" stroke="#ffffff" stroke-opacity=".26" stroke-width=".8" fill="none"/>')
    # table
    parts.append(f'    <polygon points="{poly_in}" fill="url(#{prefix}table{name})" fill-opacity=".72" stroke="#ffffff" stroke-opacity=".42" stroke-width="1"/>')
    parts.append(f'    <polygon points="{poly_in}" fill="none" stroke="#000000" stroke-opacity=".14" stroke-width="2.4"/>')
    # tiny inner facet lines
    inner2 = [pt(cx, cy, 6.5, 22.5 + 45 * k) for k in range(8)]
    for k in range(8):
        x1, y1 = inner[k]
        x2, y2 = inner2[k]
        parts.append(f'    <path d="M{n(x1)} {n(y1)} L{n(x2)} {n(y2)}" stroke="#ffffff" stroke-opacity=".24" stroke-width=".7"/>')
    parts.append(f'    <polygon points="{" ".join(f"{n(x)},{n(y)}" for x, y in inner2)}" fill="{g["hi"]}" fill-opacity=".32" stroke="#ffffff" stroke-opacity=".3" stroke-width=".7"/>')
    # specular highlights
    parts.append('    <path d="M31 37 A22 22 0 0 1 52 25.5" stroke="#ffffff" stroke-opacity=".68" stroke-width="1.6" stroke-linecap="round" fill="none"/>')
    parts.append(f'    <path d="M64 62 A21 21 0 0 1 56 67.5" stroke="{g["accent"]}" stroke-opacity=".45" stroke-width="1.3" stroke-linecap="round" fill="none"/>')
    parts.append('  </g>')
    return "\n".join(parts)


def build_sockets():
    for name, g in GEMS.items():
        p = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 96 96" width="96" height="96" fill="none">',
             socket_defs(name, g), socket_markup(name, g), '</svg>']
        (OUT / f"socket-{name}.svg").write_text("\n".join(p) + "\n", encoding="utf-8")


# --------------------------------------------------------------------------
# 4. PROOF FLASK - original round-bottom alchemical flask
# --------------------------------------------------------------------------
def build_flask():
    body = "M98 58 L98 114 C98 146 40 154 40 208 A80 80 0 0 0 200 208 C200 154 142 146 142 114 L142 58 Z"
    p = []
    p.append('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 240 320" width="240" height="320" fill="none">')
    p.append(f'''  <defs>
    <radialGradient id="fHalo" cx="50%" cy="50%" r="50%">
      <stop offset="0" stop-color="#f2b84a" stop-opacity=".34"/>
      <stop offset=".55" stop-color="#f2b84a" stop-opacity=".10"/>
      <stop offset="1" stop-color="#f2b84a" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="fRim" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="#fff1cf"/>
      <stop offset=".45" stop-color="#e9b45b"/>
      <stop offset="1" stop-color="#99672d"/>
    </linearGradient>
    <linearGradient id="fGlass" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="#1e2637" stop-opacity=".94"/>
      <stop offset=".62" stop-color="#131925" stop-opacity=".88"/>
      <stop offset="1" stop-color="#0b0e15" stop-opacity=".92"/>
    </linearGradient>
    <linearGradient id="fLiquid" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="#ffe7a6"/>
      <stop offset=".22" stop-color="#f2c36b"/>
      <stop offset=".55" stop-color="#e0aa4a"/>
      <stop offset=".84" stop-color="#b47421"/>
      <stop offset="1" stop-color="#6f3f11"/>
    </linearGradient>
    <linearGradient id="fGold" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="#fff0c4"/>
      <stop offset=".45" stop-color="#f2b84a"/>
      <stop offset="1" stop-color="#a96516"/>
    </linearGradient>
    <radialGradient id="fBottomGlow" cx="50%" cy="50%" r="50%">
      <stop offset="0" stop-color="#ffe7a6" stop-opacity=".55"/>
      <stop offset="1" stop-color="#ffe7a6" stop-opacity="0"/>
    </radialGradient>
    <clipPath id="fClip"><path d="{body}"/></clipPath>
    <filter id="fBlur" x="-60%" y="-60%" width="220%" height="220%">
      <feGaussianBlur stdDeviation="8"/>
    </filter>
  </defs>''')

    # halo + orbit
    p.append('  <circle cx="120" cy="204" r="124" fill="url(#fHalo)"/>')
    p.append('  <ellipse cx="120" cy="204" rx="104" ry="30" transform="rotate(-24 120 204)" stroke="#6ea8ff" stroke-opacity=".34" stroke-width="1.2" stroke-dasharray="2 7" stroke-linecap="round"/>')
    p.append('  <ellipse cx="120" cy="204" rx="98" ry="44" transform="rotate(32 120 204)" stroke="#e0aa4a" stroke-opacity=".18" stroke-width="1.1"/>')

    # body glass + liquid
    p.append(f'  <path d="{body}" fill="url(#fGlass)"/>')
    p.append('  <g clip-path="url(#fClip)">')
    p.append('    <rect x="34" y="204" width="172" height="100" fill="url(#fLiquid)"/>')
    # deeper wave band
    p.append('    <path d="M34 212 C64 199 90 218 120 211 C150 204 174 214 206 203 L206 300 H34Z" fill="#ffd98a" fill-opacity=".24"/>')
    p.append('    <path d="M34 248 C68 258 92 246 126 254 C154 260 180 252 206 246 L206 300 H34Z" fill="#7a4212" fill-opacity=".26"/>')
    # surface
    p.append('    <ellipse cx="120" cy="205" rx="80" ry="10.5" fill="#fff0c4" fill-opacity=".40"/>')
    p.append('    <ellipse cx="120" cy="205" rx="80" ry="10.5" stroke="#fff7df" stroke-opacity=".62" stroke-width="1.2"/>')
    p.append('    <path d="M62 204 C86 198 104 200 120 204" stroke="#fffbe9" stroke-opacity=".55" stroke-width="1.6" stroke-linecap="round"/>')
    # liquid bottom glow
    p.append('    <ellipse cx="120" cy="282" rx="48" ry="20" fill="url(#fBottomGlow)" filter="url(#fBlur)"/>')
    # bubbles
    for x, y, r, op in [(92, 240, 5.2, .28), (143, 254, 4.0, .24), (117, 266, 3.2, .26), (158, 228, 2.7, .22), (74, 262, 2.4, .20), (132, 238, 1.8, .3)]:
        p.append(f'    <circle cx="{x}" cy="{y}" r="{r}" fill="#ffe8b6" fill-opacity="{op}" stroke="#fff6dd" stroke-opacity=".36" stroke-width=".9"/>')
        p.append(f'    <circle cx="{n(x - r*.32)}" cy="{n(y - r*.32)}" r="{n(max(0.7, r*.2))}" fill="#ffffff" fill-opacity=".48"/>')
    # sediment glints
    for x, y, r in [(82, 279, 1.4), (102, 274, 1.1), (136, 281, 1.5), (154, 274, 1.0), (118, 283, 1.2), (170, 264, 1.0)]:
        p.append(f'    <circle cx="{x}" cy="{y}" r="{r}" fill="#fff0c4" fill-opacity=".48"/>')
    # liquid sheen
    p.append('    <path d="M63 233 C65 225 71 219 79 214" stroke="#ffffff" stroke-opacity=".38" stroke-width="2.2" stroke-linecap="round"/>')
    p.append('    <path d="M60 241 C60 238 61 235 62 233" stroke="#ffffff" stroke-opacity=".2" stroke-width="1.6" stroke-linecap="round"/>')
    # glass shadow at top
    p.append('    <path d="M98 58 H142 V120 C124 132 110 132 98 120Z" fill="#080b11" fill-opacity=".22"/>')
    p.append('  </g>')

    # body rim
    p.append(f'  <path d="{body}" stroke="url(#fRim)" stroke-width="2.4" stroke-linejoin="round"/>')
    # glass highlight
    p.append('  <path d="M62 180 C51 194 47.5 209 49 223" stroke="#fff4d6" stroke-opacity=".60" stroke-width="2.2" stroke-linecap="round"/>')
    p.append('  <path d="M70 167 C65 172 60 178 56 184" stroke="#fff4d6" stroke-opacity=".32" stroke-width="1.7" stroke-linecap="round"/>')
    p.append('  <path d="M193 226 C194 236 192 245 188 253" stroke="#f2c36b" stroke-opacity=".26" stroke-width="1.6" stroke-linecap="round"/>')

    # neck ticks + collar
    for i, x2 in enumerate((150, 154, 150)):
        y = 74 + i * 12
        p.append(f'  <path d="M142 {y} H{x2}" stroke="#f2c36b" stroke-opacity=".58" stroke-width="1.4" stroke-linecap="round"/>')
    p.append('  <path d="M98 58 H142" stroke="#ffe8b6" stroke-opacity=".35" stroke-width="1.3"/>')
    # lip
    p.append('  <rect x="87" y="46" width="66" height="14" rx="7" fill="#141a26" stroke="url(#fRim)" stroke-width="2.2"/>')
    p.append('  <path d="M96 50 H128" stroke="#fff1cf" stroke-opacity=".45" stroke-width="1.4" stroke-linecap="round"/>')
    # collar + stopper
    p.append('  <rect x="103" y="38" width="34" height="9" rx="3.5" fill="#2a2116" stroke="url(#fGold)" stroke-width="1.6"/>')
    p.append('  <path d="M120 16 L133 32 L120 45 L107 32Z" fill="url(#fGold)" stroke="#fff1cf" stroke-opacity=".55" stroke-width="1.2" stroke-linejoin="round"/>')
    p.append('  <path d="M120 16 V45 M107 32 H133" stroke="#5c3c14" stroke-opacity=".42" stroke-width="1"/>')
    p.append('  <path d="M120 21 L126 32 L120 29Z" fill="#fff6dd" fill-opacity=".55"/>')
    p.append('  <circle cx="120" cy="32" r="2.4" fill="#17100a" fill-opacity=".55"/>')

    # sparkles
    def sparkle(x, y, s, col, op):
        q = s * .2
        return (f'<path d="M{x} {n(y-s)} Q{n(x+q)} {n(y-q)} {x+s} {y} Q{n(x+q)} {n(y+q)} {x} {y+s} '
                f'Q{n(x-q)} {n(y+q)} {x-s} {y} Q{n(x-q)} {n(y-q)} {x} {n(y-s)}Z" fill="{col}" fill-opacity="{op}"/>')

    p.append('  ' + sparkle(199, 108, 8, "#f2c36b", .9))
    p.append('  ' + sparkle(41, 143, 5.5, "#6ea8ff", .8))
    p.append('  ' + sparkle(207, 158, 4, "#6ea8ff", .65))
    p.append('  ' + sparkle(188, 62, 3.5, "#ffe8b6", .7))
    p.append('  ' + sparkle(36, 262, 4, "#f2c36b", .55))
    for x, y, r, col, op in [(214, 204, 1.6, "#f2c36b", .65), (31, 108, 1.4, "#6ea8ff", .6), (176, 38, 1.5, "#f2c36b", .6),
                              (66, 94, 1.3, "#f2c36b", .45), (212, 80, 1.2, "#6ea8ff", .5), (52, 190, 1.2, "#f2c36b", .45)]:
        p.append(f'  <circle cx="{x}" cy="{y}" r="{r}" fill="{col}" fill-opacity="{op}"/>')

    p.append('</svg>')
    (OUT / "motif-flask.svg").write_text("\n".join(p) + "\n", encoding="utf-8")


# --------------------------------------------------------------------------
# 5. WAYPOINT CORNER - single corner bracket, rotate for the other three
# --------------------------------------------------------------------------
def build_corner():
    p = []
    p.append('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 180 180" width="180" height="180" fill="none">')
    p.append('''  <defs>
    <linearGradient id="cGold" x1="0" y1="1" x2="1" y2="0">
      <stop offset="0" stop-color="#b37425"/>
      <stop offset=".45" stop-color="#f2c36b"/>
      <stop offset="1" stop-color="#ffe8b6"/>
    </linearGradient>
    <linearGradient id="cGoldV" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="#fff0c4"/>
      <stop offset="1" stop-color="#c88a32"/>
    </linearGradient>
    <filter id="cGlow" x="-80%" y="-80%" width="260%" height="260%">
      <feGaussianBlur stdDeviation="4"/>
    </filter>
  </defs>''')
    # faint lamp glow at the elbow
    p.append('  <circle cx="32" cy="32" r="34" fill="#f2b84a" fill-opacity=".12" filter="url(#cGlow)"/>')

    # bracket frame
    p.append('  <path d="M6 166 V46 L46 6 H166" stroke="url(#cGold)" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/>')
    p.append('  <path d="M20 150 V54 L54 20 H150" stroke="url(#cGold)" stroke-opacity=".46" stroke-width="1.1" stroke-linecap="round" stroke-linejoin="round"/>')
    p.append('  <path d="M6 122 V46 L46 6 H122" stroke="#f2c36b" stroke-opacity=".16" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/>')

    # short outer echoes along the arms
    p.append('  <path d="M6 84 V62 M6 54 V50 M62 6 H84 M94 6 H98" stroke="#e0aa4a" stroke-opacity=".55" stroke-width="1.7" stroke-linecap="round"/>')
    p.append('  <path d="M20 110 V98 M110 20 H122" stroke="#6ea8ff" stroke-opacity=".5" stroke-width="1.4" stroke-linecap="round"/>')
    p.append('  <path d="M34 76 A38 38 0 0 1 76 34" stroke="#6ea8ff" stroke-opacity=".34" stroke-width="1.2" stroke-linecap="round"/>')

    # decorative diamonds on the arms
    for cx, cy, r, col in [(118, 6, 5.5, "#e0aa4a"), (6, 118, 5.5, "#e0aa4a")]:
        p.append(f'  <path d="M{cx} {cy-r} L{cx+r} {cy} L{cx} {cy+r} L{cx-r} {cy}Z" fill="#0d1119" stroke="{col}" stroke-width="1.5"/>')
        p.append(f'  <circle cx="{cx}" cy="{cy}" r="1.7" fill="#ffe8b6"/>')
    # tiny star language on the arms
    for cx, cy in [(86, 6), (6, 86)]:
        p.append(f'  <circle cx="{cx}" cy="{cy}" r="1.8" fill="#f2c36b" fill-opacity=".8"/>')

    # elbow boss
    p.append('  <path d="M31.5 16.5 L46.5 31.5 L31.5 46.5 L16.5 31.5Z" fill="#0d1119" stroke="url(#cGold)" stroke-width="1.7" stroke-linejoin="round"/>')
    p.append('  <path d="M31.5 23.5 L39.5 31.5 L31.5 39.5 L23.5 31.5Z" fill="url(#cGold)"/>')
    p.append('  <path d="M31.5 27.5 L35.5 31.5 L31.5 35.5 L27.5 31.5Z" fill="#1a130b" fill-opacity=".78"/>')
    p.append('  <circle cx="31.5" cy="31.5" r="1.6" fill="#fff1cf"/>')
    p.append('  <circle cx="24.5" cy="24.5" r="1.6" fill="#6ea8ff" fill-opacity=".9"/>')
    p.append('  <circle cx="38.5" cy="38.5" r="1.3" fill="#6ea8ff" fill-opacity=".65"/>')

    # finials
    for cx, cy, _sx, _sy in [(166, 6, 1, 1), (6, 166, 1, 1)]:
        p.append(f'  <path d="M{cx} {cy-7} L{cx+7} {cy} L{cx} {cy+7} L{cx-7} {cy}Z" fill="url(#cGoldV)" stroke="#fff1cf" stroke-opacity=".45" stroke-width="1"/>')
        p.append(f'  <circle cx="{cx}" cy="{cy}" r="2" fill="#3b2811" fill-opacity=".8"/>')
    # small inner-end diamonds
    for cx, cy in [(150, 20), (20, 150)]:
        p.append(f'  <circle cx="{cx}" cy="{cy}" r="2.1" fill="#e0aa4a" fill-opacity=".85"/>')

    p.append('</svg>')
    (OUT / "motif-corner.svg").write_text("\n".join(p) + "\n", encoding="utf-8")


# --------------------------------------------------------------------------
# 6. ASH / GRAIN TILE - static, tileable 180px texture (no filters at runtime)
# --------------------------------------------------------------------------
def build_grain():
    rng = random.Random(20261223)
    p = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 180 180" width="180" height="180">']
    p.append('  <g fill="#f2c36b">')
    for _ in range(210):
        x = rng.uniform(2, 178)
        y = rng.uniform(2, 178)
        r = rng.uniform(0.35, 0.95)
        op = rng.uniform(0.035, 0.13)
        p.append(f'    <circle cx="{n(x)}" cy="{n(y)}" r="{n(r)}" fill-opacity="{n(op)}"/>')
    p.append('  </g>')
    p.append('  <g fill="#a8c9ff">')
    for _ in range(38):
        x = rng.uniform(2, 178)
        y = rng.uniform(2, 178)
        r = rng.uniform(0.35, 0.8)
        op = rng.uniform(0.025, 0.075)
        p.append(f'    <circle cx="{n(x)}" cy="{n(y)}" r="{n(r)}" fill-opacity="{n(op)}"/>')
    p.append('  </g>')
    # a few short ember flecks
    p.append('  <g stroke="#f2c36b" stroke-linecap="round" stroke-opacity=".11" stroke-width=".7">')
    for _ in range(12):
        x = rng.uniform(6, 170)
        y = rng.uniform(6, 170)
        L = rng.uniform(1.5, 4)
        a = rng.uniform(-0.9, 0.9)
        p.append(f'    <path d="M{n(x)} {n(y)}l{n(L*math.cos(a))} {n(L*math.sin(a))}"/>')
    p.append('  </g>')
    p.append('</svg>')
    (OUT / "texture-grain.svg").write_text("\n".join(p) + "\n", encoding="utf-8")


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    build_atlas()
    build_sigil()
    build_sockets()
    build_flask()
    build_corner()
    build_grain()
    for f in sorted(OUT.glob("*.svg")):
        print(f"{f.name:24s} {f.stat().st_size/1024:6.1f} KB")
