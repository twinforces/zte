# NIST objects we will not serve

What NIST defined, what ZTE refuses, and why. Completeness is not “implement every class.” Completeness is every class that can be a fact without breaking invariants. Vendored schemas stay unmodified in `third_party/nist-cdf/`.

## Wire and scanners

| Object / idea | Why no |
|---|---|
| NIST **XML / XSD** on CQRS | REST is compact JSON. XSD is a file format, not an endpoint. |
| `ElectionResults.ContestResult` or any **counts on the scanner** | Scanning is pictures. A tallying scanner is a counter you cannot re-run. |
| `CVR.*` on `ImagingDriver` / `ScanNext` | Same. The camera must not interpret marks. |
| `CVR.Image` / `CVR.ImageData` stuffed into the cast-vote record | Images live in object storage. The CVR is occupancy bits. Mixing them hides the picture behind a count. |
| `CVR.CVRWriteIn` as **read handwriting** | Occupancy oval plus crop for humans. Optical character recognition is out. |

## Identity, PII, the roll

| Object / idea | Why no |
|---|---|
| Full **FGDC address GIS** (`addr.*` trees beyond numbered thoroughfare) | Clerks type number, street, city, state, ZIP. Lat/long is unrounded NIST `AddressLatitude` / `LatLng`. Parallel Address/Geocoding rows hold canonical string and colocator. The GIS novel is not a registration form. |
| Dominion / ES&S **EMS SQL** as the count | Published vendor docs name offices and tabulators. The database is not occupancy truth. |
| ERIC **HMAC of SSN/DOB** as identity | Field list is a superset target. The hash app is not voter login or a silent roll edit. |
| `VRI.Signature` **pixels** / `VRI.File` / `VRI.Image` of a wet signature | Tablet scribbles are not pen. Envelope matching is not watching. Append-only PII forever. Source/type fields may exist; we do not store the picture. |
| `Xmldsig.Signature` | Writers are PIV. XML DSig is not the enrollment protocol. |
| Publishing **lat/long or `colocator`** on public frequencies | Official record only. The public board is counts, not a map of houses. |
| Silent **NCOA** rewrite of a voter row | A move is a new registration fact. Oracles flag; they do not edit. |
| Builtin Democrat/Republican **Party** table | `DefineParty` is this election’s catalog. NIST Party is the shape, not a national roster. |

## Ground truth and people

| Object / idea | Why no |
|---|---|
| Direct-recording electronic as `CVR` ground truth | Paper is the election. Digital is evidence about paper. |
| Hard-delete of any NIST document | `valid=false` plus who/when/why. Erase is not a command. |
| Ordinary voter **personal contest view** (`CVR` of their own sheet without a canary) | Marks are secret unless you are a canary with `C` and `U`. |
| Clerk **passwords** as `EventLogging.UserId` identity | UserId on an event may be a PIV `key_id`. It is not a password table. |

## What *is* served (so this file is not a dodge)

Reporting units, offices, election administration, polling locations, headers, coalitions, party-registration counts, extra contest kinds (retention, party, straight-party, party-preference, activation), election event log, voter participation, ballot-request success/rejection, VRI record-results export, ERR `BallotCounts` on precinct close, parallel Address/Geocoding uses. Those have commands or queries. Detail: [03-nist-cdf-profile.md](03-nist-cdf-profile.md), [SCHEMA_SUPERSET.md](SCHEMA_SUPERSET.md).
