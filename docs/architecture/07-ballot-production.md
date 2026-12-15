# 07 — Ballot production

## Why

If the scanner or printer can tell test ballots from ordinary ones before shuffle, the test is theater. Just-in-time injection plus physical shuffle is the point.

## Designer

[NIST Ballot Definition](https://doi.org/10.6028/NIST.SP.1500-20) for geometry and registration marks. Standard grid. The designer **emits known image regions where selections may occur**. Counters and the cleaner only look there. Anything outside those rectangles is a stray mark; none are allowed.

Emoji sequences (`ZTE.EmojiSequence`) on the **ballot face** are the public identifier: **party slot, candidate slot, extra uniqueness slots**. The designer **rejects** lookalikes and collisions. [28-emoji-sequences.md](28-emoji-sequences.md). Separate from the canary in-band grid binding.

The designer **writes** a YAML forest: 2-space indent, aliases where a contest or box is shared (same node, not a copy). XML is not used. [20-yaml.md](20-yaml.md)

## Exhaustive counter fixtures

The same subsystem enumerates wire ballots (mark/no-mark per box) and **renders a test PNG for every variant**, including illegal over/under-votes as expected-fail cases. That suite is what the three counters must pass. [19-wire-ballot.md](19-wire-ballot.md)

## Printer and injector

Ordinary ballots print from the Ballot Definition. Test-oracle services commit a `ZTE.WireBallot` (intent) **before** print. The injector prints that ballot into the physical stream. Scanners see paper. Reveal is after image commitment.

Multiple independent test-oracle services. Collusion of a single oracle with the office is not enough to hide a missed inject.
