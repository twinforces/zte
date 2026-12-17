# Implementation (paste into zero-trust-elections.grok.me)

Add this as a new section after “Try to break it.” Link the deep dive; do not replace the jobs/paper offer.

---

## We built it

Four weeks after the rules, the software exists. MIT. Laptop plus a $100/month Super account. Not a $20M company.

Paper is still the record. Scanners still only take pictures. Cybersecurity does not trust the operator. This treats the election office the same way.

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

People cannot agree to a government if they cannot see that the votes were counted honestly. In cybersecurity, you do not trust the operator. You check. This uses that rule on the election office.

Finding the cheat is the point. Today nobody can see inside election day. When software names a cheat, people can still act while the paper ballots are in the room. If the public can watch paper ballots become a number, a dishonest office cannot hide in that step. Software does not get to decide a cheat was too small to care about.

The voter list is kept like money: who changed it, what they changed, when, with their name on it. You do not erase a bad line. You write a new line that reverses it. If that line is wrong, you write another. Quietly dropping people whose last names look alike, with no way to undo it, is the failure this exists to make loud the same day.

Five roles must agree: the government, the parties, a civic seat, and an auditor. One person cannot rewrite the voter list.

Anyone can see how many people are on the list, how many were removed, and how often first and last names appear, so a whole group cannot vanish unnoticed. An ordinary voter gets “we received your ballot,” not a list of their marks a boss could buy. Names that look alike on the ballot get a published symbol so they are not confused.

The paper ballot is the record. Scanning turns a pile of paper into photographs. Counting turns those photographs into marks. Those are two small jobs. Any camera that takes a picture can do the first. Any counting program can do the second. Several contests fit on one letter-size page. The scanners and counting programs sit at the county office. A sheet may go through upside-down. Ink outside the bubbles is noticed.

Two photographs have to agree on marked versus empty. Three counting programs have to say the same thing after that. You cannot average yes, yes, and no. Handwritten names are cut out of the photo for people to read later.

Hiding every ballot forever was more secrecy than the count needed. A few volunteer voters can later point to one published photograph of a ballot, so turning paper into a number is no longer owned by one office. Precincts with no internet still get paper envelopes of those volunteer slips each hour. Known test ballots, marked in public, are a second check even if nobody volunteers.

The voter list stops changing before election day. Dead and ineligible names on a list that still changes are how you never finish cleaning it. You publish a cutoff, tell people who were removed, and let the living cast a ballot that is held until they prove they belong, then put them back on. People through the door, paper in the box, and photographs taken have to match while the box is still in the room, because “the total went up faster than anyone fed the scanner” is a claim you should be able to check. Scanners and counting programs only speed the work. If you throw away the paper because you already photographed it, you threw away the record.

Cool because the parts are ordinary: letter paper, a printer, scanners that already exist, a signed record book, a license that lets any company build a piece. The safety has to live in the rules of the process, because computers get hacked. There is no magic.

### We have not done this yet (by cost)

- **$0 time** — Native Swift/Kotlin apps. Clerk-only register. Precinct-limited powers. Write-in review desk. Live PIV verify. Mail ballots. Production Redis consumers.
- **Hundreds of dollars** — App Store, Play, Apple/Google push.
- **Optional cloud bill** — Hosted Redis/OpenSearch if a county will not run the laptop stack.
- **County money** — Real PIV cards, physical collator, precinct scanners, observers.
- **Cannot buy** — Freeze cutoff law, a mulligan decision, dual custody in the room.
- **$20M refused** — Hire a sales org to sell change to people who like the old machine.

If you find a failure that is not already in the red-team catalog, that is a bug.

---
