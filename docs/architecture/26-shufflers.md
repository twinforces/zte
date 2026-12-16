# 26 — Shufflers (hands at the ADF, lab feeder, virtual at count)

## Why they were "missing"

The capture shuffler is **physical**. Software does not spin a precinct hopper. Dual-control hands, observers, maybe a recorded video. After the shuffle, neither operators nor scanner firmware should predict which sheet is next. That is why test ballots and canaries are indistinguishable in band.

Record that a shuffle happened (observer report, EEL, two keys on a `RecordShuffle` command if we want). Do not pretend the ADF is a random source.

## Physical (capture)

- Lives in the precinct, on the way into the cameras. [08-capture.md](08-capture.md)
- Mixes ordinary, canary, and injected test paper.
- Outside the software trust boundary. [01-system-context.md](01-system-context.md)
- A person can riffle the stack and load the AirScan ADF. That is the production path.

## Lab feeder (tests and laptop demos)

`LabHopperImagingDriver` (`services/capture/hopper.py`) permutes a list of PNG pages with SHA-256 Fisher–Yates (`seed:i`) and then `emit_image` pops them as `ZTE.ImageCapture`. CQRS: `LoadLabHopper`, `ShuffleLabHopper`, `ScanNext` with `source=lab`.

Why: there is no motor in this repo, and a laptop still needs to exercise capture without claiming the software shuffled live paper. Same seed, same order. The seed is a test knob, not a precinct secret.

The lab feeder **does not** replace hands at the ADF. It **does not** permute committed images for counters.

## Virtual (counting)

When we implement counters, **then** we shuffle in software: a **virtual shuffler** permutes the committed image set (or the `WireBallot` list) before each `CounterDriver` sees it.

Why: scan order is a side channel (time of day, batch, "first after lunch," inject cadence). A counter that special-cases position is cheating. A public permutation (beacon seed, or a seed per counter attested on the bulletin board) makes position uninformative. Each independent counter should get a permutation; they must still agree on **totals**, not on input order.

Virtual shuffle does **not** replace the physical hopper. Paper order in the box remains whatever hands did.
