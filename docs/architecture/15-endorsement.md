# 15 — Command matrix, mostly-one live key, versioned 3-of-5

## Why

A 2-of-3 policy with government as a required signer lets one party plus gov steamroll, or lets one withholder freeze the roll. Treating **every** command as 3-of-5 does the same freeze to typesetting and door logs. **Most commands are one live enrolled key.** 3-of-5 is reserved for remaining toxic roll and knob cases, and it is **versioned ledger data** so tightening a command later is a fact, not a silent compile. Government is a seat we cannot remove. Silence is not consent. **Withholding a required co-signature is an attack channel** and must be visible on the public bulletin board.

## In plain English

**Endorsement here is not political backing of a candidate.** It is co-signature of a ledger fact, and only when the published matrix says that command is pending.

Day-to-day clerk work (ballot definition, issue a sheet, compensate a mistake) is one government PIV, immediately live, still append-only. When someone tries a **toxic** add, change, or soft-delete on the roll, or to change an election knob, that is not a clerk typing into a private database. It is a **proposal** on the public ledger. Named seats (government, parties, civic observer, auditor, as the jurisdiction lists them) must **sign that proposal** with their hardware keys. Default for those remaining cases: **three of five** seats. Until enough signatures exist, the mutation is `pending`, not live.

That is the same idea as dual-control on a vault: more than one independent key **when the matrix says so**. It is the [Hyperledger Fabric](https://hyperledger-fabric.readthedocs.io/) word "endorsement" used for those mutations, not a campaign endorsement, and not the Fabric endorsement policy as the product.

## Command matrix (the product)

Authorize **published command names and named queries**. Enrollment is the allow-list. Policy is:

**role × command × precinct scope × current status × live / pending / provisional**

Dual Go and Rust implementations **refuse the same matrix**. Cedar or Rego may appear as tests of that matrix. They are not a blessed county policy engine. Seats exist only to co-sign pending commands. There is no POSIX/IAM ACL on the roll, no per-voter ACL, no runtime GRANT superuser, no VVSG administrator who rewrites roles, and no Zanzibar graph on voter rows.

The published file is [command-matrix.json](../contracts/command-matrix.json). Clerks read it as `GET /queries/CommandMatrix` (`m`/`n` plus role × command cells). Do not hardcode “3 of 5” in UI copy.

**Officialdom shares one allow-list.** `official`, `clerk` (alias), `registrar`, `internal_oracle` (`oracle` alias), `board`, `endorser`, and `auditor` get the command default. Do not refuse one government job so another government job can type. **Edge roles are people outside that office:** `precinct`, `party`, `canary`, `observer`, `external_oracle`. Unknown roles are refuse. Fine grain is a **named vouch subset** on the key (`may_commands`), not a second job-title product: the Director may bless front desk to add voters and withhold that command from the ballot builder. Both can still be `official` on `gov`.

A **party** card cannot `RegisterVoter` or `SoftDeleteVoter`. NVRA registration is the official. Party seats still `EndorsePending` on an office proposal (withholding is public, not a poll-book challenge form). There is no party command that contests an application.

**External oracles are untrusted feeds.** Jurisdictions already match SSA death data for alive/dead and still do not treat the USG as an honest oracle. `external_oracle` has no correctness privilege, cannot write the live roll, and is not “the feds said so.” The office still decides. More than one external is the point.

Cells on the wire stay `pending` / `live` / `gov` / `refuse`. The published legend is ⏳ wait for m of n seats, ✅ one enrolled key now, 🏛️ government seat now, 🚫 this role cannot. Clerk `/official/clerks` paints that table.

### What is official process, and what did we introduce?

[VVSG](https://www.eac.gov/voting-equipment/voluntary-voting-system-guidelines) is equipment testing. It does **not** define these jobs. [EAC](https://www.eac.gov/sites/default/files/electionofficials/postelection/Guide_to_the_Canvass_EAC.pdf) and [HAVA](https://www.eac.gov/) describe the people:

| Role here | Official process | Invented here |
|---|---|---|
| `official` / `clerk` / `registrar` | Local election official and permanent office staff | No |
| `board` | Canvass board / board of elections | No |
| `auditor` | County/state audit staff (post-election) | Naming as a writer role |
| `precinct` | Poll workers / election judges | No |
| `party` / `observer` | Poll watchers, party observers. Some states allow **poll** challenges of a voter’s eligibility, not a party veto of NVRA registration | `SubmitObserverReport`; party `EndorsePending` only |
| `internal_oracle` | Office list maintenance under [NVRA](https://www.justice.gov/crt/national-voter-registration-act-1993-nvra) / HAVA §303 | The word “oracle” |
| `external_oracle` | SSA DMF and similar **feeds** already used for dead/alive. Not trusted as honest USG truth. Flag only; official still removes. | Role name. Identified test ballots are retired. |
| `endorser` | Dual-control exists as two-person rules, not a job title | Seat co-sign as a role |
| `canary` | None in EAC/HAVA | Walk-up canary envelope |

Seats (gov / party-a / party-b / civic / auditor) are ZTE dual-control identities, not EAC job codes. Pending m-of-n on the roll is ZTE. Government-seat typesetting is ZTE policy on top of “the office prepares the ballot.”

Capture door logs (`RecordCheckIn` and kin) stay government facts with public `PrecinctClose`. They are not pending m-of-n per check-in.

**The dual-control that already exists in statute is envelope signature review**, not NVRA add/drop. Oregon: one official on an obvious match; two different officials on a dissimilarity; 21-day cure ([32](32-envelope-cure.md)). `ZTE.CurePolicy` is that rule as data. Party cards issue `RecordSignatureReview` for the bipartisan second look. They still cannot `RegisterVoter`.

## Default policy (versioned)

`ZTE.EndorsementPolicy`: for commands the matrix marks pending, start `m=3`, `n=5`. Seats are named on the ledger (example: government, party A, party B, civic observer, auditor). Exact seat labels are jurisdiction data. Government is always one of the N seats.

The integers `m` and `n` are **ledger data**, not compiled constants. Versioning covers the "but": if a command that is live-one today needs 3-of-5 tomorrow, publish a new policy fact. Do not silently drop M to "get things done." Do not leave the docs saying 3-of-5 while the cases are mostly one.

## Precinct isolation and CompensateCommand

Isolation is **in the service**. Each enrolled key has `precinct_scope`: `*` (troubleshooter, any precinct) or a comma-separated precinct list. A write whose `precinct_id` is outside that list is `403 out_of_scope`. It is not applied, then discovered by an auditor named Bill.

We still need undo. A `*` key, or an in-scope mistake, can write the wrong precinct. `CompensateCommand` is that mechanism **now**: one live government key, append-only. It does not hard-delete. It records `ZTE.Compensation` (who, target, reason, when) and applies the matching soft-delete / supersede. `GET /queries/Compensation` is the audit list: "this write was rolled back." If Bill was out of scope, there is nothing to roll back because the service refused. If Bill had `*` and edited Oakridge, compensate.

## What still needs 3-of-5 (until a later policy fact)

**Remaining toxic roll mutations** (`RegisterVoter`, `SoftDeleteVoter` as pending proposals) and later **election knobs**. That is the toxic-office case: patterned add/drop of a name cohort, freeze games, one key rewriting who may vote.

**Election definition is not that.** `SubmitElectionDefinition`, `DefineContest`, `DefineOption`, `DefineParty`, `AssignStyleContest`, `PublishBallotDefinition`, `IssueBallotSheet`, `CompensateCommand`, and their soft-deletes are a **government clerk task**. Typesetting Mayor and Measure A, which parties are on this ballot, and which precincts get a local levy, is boring office work. One gov key, immediately live, still append-only (no hard-delete). Other seats get `gov_required`. Parties still see the face on `/official`; they do not co-sign the oval placement. `IssueBallotSheet` signs stock with a demo issue key (not PIV yet); 3-of-5 still does not sit on every sheet.

Putting 3-of-5 on every candidate name would turn a clerk afternoon into a withholding channel without protecting the roll.

## What 3-of-5 does not mean

- Not "gov plus any two." Gov is a seat, not a super-vote.
- Not "wait forever for the fifth signature."
- Not "treat timeout as an automatic yes."

## Withholding

When a mutation is proposed:

1. The proposal is a ledger fact (`pending`).
2. The bulletin board lists which seats have signed and which have not (`as_of`).
3. `pending_sla_seconds` starts. **How long is governance**, set with the versioned policy, not compiled. If a required signature does not arrive, emit `ZTE.EndorsementWithholding` (EEL + BB). That event is detection.

After SLA, allowed outcomes (which class of command uses which outcome is also governance, published with the policy):

- **Status quo:** refuse the mutation. Safe default for `SoftDeleteVoter` and anything that shrinks the roll.
- **Expand N:** activate a pre-registered alternate endorser (court, neighboring jurisdiction, additional civic seat). This is the toxic-case generalization. Alternates are enrolled before election day, not invented mid-crisis.
- **Freeze:** stop further roll mutations and raise a mulligan-class ops event if withholding is systematic.

Never encode "gov absent, proceed anyway" as a hidden branch. If government withholds, it is the same withholding event as a party withholding.

## Hard delete

There is no `hard_delete` on `LedgerDriver`. A true byte-erasure would be a constitutional-scale ceremony (presidential approval, act of Congress, equivalent). That is so costly it is not a product feature. If a handler implements ordinary hard erase, it is a **bug**. Jepsen suite fails the driver.
