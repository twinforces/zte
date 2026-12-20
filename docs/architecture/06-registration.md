# 06 — Registration and roll

## Why

The roll is the highest-value target for a toxic office. Mutations must be multi-party, append-only, and mirrored. Voters get a personal view that acknowledges participation without revealing marks.

This slice of the design comes from the public election-infrastructure gist (private PII, public aggregates, freeze cutoff, precinct mirrors, provisionals). Provenance: [election-infrastructure-gist.md](../sources/election-infrastructure-gist.md).

## Services (design)

- Permissioned ledger (Fabric-style peers, orderers, chaincode) behind `LedgerDriver`.
- Registration service: VRI-shaped commands (NIST SP 1500-102 person, address, ids, classifications, request, ballot request, party, lat/long), soft-delete only, **command-matrix authorization**. Remaining toxic roll mutations still pend until versioned EndorsementPolicy m of n. Clerk `/official/register` covers those fields. `given_name` / `family_name` / `precinct_id` remain the required ZTE index for frequencies and the precinct mirror. Address points stay on the official record (unrounded NIST lat/long, `colocator`, `geocode_status`); they do not go on the public board. Parallel Address / Geocoding rows de-dupe uses (`master_id`, canonical string). Keys carry `precinct_scope` (`*` or a list), **email**, and **role**. `CompensateCommand` rolls a write back without hard-delete. Government is a seat. Withholding a required co-signature is an attack. Policy details: [15-endorsement.md](15-endorsement.md). **Voters only.** Candidates, contests, parties, and ballot styles are election definition (ERR / Ballot Definition), consumed by ballot production. There is no `RegisterCandidate` on this service. Load-bearing CQRS HTTP is Go and Rust (`services/registration/http-go/`, `http-rust/`), including pending roll, canary bind SHA-256(C||U), and government `DefineContest` / `DefineParty`. Python FastAPI (`app.py`) is the original prototype and pytest host. Fabric is a `LedgerDriver` impl, not imported by handlers. `pytest tests/harness/test_registration_http_native.py`.
- Oracle adapters: eligibility and aliveness. Office-run oracles are insufficient alone.
- Precinct mirrors: read replicas of permissioned facts for poll operations; they cannot silently drop `valid=false` history. How the slice arrives (sneakernet, internet, Fabric) is **operational**, not a product fork.
- Personal-view: status, public last-name and first-name frequencies, participation ACK, provisional ACK.
- Canaries: precinct hourly **envelope**, walk-up claim, page-id after commit. [23-canary-oracle.md](23-canary-oracle.md).
- Official hardware-key enrollment: [FIPS 201-3](https://doi.org/10.6028/NIST.FIPS.201-3) PIV, ledger-recorded. [25-auth-piv.md](25-auth-piv.md).

## Invariants here

No hard erase (a hard-delete handler is a bug). No personal-view field that is the ordinary ballot. Public frequency tables are counts only. Canary slips unused this hour do not carry over.

**Freeze cutoff** is a legislative number, not a compiled constant. Statute (with counties) picks how many days before election the check-in mirror stops taking new roll facts. A competent registration system plus [Help America Vote Act (HAVA)](https://www.congress.gov/107/plaws/publ252/PLAW-107publ252.pdf) [provisionals](https://www.law.cornell.edu/uscode/text/52/21082) ([52 U.S.C. § 21082](https://uscode.house.gov/view.xhtml?req=granuleid:USC-prelim-title52-section21082&num=0&edition=prelim)) can be as short as **seven days**. The seven-day figure is a design trade-off, not a number in the statute. A shorter freeze is faster reconciliation and less last-minute shenanigans; a longer freeze is more time for the public to notice a hacked dump of the rolls and demand a fix. Software publishes the date and refuses to apply post-cutoff mutations to the precinct check-in cache.

## Sources

- HAVA §302 provisionals: [52 U.S.C. § 21082](https://www.law.cornell.edu/uscode/text/52/21082).
- FIPS 201-3 PIV: [DOI](https://doi.org/10.6028/NIST.FIPS.201-3).
- Catalog: [REFERENCES.md](../sources/REFERENCES.md).
