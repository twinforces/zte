# 28 — Emoji sequences (design goal)

## Why

Same-name candidates (Fake Dan Sullivan) and lookalike campaign shirts are confusion attacks. Emoji on the ballot is **disambiguation**, not decoration and not a second identity for every option. Ordinary distinct names (Ada Lovelace vs Dan Sullivan) are enough. A unique **structured** sequence is required when names in **the same contest** are similar (same last name, or one name contains the other's tokens). Then it is the public identifier on the ballot and on official materials. The catalog can stay **small**: this should be rare — typically one spoiler contest per state until people stop. The Fake Dan Sullivan is **double embarrassing**: the ballot had to grow glyphs because of them, and a lookalike shirt is still statute. The **ballot creator** (designer) must **reject** missing sequences in that case, and reject collisions or lookalikes whenever sequences exist. A T-shirt is still in-real-life statute ([18](18-policy-out-of-band.md)). The designer cannot arrest a shirt. Scan registration and occupancy look at ovals and fiducials, not glyphs.

This is also not the canary in-band grid binding ([23](23-canary-oracle.md)). Two different uses of emoji.

## Structure (slots)

Each candidate's official sequence is an ordered list of glyphs. Slots have roles:

1. **Party** — party-assigned. Shared by that party's candidates in this election. Voters can learn "elephant / donkey / whatever this jurisdiction published" once. The grok.com lab example uses 🐴 for Democrats (donkey; horse-face is the glyph on that set, not 🫏) and 🐘 for Republicans. Other parties pick other allow-list silhouettes. That pairing is the labeled example, not a builtin national Party table.
2. **Candidate** — self-chosen (or assigned if they decline). Unique among candidates **within** that party, and unique as a full sequence statewide for this election.
3. **Etc.** — extra uniqueness slots as needed (contest, uniqueness padding). Glyphs must still come from the official list. The designer adds slots until the uniqueness threshold is met. Do not invent a long secret passphrase of emoji.

The published sequence is the concatenation in slot order. Campaign materials that display the official sequence must show **all** slots, high-contrast, shape-plus-text, same order as the ballot.

`ZTE.EmojiSequence.sequence` is that ordered list. Slot 0 is party, slot 1 is candidate, later slots are uniqueness. Named fields can wait; the order is the contract.

## Official allow-list (distinctive glyphs)

There is an **official list of allowed emoji**, published with the election definition. Only those glyphs may appear in any slot.

The list is a human-factors choice: **very distinctive** shapes, not near-twins. People must not squint to tell a frown from a smile (even though humans are good at facial expressions at conversation distance). Prefer high-contrast silhouettes that survive newsprint, cheap color, and 300 dpi scans: animals, objects, simple symbols. Do not put 😀 and 🙁 on the same list. Skin-tone variants of the same glyph are one glyph or none.

This is an **allow-list**, not a banned list with the rest of Unicode open. Anything not on the list is a designer reject.

The jurisdiction publishes the list (3-of-5). Changing it is a knob. The designer does not invent new faces. Humans are good at facial expressions at conversation distance; a ballot mark is not a face across a table. Distinctive objects beat similar smiles.

**Smileys rule:** at most **one** fully-qualified glyph from Unicode group Smileys & Emotion. That is why 😀 and 🙁 cannot share a list. Skin-tone modifiers are rejected. `Component` is not a ballot category. Other groups may share the list when the silhouettes are distinct (🐴 and 🐘).

The lab example is a grok.com practical disambiguation set (animals, objects, simple symbols). Unicode group membership is not the catalog. A jurisdiction may tighten (subgroups, a smaller list, a lookalike metric). It must not loosen into two smiles.

**ZTE does not ship a legal catalog.** `SLOPPY_EXAMPLE_ALLOW_LIST` is that labeled example. Unicode/Noto are not a ballot HF list. Do not treat the example as the blessed set.

## Designer reject (software)

The ballot creator **must not emit** a ballot definition if any of these fail:

- Similar names in one contest and a candidate in that pair has **no** sequence.
- A present glyph is **not on the official allow-list**.
- Two candidates share the same full sequence.
- Two sequences are **lookalikes** even among allowed glyphs (homoglyphs that slipped onto the list). Start conservative.
- A present party slot disagrees with the candidate's `party_id` in the election definition.
- A present sequence is too short (needs party slot and candidate slot).

That reject is a **unit-testable** designer rule. Fake Dan Sullivan without a unique sequence is a designer bug. Distinct names with empty sequences are not.

## IRL remainder

Decoy shirts that display a lookalike or non-official sequence remain a crime. Software does not police clothing. Official sequences are posted at the polling place and in the personal app before Election Day so a voter can compare shirt vs ballot.

## Not this note

In-band emoji on the designer **grid** as a canary/test binding the scanner cannot treat as an ID list. That stays [23](23-canary-oracle.md). Do not use the public party/candidate sequence as a secret.
