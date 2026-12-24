# Ballot production

**Why:** Ballot Definition designer, printer, JIT test-ballot injector. Emoji sequences are ZTE extensions.

Emoji designer: `emoji_designer.py` — grok.com practical disambiguation example list; 🐴 Democrat (donkey), 🐘 Republican; still refuse two Smileys & Emotion glyphs. Sequences required only when names in a contest are similar. Vendored `third_party/unicode/emoji-test.txt` (Emoji 16.0). `SLOPPY_EXAMPLE_ALLOW_LIST` is an example, not the jurisdiction catalog.

Layout slice: `layout.py` — contest list → `ZTE.BallotBook` (letter faces). Pack races onto each sheet, then paginate. Style page is cached; issued QR is `{U}/p{page}.{sig}` (`sheet_sign.py`, Ed25519 PLACEHOLDER). Minted `U` is random UUIDv4; UUIDv7 is refused (timestamp). Fiducials square UL / circle LR. Candidates are election definition, not VRI. YAML export: `yaml_flow.py` (pretty flow, wrap 100).

Arbitrary test ballots: `test_ballots.py` — clone-name candidates plus public-domain poem/Shakespeare initiative titles.

Poison pack: `poison.py` — lab stock with a cloned issued `U` and a QR signed by the wrong key. Print via `PrintPoisonBatch`. Not issued inventory.

Counter fixtures: `wire_fixtures.py` — one shard per contest, filled-bubble PNG + `ZTE.WireBallot` + SHA-256 via `scrub_from_wire` (cached style + overlay `U` + occupancy). Each fixture also wears an Elasticsearch-era comic-book `clone_name`. Write-in occupancy, no handwriting. That same scrub is how a marked camera PNG is replaced for public publication.

Print: `paint_book_pdf` is the kitchen composite (one page per face). `paint_style_pdf` / `paint_overlay_pdf` are the two shop files. `compose_print_layers` walks overlay vs style for the misalignment harness. `print_ipp.py` (`MemoryPrintDriver` in tests, CUPS `lp` when `ZTE_PRINT=cups`) still submits the composite. JIT test-ballot injector still later.
