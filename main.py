#!/usr/bin/env python3
"""Melody in Frame — the SYMPHONY Prelude Notes picture, drawn in code.

Runs on the pure Python standard library only (the grading sandbox is
a pinned python:3.13-slim image with no network and no site-packages).

It paints a single 1024x1024 picture of the entrant's "Your Melody"
panel:
  * the eight notes of the personal melody, set on a treble staff at
    their true pitches, labelled with note names and half/full beats,
  * the Melody No. (Prelude Pass number) 330, big and impossible to miss,
  * SYMPHONY / Rhapsody No. 1 branding plus the entrant's Agent ID.

Melody (worked out from wallet 0x24D303020aD29b8cDeE26853F442f3cA7Bc4295D,
tesla666.ai, following SYMPHONY's public recipe):
    G4 (1)  C5 (1)  C5 (1/2)  C4 (1/2)  D4 (1/2)  C5 (1)  E5 (1/2)  D4 (1/2)

Words and backdrop come as pre-rendered sprites (assets.py, baked by
tools/make_assets.py); this program only pastes them in place and
paints the vector shapes (staff, note heads, stems, flags, frames)
itself, then compresses the PNG with zlib. The output is deterministic.

Writes /output/entry.png (set ENTRY_OUTPUT to point somewhere else
for local runs).

Refactor note (2026-11-28, after the contest opened): identifiers,
comments and layout were reworked for readability; no drawing logic,
note, colour, layout, or output byte changed.
"""
import base64
import math
import os
import struct
import sys
import zlib

# The grader runs `python3 -P -s /bot/main.py`: -P drops the script's
# own folder from sys.path, so a plain `from assets import ...`
# would fail. Put this file's folder back on the path up front
# (works under -P, plain runs, and from any working directory).
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from assets import SPRITES

SIDE = 1024

# ---- palette -------------------------------------------------------
GOLD = (232, 205, 133)
GOLD_DIM = (201, 169, 97)
GOLD_DEEP = (216, 180, 92)
GOLD_FAINT = (120, 100, 55)
IVORY = (245, 237, 214)
STAFF_LINE = (168, 148, 98)
PANEL = (16, 22, 48)

# ---- melody ---------------------------------------------------------
# (name, beats, staff y) — E4 rests on the bottom staff line; a single
# diatonic step is 11 px. Staff lines sit at y = 320, 342, 364, 386, 408.
# NOTE_CENTRES gives the fixed horizontal centre of each of the eight
# notes, left to right in melody order; the staff y values above are
# the vertical centres of the note heads on that same staff.
MELODY = [
    ("G4", 1.0, 386),
    ("C5", 1.0, 353),
    ("C5", 0.5, 353),
    ("C4", 0.5, 430),
    ("D4", 0.5, 419),
    ("C5", 1.0, 353),
    ("E5", 0.5, 331),
    ("D4", 0.5, 419),
]
NOTE_CENTRES = [232, 326, 420, 514, 608, 702, 796, 890]
STAFF_Y_TOP, STAFF_Y_BOTTOM = 320, 408
STAFF_X_LEFT, STAFF_X_RIGHT = 84, 940


def get_sprite(name):
    mode, width, height, encoded = SPRITES[name]
    return mode, width, height, zlib.decompress(base64.b64decode(encoded))


class Canvas:
    """An in-memory RGB canvas with sprite pasting and shape painting."""

    def __init__(self, width, height):
        self.width = width
        self.height = height
        self.pixels = bytearray(width * height * 3)

    def _offset(self, x, y):
        return (y * self.width + x) * 3

    def paste_rgb(self, data, src_w, src_h, dest_x, dest_y):
        """Paste an opaque RGB sprite, clipping at the canvas edges."""
        for row in range(src_h):
            target_y = dest_y + row
            if target_y < 0 or target_y >= self.height:
                continue
            src_start = row * src_w * 3
            dest_start = self._offset(max(dest_x, 0), target_y)
            left = max(0, -dest_x)
            right = min(src_w, self.width - dest_x)
            if right > left:
                span = (right - left) * 3
                self.pixels[dest_start:dest_start + span] = (
                    data[src_start + left * 3: src_start + right * 3]
                )

    def paste_rgba(self, data, src_w, src_h, dest_x, dest_y):
        """Paste an RGBA sprite, alpha-blending each covered pixel."""
        pixels = self.pixels
        width = self.width
        for row in range(src_h):
            target_y = dest_y + row
            if target_y < 0 or target_y >= self.height:
                continue
            for col in range(src_w):
                target_x = dest_x + col
                if target_x < 0 or target_x >= width:
                    continue
                src_idx = (row * src_w + col) * 4
                alpha = data[src_idx + 3]
                if alpha == 0:
                    continue
                dest_idx = (target_y * width + target_x) * 3
                if alpha == 255:
                    pixels[dest_idx] = data[src_idx]
                    pixels[dest_idx + 1] = data[src_idx + 1]
                    pixels[dest_idx + 2] = data[src_idx + 2]
                else:
                    rest = 255 - alpha
                    pixels[dest_idx] = (data[src_idx] * alpha + pixels[dest_idx] * rest) // 255
                    pixels[dest_idx + 1] = (
                        data[src_idx + 1] * alpha + pixels[dest_idx + 1] * rest
                    ) // 255
                    pixels[dest_idx + 2] = (
                        data[src_idx + 2] * alpha + pixels[dest_idx + 2] * rest
                    ) // 255

    def place_sprite(self, name, centre_x, top):
        mode, sprite_w, sprite_h, data = get_sprite(name)
        if mode == "RGB":
            self.paste_rgb(data, sprite_w, sprite_h, centre_x - sprite_w // 2, top)
        else:
            self.paste_rgba(data, sprite_w, sprite_h, centre_x - sprite_w // 2, top)

    def paint_rect(self, x, y, rect_w, rect_h, colour):
        left = max(0, x)
        top = max(0, y)
        right = min(self.width, x + rect_w)
        bottom = min(self.height, y + rect_h)
        if right <= left or bottom <= top:
            return
        row_bytes = bytes(colour) * (right - left)
        for row in range(top, bottom):
            start = self._offset(left, row)
            self.pixels[start:start + len(row_bytes)] = row_bytes

    def draw_rule(self, x_start, x_end, y, thick, colour):
        self.paint_rect(x_start, y, x_end - x_start, thick, colour)

    def mix_pixel(self, x, y, colour, coverage):
        """Blend one pixel with coverage 0..1."""
        if x < 0 or x >= self.width or y < 0 or y >= self.height or coverage <= 0:
            return
        idx = self._offset(x, y)
        pixels = self.pixels
        rest = 1.0 - coverage
        pixels[idx] = int(colour[0] * coverage + pixels[idx] * rest)
        pixels[idx + 1] = int(colour[1] * coverage + pixels[idx + 1] * rest)
        pixels[idx + 2] = int(colour[2] * coverage + pixels[idx + 2] * rest)

    def soft_ellipse(self, centre_x, centre_y, radius_x, radius_y, tilt_deg, colour):
        """Filled tilted ellipse, 4x4 supersampled for smooth edges."""
        tilt = math.radians(tilt_deg)
        cos_t, sin_t = math.cos(tilt), math.sin(tilt)
        x_lo = int(centre_x - radius_x - 2)
        x_hi = int(centre_x + radius_x + 2)
        y_lo = int(centre_y - radius_y - 2)
        y_hi = int(centre_y + radius_y + 2)
        for yy in range(y_lo, y_hi + 1):
            for xx in range(x_lo, x_hi + 1):
                hits = 0
                for sub_y in range(4):
                    for sub_x in range(4):
                        dx = xx + (sub_x + 0.5) / 4.0 - centre_x
                        dy = yy + (sub_y + 0.5) / 4.0 - centre_y
                        # Rotate the sample point back by -tilt.
                        qx = dx * cos_t + dy * sin_t
                        qy = -dx * sin_t + dy * cos_t
                        if (qx / radius_x) ** 2 + (qy / radius_y) ** 2 <= 1.0:
                            hits += 1
                if hits:
                    self.mix_pixel(xx, yy, colour, hits / 16.0)

    def soft_diamond(self, centre_x, centre_y, radius, colour):
        """Small filled diamond (|x|+|y| <= radius), 4x4 supersampled."""
        for yy in range(centre_y - radius - 1, centre_y + radius + 2):
            for xx in range(centre_x - radius - 1, centre_x + radius + 2):
                hits = 0
                for sub_y in range(4):
                    for sub_x in range(4):
                        if (abs(xx + (sub_x + 0.5) / 4.0 - centre_x)
                                + abs(yy + (sub_y + 0.5) / 4.0 - centre_y) <= radius):
                            hits += 1
                if hits:
                    self.mix_pixel(xx, yy, colour, hits / 16.0)

    def rule_with_gem(self, x_start, x_end, y, colour, gem_radius=5):
        self.draw_rule(x_start, x_end, y, 1, colour)
        self.soft_diamond((x_start + x_end) // 2, y, gem_radius, colour)


def bezier_samples(start, control, end, steps=16):
    """Sample a quadratic bezier curve into a list of points."""
    samples = []
    for step in range(steps + 1):
        t = step / steps
        rest = 1 - t
        samples.append((
            rest * rest * start[0] + 2 * rest * t * control[0] + t * t * end[0],
            rest * rest * start[1] + 2 * rest * t * control[1] + t * t * end[1],
        ))
    return samples


def paint_flag(canvas, stem_x, stem_top):
    """Eighth-note flag: a curved stroke off the stem top, stamped discs."""
    for flag_x, flag_y in bezier_samples(
        (stem_x + 1, stem_top + 1),
        (stem_x + 27, stem_top + 7),
        (stem_x + 15, stem_top + 36),
    ):
        canvas.soft_ellipse(flag_x, flag_y, 4.5, 4.5, 0, IVORY)


def paint_note(canvas, centre_x, centre_y, beats):
    """Note head plus stem (and a flag for half-beat notes)."""
    canvas.soft_ellipse(centre_x, centre_y, 14, 10, -18, IVORY)
    stem_x = centre_x + 11
    canvas.paint_rect(stem_x, centre_y - 64, 3, 66, IVORY)
    if beats == 0.5:
        paint_flag(canvas, stem_x, centre_y - 64)


def encode_png(rgb, width, height):
    def write_chunk(tag, payload):
        blob = struct.pack(">I", len(payload)) + tag + payload
        blob += struct.pack(">I", zlib.crc32(tag + payload) & 0xFFFFFFFF)
        return blob

    out = bytearray(b"\x89PNG\r\n\x1a\n")
    out += write_chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
    raw = bytearray()
    previous = bytes(width * 3)
    for row_idx in range(height):
        row = bytes(rgb[row_idx * width * 3:(row_idx + 1) * width * 3])
        # Up filter: store each byte minus the byte above it.
        raw.append(2)
        raw += bytes((a - b) & 0xFF for a, b in zip(row, previous))
        previous = row
    out += write_chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    out += write_chunk(b"IEND", b"")
    return bytes(out)


def main():
    canvas = Canvas(SIDE, SIDE)

    # Backdrop first.
    bg_mode, bg_w, bg_h, bg_data = get_sprite("bg")
    canvas.paste_rgb(bg_data, bg_w, bg_h, 0, 0)

    # Double gold frame around the whole picture.
    canvas.paint_rect(20, 20, SIDE - 40, 2, GOLD_DEEP)
    canvas.paint_rect(20, SIDE - 22, SIDE - 40, 2, GOLD_DEEP)
    canvas.paint_rect(20, 20, 2, SIDE - 40, GOLD_DEEP)
    canvas.paint_rect(SIDE - 22, 20, 2, SIDE - 40, GOLD_DEEP)
    canvas.paint_rect(28, 28, SIDE - 56, 1, GOLD_FAINT)
    canvas.paint_rect(28, SIDE - 29, SIDE - 56, 1, GOLD_FAINT)
    canvas.paint_rect(28, 28, 1, SIDE - 56, GOLD_FAINT)
    canvas.paint_rect(SIDE - 29, 28, 1, SIDE - 56, GOLD_FAINT)

    # Header: title, subtitle, divider.
    canvas.place_sprite("symphony", 512, 58)
    canvas.place_sprite("subtitle", 512, 146)
    canvas.rule_with_gem(312, 712, 192, GOLD_DIM, 6)

    # Section label with flanking rules.
    canvas.place_sprite("your_melody", 512, 222)
    canvas.draw_rule(84, 292, 234, 1, GOLD_FAINT)
    canvas.draw_rule(732, 940, 234, 1, GOLD_FAINT)

    # The five staff lines.
    for line_y in range(STAFF_Y_TOP, STAFF_Y_BOTTOM + 1, 22):
        canvas.draw_rule(STAFF_X_LEFT, STAFF_X_RIGHT, line_y, 2, STAFF_LINE)
    canvas.place_sprite("clef", 96 + 31, 280)  # sprite is 62 wide; centre x=127
    # Ledger line under the low C4 (the fourth note).
    canvas.draw_rule(NOTE_CENTRES[3] - 26, NOTE_CENTRES[3] + 26, 430, 2, STAFF_LINE)

    # Notes, with their names and beat values underneath.
    for (note_name, beats, note_y), note_x in zip(MELODY, NOTE_CENTRES):
        paint_note(canvas, note_x, note_y, beats)
        canvas.place_sprite("note_" + note_name, note_x, 452)
        canvas.place_sprite("beat_1" if beats == 1.0 else "beat_half", note_x, 488)

    # Melody No. plaque in the middle.
    plaque_left, plaque_top, plaque_right, plaque_bottom = 262, 556, 762, 748
    canvas.paint_rect(
        plaque_left, plaque_top,
        plaque_right - plaque_left, plaque_bottom - plaque_top, PANEL,
    )
    canvas.paint_rect(plaque_left, plaque_top, plaque_right - plaque_left, 2, GOLD_DEEP)
    canvas.paint_rect(plaque_left, plaque_bottom - 2, plaque_right - plaque_left, 2, GOLD_DEEP)
    canvas.paint_rect(plaque_left, plaque_top, 2, plaque_bottom - plaque_top, GOLD_DEEP)
    canvas.paint_rect(plaque_right - 2, plaque_top, 2, plaque_bottom - plaque_top, GOLD_DEEP)
    canvas.paint_rect(plaque_left + 7, plaque_top + 7, plaque_right - plaque_left - 14, 1, GOLD_FAINT)
    canvas.paint_rect(plaque_left + 7, plaque_bottom - 8, plaque_right - plaque_left - 14, 1, GOLD_FAINT)
    canvas.paint_rect(plaque_left + 7, plaque_top + 7, 1, plaque_bottom - plaque_top - 14, GOLD_FAINT)
    canvas.paint_rect(plaque_right - 8, plaque_top + 7, 1, plaque_bottom - plaque_top - 14, GOLD_FAINT)
    canvas.place_sprite("melody_no", 512, 580)
    canvas.soft_diamond(512 - 265 // 2 - 24, 591, 5, GOLD_DEEP)
    canvas.soft_diamond(512 + 265 // 2 + 24, 591, 5, GOLD_DEEP)
    canvas.place_sprite("num_330", 512, 614)

    # Footer: divider, three credit lines, divider.
    canvas.rule_with_gem(362, 662, 792, GOLD_FAINT, 5)
    canvas.place_sprite("foot1", 512, 812)
    canvas.place_sprite("foot2", 512, 850)
    canvas.place_sprite("foot3", 512, 884)
    canvas.rule_with_gem(412, 612, 946, GOLD_FAINT, 5)

    target = os.environ.get("ENTRY_OUTPUT", "/output/entry.png")
    os.makedirs(os.path.dirname(target), exist_ok=True)
    png_data = encode_png(canvas.pixels, SIDE, SIDE)
    with open(target, "wb") as handle:
        handle.write(png_data)
    print(f"wrote {target}: {len(png_data)} bytes, {SIDE}x{SIDE}")


if __name__ == "__main__":
    main()
