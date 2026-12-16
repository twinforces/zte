# 26 — Shufflers (hands at the ADF, lab feeder, virtual at count)

## Why they were "missing"

The capture shuffler is **physical**. Software does not spin a precinct hopper. Dual-control hands, observers, maybe a recorded video. After the shuffle, neither operators nor scanner firmware should predict which sheet is next. That is why test ballots and canaries are indistinguishable in band.

Record that a shuffle happened (observer report, EEL, two keys on a `RecordShuffle` command if we want). Do not pretend the ADF is a random source.

## Physical (capture)

- Lives in the precinct, on the way into the cameras. [08-capture.md](08-capture.md)
- Mixes ordinary, canary, and injected test paper.
- Outside the software trust boundary. [01-system-context.md](01-system-context.md)
- A person can riffle the stack and load the AirScan ADF. That is still a valid production path.
- Preferred mixer when a **2- or 3-bin collator** (commercial units are 6–12 bins; we only use two or three) is available: **random riffle**, default **6 passes**. Each sheet goes to a randomly chosen bin. Software does not drive the collator. Final order is the printed sheet `U`s. No log of bin choices or cuts.

### Mechanical collator + random 2–3 bin riffle (default 6 passes)

Purpose: mix ~100 letter sheets so scan order is not time-of-day. Not a cryptographic shuffle. Randomness is per-sheet bin assignment (equal probability) plus optional human cuts. Replaces the earlier prime-step recipe: IRL collators do not have 37 bins.

One pass:

1. Jog the stack so the edges line up.
2. Deal into **2 or 3** piles, assigning each successive sheet to a **random** pile (or the machine's random routing if it has that).
3. Restack the piles. Pile order may be randomized or whatever is convenient.
4. Cut once or twice by hand if you want.

Repeat. Default **6 passes** (5–7 is the operating range). Three bins mix at least as fast as two. A random 2-pile riffle is the classic card-shuffle model; 7–8 perfect riffles mix a 52-card deck; extra bin randomness plus cuts make 6 enough for N≈100.

Do **not** keep an operator log of bins or cut points. After the last pass, read the IDs already on the paper. That is the permutation.

Caveats: feed reliability is stock-dependent; pre-jog and test a few sheets. Observers can watch the dealing. Lab PNG hopper stays Fisher–Yates; this procedure is paper. Prime-step round-robin is withdrawn.

Simulator (mixing check only): `python3 scripts/collator_shuffle.py --n 100 --passes 6 --bins 2`. Implementation: `services/capture/collator_shuffle.py`.

## Lab feeder (tests and laptop demos)

`LabHopperImagingDriver` (`services/capture/hopper.py`) permutes a list of PNG pages with SHA-256 Fisher–Yates (`seed:i`) and then `emit_image` pops them as `ZTE.ImageCapture`. CQRS: `LoadLabHopper`, `ShuffleLabHopper`, `ScanNext` with `source=lab`.

Why: there is no motor in this repo, and a laptop still needs to exercise capture without claiming the software shuffled live paper. Same seed, same order. The seed is a test knob, not a precinct secret.

The lab feeder **does not** replace hands at the ADF. It **does not** permute committed images for counters.

## Virtual (counting)

When we implement counters, **then** we shuffle in software: a **virtual shuffler** permutes the committed image set (or the `WireBallot` list) before each `CounterDriver` sees it.

Why: scan order is a side channel (time of day, batch, "first after lunch," inject cadence). A counter that special-cases position is cheating. A public permutation (beacon seed, or a seed per counter attested on the bulletin board) makes position uninformative. Each independent counter should get a permutation; they must still agree on **totals**, not on input order.

Virtual shuffle does **not** replace the physical hopper. Paper order in the box remains whatever hands did.
