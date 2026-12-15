# 26 — Shufflers (physical now, virtual at count)

## Why they were "missing"

The capture shuffler is **physical**. Software does not spin the hopper. Dual-control hands, observers, maybe a recorded video. After the shuffle, neither operators nor scanner firmware should predict which sheet is next. That is why test ballots and canaries are indistinguishable in band. The gist already required it. Architect notes listed it in the capture flow and then stopped, because there is no motor to implement in this repo.

Record that a shuffle happened (observer report, EEL, two keys on a `RecordShuffle` command if we want). Do not simulate paper order in the scanner service.

## Physical (capture)

- Lives in the precinct, on the way into the cameras. [08-capture.md](08-capture.md)
- Mixes ordinary, canary, and injected test paper.
- Outside the software trust boundary. [01-system-context.md](01-system-context.md)

## Virtual (counting)

When we implement counters, **then** we shuffle in software: a **virtual shuffler** permutes the committed image set (or the `WireBallot` list) before each `CounterDriver` sees it.

Why: scan order is a side channel (time of day, batch, "first after lunch," inject cadence). A counter that special-cases position is cheating. A public permutation (beacon seed, or a seed per counter attested on the bulletin board) makes position uninformative. Each independent counter should get a permutation; they must still agree on **totals**, not on input order.

Virtual shuffle does **not** replace the physical hopper. It is a later counting-slice feature. Paper order in the box remains whatever the hopper did.
