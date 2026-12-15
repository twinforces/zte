# 23 — Canary coupons, parties, Patriots

## Why

A canary is a scarce, **willingly linkable** sheet so the public can notice missing or swapped ballots. The election office must not issue them, starve them, or publish the day's list before the shutter. There is **no canary NGO**.

Ballot-qualified **parties** spend their own coupons with **one hardware key** (enough; no second observer). Unaffiliated volunteers are not blessed by a party. They are a **virtual party**, publicly named **Patriots**. Internally `party_id` is the well-known slug `patriots`. That inventory **auto-redeems** in chaincode when a prior intent checks in. No YubiKey in a drawer labeled Patriots, and no government co-sign.

Test ballots stay a separate inject/reveal path. Do not mix them.

## Coupons (the rate, made spendable)

The rate `1 * party * hour` per precinct is an **inventory**. `party` here includes every ballot-qualified party **and** Patriots.

Pre-election, 3-of-5 **mints** `ZTE.CanaryCoupon` rows: one UUIDv7 per `(party_id, precinct_id, hour_window)` for polling hours. Minting is public. Government cannot mint extras alone. Parties cannot mint their own extras.

**Party redeem:** that party's single hardware key. Not 3-of-5. If gov had to co-sign, a toxic office would withhold canaries.

**Patriot redeem:** chaincode predicate, not a key. Preconditions: a `ZTE.CanaryVolunteerIntent` for this election, voter checked in at this precinct in this hour, a Patriot coupon still `minted` for that window. Then the coupon becomes `redeemed` and an issuance **commit** is written. If the Patriot coupon for that hour is already gone, they vote ordinary (ACK only).

Unused coupons **expire** at the end of their hour. They do not pile up for a morning dump. Skip is allowed; overspend is not.

Public bulletin board shows minted / redeemed / expired by party (label **Patriots**, never "randos"), precinct, hour.

## Who the human is

**Party path:** party spends a coupon on a worker it already trusts. One key.

**Patriot path:** a voter **registers intent ahead of time** (`ZTE.CanaryVolunteerIntent`). Commitment hash of voter-record id + election id, not a public name list. Day of, they check in; chaincode auto-signs the Patriot coupon. No walk-up opt-in with no prior intent (coercion-adjacent).

## Commit / reveal (scanners stay blind)

Redeeming writes a **commitment** (hash of page-id + emoji sequence + coupon id), not the public page-id. JIT print, physical shuffle, dual-scan, image commitment. **Then** reveal: public canary page gets page-id, full image, `WireBallot`. Early reveal is an EEL event.

## What is public vs permissioned

**Public:** coupon lifecycle, `party_id` (including Patriots), precinct, hour, post-reveal page-id and canary images.

**Not public before reveal:** volunteer legal name, raw page-id, emoji secret. After reveal the sheet is linkable; the civil name need not hit the billboard.

## Threats this accepts

Parties only canary their own people: other parties and Patriots still run. Patriot slots exhaust: later volunteers vote ordinary; the public sees redeemed vs expired Patriot coupons. Expanding the mint list is a 3-of-5 election-definition change, not a surprise issuer on election day.
