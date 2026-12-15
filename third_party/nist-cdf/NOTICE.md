# NIST Voting Common Data Format (vendored JSON)

ZTE does not invent election domain types when a NIST Common Data Format already has them. This directory holds the **JSON** schemas only. XML/XSD from the same NIST repositories is reference material on GitHub; it is not part of the ZTE wire format. The locked API is REST + JSON.

NIST-developed software is a public service. The full NIST software disclaimer is copied next to each schema as `LICENSE.md`. Keep that notice intact. Acknowledge the National Institute of Standards and Technology as the source of these schemas. Modified copies (ZTE profiles and extensions) live under `docs/contracts/` and must note the date and nature of the change.

These files are unmodified snapshots. Pin by git SHA so Implementers do not float to a moving `master`.

Full bibliography (PDFs, DOIs): [docs/sources/REFERENCES.md](../../docs/sources/REFERENCES.md).

| CDF | NIST SP | File | Upstream | Git SHA (full) |
| --- | --- | --- | --- | --- |
| Voter Records Interchange (VRI) | [1500-102](https://doi.org/10.6028/NIST.SP.1500-102) | `vri/NIST_V0_voter_records_interchange.json` | https://github.com/usnistgov/VoterRecordsInterchange | `d642baf93a3078d65fbae1380c6873e449dfaf44` |
| Election Results Reporting (ERR) v2 | [1500-100r2](https://doi.org/10.6028/NIST.SP.1500-100r2) | `err/NIST_V2_election_results_reporting.json` | https://github.com/usnistgov/ElectionResultsReporting (branch `version2`) | `20fde5052ffcb2408b5730ac1cd43baf0dca4692` |
| Cast Vote Records (CVR) | [1500-103](https://doi.org/10.6028/NIST.SP.1500-103) | `cvr/NIST_V0_cast_vote_records.json` | https://github.com/usnistgov/CastVoteRecords | `ca637b6173127fecd2e8d9401d72a7bc0e78a654` |
| Election Event Logging (EEL) | [1500-101](https://doi.org/10.6028/NIST.SP.1500-101) | `eel/NIST_V1_election_event_logging.json` | https://github.com/usnistgov/ElectionEventLogging | `8ba4c33c4148fe4c1a50a79449eced40ea80b433` |
| Ballot Definition | [1500-20](https://doi.org/10.6028/NIST.SP.1500-20) | `ballot-definition/NIST_V1_ballot_definition.json` | https://github.com/usnistgov/BallotDefinition | `3bced54146eed6bf6173d900d33efa848a75fb69` |

Micro-CDF (`usnistgov/mcdf`) is deferred. Constrained devices are not in the first contract set.

How to refresh (Architect or Implementer, with a CHANGELOG entry):

1. Fetch the JSON at a new full SHA.
2. Replace the file in this directory.
3. Update this table.
4. Re-read `docs/architecture/03-nist-cdf-profile.md` for field-level breakage.
