# 00 — Design invariants

These are load-bearing. A feature that violates one is a defect, not a product choice.

## Trust and ground truth

- Zero-trust: the election office is a potentially toxic actor by default. No office role receives a "correctness" privilege.
- Paper is ground truth. Digital artifacts (images, commitments, CVRs, aggregates, ledger facts) are evidence about paper, not replacements for it.
- Ordinary voter ballots remain secret. Only rate-limited public canaries and identified test ballots are linkable to an identity or an oracle id.
- Soft-delete only: `valid=false` plus attribution (who, when, why). Hard erasure is forbidden on every port, including the ledger.

## Capture and count

- Scanners produce images only: PNG + device id + UTC ISO-8601 timestamp. No tally, no NIST CVR, no contest totals on the scanner.
- Dual independent scanners must agree on the image (or a defined transform of it) before commitment. Disagreement is an event, not a silent pick-one.
- Counting is separate from capture and is triple: three independent implementations of `CounterDriver`, different codebases, public validation suite.
- Test ballots are injected via external oracles plus a physical shuffler so scanners cannot distinguish them in advance.

## Detection and process

- Detection is enough. A detected attack triggers a mulligan and a double-cost fine. The system is not required to "prove who" before stopping the election.
- Assisted marking requires observers from both parties.
- Decoy campaign materials are illegal under severe penalty (policy invariant; the software still must not provide decoy features).

## Architecture defaults

- CQRS over REST + JSON only. No XML on the backbone. Any implementation of a CQRS API is indistinguishable from any other behind the same OpenAPI.
- Every external dependency sits behind a narrow driver. Live, synthetic, and red-team implementations share DTOs.
- Public aggregates and lastname frequencies are continuously visible on the public bulletin board (OpenSearch). That store is not the permissioned ledger.
- Official actions authenticate with YubiKey 5 FIPS or equivalent FIDO2/PIV.
- Time is UTC everywhere; ISO-8601 on the wire.
- A ledger driver is not accepted until a Jepsen-style suite passes (concurrent soft-deletes, partitions, crashes, clock skew). See [13-jepsen-ledger.md](13-jepsen-ledger.md).
