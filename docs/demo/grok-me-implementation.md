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

Zero trust, paper as the record, and a count the public can check. That is the whole point.

The roll is a ledger. Who, what, when. Another write, not an erase. Public counts catch a silent purge. Ordinary people get an ACK, not a receipt someone else can buy.

Paper is ground truth. Scan is stack to image. Count is image to bits. Two pictures, then three counters. No average. Upside-down still counts. Extra ink is seen. The scanner does not announce a total.

The day is not a black box. The roll freezes. Door, paper, and imaged sheets have to match in the room. Canaries and test ballots let people check the paper-to-number step. Detection names the cheat while the paper is still there.

Cool because it runs on letter paper, a printer we already owned, and MIT software. No magic. The cameras only accelerate. They are not the record.

### We have not done this yet (by cost)

- **$0 time** — Native Swift/Kotlin apps. Clerk-only register. Precinct-limited powers. Write-in review desk. Live PIV verify. Mail ballots. Production Redis consumers.
- **Hundreds of dollars** — App Store, Play, Apple/Google push.
- **Optional cloud bill** — Hosted Redis/OpenSearch if a county will not run the laptop stack.
- **County money** — Real PIV cards, physical collator, precinct scanners, observers.
- **Cannot buy** — Freeze cutoff law, a mulligan decision, dual custody in the room.
- **$20M refused** — Hire a sales org to sell change to people who like the old machine.

If you find a failure that is not already in the red-team catalog, that is a bug.

---
