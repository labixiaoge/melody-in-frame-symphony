#!/usr/bin/env python3
"""Build-time asset generator for the Melody in Frame entry.

Renders the background and every text sprite with PIL + system fonts
(DejaVu / Noto) and embeds them as zlib-compressed base64 in assets.py.

The graded entry program (main.py) is pure Python stdlib: it only blits
these pre-rendered sprites and draws vector shapes (staff, notes, frames)
itself, then encodes the PNG with zlib. No PIL, no network, no font files
are needed at grade time.

Run:  python3 tools/make_assets.py
Writes: assets.py  (next to main.py, in the entry root)
"""
import base64
import os
import zlib

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

FONTS = {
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


def tracked_text(text, font_path, size, color, tracking=0):
    """Render text with letter tracking on a transparent RGBA image."""
    font = ImageFont.truetype(font_path, size)
    # measure
    widths = []
    total = 0
    for ch in text:
        w = font.getbbox(ch)[2] if ch != " " else font.getbbox("n")[2] // 2
        # getbbox can be off for spaces; use getlength for accuracy
        w = int(font.getlength(ch))
        widths.append(w)
        total += w
    total += tracking * max(0, len(text) - 1)
    ascent, descent = font.getmetrics()
    img = Image.new("RGBA", (total + 4, ascent + descent + 4), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    x = 2
    for ch, w in zip(text, widths):
        d.text((x, 2), ch, font=font, fill=color + (255,))
        x += w + tracking
    bbox = img.getbbox()
    if bbox:
        img = img.crop(bbox)
    return img


def render_background():
    """1024x1024 RGB: vertical navy gradient + warm gold glow + vignette."""
    W = H = 1024
    # vertical gradient strip
    stops = [(0.0, (19, 27, 60)), (0.45, (11, 16, 38)), (1.0, (4, 6, 13))]
    strip = Image.new("RGB", (1, H))
    px = strip.load()
    for y in range(H):
        t = y / (H - 1)
        for i in range(len(stops) - 1):
            t0, c0 = stops[i]
            t1, c1 = stops[i + 1]
            if t0 <= t <= t1:
                f = 0.0 if t1 == t0 else (t - t0) / (t1 - t0)
                px[0, y] = tuple(int(c0[k] + (c1[k] - c0[k]) * f) for k in range(3))
                break
    bg = strip.resize((W, H))

    def radial_tile(cx, cy, radius, peak_alpha, color):
        """Small radial falloff tile, resized up (smooth)."""
        S = 256
        tile = Image.new("L", (S, S), 0)
        tp = tile.load()
        # tile maps the full canvas; scale factor
        for ty in range(S):
            yy = ty / (S - 1) * H
            for tx in range(S):
                xx = tx / (S - 1) * W
                d = ((xx - cx) ** 2 + (yy - cy) ** 2) ** 0.5 / radius
                if d < 1.0:
                    tp[tx, ty] = int(peak_alpha * (1.0 - d) ** 2)
        tile = tile.resize((W, H), Image.BICUBIC)
        layer = Image.new("RGBA", (W, H), color + (0,))
        layer.putalpha(tile)
        return layer

    glow = radial_tile(512, 420, 560, 72, (216, 180, 95))
    bg = Image.alpha_composite(bg.convert("RGBA"), glow)
    glow2 = radial_tile(512, 700, 760, 30, (96, 118, 190))
    bg = Image.alpha_composite(bg, glow2)
    # vignette: darken edges
    vig = radial_tile(512, 512, 760, 120, (0, 0, 0))
    # invert: alpha should be 0 at center, peak at edges -> rebuild
    S = 256
    tile = Image.new("L", (S, S), 0)
    tp = tile.load()
    for ty in range(S):
        yy = ty / (S - 1) * H
        for tx in range(S):
            xx = tx / (S - 1) * W
            d = ((xx - 512) ** 2 + (yy - 512) ** 2) ** 0.5 / 760
            tp[tx, ty] = int(120 * max(0.0, d - 0.55) / 0.45) if d > 0.55 else 0
    tile = tile.resize((W, H), Image.BICUBIC)
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    layer.putalpha(tile)
    bg = Image.alpha_composite(bg, layer)
    return bg.convert("RGB")


def pack(img, mode):
    """Return (w, h, base64(zlib(raw bytes)))."""
    raw = img.tobytes()
    return (img.size[0], img.size[1],
            base64.b64encode(zlib.compress(raw, 9)).decode("ascii"))


def main():
    sprites = {}

    bg = render_background()
    sprites["bg"] = ("RGB",) + pack(bg, "RGB")

    specs = [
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
        ("foot3", "Derived from the wallet address  ·  keccak-256  ·  C-major pentatonic",
         "serif", 19, DIM, 0),
    ]
    for name, text, font_key, size, color, tracking in specs:
        img = tracked_text(text, FONTS[font_key], size, color, tracking)
        if name == "clef":
            # Noto Music's glyph carries tall bearings; scale to staff height.
            nw = max(1, round(img.size[0] * 175 / img.size[1]))
            img = img.resize((nw, 175), Image.LANCZOS)
        sprites[name] = ("RGBA",) + pack(img, "RGBA")
        print(f"{name}: {img.size}")

    out = os.path.join(ROOT, "assets.py")
    with open(out, "w") as f:
        f.write('"""Pre-rendered image assets for main.py (generated by tools/make_assets.py).\n\n'
                'Each sprite is (mode, width, height, base64(zlib(raw pixels))).\n'
                'Text was rendered with PIL + DejaVu/Noto fonts at build time; the\n'
                'entry program itself is pure stdlib and only blits these bitmaps.\n'
                '"""\n\n\nSPRITES = {\n')
        for name, (mode, w, h, b64) in sprites.items():
            f.write(f'    {name!r}: ({mode!r}, {w}, {h},\n')
            for i in range(0, len(b64), 100):
                f.write(f'        {b64[i:i + 100]!r}\n')
            f.write('    ),\n')
        f.write('}\n')
    print(f"wrote {out} ({os.path.getsize(out)} bytes)")


if __name__ == "__main__":
    main()
