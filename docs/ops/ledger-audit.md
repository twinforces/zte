# Operator best practices — ledger, PIV, tattle

## Why

You cannot alert on a level you have not seen. You cannot trust a peer’s world state. You cannot treat PKI as a password you forgot to make changeable.

## 1. Chart, then tattle

Grafana first. Watch `command.SetVoterStatus` (and kin) **by_actor** for a quiet week. Then put grafana-relay tattle on a closed `[min, max]` for `counter − timeshift(window)`. Template: [tattle-command-piv.json](tattle-command-piv.json). **PLACEHOLDER** min/max until the chart exists. Too-low and too-high both page.

Sum all keys for the office. Drill one squirrelly `actor_key_id` the way you used to watch one Graphite hostname.

Do not put voter, sheet, or fact ids on the series. If enrollment mints a key per poll worker nationwide, stop: cardinality is no longer hostname-shaped.

## 2. Commands only

Only commands mutate. Queries stay untagged. A script of singles is still a thousand facts; tattle plus postcards catch bulk-shaped use. Do not “fix” that with a column ACL.

## 3. Store drift (the poke you never saw)

Cron `zte-ledger-audit journal.json store.json`. Exit 1 is DETECTED (`ZTE.StoreDrift`). **Uncommanded** keys are CouchDB / world-state edits. Tattle that count with **max 0**. That is the rare band you do not need a week of charts for.

Never point precinct mirrors at one office peer’s CouchDB. Rebuild from blocks / signed facts. mTLS with real verification so a random box cannot **promote**. Run [ssl-platform.md](ssl-platform.md) on the box (`zte-ssl-platform`); a completed handshake is not the test. mTLS does not make a blessed node honest.

## 4. Revoke is the password change

Stolen PIV: `RevokeHardwareKey` in seconds (that card stops signing). Check the **revoked-key cache** first (miss = No). TTL `ZTE_REVOKE_CACHE_TTL_SECONDS` (start 5). The applying node remembers immediately. Federal CRL if the card is real PIV; the **ledger list** is what ZTE honors. Last remaining key for a seat still revokes (`last_key_for_seat`); that is freeze-shaped and public, not a quiet SQL update.

## 5. Three languages

Go and Rust CQRS both emit command×PIV and refuse a revoked key (when that command exists). The auditor is one Go verifier of JSON. Do not build three CRLs or three policy engines.
