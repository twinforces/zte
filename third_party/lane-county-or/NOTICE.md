# Lane County, Oregon — 2026 proof ballots

Vendored so the ballot designer tests rebuild real county catalogs instead of a made-up Mayor race. These are **not** live elections, not Cast Vote Records, and not handwriting. Each PDF is a public proof list of every race and measure; individual voter ballots contain only the contests for that address **and**, in the May primary, the voter’s party.

| File | What |
| --- | --- |
| `GE26_E_019_Web.pdf` | Lane County Clerk *Proof Ballot Content*, report E-019, election 11/03/2026 General. ActiveReports 12, dated 2026-09-08. |
| `GE26_E_019_Web.layout.txt` | `pdfplumber` `extract_text(layout=True)` of that PDF. Parser input so pytest does not need pdfplumber. |
| `PE26_E_019.pdf` | Same report form for 05/19/2026 Primary (file `E-19_3-27-26.pdf` on CivicLive). Dated 2026-03-27. |
| `PE26_E_019.layout.txt` | Layout extract of the primary PDF. |

- **General upstream:** https://www.lanecountyor.gov/government/county_departments/county_administration/general_county_administration/operations/county_clerk/elections/november_3__2026_general_election
- **General PDF:** https://cdnsm5-hosted.civiclive.com/UserFiles/Servers/Server_3585797/File/County%20Clerk/Elections/Dated%20Elections/November%203,%202026/GE26_E_019%20Web.pdf
- **SHA-256** of `GE26_E_019_Web.pdf`: `e6ff45b981612ff1064a240447595e7697c7ee2d8535cfa0a9c59a790a8e5cb0`
- **General counts:** 72 contests, 112 filed candidates.
- **Primary upstream:** https://www.lanecountyor.gov/government/county_departments/county_administration/general_county_administration/operations/county_clerk/elections/may_19__2026_primary_election
- **Primary PDF:** https://www.lanecounty.org/UserFiles/Servers/Server_3585797/File/County%20Clerk/Elections/Dated%20Elections/May%2019,%202026/E-19_3-27-26.pdf
- **SHA-256** of `PE26_E_019.pdf`: `26a68de04cec11b40f4bd9ed43a68f9a65f265dff374cdc8439d62abe580bd15`
- **Primary counts (page 37):** 196 contests, 404 filed candidates (includes precinct committee person races).

Lane County publishes these as public elections records. Keep the PDFs unmodified. Parser and designer tests live under `services/ballot-production/lane_county_proof.py` and `tests/harness/test_lane_county_*.py`.
