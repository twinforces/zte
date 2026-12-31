# Referenced sources

Every NIST special publication, EAC guideline, federal statute, FIPS, RFC, and scanner protocol named in ZTE docs is listed here with a stable official URL. Architecture notes should **link on first mention** and, when they cite more than one external instrument, add a short **Sources** list that points back here.

This file is the bibliography, not the spec. Architecture notes and contracts win on ZTE rules. The gist snapshot is not the legal text.

Vendored JSON schemas (unmodified NIST CDF snapshots) stay in [third_party/nist-cdf/NOTICE.md](../../third_party/nist-cdf/NOTICE.md). Pin by git SHA there; cite the Special Publication here.

## How to cite in notes

- Prefer the **DOI** or **House U.S. Code** / **LII** link, not a blog recap.
- Name the instrument, then the clause (for example VVSG 2.0 requirement 1.1.6-H, VRA §208).
- Do not paste statute text at length. Link it.

## NIST Voting Common Data Format

| Short | Instrument | Official |
| --- | --- | --- |
| VRI | NIST SP 1500-102, *Voter Records Interchange Common Data Format Specification* Version 1.0 (Nov 2019; updates Mar 2020) | [PDF](https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.1500-102.pdf), [DOI](https://doi.org/10.6028/NIST.SP.1500-102), [HTML](https://pages.nist.gov/VoterRecordsInterchange/), [GitHub](https://github.com/usnistgov/VoterRecordsInterchange) |
| ERR v2 | NIST SP 1500-100r2, *Election Results Common Data Format Specification* Revision 2.0 (Dec 2019; updates Mar 2020) | [PDF](https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.1500-100r2.pdf), [DOI](https://doi.org/10.6028/NIST.SP.1500-100r2), [GitHub](https://github.com/usnistgov/ElectionResultsReporting) (`version2`) |
| CVR | NIST SP 1500-103, *Cast Vote Records Common Data Format Specification* Version 1.0 (Nov 2019; updates Mar 2020) | [PDF](https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.1500-103.pdf), [DOI](https://doi.org/10.6028/NIST.SP.1500-103), [HTML](https://pages.nist.gov/CastVoteRecords/), [GitHub](https://github.com/usnistgov/CastVoteRecords) |
| EEL | NIST SP 1500-101, *Election Event Logging Common Data Format Specification* Version 1.0 (Apr 2020) | [PDF](https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.1500-101.pdf), [DOI](https://doi.org/10.6028/NIST.SP.1500-101), [HTML](https://pages.nist.gov/ElectionEventLogging/), [GitHub](https://github.com/usnistgov/ElectionEventLogging) |
| Ballot Definition | NIST SP 1500-20, *Ballot Definition Common Data Format Specification* Version 1.0 (Jan 2023) | [PDF](https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.1500-20.pdf), [DOI](https://doi.org/10.6028/NIST.SP.1500-20), [GitHub](https://github.com/usnistgov/BallotDefinition) |

ZTE uses the **JSON** schemas only. NIST also publishes XML/XSD; those are not on the ZTE CQRS wire. See [03-nist-cdf-profile.md](../architecture/03-nist-cdf-profile.md). Other published election shapes (VIP, ERIC field list, Dominion EMS domain, OASIS EML): [SCHEMA_SUPERSET.md](../architecture/SCHEMA_SUPERSET.md).

## Voluntary Voting System Guidelines (EAC)

| Short | Instrument | Official |
| --- | --- | --- |
| VVSG 2.0 | U.S. Election Assistance Commission, *Voluntary Voting System Guidelines Version 2.0*, requirements (Feb 10, 2021). 336 pages. ZTE cites **1.1.6-G** (published mark-detection thresholds) and **1.1.6-H** (detect a 1 mm centered #2-pencil line across the contest-option position). **1.1.9** is post-election cast-ballot reporting (read vs counted, by style). **3.2-E** is software identification the clerk can read. **14.3-C** is equipment inventory. **9.1.1-A.1** paper SI is in; cryptographic E2E as SI is refused. VVSG 2.0 does **not** name a DPI floor. Do not vendor this PDF. | [PDF](https://www.eac.gov/sites/default/files/TestingCertification/Voluntary_Voting_System_Guidelines_Version_2_0.pdf), [EAC VVSG page](https://www.eac.gov/voting-equipment/voluntary-voting-system-guidelines) |
| VVSG 2.0 TA 1.4 | U.S. Election Assistance Commission, *VVSG 2.0 Test Assertions* Version 1.4 (30 Jan 2026). ZTE maps TA ids to pytest pass / na / refuse in [vvsg-2.0-ta.json](../contracts/vvsg-2.0-ta.json). Not a VSTL. Do not vendor this PDF. | [PDF](https://www.eac.gov/sites/default/files/2026-01/VVSG_2.0_Test_Assertions_v1.4.pdf) |

## Vendor EMS (Lane: ES&S then ClearVote)

Feature names mined from public certificates and memos, not a dump of operator books: [vendor-ems-lane.md](vendor-ems-lane.md).

| Short | Instrument | Official |
| --- | --- | --- |
| ClearVote 2.5 EAC | Pro V&V test report TR-01-01-CBG-07-01.03 (26 Sep 2025); certificate CBG-CV-25 (19 Nov 2025). ClearCount software **2.5.8**. | [Test report](https://www.eac.gov/sites/default/files/2025-09/ClearVote%202.5%20Test%20Report%20TR-01-01-CBG-07-01.03.pdf), [scope](https://www.eac.gov/sites/default/files/2025-11/Certificate_and_Scope_of_Conformance_CBG_CV_2.5.pdf), [EAC product page](https://www.eac.gov/voting-equipment/clearvote-25) |
| Oregon voting systems | SOS Elections Division certified-system index (ClearVote 1.3–2.5-OR). | [Page](https://sos.oregon.gov/elections/Pages/voting-systems.aspx) |
| Lane Clear Ballot 2016 | BCC Order 16-07-12-07; agenda memo 12 Jul 2016. $472,425. | [Memo](https://cdnsm5-hosted.civiclive.com/UserFiles/Servers/Server_3585797/File/Government/BCC/2016/2016_AGENDAS/071216agenda/T.8.B.pdf) |
| Lane Clear Ballot 2022 | BCC Order 22-06-07-02; memo 7 Jun 2022. $323,900.07 through 7/25/2027. | [Memo](https://cdnsm5-hosted.civiclive.com/UserFiles/Servers/Server_3585797/File/Government/BCC/2022/2022_AGENDAS/060722agenda/T.5.B.2.pdf) |
| DS850 operator | ES&S DS850 Operator’s Guide v4.0, software 2.10 (26 Feb 2014). Court/audit copies. | [PDF](https://www.auditelectionsusa.org/wp-content/uploads/2018/12/Exhibit-24.DS850-Operator%E2%80%99s-Guide-ESS-2.26.2014..pdf) |
| ES&S EVS TDP list | EVS 6.0.2.0 Attachment C (Electionware volumes named, not hosted). | [PDF](https://www.eac.gov/sites/default/files/voting_system/files/Attachment_C_-_ES_S_EVS6020_Documentation_Listing.pdf) |

## Ballot accounting (reconciliation)

These are **office procedures**, not scanner contest totals. ZTE maps them in [29-ballot-reconciliation.md](../architecture/29-ballot-reconciliation.md).

| Short | Instrument | Official |
| --- | --- | --- |
| EAC Ballot Reconciliation QSG | U.S. Election Assistance Commission, *Ballot Reconciliation: Election Day* Quick Start Guide. Printed/issued vs used vs unused. | [PDF](https://www.eac.gov/sites/default/files/electionofficials/QuickStartGuides/Ballot_Reconciliation_Election%20Day_EAC_Quick_Start_Guide_508.pdf) |
| EAC Guide to the Canvass | U.S. Election Assistance Commission, *Guide to the Canvass*. Ballot-and-voter reconciliation by precinct and type; chain of custody. | [PDF](https://www.eac.gov/sites/default/files/electionofficials/postelection/Guide_to_the_Canvass_EAC.pdf) |
| Knowing It’s Right 4 | Democracy Fund, *Knowing It’s Right*, Part 4 (Feb 2021). Ballot accounting as two-record reconciliation. | [PDF](https://democracyfund.org/wp-content/uploads/2021/02/2021_DF_KnowingItsRight_Part4.pdf) |
| Brennan ballot accounting | Brennan Center for Justice, *Best Practices for Ballot Accounting and Reconciliation* (2008). Poll-place unused/spoiled/provisional vs signatures vs tapes. | [PDF](https://www.brennancenter.org/sites/default/files/legacy/Democracy/9.25.08.BestPracticesChecklist.pdf) |

## Optical-scan research (300 dpi working quality)

NIST optical-scan mark collection used **300 dpi** as working scan quality. That is research practice, not a VVSG requirement. ZTE **decrees** 300 dpi optical as the vendor qualification floor. See [19-wire-ballot.md](../architecture/19-wire-ballot.md).

| Short | Instrument | Official |
| --- | --- | --- |
| Test markings Phase 1 | Trachtenberg, *Development of Appropriate Test Markings for Optical Scan Voting Machines, Phase 1: Ballot Scanning and Collection* (NIST contract SB1341-10-SE-0745, May 2011). Scans at 300 dpi. | [NIST pubs record](https://www.nist.gov/publications/development-appropriate-test-markings-optical-scan-voting-machines-phase-1-ballot), [PDF](https://tsapps.nist.gov/publication/get_pdf.cfm?pub_id=907866) |
| Marginal marks | Bajcsy, Li-Baboud, Brady, NIST IR 8069, *Systematic Measurement of Marginal Mark Types on Voting Ballots* (Jul 2015). | [PDF](https://nvlpubs.nist.gov/nistpubs/ir/2015/NIST.IR.8069.pdf), [DOI](https://doi.org/10.6028/NIST.IR.8069) |

## Federal statute

| Short | Instrument | Official |
| --- | --- | --- |
| VRA §208 | Voting Rights Act of 1965, title II, §208, as added Pub. L. 97–205 §5 (June 29, 1982). Codified at **52 U.S.C. § 10508**. Voter who needs assistance because of blindness, disability, or inability to read or write may use a person of the voter’s choice (not the employer or union agent). | [House U.S. Code](https://uscode.house.gov/view.xhtml?req=granuleid:USC-prelim-title52-section10508&num=0&edition=prelim), [LII](https://www.law.cornell.edu/uscode/text/52/10508) |
| HAVA provisionals | Help America Vote Act of 2002, §302. Codified at **52 U.S.C. § 21082**. Provisional ballot when the voter declares registration and eligibility but is absent from the poll list or is challenged. | [House U.S. Code](https://uscode.house.gov/view.xhtml?req=granuleid:USC-prelim-title52-section21082&num=0&edition=prelim), [LII](https://www.law.cornell.edu/uscode/text/52/21082) |
| HAVA (Pub. L.) | Pub. L. 107–252, 116 Stat. 1666 (Oct 29, 2002). | [Congress.gov](https://www.congress.gov/107/plaws/publ252/PLAW-107publ252.pdf) |

ZTE’s freeze-cutoff **seven-day** example is a design trade-off that *relies on* HAVA provisionals plus a competent roll. It is **not** a number written in § 21082. Statute (with counties) still picks the cutoff. See [06-registration.md](../architecture/06-registration.md).

## Identity, cards, hashes, identifiers, time

| Short | Instrument | Official |
| --- | --- | --- |
| FIPS 201-3 | NIST FIPS 201-3, *Personal Identity Verification (PIV) of Federal Employees and Contractors* (Jan 2022). | [PDF](https://nvlpubs.nist.gov/nistpubs/FIPS/NIST.FIPS.201-3.pdf), [DOI](https://doi.org/10.6028/NIST.FIPS.201-3), [CSRC](https://csrc.nist.gov/pubs/fips/201-3/final) |
| SP 800-73-5 | NIST SP 800-73-5, *Interfaces for Personal Identity Verification* (Jul 2024). Card data model and command interface. | [Part 1 PDF](https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-73pt1-5.pdf), [DOI pt1](https://doi.org/10.6028/NIST.SP.800-73pt1-5), [CSRC](https://csrc.nist.gov/pubs/sp/800/73/pt1/5/final) |
| HSPD-12 | Homeland Security Presidential Directive 12, *Policy for a Common Identification Standard for Federal Employees and Contractors* (Aug 27, 2004). | [DHS](https://www.dhs.gov/homeland-security-presidential-directive-12) |
| FIPS 180-4 | NIST FIPS 180-4, *Secure Hash Standard (SHS)* (SHA-256). | [PDF](https://nvlpubs.nist.gov/nistpubs/FIPS/NIST.FIPS.180-4.pdf), [DOI](https://doi.org/10.6028/NIST.FIPS.180-4) |
| RFC 9562 | IETF RFC 9562, *Universally Unique IDentifiers (UUIDs)* (May 2024). **UUIDv7** is §5.7. Obsoletes RFC 4122. | [RFC Editor](https://www.rfc-editor.org/rfc/rfc9562.html), [info](https://www.rfc-editor.org/info/rfc9562) |
| RFC 3339 | IETF RFC 3339, *Date and Time on the Internet: Timestamps* (profile of ISO 8601). ZTE wire times are UTC ISO-8601; RFC 3339 is the internet profile. | [RFC Editor](https://www.rfc-editor.org/rfc/rfc3339.html) |
| ISO 8601 | ISO 8601 date and time. | [ISO](https://www.iso.org/iso-8601-date-and-time-format.html) |
| WebAuthn | W3C *Web Authentication: An API for accessing Public Key Credentials* Level 3 (and Level 2). Passkeys are discoverable WebAuthn credentials. Placeholder for phone/browser officials; not PIV replacement. | [Level 3](https://www.w3.org/TR/webauthn-3/), [Level 2](https://www.w3.org/TR/webauthn-2/) |
| Passkeys | FIDO / platform credential managers (iCloud Keychain, Google Password Manager, Windows Hello). Web conditional UI; native Apple AuthenticationServices; Android Credential Manager. | [passkeys.dev](https://passkeys.dev/), [Android](https://developer.android.com/identity/passkeys), [Apple](https://developer.apple.com/documentation/authenticationservices/supporting-passkeys), [Google RP guide](https://developers.google.com/identity/passkeys/developer-guides) |
| FIDO2 | FIDO Alliance FIDO2 (WebAuthn + CTAP). | [FIDO Alliance](https://fidoalliance.org/fido2/) |
| Digital Credentials API | W3C presentations (mDL-class). **Not** passkeys. Do not mix. | [W3C](https://www.w3.org/TR/digital-credentials/) |
| Unicode Emoji 16.0 | `emoji-test.txt` group names (UTS #51). Categories for the sloppy one-per-group allow-list. Not a ballot catalog. | [emoji-test.txt](https://www.unicode.org/Public/emoji/16.0/emoji-test.txt), [UTS #51](https://www.unicode.org/reports/tr51/), [terms](https://www.unicode.org/terms_of_use.html) |

## Scanner network APIs (ImagingDriver)

None of these return contest totals. Do not call a vendor tally endpoint. See [08-capture.md](../architecture/08-capture.md).

| Short | Instrument | Official |
| --- | --- | --- |
| IPP / AirPrint | PWG 5100.12 IPP Everywhere; Apple **AirPrint** is the common Mac queue. CUPS `lp` submits the letter PDF. | [PWG 5100.12](https://ftp.pwg.org/pub/pwg/candidates/cs-ippeve11-20131009-5100.12.pdf), [PWG standards](https://www.pwg.org/standards.html) |
| eSCL / AirScan | Mopria eSCL (Apple **AirScan**). HTTP(+XML on the device) to drive a scanner engine. | [Mopria eSCL specification](https://mopria.org/mopria-escl-specification) |
| IPP Scan | PWG 5100.17-2014, *IPP Scan Service (SCAN)* (Sep 18, 2014). | [PWG standards index](https://www.pwg.org/standards.html), [candidate PDF](https://ftp.pwg.org/pub/pwg/candidates/cs-ippscan10-20140918-5100.17.pdf) |
| TWAIN Direct | TWAIN Direct (HTTPS JSON scanner protocol). | [twaindirect.org](https://twaindirect.org/), [TWAIN Working Group](https://twain.org/) |

Classic TWAIN / ISIS / WIA remain USB/local adapters behind the same `ImagingDriver` port.

## Ledger adapter (implementation, not the product)

| Short | Instrument | Official |
| --- | --- | --- |
| Hyperledger Fabric | Permissioned ledger used as the **first** `LedgerDriver` implementation. MSP/CA is the same *idea* as PIV enrollment, not the writer product. | [Docs](https://hyperledger-fabric.readthedocs.io/) |

## Design baseline (this project)

| Short | What | URL |
| --- | --- | --- |
| Election-infrastructure gist | Portable DESIGN BASELINE (not the spec). | [gist](https://gist.github.com/twinforces/d99236e3da06118ee14506f6979997e5), [provenance](election-infrastructure-gist.md), [snapshot](election-infrastructure-gist-raw.md) |
| Zero-trust-elections site | Public jobs/paper offer. **The Crypto Fairy** is the metaphor for enrolled who/what/where. | https://zero-trust-elections.grok.me |
| ZTE repo | Architecture notes and contracts. | https://github.com/twinforces/zte |
