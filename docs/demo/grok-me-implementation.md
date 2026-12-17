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

1. **Register** — 3-of-5 writes today. Clerk-only register is still owed. Soft-delete keeps the row. Public counts and name frequencies. ACK only for ordinary voters.
2. **Build candidates** — Contests, options, official emoji sequences. Write-in ovals are cropped for humans. No handwriting OCR. No live write-in desk this release.
3. **Setup ballots** — Per-precinct styles, packed letter pages, signed QR, AirPrint. Poison pack is lab paper, not inventory.
4. **Setup personnel** — Five seats. Passkeys are a labeled placeholder. PIV is the real writer rule. Observer notes are not the total. Precinct staff: limited powers, not all.
5. **Setup precinct hardware** — eSCL, TWAIN Direct, IPP Scan, or a lab PNG hopper. Dual-scan agrees on mark/no-mark. C++ / Go / Rust counters. County office, not a magic precinct tabulator.
6. **Freeze rolls** — Published cutoff. Check-in mirror does not take post-cutoff facts. Living people who were removed can provisional and re-add.
7. **Run election** — Door, paper, processed sheets. Canaries after image commit. Hourly envelopes without a network. Test ballots everyone subtracts.
8. **Process ballots** — Virtual shuffle, triple occupancy, NIST hashes, RLA against paper. Software detects. Prosecution and a fine are the next step.

### We did this (why it exists)

Last cycle is already history. This is built for the next one. Mail-in is not the repair. Consent of the governed is empty if the count is a secret owned by the counters. “Most secure ever” is not an argument the same week a scanner CVE hits the inbox. Zero trust is the standard. Trust-the-office is not.

Detection is the point. Naming the cheat loops people back in while the paper is still in the room. Software does not get to decide a cheat was too small to care about.

The roll is a ledger, the same idea as money: who, what, when, signed. You write an adjustment. You do not erase. A silent, irreversible purge of one last-name pattern is the failure this exists to make loud.

Five seats because government is a permanent seat. Routine clerk work should not grow extra signatures. Precinct staff get some powers, not the whole console.

Public counts catch a vanished cohort. Ordinary people get an ACK, not a receipt a boss can buy. Lookalike names get an official mark.

Paper is the record. Scan is stack to image. Count is image to bits. Packed letter sheets. County cameras. Kitchen AirPrint / AirScan was hardware we already owned. Upside-down still counts. Extra ink is seen.

Two pictures, then three counters. No average of yes, yes, and no. Write-ins wait for humans later.

Total secrecy of every sheet was more than the count needed. A scarce canary, plus an hourly envelope with no network, plus identified test ballots, make paper-to-number watchable outside one office.

The roll freezes so the living can fix a bad removal. Door, paper, and imaged sheets have to match in the room. Cameras accelerate. They are not the record.

Meters exist because a twice-a-year high-volume operation without them is how you miss the fire.

Cool because it is ordinary parts, MIT, no magic, no company. Security lives in the protocol because computers get owned. The hard part is getting people who won under the old process to adopt a louder one.

### We have not done this yet (by cost)

- **$0 time** — Native Swift/Kotlin apps. Clerk-only register. Precinct-limited powers. Write-in review desk. Live PIV verify. Mail ballots. Production Redis consumers.
- **Hundreds of dollars** — App Store, Play, Apple/Google push.
- **Optional cloud bill** — Hosted Redis/OpenSearch if a county will not run the laptop stack.
- **County money** — Real PIV cards, physical collator, precinct scanners, observers.
- **Cannot buy** — Freeze cutoff law, a mulligan decision, dual custody in the room.
- **$20M refused** — Hire a sales org to sell change to people who like the old machine.

If you find a failure that is not already in the red-team catalog, that is a bug.

---
