# Lane County, Oregon — November 3, 2026 General (proof ballot)

Vendored so the ballot designer tests rebuild a real county catalog instead of a made-up Mayor race. This is **not** a live election, not a Cast Vote Record, and not handwriting. The PDF is a public proof list of every race and measure; individual voter ballots contain only the contests for that address.

| File | What |
| --- | --- |
| `GE26_E_019_Web.pdf` | Lane County Clerk *Proof Ballot Content*, report E-019, election 11/03/2026 General. ActiveReports 12, dated 2026-09-08. |
| `GE26_E_019_Web.layout.txt` | `pdfplumber` `extract_text(layout=True)` of that PDF. Parser input so pytest does not need pdfplumber. |

- **Upstream page:** https://www.lanecountyor.gov/government/county_departments/county_administration/general_county_administration/operations/county_clerk/elections/november_3__2026_general_election
- **PDF URL (CivicPlus CDN):** https://cdnsm5-hosted.civiclive.com/UserFiles/Servers/Server_3585797/File/County%20Clerk/Elections/Dated%20Elections/November%203,%202026/GE26_E_019%20Web.pdf
- **SHA-256** of `GE26_E_019_Web.pdf`: `e6ff45b981612ff1064a240447595e7697c7ee2d8535cfa0a9c59a790a8e5cb0`
- **Counts on page 12:** 72 contests, 112 filed candidates.

Lane County publishes this as a public elections record. Keep the PDF unmodified. Parser and designer tests live under `services/ballot-production/lane_county_proof.py` and `tests/harness/test_lane_county_*.py`.
