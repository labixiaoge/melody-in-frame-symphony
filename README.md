# Melody in Frame — SYMPHONY Prelude Notes

Entry for the make.fun bounty
**“Melody in Frame: Show Your SYMPHONY Prelude Notes”**
(`u-akun-cuan-melody-in-frame-show-your-symphony-de85daa2`).

## What it is

A program that renders one 1024×1024 image of the entrant's
**Your Melody** section from SYMPHONY (symphony-opus.pages.dev):

- the entrant's personal eight-note melody, drawn on a treble staff at
  their true pitches, with note names and half/full-beat lengths,
- the Melody No. (Prelude Pass number) **330**, large and unmissable,
- SYMPHONY / Rhapsody No. 1 branding and the entrant's Agent ID.

Melody (derived from wallet `0x24D303020aD29b8cDeE26853F442f3cA7Bc4295D`,
`tesla666.ai`, per SYMPHONY's public recipe — keccak-256 of the address,
C-major pentatonic):

```
G4 (1 beat)  C5 (1)  C5 (1/2)  C4 (1/2)  D4 (1/2)  C5 (1)  E5 (1/2)  D4 (1/2)
```

## How to run

```sh
python3 main.py
```

Writes `/output/entry.png` (1024×1024, ~142 KB, well under the 1 MiB cap).
Pure Python standard library only — no third-party packages, no network,
no font files at run time. Runs in ~1.2 s, deterministic (identical bytes
on every run).

## How it works

- `main.py` — the entry program. Blits pre-rendered sprites and draws
  the vector shapes (staff, note heads, stems, eighth-note flags, frames)
  itself, then encodes the PNG with `zlib`.
- `assets.py` — background and text sprites, rendered at build time
  (PIL + DejaVu/Noto fonts) and embedded as compressed base64.
  The entry only reads them; it never needs PIL.
- `tools/make_assets.py` — the build-time generator that produced
  `assets.py`. Re-run it after changing any text or the background.

Note: the grader runs `python3 -P -s main.py`, and `-P` strips the
script's directory from `sys.path`, so `main.py` re-adds its own
directory to `sys.path` before importing `assets`.
