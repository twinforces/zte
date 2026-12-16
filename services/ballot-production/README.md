# Ballot production

**Why:** Ballot Definition designer, printer, JIT test-ballot injector. Emoji sequences are ZTE extensions.

Emoji designer (sloppy): `emoji_designer.py` — at most one fully-qualified glyph per Unicode emoji group. Vendored `third_party/unicode/emoji-test.txt` (Emoji 16.0). `SLOPPY_EXAMPLE_ALLOW_LIST` is an example, not the jurisdiction catalog.

Layout slice: `layout.py` — contest list → `ZTE.BallotFace` + 300 dpi PNG. QR of `U`. Fiducials square UL / circle LR. Candidates are election definition, not VRI. Printer/JIT injector still later.
