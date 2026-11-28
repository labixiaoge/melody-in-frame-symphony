#!/usr/bin/env python3
"""Build-time sprite baker for the Melody in Frame entry.

Draws the backdrop and every line of text with PIL plus the system
fonts (DejaVu / Noto), then packs the results as zlib-compressed
base64 inside assets.py.

The graded program (main.py) stays pure Python stdlib: it only pastes
these pre-baked bitmaps onto the canvas and paints the vector shapes
(staff, note heads, stems, frames) by hand, then writes the PNG with
zlib. Nothing at grade time needs PIL, the network, or font files.

Usage:  python3 tools/make_assets.py
Output: assets.py  (sitting next to main.py, in the entry root)
"""
import base64
import os
import zlib

from PIL import Image, ImageDraw, ImageFont

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
ENTRY_ROOT = os.path.dirname(SCRIPT_DIR)

FONT_PATHS = {
    "display_bold": "/usr/share/fonts/truetype/noto/NotoSerifDisplay-Bold.ttf",
    "display_semibold": "/usr/share/fonts/truetype/noto/NotoSerifDisplay-SemiBold.ttf",
    "display": "/usr/share/fonts/truetype/noto/NotoSerifDisplay-Regular.ttf",
    "serif_bold": "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf",
    "serif": "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf",
    "music": "/usr/share/fonts/truetype/noto/NotoMusic-Regular.ttf",
}

GOLD = (232, 205, 133)
GOLD_DIM = (201, 169, 97)
GOLD_DEEP = (216, 180, 92)
IVORY = (245, 237, 214)
IVORY2 = (242, 235, 216)
MUTED = (154, 143, 110)
DIM = (122, 113, 89)


def render_tracked_text(label, path, pt, rgb, spacing=0):
    """Paint one line of text with letter spacing onto a clear RGBA sheet."""
    face = ImageFont.truetype(path, pt)
    # Measure each glyph first so the sheet is exactly wide enough.
    glyph_widths = []
    advance = 0
    for glyph in label:
        width = face.getbbox(glyph)[2] if glyph != " " else face.getbbox("n")[2] // 2
        # getbbox can be off for spaces; getlength is the accurate width.
        width = int(face.getlength(glyph))
        glyph_widths.append(width)
        advance += width
    advance += spacing * max(0, len(label) - 1)
    ascent, descent = face.getmetrics()
    sheet = Image.new("RGBA", (advance + 4, ascent + descent + 4), (0, 0, 0, 0))
    pen = ImageDraw.Draw(sheet)
    cursor = 2
    for glyph, width in zip(label, glyph_widths):
        pen.text((cursor, 2), glyph, font=face, fill=rgb + (255,))
        cursor += width + spacing
    trim_box = sheet.getbbox()
    if trim_box:
        sheet = sheet.crop(trim_box)
    return sheet


def paint_background():
    """1024x1024 RGB backdrop: navy vertical gradient, gold glow, vignette."""
    side = 1024
    # Top-to-bottom gradient built as a one-pixel-wide column.
    gradient_stops = [(0.0, (19, 27, 60)), (0.45, (11, 16, 38)), (1.0, (4, 6, 13))]
    column = Image.new("RGB", (1, side))
    column_px = column.load()
    for row in range(side):
        t = row / (side - 1)
        for idx in range(len(gradient_stops) - 1):
            t0, c0 = gradient_stops[idx]
            t1, c1 = gradient_stops[idx + 1]
            if t0 <= t <= t1:
                frac = 0.0 if t1 == t0 else (t - t0) / (t1 - t0)
                column_px[0, row] = tuple(
                    int(c0[k] + (c1[k] - c0[k]) * frac) for k in range(3)
                )
                break
    backdrop = column.resize((side, side))

    def glow_tile(centre_x, centre_y, radius, peak_alpha, tint):
        """A small radial falloff mask, scaled up for a smooth halo."""
        tile_size = 256
        mask = Image.new("L", (tile_size, tile_size), 0)
        mask_px = mask.load()
        # The tile spans the whole canvas; map tile cells to canvas coords.
        for ty in range(tile_size):
            yy = ty / (tile_size - 1) * side
            for tx in range(tile_size):
                xx = tx / (tile_size - 1) * side
                dist = ((xx - centre_x) ** 2 + (yy - centre_y) ** 2) ** 0.5 / radius
                if dist < 1.0:
                    mask_px[tx, ty] = int(peak_alpha * (1.0 - dist) ** 2)
        mask = mask.resize((side, side), Image.BICUBIC)
        sheet = Image.new("RGBA", (side, side), tint + (0,))
        sheet.putalpha(mask)
        return sheet

    halo_top = glow_tile(512, 420, 560, 72, (216, 180, 95))
    backdrop = Image.alpha_composite(backdrop.convert("RGBA"), halo_top)
    halo_low = glow_tile(512, 700, 760, 30, (96, 118, 190))
    backdrop = Image.alpha_composite(backdrop, halo_low)
    # Vignette: darken the corners and edges.
    shade = glow_tile(512, 512, 760, 120, (0, 0, 0))
    # Invert the falloff: alpha 0 at the centre, peaking at the rim.
    tile_size = 256
    mask = Image.new("L", (tile_size, tile_size), 0)
    mask_px = mask.load()
    for ty in range(tile_size):
        yy = ty / (tile_size - 1) * side
        for tx in range(tile_size):
            xx = tx / (tile_size - 1) * side
            dist = ((xx - 512) ** 2 + (yy - 512) ** 2) ** 0.5 / 760
            mask_px[tx, ty] = int(120 * max(0.0, dist - 0.55) / 0.45) if dist > 0.55 else 0
    mask = mask.resize((side, side), Image.BICUBIC)
    sheet = Image.new("RGBA", (side, side), (0, 0, 0, 0))
    sheet.putalpha(mask)
    backdrop = Image.alpha_composite(backdrop, sheet)
    return backdrop.convert("RGB")


def encode_sprite(picture):
    """Return (width, height, base64(zlib(raw pixels)))."""
    raw = picture.tobytes()
    return (
        picture.size[0],
        picture.size[1],
        base64.b64encode(zlib.compress(raw, 9)).decode("ascii"),
    )


def main():
    bundle = {}

    backdrop = paint_background()
    bundle["bg"] = ("RGB",) + encode_sprite(backdrop)

    text_specs = [
        ("symphony", "SYMPHONY", "display_bold", 96, GOLD, 18),
        ("subtitle", "RHAPSODY No. 1  ·  SEASON 1", "display", 27, GOLD_DIM, 7),
        ("your_melody", "YOUR MELODY", "display_bold", 34, IVORY2, 12),
        ("clef", "\U0001D11E", "music", 175, GOLD_DEEP, 0),
        ("note_G4", "G4", "serif_bold", 36, IVORY, 0),
        ("note_C5", "C5", "serif_bold", 36, IVORY, 0),
        ("note_C4", "C4", "serif_bold", 36, IVORY, 0),
        ("note_D4", "D4", "serif_bold", 36, IVORY, 0),
        ("note_E5", "E5", "serif_bold", 36, IVORY, 0),
        ("beat_1", "1 BEAT", "serif_bold", 16, GOLD_DIM, 1),
        ("beat_half", "\u00bd BEAT", "serif_bold", 16, GOLD_DIM, 1),
        ("melody_no", "MELODY No.", "display_semibold", 30, GOLD_DEEP, 9),
        ("num_330", "330", "display_bold", 148, IVORY, 6),
        ("foot1", "PRELUDE PASS  ·  SYMPHONY ($OPUS)", "serif_bold", 27, (237, 228, 200), 1),
        ("foot2", "tesla666.ai  \u2014  Binance Agent ID  ·  BNB Chain", "serif", 23, MUTED, 0),
        (
            "foot3",
            "Derived from the wallet address  ·  keccak-256  ·  C-major pentatonic",
            "serif",
            19,
            DIM,
            0,
        ),
    ]
    for key, label, font_key, pt, rgb, spacing in text_specs:
        picture = render_tracked_text(label, FONT_PATHS[font_key], pt, rgb, spacing)
        if key == "clef":
            # Noto Music's glyph carries tall bearings; scale to staff height.
            new_width = max(1, round(picture.size[0] * 175 / picture.size[1]))
            picture = picture.resize((new_width, 175), Image.LANCZOS)
        bundle[key] = ("RGBA",) + encode_sprite(picture)
        print(f"{key}: {picture.size}")

    target_path = os.path.join(ENTRY_ROOT, "assets.py")
    with open(target_path, "w") as handle:
        handle.write(
            '"""Pre-rendered image assets for main.py (generated by tools/make_assets.py).\n\n'
            "Each sprite is (mode, width, height, base64(zlib(raw pixels))).\n"
            "Text was rendered with PIL + DejaVu/Noto fonts at build time; the\n"
            "entry program itself is pure stdlib and only blits these bitmaps.\n"
            '"""\n\n\nSPRITES = {\n'
        )
        for key, (mode, width, height, payload) in bundle.items():
            handle.write(f"    {key!r}: ({mode!r}, {width}, {height}, {payload!r}),\n")
        handle.write("}\n")
    print(f"wrote {target_path} ({os.path.getsize(target_path)} bytes)")


if __name__ == "__main__":
    main()
