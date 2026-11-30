#!/usr/bin/env python3
"""Front page for Sunday 29 November 2026.

Draws one 1024x1024 newspaper front page summarising the day's world news
with the Python standard library only (zlib + struct for the PNG writer),
and writes it to $MAKEFUN_OUTPUT_DIR/entry.png (default /output).

The stories are the ones reported on 29 November 2026: Spain's snap general
election; Taiwan's local elections and nuclear referendum; two more tankers
hit by mines in the Strait of Hormuz; the Kunar school blast in Afghanistan;
funerals for the MSF watchmen killed in Gaza; Ukraine's drone war; Spain
reaching the Davis Cup final; and the day's briefs (LA earthquake, the
Cloud One breach, Myanmar airstrikes, the World Chess Championship and more).

Deterministic: no network, no clock, no randomness -- two runs write the
same bytes.
"""

import os
import struct
import zlib

W, H = 1024, 1024

# ---------------------------------------------------------------- palette ---
PAPER = (248, 244, 233)
INK = (18, 18, 18)
NAVY = (22, 42, 74)
NAVY_DK = (14, 30, 56)
RED = (176, 42, 32)
GOLD = (201, 162, 39)
GREY = (90, 86, 78)
RULE = (60, 58, 52)
LIGHT = (255, 255, 255)
BLUE = (38, 84, 124)
SKY = (214, 230, 240)

# ------------------------------------------------------------------ canvas --
class Canvas:
    def __init__(self, w, h, bg):
        self.w, self.h = w, h
        self.px = bytearray(bg) * (w * h)

    def set(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i], self.px[i + 1], self.px[i + 2] = c

    def fill_rect(self, x, y, w, h, c):
        x0, y0 = max(0, x), max(0, y)
        x1, y1 = min(self.w, x + w), min(self.h, y + h)
        for yy in range(y0, y1):
            base = (yy * self.w + x0) * 3
            for xx in range(x0, x1):
                i = base + (xx - x0) * 3
                self.px[i], self.px[i + 1], self.px[i + 2] = c

    def rect(self, x, y, w, h, c, t=1):
        self.fill_rect(x, y, w, t, c)
        self.fill_rect(x, y + h - t, w, t, c)
        self.fill_rect(x, y, t, h, c)
        self.fill_rect(x + w - t, y, t, h, c)

    def hline(self, x, y, w, c, t=1):
        self.fill_rect(x, y, w, t, c)

    def vline(self, x, y, h, c, t=1):
        self.fill_rect(x, y, t, h, c)

    def line(self, x0, y0, x1, y1, c, t=1):
        """Bresenham line with a square brush of side t."""
        dx, dy = abs(x1 - x0), abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx - dy
        r = t // 2
        while True:
            self.fill_rect(x0 - r, y0 - r, t, t, c)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 > -dy:
                err -= dy
                x0 += sx
            if e2 < dx:
                err += dx
                y0 += sy

    def circle(self, cx, cy, r, c, fill=False):
        for yy in range(cy - r, cy + r + 1):
            for xx in range(cx - r, cx + r + 1):
                d = (xx - cx) ** 2 + (yy - cy) ** 2
                if fill:
                    if d <= r * r:
                        self.set(xx, yy, c)
                elif abs(d - r * r) <= r:
                    self.set(xx, yy, c)

    def poly(self, pts, c):
        """Fill a polygon with a scanline fill."""
        ys = [p[1] for p in pts]
        for y in range(min(ys), max(ys) + 1):
            xs = []
            n = len(pts)
            for i in range(n):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % n]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    xs.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                for x in range(int(xs[i]), int(xs[i + 1]) + 1):
                    self.set(x, y, c)


# -------------------------------------------------------------- stroke font --
# Glyphs as polylines on an 8-wide, 10-tall grid (baseline y = 9).
# Only capitals, digits and common punctuation: the whole page is set in
# newspaper capitals.
FONT = {
    "A": [[(0, 9), (4, 0), (8, 9)], [(2, 6), (6, 6)]],
    "B": [[(0, 0), (0, 9)], [(0, 0), (5, 0), (7, 2), (5, 4), (0, 4)],
          [(0, 4), (5, 4), (7, 6), (5, 9), (0, 9)]],
    "C": [[(7, 2), (5, 0), (2, 0), (0, 2), (0, 7), (2, 9), (5, 9), (7, 7)]],
    "D": [[(0, 0), (0, 9)], [(0, 0), (5, 0), (7, 2), (7, 7), (5, 9), (0, 9)]],
    "E": [[(0, 0), (0, 9)], [(0, 0), (6, 0)], [(0, 4), (5, 4)], [(0, 9), (6, 9)]],
    "F": [[(0, 0), (0, 9)], [(0, 0), (6, 0)], [(0, 4), (5, 4)]],
    "G": [[(7, 2), (5, 0), (2, 0), (0, 2), (0, 7), (2, 9), (5, 9), (7, 7),
           (7, 5), (4, 5)]],
    "H": [[(0, 0), (0, 9)], [(8, 0), (8, 9)], [(0, 4), (8, 4)]],
    "I": [[(2, 0), (6, 0)], [(4, 0), (4, 9)], [(2, 9), (6, 9)]],
    "J": [[(1, 0), (6, 0)], [(5, 0), (5, 7), (3, 9), (1, 8)]],
    "K": [[(0, 0), (0, 9)], [(7, 0), (1, 4)], [(2, 4), (7, 9)]],
    "L": [[(0, 0), (0, 9)], [(0, 9), (6, 9)]],
    "M": [[(0, 9), (0, 0), (4, 5), (8, 0), (8, 9)]],
    "N": [[(0, 9), (0, 0), (8, 9), (8, 0)]],
    "O": [[(2, 0), (6, 0), (8, 2), (8, 7), (6, 9), (2, 9), (0, 7), (0, 2), (2, 0)]],
    "P": [[(0, 0), (0, 9)], [(0, 0), (5, 0), (7, 2), (5, 4), (0, 4)]],
    "Q": [[(2, 0), (6, 0), (8, 2), (8, 7), (6, 9), (2, 9), (0, 7), (0, 2), (2, 0)],
          [(5, 6), (8, 9)]],
    "R": [[(0, 0), (0, 9)], [(0, 0), (5, 0), (7, 2), (5, 4), (0, 4)], [(3, 4), (8, 9)]],
    "S": [[(7, 1), (6, 0), (2, 0), (0, 2), (0, 4), (2, 5), (6, 5), (8, 6),
           (8, 8), (6, 9), (2, 9), (0, 8)]],
    "T": [[(0, 0), (8, 0)], [(4, 0), (4, 9)]],
    "U": [[(0, 0), (0, 7), (2, 9), (6, 9), (8, 7), (8, 0)]],
    "V": [[(0, 0), (4, 9), (8, 0)]],
    "W": [[(0, 0), (2, 9), (4, 4), (6, 9), (8, 0)]],
    "X": [[(0, 0), (8, 9)], [(8, 0), (0, 9)]],
    "Y": [[(0, 0), (4, 4), (8, 0)], [(4, 4), (4, 9)]],
    "Z": [[(0, 0), (8, 0), (0, 9), (8, 9)]],
    "0": [[(2, 0), (6, 0), (8, 2), (8, 7), (6, 9), (2, 9), (0, 7), (0, 2), (2, 0)]],
    "1": [[(3, 2), (5, 0)], [(5, 0), (5, 9)], [(2, 9), (7, 9)]],
    "2": [[(0, 1), (2, 0), (6, 0), (8, 2), (8, 4), (0, 9), (8, 9)]],
    "3": [[(0, 0), (6, 0), (8, 2), (6, 4), (4, 4)], [(4, 4), (6, 4), (8, 6), (6, 9), (0, 9)]],
    "4": [[(0, 0), (0, 4), (8, 4)], [(6, 0), (6, 9)]],
    "5": [[(7, 0), (0, 0), (0, 4), (6, 4), (8, 6), (6, 9), (1, 9)]],
    "6": [[(6, 0), (4, 0), (1, 2), (0, 5), (0, 7), (2, 9), (6, 9), (8, 7),
           (8, 5), (6, 4), (2, 4)]],
    "7": [[(0, 0), (8, 0), (5, 9)]],
    "8": [[(2, 0), (6, 0), (8, 2), (6, 4), (2, 4), (0, 2), (2, 0)],
          [(2, 4), (6, 4), (8, 6), (6, 9), (2, 9), (0, 7), (2, 4)]],
    "9": [[(2, 0), (6, 0), (8, 2), (8, 5), (6, 7), (2, 7), (0, 5), (0, 2), (2, 0)],
          [(8, 5), (8, 7), (6, 9), (4, 9)]],
    " ": [],
    ".": [[(4, 9), (4, 9)]],
    ",": [[(4, 8), (3, 10)]],
    ":": [[(4, 3), (4, 3)], [(4, 8), (4, 8)]],
    ";": [[(4, 3), (4, 3)], [(4, 8), (3, 10)]],
    "!": [[(4, 0), (4, 6)], [(4, 8), (4, 8)]],
    "?": [[(1, 1), (3, 0), (6, 0), (8, 2), (8, 4), (6, 5), (4, 5)], [(4, 8), (4, 8)]],
    "'": [[(4, 0), (3, 3)]],
    '"': [[(2, 0), (1, 3)], [(5, 0), (4, 3)]],
    "-": [[(1, 4), (7, 4)]],
    "(": [[(6, 0), (3, 2), (3, 7), (6, 9)]],
    ")": [[(2, 0), (5, 2), (5, 7), (2, 9)]],
    "/": [[(7, 9), (1, 0)]],
    "%": [[(1, 0), (7, 9)], [(1, 2), (1, 2)], [(7, 7), (7, 7)]],
    "+": [[(4, 1), (4, 8)], [(1, 4), (7, 4)]],
    "=": [[(1, 3), (7, 3)], [(1, 6), (7, 6)]],
    "*": [[(4, 0), (4, 8)], [(0, 2), (8, 6)], [(8, 2), (0, 6)]],
    "•": [[(4, 4), (4, 4)]],
}

ADV = 9  # glyph advance in font units


def text_width(s, scale):
    return int(len(s) * ADV * scale)


def draw_text(cv, x, y, s, scale, color, align="left"):
    """Draw text with its top-left at (x, y); y is the cap top."""
    s = s.upper()
    if align == "center":
        x -= text_width(s, scale) // 2
    elif align == "right":
        x -= text_width(s, scale)
    t = max(1, int(round(scale * 0.85)))
    for ch in s:
        for stroke in FONT.get(ch, []):
            for (ax, ay), (bx, by) in zip(stroke, stroke[1:]):
                cv.line(int(x + ax * scale), int(y + ay * scale),
                        int(x + bx * scale), int(y + by * scale), color, t)
            if len(stroke) == 1:
                ax, ay = stroke[0]
                cv.fill_rect(int(x + ax * scale) - t // 2,
                             int(y + ay * scale) - t // 2, t, t, color)
        x += int(ADV * scale)


def wrap_text(s, max_w, scale):
    """Greedy word wrap; returns a list of lines fitting max_w pixels."""
    lines, cur = [], ""
    for word in s.upper().split():
        trial = word if not cur else cur + " " + word
        if text_width(trial, scale) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def para(cv, x, y, s, max_w, scale, color, leading=None):
    """Draw a wrapped paragraph; returns the y just below it."""
    lh = leading if leading is not None else int(11 * scale) + 3
    for line in wrap_text(s, max_w, scale):
        draw_text(cv, x, y, line, scale, color)
        y += lh
    return y


# ------------------------------------------------------------------ png ------
def write_png(cv, path):
    raw = bytearray()
    stride = cv.w * 3
    for y in range(cv.h):
        raw.append(0)
        raw += cv.px[y * stride:(y + 1) * stride]

    def chunk(kind, data):
        c = struct.pack(">I", len(data)) + kind + data
        return c + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", cv.w, cv.h, 8, 2, 0, 0, 0)
    png = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


# ------------------------------------------------------------------ icons ---
def icon_ballot(cv, x, y, s):
    """A ballot box with a ticked paper slip."""
    cv.rect(x, y + s // 2, s, s // 2, INK, 2)
    cv.line(x + s // 4, y + s // 2, x + s // 2, y, INK, 2)
    cv.line(x + s // 2, y, x + 3 * s // 4, y + s // 2, INK, 2)
    cv.fill_rect(x + s // 5, y + s // 2 + 3, s // 5, s // 5, RED)
    cv.line(x + s // 2, y + 5 * s // 8, x + 11 * s // 20, y + 3 * s // 4, LIGHT, 3)
    cv.line(x + 11 * s // 20, y + 3 * s // 4, x + 4 * s // 5, y + 9 * s // 16, LIGHT, 3)


def icon_ship(cv, x, y, s):
    """A tanker on waves."""
    cv.poly([(x, y + s // 2), (x + s, y + s // 2), (x + 4 * s // 5, y + 3 * s // 4),
             (x + s // 5, y + 3 * s // 4)], INK)
    cv.fill_rect(x + s // 4, y + s // 4, s // 2, s // 4, RED)
    cv.line(x + s // 2, y, x + s // 2, y + s // 4, INK, 2)
    for k in range(3):
        cv.line(x + k * s // 3, y + 7 * s // 8, x + s // 6 + k * s // 3,
                y + 7 * s // 8, BLUE, 2)


def icon_school(cv, x, y, s):
    """A schoolhouse."""
    cv.poly([(x, y + s // 3), (x + s // 2, y), (x + s, y + s // 3)], RED)
    cv.rect(x + s // 8, y + s // 3, 3 * s // 4, s // 2, INK, 2)
    cv.fill_rect(x + 3 * s // 8, y + 3 * s // 5, s // 4, s // 4, INK)
    cv.line(x + s // 2, y - s // 6, x + s // 2, y, INK, 2)


def icon_cross(cv, x, y, s):
    """A medical cross in a circle."""
    cv.circle(x + s // 2, y + s // 2, s // 2, RED, fill=True)
    cv.fill_rect(x + s // 2 - 2, y + s // 6, 4, 2 * s // 3, LIGHT)
    cv.fill_rect(x + s // 6, y + s // 2 - 2, 2 * s // 3, 4, LIGHT)


def icon_drone(cv, x, y, s):
    """A quadcopter drone seen from above."""
    cv.line(x, y, x + s, y + s, INK, 2)
    cv.line(x + s, y, x, y + s, INK, 2)
    cv.fill_rect(x + s // 2 - 3, y + s // 2 - 3, 6, 6, RED)
    for cx, cy in ((x, y), (x + s, y), (x, y + s), (x + s, y + s)):
        cv.circle(cx, cy, s // 6, INK)


def icon_ball(cv, x, y, s):
    """A tennis ball."""
    cv.circle(x + s // 2, y + s // 2, s // 2 - 2, (200, 210, 60), fill=True)
    cv.circle(x + s // 2, y + s // 2, s // 2 - 2, INK)
    cv.line(x + s // 4, y + s // 6, x + s // 4, y + 5 * s // 6, LIGHT, 2)
    cv.line(x + 3 * s // 4, y + s // 6, x + 3 * s // 4, y + 5 * s // 6, LIGHT, 2)


def icon_quake(cv, x, y, s):
    """A seismograph trace."""
    pts = [(x, y + s // 2), (x + s // 5, y + s // 2), (x + s // 4, y + s // 5),
           (x + 2 * s // 5, y + 4 * s // 5), (x + s // 2, y + s // 2),
           (x + 3 * s // 5, y + s // 6), (x + 4 * s // 5, y + 5 * s // 6),
           (x + s, y + s // 2)]
    for (ax, ay), (bx, by) in zip(pts, pts[1:]):
        cv.line(ax, ay, bx, by, RED, 2)


def icon_globe(cv, x, y, s):
    """A globe: circle, meridians and a latitude line."""
    cv.circle(x + s // 2, y + s // 2, s // 2, NAVY, fill=True)
    cv.circle(x + s // 2, y + s // 2, s // 2, GOLD, fill=False)
    cv.line(x + s // 2, y + 2, x + s // 2, y + s - 2, GOLD, 2)
    cv.line(x + 2, y + s // 2, x + s - 2, y + s // 2, GOLD, 2)
    cv.circle(x + s // 2, y + s // 2, s // 4, GOLD)


# ------------------------------------------------------------- story block --
def story_box(cv, x, y, w, h, kicker, headline, body, icon=None, head_scale=2.6):
    cv.rect(x, y, w, h, RULE, 1)
    cv.fill_rect(x, y, w, 4, NAVY)
    ix = x + 14
    iy = y + 14
    if icon is not None:
        icon(cv, x + w - 52, y + 12, 38)
    draw_text(cv, ix, iy, kicker, 1.7, RED)
    hy = iy + 24
    for line in wrap_text(headline, w - 28, head_scale):
        draw_text(cv, ix, hy, line, head_scale, INK)
        hy += int(11 * head_scale) + 2
    para(cv, ix, hy + 4, body, w - 28, 1.35, INK, leading=17)


# ------------------------------------------------------------------- page ---
def build():
    cv = Canvas(W, H, PAPER)
    cv.rect(6, 6, W - 12, H - 12, INK, 3)
    cv.rect(14, 14, W - 28, H - 28, RULE, 1)

    # Masthead.
    cv.fill_rect(16, 16, W - 32, 132, NAVY)
    cv.fill_rect(16, 16, W - 32, 4, GOLD)
    cv.fill_rect(16, 144, W - 32, 4, GOLD)
    draw_text(cv, W // 2, 30, "THE WORLD TODAY", 5.4, LIGHT, align="center")
    draw_text(cv, W // 2, 108, "SUNDAY 29 NOVEMBER 2026", 2.6, GOLD, align="center")
    icon_globe(cv, 36, 36, 88)
    icon_globe(cv, 900, 36, 88)

    # Dateline strip.
    draw_text(cv, W // 2, 162, "THE DAY'S NEWS IN ONE PAGE", 2.0, GREY,
              align="center")
    cv.hline(24, 188, W - 48, RULE, 2)

    # ---- Lead story: Spain votes -----------------------------------------
    lx, ly, lw = 24, 200, 600
    draw_text(cv, lx, ly, "SPAIN DECIDES", 2.0, RED)
    hy = ly + 30
    for line in ("SPAIN VOTES", "TODAY"):
        draw_text(cv, lx, hy, line, 5.0, INK)
        hy += 54
    hy += 4
    hy = para(cv, lx, hy,
              "Snap election: 38.7 million voters choose all 350 "
              "Congress seats, 176 for a majority. Polls open 09:00 to "
              "20:00 CET.",
              lw - 90, 1.8, INK, leading=22)
    icon_ballot(cv, lx + lw - 84, ly + 34, 72)
    cv.hline(lx, hy + 8, lw, RULE, 1)
    hy = para(cv, lx, hy + 18,
              "The conservative People's Party leads the polls. The "
              "result shapes the EU's fourth-largest economy.",
              lw, 1.55, INK)

    # ---- Right column: Taiwan --------------------------------------------
    rx, ry, rw = 648, 200, 352
    cv.vline(rx - 12, ry, 296, RULE, 1)
    draw_text(cv, rx, ry, "TAIWAN", 2.0, RED)
    hy = ry + 30
    for line in wrap_text("KMT WINS LOCAL POLLS", rw - 10, 3.4):
        draw_text(cv, rx, hy, line, 3.4, INK)
        hy += 42
    hy = para(cv, rx, hy + 8,
              "The opposition KMT takes 11 of 22 mayor and county posts "
              "to the DPP's 10 and one independent.",
              rw - 10, 1.45, INK, leading=19)
    cv.hline(rx, hy + 10, rw, RULE, 1)
    draw_text(cv, rx, hy + 22, "NUCLEAR VOTE PASSES", 1.9, INK)
    hy = para(cv, rx, hy + 50,
              "Nuclear referendum passes with 62% voting yes: "
              "7,434,677 to 4,557,768.",
              rw - 10, 1.45, INK, leading=19)

    # ---- Middle row -------------------------------------------------------
    cv.hline(24, 512, W - 48, RULE, 2)
    bw, bh = 312, 196
    story_box(cv, 24, 524, bw, bh, "STRAIT OF HORMUZ",
              "TANKERS HIT BY MINES",
              "Iran's IRGC Navy says two more tankers exploded and "
              "caught fire after hitting mines near Khasab port.",
              icon_ship, head_scale=2.4)
    story_box(cv, 356, 524, bw, bh, "AFGHANISTAN",
              "SCHOOL BLAST KILLS 10",
              "Blast at a depot beside a school in Asadabad, Kunar, "
              "kills 10 and wounds 110, most of them children.",
              icon_school, head_scale=2.4)
    story_box(cv, 688, 524, bw, bh, "GAZA",
              "FUNERALS FOR MSF STAFF",
              "Funerals in Gaza City for two MSF watchmen killed outside "
              "an MSF clinic. MSF staff killed in Gaza now number 17.",
              icon_cross, head_scale=2.4)

    # ---- Bottom row -------------------------------------------------------
    cv.hline(24, 732, W - 48, RULE, 2)
    story_box(cv, 24, 744, bw, 196, "UKRAINE",
              "DRONE WAR ESCALATES",
              "Zelensky: the strike that sank the corvette Merkury was "
              "not cleared with allies. Russian drones kill 10.",
              icon_drone, head_scale=2.4)
    story_box(cv, 356, 744, bw, 196, "DAVIS CUP",
              "SPAIN INTO THE FINAL",
              "Spain beat Great Britain 2-0 in Bologna on Saturday. "
              "Jodar beat Norrie 6-2, 7-5; Alcaraz beat Fery 6-2, 6-1.",
              icon_ball, head_scale=2.4)

    # ---- Also today -------------------------------------------------------
    ax, ay, aw = 688, 744, 312
    cv.rect(ax, ay, aw, 196, RULE, 1)
    cv.fill_rect(ax, ay, aw, 4, NAVY)
    draw_text(cv, ax + 14, ay + 16, "ALSO TODAY", 1.9, RED)
    icon_quake(cv, ax + aw - 52, ay + 14, 38)
    briefs = [
        "LA: 5.0 QUAKE, NO DAMAGE",
        "CLOUD ONE HACKED",
        "MYANMAR STRIKES KILL 60",
        "GUKESH-SINDAROV 2-2",
        "NZ DEADLOCK; MACYS PARADE",
        "US STORM: 160,000 OUT",
    ]
    yy = ay + 46
    for b in briefs:
        draw_text(cv, ax + 14, yy, "*", 1.5, RED)
        yy = para(cv, ax + 30, yy, b, aw - 44, 1.15, INK, leading=15)

    # ---- Footer -----------------------------------------------------------
    cv.hline(24, 956, W - 48, RULE, 2)
    draw_text(cv, W // 2, 966, "SUNDAY 29 NOVEMBER 2026", 1.9, INK, align="center")
    draw_text(cv, W // 2, 988, "REPORTED BY REUTERS, BBC, THE HINDU, NYT, AL JAZEERA",
              1.3, GREY, align="center")
    return cv


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    size = write_png(build(), path)
    print(f"wrote {path} ({size} bytes, {W}x{H})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
