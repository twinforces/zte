# Schema humility: ZTE is a superset unless we refuse

Working election systems already store people, places, contests, and counts. ZTE does not invent a private dialect first. We take published schemas as the floor, then add invariants (paper, occupancy, soft-delete, colocator). Conscious refusals live in [NIST_NO.md](NIST_NO.md). This note is the inventory of **other** published or leaked shapes, and what we do with them.

XML is not on the CQRS wire. JSON mapping of a published type is allowed. Copying a vendor SQL catalog as election truth is not.

## Published interchange (use)

| Source | What it is | ZTE |
| --- | --- | --- |
| NIST CDF JSON (VRI, ERR, CVR, EEL, Ballot Definition) | US common data formats | Floor. Vendored, not forked. |
| VVSG 2.0 | Requirements, not a database | Occupancy and reporting rules. |
| Voting Information Project 6.0 | Polling places, contests, shapefiles for public lookup | Overlaps ERR reporting units and polling locations. JSON later if clerks need VIP export. XML feed is not the wire. [spec](https://github.com/votinginfoproject/vip-specification) |

## Published enough to list fields, not a public API schema

| Source | What exists | ZTE |
| --- | --- | --- |
| ERIC | Tech brief: members send name, address, DL/state ID, SSN4, DOB, status, activity date, optional phone/email. Sensitive fields hashed HMAC-SHA2-256 before leave the state. [PDF](https://ericstates.org/wp-content/uploads/documents/ERIC-Tech-Security-Brief.pdf) | Those fields already sit on VRI. We do not speak ERIC’s hash app, and we do not treat a hash as login. Cross-state match is an oracle later, not a silent NCOA rewrite. |
| OCVR (Oregon) | Live statewide list. Procurement/ICDs, not a public developer spec | VRI on the wire. Not Oregon’s SQL. |
| Dominion Democracy Suite EMS | EAC/Colorado docs: election project, office, choice, ballot, voting location, tabulator on SQL Server. Domain model in client apps, not a standalone JSON schema. [2.03](https://coloradosos.gov/pubs/elections/VotingSystems/DVS-DemocracySuite517/documentation/2-03-EMSFunctionalityDescription517CO.pdf) | Map names onto ERR/Ballot Definition. Do not ingest EMS SQL as the count. Scanner still pictures. |
| ES&S / Hart / Premier exports | Illinois EDC: Hart hierarchical XML; others delimited flats. No single public schema | Import adapters later, occupancy remains WireBallot. |
| Lane ES&S then ClearVote | Public EAC/Oregon reports + DS850 operator guide + Lane BCC memos. Full ClearCount/Electionware manuals are TDP, not the open web. | Named-feature mine: [vendor-ems-lane.md](../sources/vendor-ems-lane.md). Do not ingest EMS SQL. |
| OASIS EML | XML election markup; IEEE 1622 considered it | Same XML refusal. Types we keep are NIST JSON. |

## ZTE extensions (superset)

| Extra | Why |
| --- | --- |
| Parallel `ZTE.Address` + `ZTE.Geocoding` | NIST address stays on the voter. 990-style uses: `address_type`, `master_id`, canonical string, unrounded lat/long, colocator grid. |
| `colocator` `LL:0.0001°` | String equality for a building. Not rounded storage. |
| Occupancy `WireBallot` | Counters, not vendor CVR. |
| Soft-delete attribution | No hard erase. |

## Intentionally not a superset of

Vendor DRE as ground truth. Scanner contest totals. ERIC hashed SSN as identity. FGDC GIS trees on the clerk form. Signature pixel blobs. XML on REST. Silent NCOA. Builtin national party table.
