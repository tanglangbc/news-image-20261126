#!/usr/bin/env python3
"""THE WORLD TODAY -- Thursday 26 November 2026.

Draws a one-page newspaper front page (1024 x 1024) using only the
Python standard library. Nothing is fetched from the network and no
third-party package is used, so running the script twice produces a
byte-identical PNG.

Usage:
    python3 main.py

The picture is written next to this script as entry.png, unless the
MAKEFUN_OUTPUT_DIR environment variable points elsewhere, or an
/output directory exists (then it goes to /output/entry.png).
"""

import math
import os
import struct
import zlib

PAGE_W = 1024
PAGE_H = 1024
INK = (0, 0, 0)
PAPER = (253, 251, 245)

# ------------------------------------------------------------------ type
# A tiny 5-wide by 7-tall bitmap face. Each character maps to seven
# integers; bit 4 is the leftmost column, bit 0 the rightmost. A set
# bit means ink. Characters outside the table print as a blank cell.
EMPTY_GLYPH = (0, 0, 0, 0, 0, 0, 0)

GLYPHS = {
    'A': (0b01110, 0b10001, 0b10001, 0b11111, 0b10001, 0b10001, 0b10001),
    'B': (0b11110, 0b10001, 0b10001, 0b11110, 0b10001, 0b10001, 0b11110),
    'C': (0b01110, 0b10001, 0b10000, 0b10000, 0b10000, 0b10001, 0b01110),
    'D': (0b11110, 0b10001, 0b10001, 0b10001, 0b10001, 0b10001, 0b11110),
    'E': (0b11111, 0b10000, 0b10000, 0b11110, 0b10000, 0b10000, 0b11111),
    'F': (0b11111, 0b10000, 0b10000, 0b11110, 0b10000, 0b10000, 0b10000),
    'G': (0b01110, 0b10001, 0b10000, 0b10111, 0b10001, 0b10001, 0b01111),
    'H': (0b10001, 0b10001, 0b10001, 0b11111, 0b10001, 0b10001, 0b10001),
    'I': (0b01110, 0b00100, 0b00100, 0b00100, 0b00100, 0b00100, 0b01110),
    'J': (0b00111, 0b00010, 0b00010, 0b00010, 0b00010, 0b10010, 0b01100),
    'K': (0b10001, 0b10010, 0b10100, 0b11000, 0b10100, 0b10010, 0b10001),
    'L': (0b10000, 0b10000, 0b10000, 0b10000, 0b10000, 0b10000, 0b11111),
    'M': (0b10001, 0b11011, 0b10101, 0b10101, 0b10001, 0b10001, 0b10001),
    'N': (0b10001, 0b11001, 0b10101, 0b10011, 0b10001, 0b10001, 0b10001),
    'O': (0b01110, 0b10001, 0b10001, 0b10001, 0b10001, 0b10001, 0b01110),
    'P': (0b11110, 0b10001, 0b10001, 0b11110, 0b10000, 0b10000, 0b10000),
    'Q': (0b01110, 0b10001, 0b10001, 0b10001, 0b10101, 0b10010, 0b01101),
    'R': (0b11110, 0b10001, 0b10001, 0b11110, 0b10100, 0b10010, 0b10001),
    'S': (0b01111, 0b10000, 0b10000, 0b01110, 0b00001, 0b00001, 0b11110),
    'T': (0b11111, 0b00100, 0b00100, 0b00100, 0b00100, 0b00100, 0b00100),
    'U': (0b10001, 0b10001, 0b10001, 0b10001, 0b10001, 0b10001, 0b01110),
    'V': (0b10001, 0b10001, 0b10001, 0b10001, 0b10001, 0b01010, 0b00100),
    'W': (0b10001, 0b10001, 0b10001, 0b10101, 0b10101, 0b11011, 0b10001),
    'X': (0b10001, 0b10001, 0b01010, 0b00100, 0b01010, 0b10001, 0b10001),
    'Y': (0b10001, 0b10001, 0b01010, 0b00100, 0b00100, 0b00100, 0b00100),
    'Z': (0b11111, 0b00001, 0b00010, 0b00100, 0b01000, 0b10000, 0b11111),
    '0': (0b01110, 0b10001, 0b10011, 0b10101, 0b11001, 0b10001, 0b01110),
    '1': (0b00100, 0b01100, 0b00100, 0b00100, 0b00100, 0b00100, 0b01110),
    '2': (0b01110, 0b10001, 0b00001, 0b00110, 0b01000, 0b10000, 0b11111),
    '3': (0b11111, 0b00010, 0b00100, 0b00010, 0b00001, 0b10001, 0b01110),
    '4': (0b00010, 0b00110, 0b01010, 0b10010, 0b11111, 0b00010, 0b00010),
    '5': (0b11111, 0b10000, 0b11110, 0b00001, 0b00001, 0b10001, 0b01110),
    '6': (0b00110, 0b01000, 0b10000, 0b11110, 0b10001, 0b10001, 0b01110),
    '7': (0b11111, 0b00001, 0b00010, 0b00100, 0b01000, 0b01000, 0b01000),
    '8': (0b01110, 0b10001, 0b10001, 0b01110, 0b10001, 0b10001, 0b01110),
    '9': (0b01110, 0b10001, 0b10001, 0b01111, 0b00001, 0b00010, 0b01100),
    ' ': EMPTY_GLYPH,
    '.': (0, 0, 0, 0, 0, 0b01100, 0b01100),
    ',': (0, 0, 0, 0, 0b01100, 0b00100, 0b01000),
    "'": (0b00100, 0b00100, 0b01000, 0, 0, 0, 0),
    '-': (0, 0, 0, 0b01110, 0, 0, 0),
    ':': (0, 0b01100, 0b01100, 0, 0b01100, 0b01100, 0),
    ';': (0, 0b01100, 0b01100, 0, 0b01100, 0b00100, 0b01000),
    '/': (0b00001, 0b00010, 0b00010, 0b00100, 0b01000, 0b01000, 0b10000),
    '!': (0b00100, 0b00100, 0b00100, 0b00100, 0b00100, 0, 0b00100),
    '?': (0b01110, 0b10001, 0b00001, 0b00110, 0b00100, 0, 0b00100),
    '(': (0b00010, 0b00100, 0b01000, 0b01000, 0b01000, 0b00100, 0b00010),
    ')': (0b01000, 0b00100, 0b00010, 0b00010, 0b00010, 0b00100, 0b01000),
    '%': (0b11001, 0b11010, 0b00010, 0b00100, 0b01000, 0b01011, 0b10011),
    '+': (0, 0b00100, 0b00100, 0b11111, 0b00100, 0b00100, 0),
}

CELL_W = 6  # five glyph columns plus one blank column, in font units


# ------------------------------------------------------------------ sheet
class Page:
    """An RGB raster with a handful of drawing helpers."""

    def __init__(self, width, height, background):
        self.width = width
        self.height = height
        self.buf = bytearray(bytes(background) * (width * height))

    def dot(self, x, y, colour):
        if 0 <= x < self.width and 0 <= y < self.height:
            pos = (y * self.width + x) * 3
            self.buf[pos:pos + 3] = bytes(colour)

    def span(self, x, y, length, colour):
        """One horizontal run of pixels, clipped to the sheet."""
        if y < 0 or y >= self.height:
            return
        x0 = max(x, 0)
        x1 = min(x + length, self.width)
        if x1 <= x0:
            return
        pos = (y * self.width + x0) * 3
        self.buf[pos:pos + (x1 - x0) * 3] = bytes(colour) * (x1 - x0)

    def box(self, x, y, w, h, colour):
        for yy in range(y, y + h):
            self.span(x, yy, w, colour)

    def frame(self, x, y, w, h, colour, thick=1):
        for k in range(thick):
            self.span(x, y + k, w, colour)
            self.span(x, y + h - 1 - k, w, colour)
            for yy in range(y, y + h):
                self.dot(x + k, yy, colour)
                self.dot(x + w - 1 - k, yy, colour)

    def rule(self, x, y, length, colour, thick=1):
        self.box(x, y, length, thick, colour)

    def seg(self, x0, y0, x1, y1, colour, thick=1):
        """Bresenham segment; thickness is a square brush."""
        dx = abs(x1 - x0)
        dy = abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx - dy
        x, y = x0, y0
        half = thick // 2
        while True:
            self.box(x - half, y - half, thick, thick, colour)
            if x == x1 and y == y1:
                return
            e2 = 2 * err
            if e2 > -dy:
                err -= dy
                x += sx
            if e2 < dx:
                err += dx
                y += sy

    def disc(self, cx, cy, r, colour):
        """Filled circle, built row by row with exact integer roots."""
        for dy in range(-r, r + 1):
            dx = math.isqrt(r * r - dy * dy)
            self.span(cx - dx, cy + dy, 2 * dx + 1, colour)

    def ring(self, cx, cy, r, colour, thick=2):
        for yy in range(cy - r - thick, cy + r + thick + 1):
            for xx in range(cx - r - thick, cx + r + thick + 1):
                d2 = (xx - cx) ** 2 + (yy - cy) ** 2
                if abs(d2 - r * r) <= r * thick:
                    self.dot(xx, yy, colour)

    def polyfill(self, points, colour):
        """Scanline fill: a pixel is in when a ray crosses odd edges."""
        xs = [p[0] for p in points]
        ys = [p[1] for p in points]
        n = len(points)
        for yy in range(min(ys), max(ys) + 1):
            for xx in range(min(xs), max(xs) + 1):
                inside = False
                for i in range(n):
                    x0, y0 = points[i]
                    x1, y1 = points[(i + 1) % n]
                    if (y0 > yy) != (y1 > yy):
                        cross = x0 + (yy - y0) * (x1 - x0) / (y1 - y0)
                        if xx < cross:
                            inside = not inside
                if inside:
                    self.dot(xx, yy, colour)


# ------------------------------------------------------------------ text
def measure(text, size):
    return len(text) * CELL_W * size - size


def blit(pg, x, y, text, size, colour=INK):
    """Draw text at (x, y); everything is upper-cased to fit the face."""
    pen = x
    for ch in text.upper():
        glyph = GLYPHS.get(ch, EMPTY_GLYPH)
        for row in range(7):
            bits = glyph[row]
            for col in range(5):
                if (bits >> (4 - col)) & 1:
                    pg.box(pen + col * size, y + row * size,
                           size, size, colour)
        pen += CELL_W * size
    return pen


def centre(pg, cx, y, text, size, colour=INK):
    blit(pg, cx - measure(text, size) // 2, y, text, size, colour)


def flow(text, limit):
    """Greedy word wrap; returns lines of at most `limit` characters."""
    lines = []
    current = ""
    for word in text.split(" "):
        trial = (current + " " + word).strip()
        if len(trial) <= limit:
            current = trial
        else:
            if current:
                lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


# ------------------------------------------------------------- pictograms
# Each one draws inside a 96 x 96 area whose top-left corner is (ox, oy).

def draw_tariffs(pg, ox, oy):
    """Rising bars with an upward arrow: trade duties going up."""
    pg.rule(ox + 8, oy + 84, 80, INK, 4)
    for bx, top in ((ox + 12, 58), (ox + 34, 44), (ox + 56, 28)):
        pg.box(bx, oy + top, 14, 84 - top, INK)
    pg.seg(ox + 10, oy + 56, ox + 36, oy + 38, INK, 4)
    pg.seg(ox + 36, oy + 38, ox + 60, oy + 22, INK, 4)
    pg.seg(ox + 60, oy + 22, ox + 82, oy + 8, INK, 4)
    pg.seg(ox + 82, oy + 8, ox + 70, oy + 8, INK, 4)
    pg.seg(ox + 82, oy + 8, ox + 82, oy + 20, INK, 4)


def draw_flag(pg, ox, oy):
    """A flag on a pole: a treaty between partners."""
    pg.box(ox + 14, oy + 6, 4, 82, INK)
    pg.box(ox + 18, oy + 8, 58, 26, INK)
    pg.box(ox + 26, oy + 16, 42, 8, PAPER)
    pg.box(ox + 26, oy + 26, 42, 4, PAPER)
    pg.rule(ox + 10, oy + 88, 76, INK, 4)


def draw_factory(pg, ox, oy):
    """A refinery block with a chimney and a flame on top."""
    pg.box(ox + 10, oy + 56, 28, 32, INK)
    pg.box(ox + 42, oy + 44, 30, 44, INK)
    pg.box(ox + 76, oy + 26, 10, 62, INK)
    pg.polyfill([(ox + 81, oy + 4), (ox + 72, oy + 24),
                 (ox + 90, oy + 24)], INK)
    for wx in (ox + 16, ox + 26):
        pg.box(wx, oy + 64, 6, 6, PAPER)
    pg.box(ox + 48, oy + 52, 7, 7, PAPER)
    pg.box(ox + 59, oy + 52, 7, 7, PAPER)
    pg.rule(ox + 8, oy + 88, 80, INK, 4)


def draw_anchor(pg, ox, oy):
    """An anchor: the two ports under attack."""
    cx = ox + 48
    pg.ring(cx, oy + 14, 8, INK, 2)
    pg.box(cx - 2, oy + 22, 4, 58, INK)
    pg.rule(cx - 18, oy + 32, 36, INK, 4)
    pg.seg(cx, oy + 78, cx - 28, oy + 52, INK, 4)
    pg.seg(cx, oy + 78, cx + 28, oy + 52, INK, 4)
    pg.seg(cx - 28, oy + 52, cx - 28, oy + 42, INK, 4)
    pg.seg(cx + 28, oy + 52, cx + 28, oy + 42, INK, 4)
    pg.seg(cx - 28, oy + 42, cx - 20, oy + 48, INK, 3)
    pg.seg(cx + 28, oy + 42, cx + 20, oy + 48, INK, 3)
    pg.rule(ox + 8, oy + 88, 80, INK, 4)


def draw_storm(pg, ox, oy):
    """A heavy cloud, slanting rain and a lightning bolt."""
    cx = ox + 48
    pg.disc(cx - 18, oy + 32, 16, INK)
    pg.disc(cx + 8, oy + 26, 20, INK)
    pg.disc(cx + 28, oy + 36, 13, INK)
    pg.box(ox + 14, oy + 40, 68, 10, INK)
    for dx in (-28, -12):
        pg.seg(cx + dx, oy + 58, cx + dx - 6, oy + 74, INK, 3)
    pg.polyfill([(cx + 10, oy + 56), (cx - 2, oy + 72), (cx + 6, oy + 72),
                 (cx - 4, oy + 88), (cx + 12, oy + 68), (cx + 4, oy + 68)],
                INK)


def draw_shield(pg, ox, oy):
    """A shield with a keyhole: personal records laid bare."""
    cx = ox + 48
    pg.polyfill([(cx - 30, oy + 10), (cx + 30, oy + 10),
                 (cx + 30, oy + 52), (cx, oy + 86),
                 (cx - 30, oy + 52)], INK)
    pg.polyfill([(cx - 24, oy + 16), (cx + 24, oy + 16),
                 (cx + 24, oy + 50), (cx, oy + 78),
                 (cx - 24, oy + 50)], PAPER)
    pg.disc(cx, oy + 38, 9, INK)
    pg.box(cx - 4, oy + 44, 8, 16, INK)


PICTOGRAMS = [draw_tariffs, draw_flag, draw_factory,
              draw_anchor, draw_storm, draw_shield]

# ---------------------------------------------------------------- content
# Headline, summary and source for each of the six stories. Wording is
# my own; the facts and sources follow the brief.
STORIES = [
    ("US TARIFFS HIT 14 PARTNERS",
     "Washington plans fresh duties on goods from China, the EU, Japan "
     "and 11 more partners, citing excess factory capacity.",
     "REUTERS"),
    ("SOLOMONS PICK AUSTRALIA",
     "Solomon Islands signs a treaty making Australia its chief "
     "security partner and barring foreign military bases.",
     "AP"),
    ("BANGKOK REFINERY BLAST",
     "An explosion and fire at a Bangkok oil refinery hurts at least "
     "nine people, and nearby residents are evacuated.",
     "AL JAZEERA"),
    ("HOUTHIS STRIKE SAUDI PORTS",
     "Houthi forces hit Jazan and Jeddah ports in Saudi Arabia. A "
     "projectile lands in Jazan; a drone near Jeddah is shot down.",
     "REUTERS"),
    ("PARADE DELAYED BY STORM",
     "New York puts off the Macy's Thanksgiving Day Parade as a storm "
     "bears down on the US East Coast, a first in a century.",
     "NDTV"),
    ("3.5BN PASSWORDS EXPOSED",
     "Roughly 3.5 billion passwords and personal records surface in a "
     "huge data leak, researchers say.",
     "NDTV"),
]


# ------------------------------------------------------------------ page
def compose():
    pg = Page(PAGE_W, PAGE_H, PAPER)
    pg.frame(16, 16, PAGE_W - 32, PAGE_H - 32, INK, 3)
    pg.frame(22, 22, PAGE_W - 44, PAGE_H - 44, INK, 1)

    # Masthead.
    centre(pg, PAGE_W // 2, 40, "THE WORLD TODAY", 7)
    pg.rule(48, 104, PAGE_W - 96, INK, 4)
    pg.rule(48, 112, PAGE_W - 96, INK, 2)
    centre(pg, PAGE_W // 2, 128, "THURSDAY 26 NOVEMBER 2026", 3)
    centre(pg, PAGE_W // 2, 154,
           "SIX STORIES FROM AROUND THE WORLD - IN ONE PAGE", 2)

    # Two columns by three rows of story panels.
    origin_x, origin_y = 30, 182
    panel_w, panel_h, gap = 474, 254, 14
    for i, (headline, body, source) in enumerate(STORIES):
        px = origin_x + (i % 2) * (panel_w + gap)
        py = origin_y + (i // 2) * (panel_h + gap)
        pg.frame(px, py, panel_w, panel_h, INK, 2)

        # Number badge and headline.
        pg.box(px, py, 34, 26, INK)
        blit(pg, px + 12, py + 6, str(i + 1), 2, PAPER)
        head_y = py + 10
        for line in flow(headline, 34)[:2]:
            blit(pg, px + 46, head_y, line, 2)
            head_y += 20
        pg.rule(px + 14, py + 56, panel_w - 28, INK, 2)

        # Pictogram on the left, summary on the right.
        pg.frame(px + 14, py + 70, 100, 100, INK, 2)
        PICTOGRAMS[i](pg, px + 16, py + 72)
        # Summary text, clipped to the space above the source rule so a
        # long wrap can never spill over it: lines start at py + 74,
        # 19 px apart, and the last line must end by py + 210.
        line_y = py + 74
        max_lines = (py + 210 - line_y) // 19
        for line in flow(body, 26)[:max_lines]:
            blit(pg, px + 128, line_y, line, 2)
            line_y += 19

        # Source line along the bottom of the panel.
        pg.rule(px + 14, py + 222, panel_w - 28, INK, 1)
        blit(pg, px + 14, py + 230, "SOURCE: " + source, 2)

    centre(pg, PAGE_W // 2, 986, "THE WORLD TODAY - 26 NOVEMBER 2026", 2)
    return pg


# ------------------------------------------------------------------- PNG
def _chunk(tag, payload):
    size = struct.pack(">I", len(payload))
    crc = struct.pack(">I", zlib.crc32(tag + payload) & 0xFFFFFFFF)
    return size + tag + payload + crc


def png_bytes(pg):
    rows = bytearray()
    for y in range(pg.height):
        rows.append(0)  # filter type: none
        start = y * pg.width * 3
        rows += pg.buf[start:start + pg.width * 3]
    header = struct.pack(">IIBBBBB", pg.width, pg.height, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n"
            + _chunk(b"IHDR", header)
            + _chunk(b"IDAT", zlib.compress(bytes(rows), 9))
            + _chunk(b"IEND", b""))


def output_path():
    wanted = os.environ.get("MAKEFUN_OUTPUT_DIR")
    if wanted:
        os.makedirs(wanted, exist_ok=True)
        return os.path.join(wanted, "entry.png")
    if os.path.isdir("/output"):
        return "/output/entry.png"
    here = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(here, "entry.png")


def main():
    path = output_path()
    data = png_bytes(compose())
    with open(path, "wb") as handle:
        handle.write(data)
    print("wrote %s (%d bytes)" % (path, len(data)))


if __name__ == "__main__":
    main()
