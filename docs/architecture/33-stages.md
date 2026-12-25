# 33 — Scan, count, canary, audit

Words: [glossary](../GLOSSARY.md) (**gate** = yes/no door, not the count). Broad map, then one sequence per stage. `.mmd` copies: [00](../sequences/00-overall-scan-count-canary-audit.mmd) overall, [05](../sequences/05-dual-scan-commit-publish.mmd) Scan, [06](../sequences/06-triple-count-agree.mmd) Count, [03](../sequences/03-canary-issuance.mmd) Canary, [07](../sequences/07-rla-mulligan.mmd) Audit. Identified test ballots retired: [04](../sequences/04-test-ballot-inject.mmd). Paper is still ground truth. The capture host that saw the full PNG is still a ballot box.

## Overall

Scan commits paired camera files. Count is the only canvass. Canary is a scarce, willing reveal. Audit reads paper against the agreed occupancy bits, not capture's gate wire.

```mermaid
flowchart TB
  subgraph scan [Scan]
    ADF[Generic scanner PNG]
    Gate[Dual-scan gate]
    Strip[Orient then strip overlay]
    ADF --> Gate
    Gate -->|boxes agree| Strip
    Gate -->|disagree| SD[ScanDisagreement no commit]
  end
  subgraph count [Count]
    Triple[C++ Go Rust]
    Wires[OccupancyWires]
    Triple --> Wires
  end
  subgraph canary [Canary]
    Slip[Hourly slip C]
    Reveal[Reveal after commit]
    Slip --> Reveal
  end
  subgraph audit [Audit]
    RLA[RLA vs paper]
    Orig[Permissioned originals]
    Orig --> RLA
  end
  Strip --> Triple
  Strip --> Reveal
  Wires --> RLA
```

## Scan

Commodity eSCL is a camera. Dual-scan `WireBallot` is a **gate**. Public raster is `canonicalize_then_strip` of a camera PNG. Counters do not receive occupancy painted from that gate. Detail: [08](08-capture.md), [19](19-wire-ballot.md).

```mermaid
sequenceDiagram
  autonumber
  participant ADF as Generic scanner
  participant Cap as Capture
  participant Store as Object store
  participant Board as Bulletin

  Note over ADF: ballot box custody
  ADF->>Cap: two PNGs with QR
  Cap->>Cap: canonicalize then read U
  Cap->>Cap: gate WireBallot vs WireBallot
  alt boxes differ
    Cap->>Board: ScanDisagreement
  else boxes agree
    Cap->>Store: original camera PNG
    Cap->>Store: orient then strip overlay
    Cap->>Board: ImageCommitment
    Cap->>Board: PublishImages stripped raster
    Note over Cap: RAM still saw U and ovals
  end
```

## Count

Each implementation **emits** `WireBallot` from the published stripped camera rasters. Capture's gate wire is not this JSON. Occupancy paint from a known wire is the fixture suite only. Detail: [09](09-counting.md).

```mermaid
sequenceDiagram
  autonumber
  participant Board as Bulletin
  participant C1 as Counter C++
  participant C2 as Counter Go
  participant C3 as Counter Rust
  participant Count as Counting

  Board-->>C1: stripped camera PNGs
  Board-->>C2: stripped camera PNGs
  Board-->>C3: stripped camera PNGs
  C1->>Count: RecordCounterReport WireBallot list
  C2->>Count: RecordCounterReport WireBallot list
  C3->>Count: RecordCounterReport WireBallot list
  alt three lists match
    Count->>Board: CounterAgreement
    Count->>Board: OccupancyWires
  else split
    Count->>Board: CounterDisagreement
    Note over Count: UncountableSheet scanners already succeeded
  end
```

## Canary

Ordinary paper plus a slip. Lookup is checksum of `C` and `U`, not a QR on the gallery. Identified test ballots are retired. Detail: [23](23-canary-oracle.md), [22](22-identity.md).

```mermaid
sequenceDiagram
  autonumber
  actor Voter
  actor Staff
  participant Env as Hourly envelope
  participant Reg as Registration
  participant Scan as Dual-scan gate
  participant Board as Bulletin

  Voter->>Staff: I am a canary
  alt envelope empty
    Staff-->>Voter: ordinary ACK only
  else slip remains
    Staff->>Env: take one C observers watch
    Staff->>Reg: RecordCanaryClaim bind hash not U
    Scan->>Reg: CommitImagePair
    Voter->>Reg: RevealCanary C and U
    Reg->>Board: CanaryPage keyed by checksum
    Note over Board: not a self-serve index by printed U
  end
```

## Audit

RLA compares paper to **agreed occupancy bits**. Originals stay permissioned. Mulligan is government. Detail: [10](10-audit-ops.md).

```mermaid
sequenceDiagram
  autonumber
  actor Auditor
  participant Audit as Audit
  participant Count as OccupancyWires
  participant Store as Originals
  actor Gov as Government

  Auditor->>Audit: DrawRLASample public seed
  Audit-->>Auditor: sheet ids
  Auditor->>Count: agreed bits
  Auditor->>Store: permissioned camera PNG
  Note over Auditor: paper still wins
  alt paper matches bits
    Auditor->>Audit: RecordRLAComparison
  else paper disagrees or readers split
    Audit->>Audit: RLADiscrepancy or RLAPaperDisagreement
    opt they choose a re-run
      Gov->>Audit: TriggerMulligan
    end
  end
```
