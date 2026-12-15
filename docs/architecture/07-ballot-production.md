# 07 — Ballot production

## Why

If the scanner or printer can tell test ballots from ordinary ones before shuffle, the test is theater. Just-in-time injection plus physical shuffle is the point.

## Designer

NIST Ballot Definition for geometry and registration marks. Standard grid. Emoji sequences (`ZTE.EmojiSequence`) are a ZTE control channel for canaries/tests, not decoration.

## Printer and injector

Ordinary ballots print from the Ballot Definition. Test-oracle services commit a test ballot (hash of intended marks) **before** print. The injector prints that ballot into the physical stream. Scanners see paper. Reveal is after image commitment.

Multiple independent test-oracle services. Collusion of a single oracle with the office is not enough to hide a missed inject.
