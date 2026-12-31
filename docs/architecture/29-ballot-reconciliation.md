# 29 — Ballot reconciliation (what existing systems do)

## Why

US election offices already “reconcile ballots.” ZTE must not invent a private dialect of that work, and must not copy the part that trusts a scanner’s contest total. This note records the **common accounting identity**, what vendors print on close tapes, and how ZTE’s three-way close maps onto it.

## What officials mean

The U.S. Election Assistance Commission treats ballot reconciliation as **accounting for every sheet that was printed or issued**: supplied, used, unused, spoiled, provisional, mail, UOCAVA. When results are certified, the canvass checks that counted ballots match that account, **by precinct and by ballot type** (not only a county total). See the EAC [Election Day Ballot Reconciliation Quick Start Guide](https://www.eac.gov/sites/default/files/electionofficials/QuickStartGuides/Ballot_Reconciliation_Election%20Day_EAC_Quick_Start_Guide_508.pdf) and [Guide to the Canvass](https://www.eac.gov/sites/default/files/electionofficials/postelection/Guide_to_the_Canvass_EAC.pdf).

Democracy Fund’s *Knowing It’s Right* part 4 calls the same practice **ballot accounting**: two or more independent records must agree; unexplained remainder is the fraud signal, not a rounding error. Categories they keep: in-person issued/counted/spoiled; provisional issued/received/counted/rejected; mail requested/received/duplicated/counted/rejected; UOCAVA/FWAB; poll-book vote credit.

Brennan Center (2008) polling-place checklist: count blank stock **before open**; **zero tape** on each machine; after close, unused + spoiled + provisional + voted must equal stock sent; poll-book signatures vs machine public count; explain walk-aways. Those jobs live on the product phase checklists (pre-election, L&A hashes instead of a results tape, poll worker, election night sheet identity). County wording is an overlay file, not a second product.

## The identity they actually run

At a precinct or vote center, the durable equation is inventory, not races:

```
ballots_supplied (+ on-demand printed)
  = ballots_cast
  + spoiled_or_voided
  + provisional_held
  + unused_returned
```

And separately:

```
voters_checked_in  ≈  ballots_issued_to_voters
ballots_cast       ≈  scanner_public_count
```

Poll workers write explanations for the acceptable deltas (signed in, left without a ballot; fleeing voter / voided sheet). Unexplained extras are the stuffing signal.

**Mail / early / UOCAVA** get the same shape with extra buckets: requested, received, rejected, cured, duplicated (remade onto scannable stock). The EAC canvass guide requires that accounting **by precinct**, because a county total can hide the wrong ballot style.

## What the machines contribute today

Certified optical-scan systems treat **scanner public count** as the `ballots_cast` number:

- **ES&S DS200:** poll-close **Ballot Status Accounting Report** / public count. Statement of results forms (example: Virginia chief-officer training) add DS200 “Total Standard Ballot Sheets” to spoiled, voided, provisional, unused and require that sum to equal ballots issued to the precinct.
- **Hart Verity (California use procedures):** canvass requires a **full reconciliation of ballots voted, spoiled, or voided against ballots supplied and the poll book** per precinct.
- **Dominion ImageCast / similar precinct scanners:** same pattern: public count on the close tape vs poll book vs unused/spoiled envelopes. Vendor manuals differ in labels, not in the identity.

[VVSG 2.0](https://www.eac.gov/sites/default/files/TestingCertification/Voluntary_Voting_System_Guidelines_Version_2_0.pdf) **1.1.9-A/B/C** require the *voting system* to report post-election **cast-ballot counts** (read vs counted, by style, absentee, blank, in-person, write-ins, accepted/rejected reviewed). That is sheet accounting **plus** contest-adjacent categories, still emitted by the tabulator.

## What ZTE refuses

ZTE scanners are cameras. They have **no public count of races** and no close tape of votes. Reconciling “door vs DS200 1005 votes” is how last election’s example failed: the machine number is not an independent record.

Do **not**:

- Call a vendor tally endpoint and treat it as `ballots_cast`.
- Balance the precinct against contest totals.
- Let poison-pack lab sheets (`PrintPoisonBatch`) sit in `issued_sheets`.

Do keep the parts that are actually inventory:

| Existing bucket | ZTE fact |
|---|---|
| Ballots supplied / printed | Print jobs + unused stock (hands, seals). On-demand mint is `IssueBallotSheet` / `PrintIssuedBatch`. |
| Voters checked in | Roll ACK / check-in facts. Ordinary personal view stays ACK. |
| Ballots issued to voters | Unique issued `U` (`issued_sheets`). |
| Ballots cast / scanned | **Committed** dual-scan pairs (`ImageSet.commitments`), unique `U`. Not ImagingDriver totals. |
| Spoiled / voided / fleeing | Government envelope; software records the event when they say so. Not auto-void. |
| Provisional held | HAVA provisionals; counted only after eligibility. Separate from ordinary commitments. |
| Unused returned | Physical count of leftover stock. |
| Mail / UOCAVA / FWAB | `RecordMailReceived` then envelope review ([32](32-envelope-cure.md)) then `RecordMailCounted`. Join `person_id`. **In-person overrides mail.** Still not scanner contest totals. |
| Uncountable / rejected reviewed | Counters will not commit every occupancy triple. `ZTE.UncountableSheet` (`counter_disagreement`, torn, damaged, blank_unprocessable). Close `sheets.uncountable`. Cameras still succeed. Not a silent drop. |
| Lab poison (clone `U`, bad sig) | `ZTE.PoisonSheet` (`lab: true`). Detection on capture. Not inventory. |

## People identity (1 person = 1 successful vote)

Inventory above is **sheets**. The election is **people**. ZTE’s counted total is:

```
unique_persons_checked_in
  = successful_votes
  + logged_nonvotes
```

**Successful vote** = that person has **one** counted commitment: unique issued `U`, dual-scan agreed `ZTE.WireBallot`, `ImageCommitment`, not spoiled/voided, not a held provisional. That is the 1.

**Logged nonvotes** (attributed facts, not a second vote): walk-away after check-in; spoil / void / fleeing with **no counted replacement**; HAVA provisional still held; rejected provisional. A spoil-then-replacement is still **one** successful vote; the voided sheet lives in the inventory identity, not as a second person.

A stuffed extra sheet (`ZTE.DuplicateSheetEvent`) is a sheet remainder, not another person. Software does not auto-void the *race*. Government labels the *sheet*. Queries: `GET /queries/PrecinctClose` (ZTE people/sheets plus ERR `BallotCounts` by CountItemType), `GET /queries/AbsenteeReconciliation`. Government commands `RecordCheckIn`, `RecordBallotIssued`, `RecordWalkaway`, `RecordSheetVoid` (reason spoil / void / fleeing / absentee_superseded), `RecordUncountableSheet`, `RecordProvisionalHeld`, `RecordMailReceived`, `RecordMailCounted`, `ReconcileAbsentee`. Software does not auto-void the race. `PeopleClose` / `SheetClose` in `services/capture/close.py`.

## Absentee reconciliation (in-person overrides mail)

Mail is a second **sheet** for the same **person**, not a second check-in and not a cloned `U`.

| What showed up | Join | Fact |
|---|---|---|
| Same printed `U` committed twice | sheet | `DuplicateSheetEvent` — stuffing. First-`U` detection stays. |
| Mail `U_m` counted, then door issues `U_p` | person | `ZTE.AbsenteeReconciliation` — in-person wins. Night totals get a public delta (`night_included`). |
| Door `U_p` already issued, then mail arrives | person | `already_voted_in_person`. Reject mail. Not stuffing. |
| Mail only | person | `U_m` is the successful vote |
| Door only | person | `U_p` is the successful vote |

`RecordMailReceived` does **not** 409 a later `RecordCheckIn`. Second **door** check-in still 409 `duplicate_checkin`. Issuing the precinct `U` appends reconciliation and voids `U_m` with `absentee_superseded`. HAVA provisionals stay eligibility-uncertain; this channel change is not `RecordProvisionalHeld`. Certification uses `successful_votes` after the delta, not the night tape.

## ZTE three-way close

Locked in [00](00-invariants.md) and [08](08-capture.md). Paper still has to exist:

```
door / unique check-ins
  ≈  physical paper in the hopper or sealed container
  ≈  processed sheet count (committed ImageCommitment / agreed WireBallot, unique U)
```

The **public count** is `successful_votes`, not processed sheets and not a scanner tape. Processed unique `U` includes every committed camera pair; voids pulled before commit never enter it. Acceptable documented people deltas: walk-away, spoil with replacement, provisional not yet counted. A second commitment with the same `U` is stuffing (`ZTE.DuplicateSheetEvent`), not a rounding error. A forged QR is not issued stock (`ZTE.BadSheetSignature`).

VVSG 1.1.9-style **reports** still exist: they are queries over issued sheets, commitments, disagreements, poison, and (later) provisionals — **not** a scanner totals tape. [NIST ERR v2](https://doi.org/10.6028/NIST.SP.1500-100r2) can carry geography and sheet counts; it must not be filled from an ImagingDriver tally.

## Sources

- EAC, *Ballot Reconciliation: Election Day* Quick Start Guide: [PDF](https://www.eac.gov/sites/default/files/electionofficials/QuickStartGuides/Ballot_Reconciliation_Election%20Day_EAC_Quick_Start_Guide_508.pdf)
- EAC, *Guide to the Canvass*: [PDF](https://www.eac.gov/sites/default/files/electionofficials/postelection/Guide_to_the_Canvass_EAC.pdf)
- EAC, *Voluntary Voting System Guidelines Version 2.0* (Feb 10, 2021), 1.1.9 reporting: [PDF](https://www.eac.gov/sites/default/files/TestingCertification/Voluntary_Voting_System_Guidelines_Version_2_0.pdf)
- Democracy Fund, *Knowing It’s Right*, Part 4 (ballot accounting): [PDF](https://democracyfund.org/wp-content/uploads/2021/02/2021_DF_KnowingItsRight_Part4.pdf)
- Brennan Center, *Best Practices for Ballot Accounting and Reconciliation* (2008): [PDF](https://www.brennancenter.org/sites/default/files/legacy/Democracy/9.25.08.BestPracticesChecklist.pdf)
- Catalog: [REFERENCES.md](../sources/REFERENCES.md)
