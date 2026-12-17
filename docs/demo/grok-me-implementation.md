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
8. **Process ballots** — Virtual shuffle, triple occupancy, NIST hashes, RLA against paper, mulligan is government.

### We did this (why it is cool)

The roll is no longer a file someone can quietly rewrite. Every change has a who, a what, and a when. Taking someone off is another write, not an erase. One official cannot do it alone.

The public can watch the same day without a shopping list of voters. You can check that they got your ballot. You do not get a receipt a boss can demand.

Paper is still the record. Kitchen AirPrint / AirScan. Upside-down is still the same sheet. Stray ink is seen. The scanner is a camera. It does not get to announce a total.

Two pictures have to agree on mark versus no-mark. Three counters have to agree after that. No average of a cheat. Lookalike names get a unique mark. Software does not read handwriting.

Ordinary ballots stay secret. A scarce canary can later point at one published sheet. Test ballots are a public constant everyone subtracts.

The roll freezes. Check-ins, paper in the box, and sheets that were imaged have to match while the box is still in the room.

Software names the disagreement. A mulligan is still a government decision. Bad actors still pay.

Cool because it runs on SuperGrok, MIT, letter paper, and a printer we already owned.

### We have not done this yet (by cost)

- **$0 time** — Native Swift/Kotlin apps. Live PIV verify. Mail ballots. Production Redis consumers.
- **Hundreds of dollars** — App Store, Play, Apple/Google push.
- **Optional cloud bill** — Hosted Redis/OpenSearch if a county will not run the laptop stack.
- **County money** — Real PIV cards, physical collator, precinct scanners, observers.
- **Cannot buy** — Freeze cutoff law, a mulligan decision, dual custody in the room.
- **$20M refused** — Hire a sales org to sell change to people who like the old machine.

If you find a failure that is not already in the red-team catalog, that is a bug.

---
