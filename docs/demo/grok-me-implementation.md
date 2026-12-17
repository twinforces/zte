# Implementation (paste into zero-trust-elections.grok.me)

Add this as a new section after “Try to break it.” Link the deep dive; do not replace the jobs/paper offer.

---

## We built it

Four weeks after the rules, the software exists. MIT. Laptop plus a $100/month Super account. Not a $20M company.

Paper is still the record. Scanners still only take pictures. The election office is still a potentially toxic actor by default.

**See the running surfaces, election-day order, and the cost lists:**
https://twinforces.github.io/zte/implementation.html

**Code:** https://github.com/twinforces/zte

**Stills:** https://twinforces.github.io/zte/

### In election order (what the code actually does)

1. **Register** — 3-of-5 writes. Soft-delete keeps the row. Public counts and name frequencies. ACK only for ordinary voters.
2. **Build candidates** — Contests, options, official emoji sequences. Write-in ovals are cropped for humans. No handwriting OCR.
3. **Setup ballots** — Per-precinct styles, packed letter pages, signed QR, AirPrint. Poison pack is lab paper, not inventory.
4. **Setup personnel** — Five seats. Passkeys are a labeled placeholder. PIV is the real writer rule. Observer notes are not the total.
5. **Setup precinct hardware** — eSCL, TWAIN Direct, IPP Scan, or a lab PNG hopper. Dual-scan agrees on mark/no-mark. C++ / Go / Rust counters.
6. **Freeze rolls** — Published cutoff. Check-in mirror does not take post-cutoff facts.
7. **Run election** — Door, paper, processed sheets. Canaries after image commit. Test ballots everyone subtracts.
8. **Process ballots** — Virtual shuffle, triple occupancy, NIST hashes, RLA against paper. Software detects; people act.

### We did this

Consent of the governed is empty if the count is a secret owned by the counters. Zero trust is the standard. Trust-the-office is not.

Detection is the point. Today the day is a black box. Naming the cheat loops people back in while the paper is still in the room. If the public can watch the paper become a number, a dishonest office cannot hide inside that step. Software does not get to decide a cheat was too small to care about.

The roll is a ledger, the same idea as money: who, what, when, signed. You do not erase a bad line. You write an adjustment. If that write is wrong, you write another. A silent, irreversible purge of one last-name pattern is the failure this exists to make loud the same day.

Five seats sign: government, parties, civic, and auditor. One person cannot rewrite the roll.

Public counts and name frequencies let anyone see whether a cohort vanished. Ordinary people get an ACK, not a list of marks, so a boss cannot buy the receipt. Lookalike names on the ballot get an official mark.

Paper is the record. Scanning is stack to image. Counting is image to bits. Two small problems, interchangeable cameras, interchangeable counters. Races share a letter sheet. Scanners and counters live at the county. Sheets may go in upside-down. Extra ink is seen.

Two pictures agree on mark versus empty. Three counters have to say the same thing after that. You cannot average yes, yes, and no. Write-in boxes are cropped for humans later.

Keeping every sheet forever secret was more privacy than the count needed. A scarce canary can later point at one published image, so the paper-to-number step is no longer owned by one office. Hourly envelopes work when the precinct has no network. Identified test ballots are a second audit even if nobody draws a canary.

The roll freezes. Dead and ineligible names on a live file are how you never get to 100%. You publish a cutoff, notify people who were removed, and let the living file a provisional and get back on. Door, paper in the box, and sheets that were actually imaged have to match in the room, because “the tape moved faster than the feed” is a claim you should be able to check. Cameras and counters are acceleration. If you throw away the paper because you already scanned, you threw away the record.

Cool because it is ordinary parts: letter paper, a printer, existing scan protocols, a signed ledger, MIT so any vendor can take a piece. Security lives in the protocol because computers get owned. There is no magic.

### We have not done this yet (by cost)

- **$0 time** — Native Swift/Kotlin apps. Clerk-only register. Precinct-limited powers. Write-in review desk. Live PIV verify. Mail ballots. Production Redis consumers.
- **Hundreds of dollars** — App Store, Play, Apple/Google push.
- **Optional cloud bill** — Hosted Redis/OpenSearch if a county will not run the laptop stack.
- **County money** — Real PIV cards, physical collator, precinct scanners, observers.
- **Cannot buy** — Freeze cutoff law, a mulligan decision, dual custody in the room.
- **$20M refused** — Hire a sales org to sell change to people who like the old machine.

If you find a failure that is not already in the red-team catalog, that is a bug.

---
