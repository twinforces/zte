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

### We did this (by major piece)

- **Voter list.** Signed book of who is on, who came off, who wrote it, and when. Removals stay. Public counts and name frequencies. Ordinary people get “we received your ballot.” The list can freeze; check-in uses that copy. Network service under load is Go and Rust; Python is tests only.
- **Ballot definition and print.** Contests, candidates, measures. Lookalike names get a published symbol. Write-in is a bubble for humans later. Ordinary printer. Signed code on each sheet.
- **Scanning.** Photographs only. Two pictures agree on marked versus empty. Upside-down still counts. Extra ink is noticed. Ordinary office scanners. Network service under load is Go and Rust; Python is tests only.
- **Counting.** Three separate programs (C++, Go, Rust). Different order each. They have to agree. No average. Agreement and shuffle also exist in C++, Go, and Rust. The counting network service under load is Go and Rust; Python is tests only. Standard US result formats. Handwriting cut out for people.
- **Volunteer checkers and known test sheets.** A few voters can later point at one published photograph. Hourly paper envelopes with no internet. Known test ballots everyone subtracts.
- **Election-day close.** Door, paper in the box, and photographs have to match in the room. Spoils and walk-aways are logs. Paper can be mixed before it is photographed.
- **Public board and audit.** Photographs and detections are public. Observer notes are evidence, not the total. Paper sample from a public seed. Software names a cheat. Re-run is a recorded government decision. Network service under load is Go and Rust; Python is tests only.
- **Watching the shop.** Rates and error logs, no voter names on the charts.

### In election order (what the code actually does)

1. **Register** — 3-of-5 writes. Soft-delete keeps the row. Public counts and name frequencies. ACK only for ordinary voters.
2. **Build candidates** — Contests, options, official emoji sequences. Write-in ovals are cropped for humans. No handwriting OCR.
3. **Setup ballots** — Per-precinct styles, packed letter pages, signed QR, AirPrint. Poison pack is lab paper, not inventory.
4. **Setup personnel** — Five seats. Passkeys are a labeled placeholder. PIV is the real writer rule. Observer notes are not the total.
5. **Setup precinct hardware** — eSCL, TWAIN Direct, IPP Scan, or a lab PNG hopper. Dual-scan agrees on mark/no-mark. C++ / Go / Rust counters.
6. **Freeze rolls** — Published cutoff. Check-in mirror does not take post-cutoff facts.
7. **Run election** — Door, paper, processed sheets. Canaries after image commit. Test ballots everyone subtracts.
8. **Process ballots** — Virtual shuffle, triple occupancy, NIST hashes, RLA against paper. Software detects; people act.

### Why this was necessary

People cannot agree to a government if they cannot see that the votes were counted honestly. In cybersecurity, you do not trust the operator. You check. This uses that rule on the election office.

The Intelligence Community agreed. Their files say an adversary who has voter-registration data can change it so people, or whole groups of people, never get to vote. [White House fact sheet, July 2026](https://www.whitehouse.gov/releases/2026/07/the-white-house-government-transparency-task-force-fact-sheet/) (from the [election-integrity drop](https://www.whitehouse.gov/election-integrity/)).

We should track votes and voters with as much care as we track money. Venetian merchants were already writing every change in ink and accounting for it. Luca Pacioli put that method in print in 1494. You do not erase a line. You write a new one that explains it.

Transparency matters because today a voter has to take on faith that they are still on the list. Anyone should be able to see how many people are on it, how many were removed, and whether a whole group of names vanished.

Scanning and counting used to be one black box. Split them and you have two jobs you can audit on their own: a pile of paper into photographs, and those photographs into marks. How big each job is does not matter.

Secrecy and auditing look like they fight. They do not need 100 percent secrecy. Yard signs and precinct captains already exist. Use them as part of the check, so turning paper into a number is not owned by one office.

Freezing the voter list before election day already happens. The leftover problem is mostly the dead, not the ineligible living; there are about ten times as many dead names as illegal ones. Offices avoid the federal death and move lists because they do not want a living person to show up after the list says they are dead — the Tom Sawyer problem. If those lists are public, and a living person can see the mistake, cast a held ballot, and get put back on, offices will use the lists.

Cool because the parts are ordinary: letter paper, a printer, scanners that already exist, a signed record book, a license that lets any company build a piece. The safety has to live in the rules of the process, because computers get hacked. There is no magic.

### Time (no check)

- `/official/register`, `/official/create`, `/official/ballotdesign`, voter edit. Kitchen-sink `/official` is not those desks.
- Full Fabric node set + live Jepsen (Docker on a fat Mac). DuckDB partition wrapper is not that.
- Let’s Encrypt on an existing hostname in front of Go/Rust HTTP. Static files are the gallery only.
- Kotlin, ship SwiftUI, verify PIV after keys, write-in desk, mail buckets.

### What a check can buy (Dec 2026 street)

- **Mac Studio, max RAM** — $22,299–29,799. M5 Ultra 512 GB unified (soldered). Elections Compose plus fraud/DOT local models. Cannot add RAM later.
- **Five mini-PCs** — $2,000–3,500 (16–32 GB class) or ~$7,500 (64 GB × 5). Independent Fabric/Jepsen kernels. Not 512 GB in one box.
- **Martin Yale CL6** — $120–220. Manual: load 6 bins, pull lever, top sheet from each. Not a riffle. Automatic collators are high four figures (FC-10 ~$6k used).
- **Epson ES-590W ADF** — $449.99, 100-sheet duplex 300 dpi. Pair $900. fi-8170 is the duty-cycle step-up.
- **Ten YubiKey 5 FIPS 140-3** — $880–1,200. CAC is issued, not sold.
- **Two YubiHSM 2 FIPS** — ~$1,900 hardware CA.
- **Lab kit with Studio** — about $26k–27k (cheap paper path). **With five mini-PCs instead** — about $6k–12k. Clerk UIs are not in that total.
- **Cannot buy** — Freeze law, mulligan, observers, a federal PIV issuer, a county fleet.

If you find a failure that is not already in the red-team catalog, that is a bug.

---
