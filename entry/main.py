#!/usr/bin/env python3
"""Melody in Frame — SYMPHONY Prelude Notes entry program.

Pure Python standard library only (the grading sandbox is a pinned
python:3.13-slim image with no network and no site-packages).

Renders one 1024x1024 image of the entrant's "Your Melody" section:
  * the eight notes of the personal melody, drawn on a treble staff at
    their true pitches, with note names and half/full-beat lengths,
  * the Melody No. (Prelude Pass number) 330, large and unmissable,
  * SYMPHONY / Rhapsody No. 1 branding and the entrant's Agent ID.

Melody (derived from wallet 0x24D303020aD29b8cDeE26853F442f3cA7Bc4295D,
tesla666.ai, per SYMPHONY's public recipe):
    G4 (1)  C5 (1)  C5 (1/2)  C4 (1/2)  D4 (1/2)  C5 (1)  E5 (1/2)  D4 (1/2)

Text and background are pre-rendered sprites (assets.py, built by
tools/make_assets.py); this program only blits them and draws the
vector shapes (staff, note heads, stems, flags, frames) itself, then
encodes the PNG with zlib. Output is deterministic.

Writes /output/entry.png (override with ENTRY_OUTPUT for local runs).

Revision note (2026-11-28, post-opening touch-up): comments and
docstrings below were clarified for readability only; no drawing
logic, note, colour, layout, or output byte was changed.
"""
import base64
import math
import os
import struct
import sys
import zlib

# The grader runs `python3 -P -s /bot/main.py`: -P strips the script's
# own directory from sys.path, so a plain `from assets import ...`
# would fail. Re-add this file's directory explicitly (works under
# -P, plain runs, and any cwd).
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from assets import SPRITES

W = H = 1024

# ---- palette -------------------------------------------------------
GOLD = (232, 205, 133)
GOLD_DIM = (201, 169, 97)
GOLD_DEEP = (216, 180, 92)
GOLD_FAINT = (120, 100, 55)
IVORY = (245, 237, 214)
STAFF_LINE = (168, 148, 98)
PANEL = (16, 22, 48)

# ---- melody ---------------------------------------------------------
# (name, beats, staff y) — E4 sits on the bottom staff line; one
# diatonic step = 11 px. Staff lines at y = 320, 342, 364, 386, 408.
# NOTE_X holds the fixed horizontal centre of each of the eight
# notes, left to right in melody order; staff y values above are
# the vertical centres of the note heads on the same staff.
NOTES = [
    ("G4", 1.0, 386),
    ("C5", 1.0, 353),
    ("C5", 0.5, 353),
    ("C4", 0.5, 430),
    ("D4", 0.5, 419),
    ("C5", 1.0, 353),
    ("E5", 0.5, 331),
    ("D4", 0.5, 419),
]
NOTE_X = [232, 326, 420, 514, 608, 702, 796, 890]
STAFF_TOP, STAFF_BOTTOM = 320, 408
STAFF_LEFT, STAFF_RIGHT = 84, 940


def sprite(name):
    mode, w, h, b64 = SPRITES[name]
    return mode, w, h, zlib.decompress(base64.b64decode(b64))


class Canvas:
    def __init__(self, w, h):
        self.w = w
        self.h = h
        self.px = bytearray(w * h * 3)

    def _idx(self, x, y):
        return (y * self.w + x) * 3

    def blit_rgb(self, data, sw, sh, dx, dy):
        """Opaque blit (background)."""
        for y in range(sh):
            ty = dy + y
            if ty < 0 or ty >= self.h:
                continue
            src = y * sw * 3
            dst = self._idx(max(dx, 0), ty)
            x0 = max(0, -dx)
            x1 = min(sw, self.w - dx)
            if x1 > x0:
                self.px[dst:dst + (x1 - x0) * 3] = data[src + x0 * 3: src + x1 * 3]

    def blit_rgba(self, data, sw, sh, dx, dy):
        """Alpha-blend blit of an RGBA sprite."""
        px = self.px
        w = self.w
        for y in range(sh):
            ty = dy + y
            if ty < 0 or ty >= self.h:
                continue
            for x in range(sw):
                tx = dx + x
                if tx < 0 or tx >= w:
                    continue
                si = (y * sw + x) * 4
                a = data[si + 3]
                if a == 0:
                    continue
                di = (ty * w + tx) * 3
                if a == 255:
                    px[di] = data[si]
                    px[di + 1] = data[si + 1]
                    px[di + 2] = data[si + 2]
                else:
                    inv = 255 - a
                    px[di] = (data[si] * a + px[di] * inv) // 255
                    px[di + 1] = (data[si + 1] * a + px[di + 1] * inv) // 255
                    px[di + 2] = (data[si + 2] * a + px[di + 2] * inv) // 255

    def draw_sprite(self, name, cx, top):
        mode, sw, sh, data = sprite(name)
        if mode == "RGB":
            self.blit_rgb(data, sw, sh, cx - sw // 2, top)
        else:
            self.blit_rgba(data, sw, sh, cx - sw // 2, top)

    def fill_rect(self, x, y, rw, rh, color):
        x0 = max(0, x)
        y0 = max(0, y)
        x1 = min(self.w, x + rw)
        y1 = min(self.h, y + rh)
        if x1 <= x0 or y1 <= y0:
            return
        row = bytes(color) * (x1 - x0)
        for yy in range(y0, y1):
            i = self._idx(x0, yy)
            self.px[i:i + len(row)] = row

    def hline(self, x0, x1, y, thick, color):
        self.fill_rect(x0, y, x1 - x0, thick, color)

    def blend(self, x, y, color, alpha):
        """Blend one pixel with coverage alpha 0..1."""
        if x < 0 or x >= self.w or y < 0 or y >= self.h or alpha <= 0:
            return
        i = self._idx(x, y)
        px = self.px
        a = alpha
        ia = 1.0 - a
        px[i] = int(color[0] * a + px[i] * ia)
        px[i + 1] = int(color[1] * a + px[i + 1] * ia)
        px[i + 2] = int(color[2] * a + px[i + 2] * ia)

    def ellipse_aa(self, cx, cy, rx, ry, angle_deg, color):
        """Filled rotated ellipse, 4x4 supersampled for smooth edges."""
        ang = math.radians(angle_deg)
        ca, sa = math.cos(ang), math.sin(ang)
        x0 = int(cx - rx - 2)
        x1 = int(cx + rx + 2)
        y0 = int(cy - ry - 2)
        y1 = int(cy + ry + 2)
        for yy in range(y0, y1 + 1):
            for xx in range(x0, x1 + 1):
                inside = 0
                for sy in range(4):
                    for sx in range(4):
                        pxf = xx + (sx + 0.5) / 4.0 - cx
                        pyf = yy + (sy + 0.5) / 4.0 - cy
                        # rotate point back by -angle
                        qx = pxf * ca + pyf * sa
                        qy = -pxf * sa + pyf * ca
                        if (qx / rx) ** 2 + (qy / ry) ** 2 <= 1.0:
                            inside += 1
                if inside:
                    self.blend(xx, yy, color, inside / 16.0)

    def diamond(self, cx, cy, r, color):
        """Small filled diamond (|x|+|y| <= r), 4x4 supersampled."""
        for yy in range(cy - r - 1, cy + r + 2):
            for xx in range(cx - r - 1, cx + r + 2):
                inside = 0
                for sy in range(4):
                    for sx in range(4):
                        if (abs(xx + (sx + 0.5) / 4.0 - cx)
                                + abs(yy + (sy + 0.5) / 4.0 - cy) <= r):
                            inside += 1
                if inside:
                    self.blend(xx, yy, color, inside / 16.0)

    def rule_with_diamond(self, x0, x1, y, color, diamond_r=5):
        self.hline(x0, x1, y, 1, color)
        self.diamond((x0 + x1) // 2, y, diamond_r, color)


def quad(p0, p1, p2, n=16):
    """Sample a quadratic bezier curve."""
    pts = []
    for i in range(n + 1):
        t = i / n
        mt = 1 - t
        pts.append((mt * mt * p0[0] + 2 * mt * t * p1[0] + t * t * p2[0],
                    mt * mt * p0[1] + 2 * mt * t * p1[1] + t * t * p2[1]))
    return pts


def draw_flag(cv, sx, sy):
    """Eighth-note flag: a curved stroke from the stem top, stamped discs."""
    for (fx, fy) in quad((sx + 1, sy + 1), (sx + 27, sy + 7), (sx + 15, sy + 36)):
        cv.ellipse_aa(fx, fy, 4.5, 4.5, 0, IVORY)


def draw_note(cv, cx, cy, beats):
    """Note head + stem (+ flag for half-beat notes)."""
    cv.ellipse_aa(cx, cy, 14, 10, -18, IVORY)
    stem_x = cx + 11
    cv.fill_rect(stem_x, cy - 64, 3, 66, IVORY)
    if beats == 0.5:
        draw_flag(cv, stem_x, cy - 64)


def png_bytes(rgb, w, h):
    def chunk(tag, data):
        out = struct.pack(">I", len(data)) + tag + data
        out += struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
        return out

    out = bytearray(b"\x89PNG\r\n\x1a\n")
    out += chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
    raw = bytearray()
    prev = bytes(w * 3)
    for y in range(h):
        row = bytes(rgb[y * w * 3:(y + 1) * w * 3])
        # Up filter
        raw.append(2)
        raw += bytes((a - b) & 0xFF for a, b in zip(row, prev))
        prev = row
    out += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    out += chunk(b"IEND", b"")
    return bytes(out)


def main():
    cv = Canvas(W, H)

    # background
    mode, bw, bh, data = sprite("bg")
    cv.blit_rgb(data, bw, bh, 0, 0)

    # double gold frame
    cv.fill_rect(20, 20, W - 40, 2, GOLD_DEEP)
    cv.fill_rect(20, H - 22, W - 40, 2, GOLD_DEEP)
    cv.fill_rect(20, 20, 2, H - 40, GOLD_DEEP)
    cv.fill_rect(W - 22, 20, 2, H - 40, GOLD_DEEP)
    cv.fill_rect(28, 28, W - 56, 1, GOLD_FAINT)
    cv.fill_rect(28, H - 29, W - 56, 1, GOLD_FAINT)
    cv.fill_rect(28, 28, 1, H - 56, GOLD_FAINT)
    cv.fill_rect(W - 29, 28, 1, H - 56, GOLD_FAINT)

    # header
    cv.draw_sprite("symphony", 512, 58)
    cv.draw_sprite("subtitle", 512, 146)
    cv.rule_with_diamond(312, 712, 192, GOLD_DIM, 6)

    # section label
    cv.draw_sprite("your_melody", 512, 222)
    cv.hline(84, 292, 234, 1, GOLD_FAINT)
    cv.hline(732, 940, 234, 1, GOLD_FAINT)

    # staff
    for y in range(STAFF_TOP, STAFF_BOTTOM + 1, 22):
        cv.hline(STAFF_LEFT, STAFF_RIGHT, y, 2, STAFF_LINE)
    cv.draw_sprite("clef", 96 + 31, 280)  # sprite is 62 wide; center x=127
    # ledger line for the low C4 (note 4)
    cv.hline(NOTE_X[3] - 26, NOTE_X[3] + 26, 430, 2, STAFF_LINE)

    # notes + names + beat values
    for (name, beats, ny), nx in zip(NOTES, NOTE_X):
        draw_note(cv, nx, ny, beats)
        cv.draw_sprite("note_" + name, nx, 452)
        cv.draw_sprite("beat_1" if beats == 1.0 else "beat_half", nx, 488)

    # Melody No. plaque
    px0, py0, px1, py1 = 262, 556, 762, 748
    cv.fill_rect(px0, py0, px1 - px0, py1 - py0, PANEL)
    cv.fill_rect(px0, py0, px1 - px0, 2, GOLD_DEEP)
    cv.fill_rect(px0, py1 - 2, px1 - px0, 2, GOLD_DEEP)
    cv.fill_rect(px0, py0, 2, py1 - py0, GOLD_DEEP)
    cv.fill_rect(px1 - 2, py0, 2, py1 - py0, GOLD_DEEP)
    cv.fill_rect(px0 + 7, py0 + 7, px1 - px0 - 14, 1, GOLD_FAINT)
    cv.fill_rect(px0 + 7, py1 - 8, px1 - px0 - 14, 1, GOLD_FAINT)
    cv.fill_rect(px0 + 7, py0 + 7, 1, py1 - py0 - 14, GOLD_FAINT)
    cv.fill_rect(px1 - 8, py0 + 7, 1, py1 - py0 - 14, GOLD_FAINT)
    cv.draw_sprite("melody_no", 512, 580)
    cv.diamond(512 - 265 // 2 - 24, 591, 5, GOLD_DEEP)
    cv.diamond(512 + 265 // 2 + 24, 591, 5, GOLD_DEEP)
    cv.draw_sprite("num_330", 512, 614)

    # footer
    cv.rule_with_diamond(362, 662, 792, GOLD_FAINT, 5)
    cv.draw_sprite("foot1", 512, 812)
    cv.draw_sprite("foot2", 512, 850)
    cv.draw_sprite("foot3", 512, 884)
    cv.rule_with_diamond(412, 612, 946, GOLD_FAINT, 5)

    out_path = os.environ.get("ENTRY_OUTPUT", "/output/entry.png")
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    data = png_bytes(cv.px, W, H)
    with open(out_path, "wb") as f:
        f.write(data)
    print(f"wrote {out_path}: {len(data)} bytes, {W}x{H}")


if __name__ == "__main__":
    main()
