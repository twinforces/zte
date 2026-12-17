# Operator note — new machine bootstrap

## Why

A clone is not a lab. Go `crypto/tls`, rustls, C++ occupancy, and pytest each need a toolchain that is **on this box**, not in Docker-by-default. Fabric and Grafana are extra layers. Do not hide a missing `clang++` behind a green Compose.

`scripts/doctor.sh` only **names** what is missing. It does not `brew install`. `scripts/bootstrap.sh` builds the suite after doctor is green.

## Layers

1. **Doctor** — python3 ≥ 3.11, go, rustc/cargo, clang++, openssl. Node/npm for the ACK web tests. Docker only if you want OpenSearch/Compose Grafana.
2. **Bootstrap** — `.venv`, `pip install -r requirements.txt`, `npm install` in `clients/web`, every `build.sh` under counters / agree / shuffle / Timer / CQRS HTTP / load / ledger-audit / ssl-platform, then `zte-ssl-platform`, then `pytest`.
3. **Fabric (opt-in)** — `./scripts/bootstrap.sh --with-fabric` runs `infra/fabric/native/fetch.sh` and `up.sh`. That is the laptop Crypto Fairy, not election-night ink.
4. **Compose (not bootstrap)** — `docker compose up -d` for OpenSearch/Graylog/Grafana when you want those sinks. Observability default is Null.

## Run

```sh
git clone git@github.com:twinforces/zte.git
cd zte
./scripts/doctor.sh
./scripts/bootstrap.sh
```

`--no-test` stops after builds and the TLS check. `--with-fabric` pulls the pinned 2.5.16 native tarball.

macOS starting from nothing: Command Line Tools, then `brew install go rust python@3 openssl`. Node 22 if you care about `clients/web`.

## What this is not

Not a package manager. Not three language-specific bootstrap trees. Not “TLS is fine because the OS installer said so” — `zte-ssl-platform` still has to exit 0. Not Swift/Kotlin. Not downloading scanners.
