# Operator note — new machine bootstrap

## Why

A clone is not a lab. Go `crypto/tls`, rustls, C++ occupancy, and pytest each need a toolchain that is **on this box**, not in Docker-by-default. Fabric and Grafana are extra layers. Do not hide a missing compiler behind a green Compose.

Linux is already GitHub Actions (`ubuntu-latest`) and a likely precinct/office OS. Doctor, C++ (`clang++` or `g++`), and Fabric fetch must work there. This is not a second election product and not Windows.

`scripts/doctor.sh` only **names** what is missing. It does not `brew install` or `apt install`. `scripts/bootstrap.sh` builds the suite after doctor is green.

## Layers

1. **Doctor** — python3 ≥ 3.11, go ≥ 1.23, rustc/cargo, clang++ **or** g++, openssl. Node/npm for the ACK web tests. Docker only if you want OpenSearch/Compose Grafana. C++ occupancy wants `zlib.h` (`zlib1g-dev` on Debian).
2. **Bootstrap** — `.venv`, `pip install -r requirements.txt`, `npm install` in `clients/web`, every `build.sh` under counters / agree / shuffle / Timer / CQRS HTTP / load / ledger-audit / ssl-platform, then `zte-ssl-platform`, then `pytest`.
3. **Fabric (opt-in)** — `./scripts/bootstrap.sh --with-fabric` runs `infra/fabric/native/fetch.sh` and `up.sh`. Pinned 2.5.17 tarball for darwin-arm64, darwin-amd64, linux-amd64, linux-arm64. That is the laptop Crypto Fairy, not election-night ink.
4. **Compose (not bootstrap)** — `docker compose up -d` for OpenSearch/Graylog/Grafana when you want those sinks. Observability default is Null.

## Run

```sh
git clone git@github.com:twinforces/zte.git
cd zte
./scripts/doctor.sh
./scripts/bootstrap.sh
```

`--no-test` stops after builds and the TLS check. `--with-fabric` pulls the pinned 2.5.17 native tarball for this `uname`.

macOS starting from nothing: Command Line Tools, then `brew install go rust python@3 openssl`. Node 22 if you care about `clients/web`.

Debian/Ubuntu starting from nothing: `sudo apt install python3 python3-venv python3-pip g++ zlib1g-dev libssl-dev openssl curl fonts-dejavu-core fonts-noto-color-emoji`. Install Go 1.23+ and a current Rust if `apt` is behind. Distro `golang` on older Ubuntu is often too old for `zte-ssl-platform`. C++ shuffle and Boring Image Rectangles link libcrypto on Linux.

GitHub Actions `harness` job is this stack on `ubuntu-latest` (`ZTE_CI_REQUIRE_NATIVE=1`): a toolchain skip is a fail. Live Fabric still skips. `consume.yml` joins ZTE lockfile ids to cve-terminator (`docs/security/consume-allow.txt`). `consume-fabric` joins the pinned Fabric 2.5.17 peer/orderer binaries and `hyperledger/fabric` tag (`docs/security/consume-allow-fabric.txt`).

## What this is not

Not a package manager. Not three language-specific bootstrap trees. Not “TLS is fine because the OS installer said so” — `zte-ssl-platform` still has to exit 0. Not Swift/Kotlin. Not downloading scanners. Not Windows. Not a ZTE Linux distro.
