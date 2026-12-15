# 28 — Emoji sequences (design goal)

## Why

Same-name candidates (Fake Dan Sullivan) and lookalike campaign shirts are confusion attacks. A unique **structured** emoji sequence on the ballot and on official materials is the public identifier. The **ballot creator** (designer) must **reject** lookalikes at design time. A T-shirt is still in-real-life statute ([18](18-policy-out-of-band.md)). The designer cannot arrest a shirt. It can refuse to publish colliding official sequences.

This is not decoration. It is also not the canary in-band grid binding ([23](23-canary-oracle.md)). Two different uses of emoji.

## Structure (slots)

Each candidate's official sequence is an ordered list of glyphs. Slots have roles:

1. **Party** — party-assigned. Shared by that party's candidates in this election. Voters can learn "elephant / donkey / whatever this jurisdiction published" once.
2. **Candidate** — self-chosen (or assigned if they decline). Unique among candidates **within** that party, and unique as a full sequence statewide for this election.
3. **Etc.** — extra uniqueness slots as needed (contest, uniqueness padding, banned-list replacements). The designer adds slots until the uniqueness threshold is met. Do not invent a long secret passphrase of emoji.

The published sequence is the concatenation in slot order. Campaign materials that display the official sequence must show **all** slots, high-contrast, shape-plus-text, same order as the ballot.

`ZTE.EmojiSequence.sequence` is that ordered list. Slot 0 is party, slot 1 is candidate, later slots are uniqueness. Named fields can wait; the order is the contract.

## Designer reject (software)

The ballot creator **must not emit** a ballot definition if any of these fail:

- Two candidates share the same full sequence.
- Two sequences are **lookalikes** (same or confusingly similar glyphs: near-duplicate faces, skin-tone-only diffs, obvious homoglyphs). Exact similarity metric is a public operator knob later; start conservative (reject close family matches).
- A glyph is on the **banned list** (confusable, offensive, or too low-contrast at print size).
- Party slot disagrees with the candidate's `party_id` in the election definition.
- Uniqueness threshold not met (too few slots or too common a pair).

That reject is a **unit-testable** designer rule. Fake Dan Sullivan without a unique sequence is a designer bug.

## IRL remainder

Decoy shirts that display a lookalike or non-official sequence remain a crime. Software does not police clothing. Official sequences are posted at the polling place and in the personal app before Election Day so a voter can compare shirt vs ballot.

## Not this note

In-band emoji on the designer **grid** as a canary/test binding the scanner cannot treat as an ID list. That stays [23](23-canary-oracle.md). Do not use the public party/candidate sequence as a secret.
