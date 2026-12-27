# 30 — Command×PIV audit and store drift

## Why

Fabric world state is a cache. ZTE HTTP only sees **commands**. A poke to the store, or a stolen PIV looping `SetVoterStatus`, never looks like an error_rate page unless we count **who issued the command** and independently **replay the journal**.

Crypto is a black box. `RevokeHardwareKey` is the password change. mTLS (with real cert checks) is who may talk, not who may mark you dead. Real means [31](31-ssl-platform.md): invalid signatures fail on this host.

## What we build

- **SLO meters** stay `command.Op` with no ids. p95 and `error_rate` are health.
- **Audit meters:** the same command nests `by_actor` keyed by enrolled `actor_key_id` from `X-ZTE-Actor-Key-Id`. Hostname-shaped: tens to hundreds of PIVs, not voters. Bad charset or length > 128 is dropped. Queries never get `by_actor`. Peer IP and User-Agent live on command facts, not as meter tags.
- **Auditor** (`zte-ledger-audit`): last command wins per key; extra store keys are `uncommanded`. Exit 1 when drifted. One Go verifier. Not a third copy of command policy.
- **Tattle:** grafana-relay `-tattle` pages `counter − timeshift` vs a closed `[min, max]`. **The chart comes first.** Guessing max is how you page all night.

## Operator practices

See [docs/ops/ledger-audit.md](../ops/ledger-audit.md).

## What this is not

Not Fabric channel ACLs as product policy. Not per-record GRANT. Not CouchDB as the roll. Not three CRLs in three languages.
