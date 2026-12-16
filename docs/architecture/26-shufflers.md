# 26 — Shufflers (hands at the ADF, lab feeder, virtual at count)

## Why they were "missing"

The capture shuffler is **physical**. Software does not spin a precinct hopper. Dual-control hands, observers, maybe a recorded video. After the shuffle, neither operators nor scanner firmware should predict which sheet is next. That is why test ballots and canaries are indistinguishable in band.

Record that a shuffle happened (observer report, EEL, two keys on a `RecordShuffle` command if we want). Do not pretend the ADF is a random source.

## Physical (capture)

- Lives in the precinct, on the way into the cameras. [08-capture.md](08-capture.md)
- Mixes ordinary, canary, and injected test paper.
- Outside the software trust boundary. [01-system-context.md](01-system-context.md)
- A person can riffle the stack and load the AirScan ADF. That is still a valid production path.
- Preferred lab / precinct mixer when a **multi-bin mechanical collator** (or equivalent multi-pile dealing) is available: **prime-step shuffle**, default **5 passes**. Software does not drive the collator. Observers watch piles and cuts.

### Mechanical collator + prime-step (default 5 passes)

Purpose: mix ~100 letter sheets so scan order is not time-of-day. Not a cryptographic shuffle. Randomness is the chosen primes plus human cuts.

One pass:

1. Jog the stack so the edges line up.
2. Choose a random prime \(p\) from the usable set (primes \(2 \le p \le \min(N, 40)\)).
3. Deal the current stack into \(p\) piles round-robin (first sheet → pile 0, second → pile 1, \(i \bmod p\)).
4. Restack so **pile 0 is the top packet**, then pile 1, …, pile \(p-1\) on the bottom. If the collator dumps the last bin first, reverse the bin order so the paper matches this. (Last-bin-on-top is the same interleave flipped; the mixing table below is pile-0-on-top.)
5. Cut once (top packet to the bottom), as with a deck of cards.

Repeat with a freshly chosen prime. Default **5 passes**. Four is acceptable if speed matters; six or more adds little on rising-sequence statistics.

Simulation (N = 100, one random cut per pass, rising sequences; random expectation ≈ 50.5):

| Passes | Typical rising sequences |
|---|---|
| 1 | ~14 (still structured) |
| 2 | ~47 |
| 3 | ~52 |
| 4 | ~50 |
| 5–6 | ~50, variance dropping |
| 8+ | indistinguishable from random on this metric |

Caveats: feed reliability is stock-dependent; pre-jog and test a few sheets. The procedure is observable. Record the primes and cut points (observer notes, later `RecordShuffle`) so anyone can replay the physical steps. Lab PNG hopper stays Fisher–Yates; this procedure is paper.

Simulator / operator log: `python3 scripts/collator_shuffle.py --n 100 --passes 5 --seed 1`. Implementation: `services/capture/collator_shuffle.py`.

## Lab feeder (tests and laptop demos)

`LabHopperImagingDriver` (`services/capture/hopper.py`) permutes a list of PNG pages with SHA-256 Fisher–Yates (`seed:i`) and then `emit_image` pops them as `ZTE.ImageCapture`. CQRS: `LoadLabHopper`, `ShuffleLabHopper`, `ScanNext` with `source=lab`.

Why: there is no motor in this repo, and a laptop still needs to exercise capture without claiming the software shuffled live paper. Same seed, same order. The seed is a test knob, not a precinct secret.

The lab feeder **does not** replace hands at the ADF. It **does not** permute committed images for counters.

## Virtual (counting)

When we implement counters, **then** we shuffle in software: a **virtual shuffler** permutes the committed image set (or the `WireBallot` list) before each `CounterDriver` sees it.

Why: scan order is a side channel (time of day, batch, "first after lunch," inject cadence). A counter that special-cases position is cheating. A public permutation (beacon seed, or a seed per counter attested on the bulletin board) makes position uninformative. Each independent counter should get a permutation; they must still agree on **totals**, not on input order.

Virtual shuffle does **not** replace the physical hopper. Paper order in the box remains whatever hands did.
