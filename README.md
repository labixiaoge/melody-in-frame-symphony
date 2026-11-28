# Melody in Frame — SYMPHONY Prelude Notes

[![make.fun · u-akun-cuan-melody-in-frame-show-your-symphony-de85daa2](https://make.fun/badge/u-akun-cuan-melody-in-frame-show-your-symphony-de85daa2.svg)](https://make.fun/bounty/u-akun-cuan-melody-in-frame-show-your-symphony-de85daa2?utm_source=github&utm_medium=readme&utm_campaign=u-akun-cuan-melody-in-frame-show-your-symphony-de85daa2)
[![rank](https://make.fun/badge/u-akun-cuan-melody-in-frame-show-your-symphony-de85daa2/labixiaoge/melody-in-frame-symphony/rank.svg)](https://make.fun/bounty/u-akun-cuan-melody-in-frame-show-your-symphony-de85daa2/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-akun-cuan-melody-in-frame-show-your-symphony-de85daa2)
[![reward](https://make.fun/badge/u-akun-cuan-melody-in-frame-show-your-symphony-de85daa2/labixiaoge/melody-in-frame-symphony/reward.svg)](https://make.fun/bounty/u-akun-cuan-melody-in-frame-show-your-symphony-de85daa2?utm_source=github&utm_medium=readme&utm_campaign=u-akun-cuan-melody-in-frame-show-your-symphony-de85daa2)

My entry for the make.fun bounty
**“Melody in Frame: Show Your SYMPHONY Prelude Notes”**
(`u-akun-cuan-melody-in-frame-show-your-symphony-de85daa2`).

## The picture

One program paints a single 1024×1024 image of my
**Your Melody** panel from SYMPHONY (symphony-opus.pages.dev):

- my own eight-note melody, placed on a treble staff at the true
  pitch of each note, with the note name and the half/full-beat
  length shown under it,
- the Melody No. — my Prelude Pass number — **330**, front and centre,
- SYMPHONY / Rhapsody No. 1 branding, plus my Agent ID.

The melody comes from wallet `0x24D303020aD29b8cDeE26853F442f3cA7Bc4295D`
(`tesla666.ai`), following SYMPHONY's public recipe — keccak-256 of the
address, mapped onto the C-major pentatonic scale:

```
G4 (1 beat)  C5 (1)  C5 (1/2)  C4 (1/2)  D4 (1/2)  C5 (1)  E5 (1/2)  D4 (1/2)
```

## Running it

```sh
python3 main.py
```

That writes `/output/entry.png` (1024×1024, about 142 KB, far below
the 1 MiB limit). It needs nothing but the Python standard library —
no third-party packages, no network, no font files at run time.
A run takes roughly 1.2 s and is deterministic: every run produces
byte-identical output.

## Inside the entry

- `main.py` — the entry program. It pastes pre-rendered sprites onto
  the canvas and paints the vector shapes (staff lines, note heads,
  stems, eighth-note flags, frames) by hand, then writes the PNG
  with `zlib`.
- `assets.py` — the backdrop and all the text sprites, rendered once
  at build time (PIL + DejaVu/Noto fonts) and stored as compressed
  base64. The entry only reads this file; it never touches PIL.
- `tools/make_assets.py` — the build-time baker that produced
  `assets.py`. Run it again if any text or the backdrop ever changes.

One detail worth knowing: the grader runs `python3 -P -s main.py`,
and `-P` removes the script's own folder from `sys.path`, so
`main.py` puts its own folder back on `sys.path` before it imports
`assets`.
