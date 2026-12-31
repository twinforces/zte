# LogDriver

## Why

Ops logs are not the bulletin and not the ledger. Graylog will change. CQRS handlers must not import a Graylog SDK.

## Contract

- `log(short_message, level=6)` — one GELF 1.1 UDP datagram (`version`, `host`, `short_message`, `level`, `_facility=zte`).
- `observe_http` logs `{meter} {status}` at level 3 on **5xx** (including unhandled exceptions). 4xx is a metric only.
- Ids, paths, and voter keys never enter the payload.
- Export failure is swallowed. Paper still commits.

**Default:** `NullLogDriver` when `ZTE_GELF_UDP` is unset. Pytest never boots Graylog.

**Live:** `GelfLogDriver` when `ZTE_GELF_UDP` is `host:port` (Compose Graylog is `127.0.0.1:12201`, profile `logs`).

**Forbidden:** importing Graylog from a handler; treating Graylog as the public bulletin; NIST EEL on this path; a per-device vendor error catalog as clerk product; expecting an eSCL camera to emit GELF.

COTS scanners stay image-only. Capture HTTP 5xx and scan disagreement funnel here. The Fujitsu does not.
