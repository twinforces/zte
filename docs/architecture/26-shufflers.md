# 26 — Shufflers (hands at the ADF, lab feeder, virtual at count)

## Why they were "missing"

The capture shuffler is **physical**. Software does not spin a precinct hopper. Dual-control hands, observers, maybe a recorded video. After the shuffle, neither operators nor scanner firmware should predict which sheet is next. That is why test ballots and canaries are indistinguishable in band.

Record that a shuffle happened (observer report, EEL, two keys on a `RecordShuffle` command if we want). Do not pretend the ADF is a random source.

## Physical (capture)

- Lives in the precinct, on the way into the cameras. [08-capture.md](08-capture.md)
- Mixes ordinary, canary, and injected test paper.
- Outside the software trust boundary. [01-system-context.md](01-system-context.md)
- A person can riffle the stack and load the AirScan ADF. That is still a valid production path.
- Preferred mixer: a **6–12 bin commercial collator**. Draw \(k\) uniformly from \(2..n\) (\(n\) = bin count), then \(k\) random riffles into those \(n\) bins. Software does not drive the collator. Final order is the printed sheet `U`s. No log of bin choices, cuts, or \(k\).

### Mechanical collator + variable-count random riffle

Purpose: mix ~100 letter sheets so scan order is not time-of-day. Not a cryptographic shuffle. IRL machines are 6–12 bins. Replaces prime-step (no 37-bin collator) and the 2–3 bin fixed-pass recipe (we use every tray the box has; pass count is itself random).

Let \(n\) be the bin count (\(6 \le n \le 12\)).

1. Jog the stack so the edges line up.
2. Draw \(k\) uniformly from \(2\) to \(n\).
3. Do exactly \(k\) passes. Each pass: assign every sheet to a random bin (equal probability among \(n\)), restack (bin order fixed or shuffled), optional hand cut.
4. Read the IDs already on the paper. That is the permutation. No process log.

Simulation (N = 100, random restack, one cut per pass, 150 trials; random rising sequences ≈ 50):

| Bins \(n\) | \(k\) | Mean RS | Std | Range |
|---|---|---|---|---|
| 6 | 2–6 | 47.3 | 7.1 | 28–56 |
| 8 | 2–8 | 49.1 | 4.9 | 34–57 |
| 10 | 2–10 | 49.4 | 4.0 | 39–58 |
| 12 | 2–12 | 49.9 | 3.5 | 38–58 |

Takeaway: even 6 bins with \(k\) only up to 6 lands near random; more bins tighten variance. Occasional small \(k\) is offset by random routing and cuts. Exact pass count stays unpredictable inside the hardware you can buy.

**IRL mixing depth (2026-12-17):** we riffle by hand (deal into piles, restack), about **five cycles**. That mixes like five cycles of prime-step from ~100 piles. There is still no 100-bin machine. Five is observed saturation, not a logged \(k\).

The cheap **Martin Yale CL6** is not that mixer. You load six bins and **pull a lever**; it takes the **top sheet from each bin** and makes a 6-sheet set. Manual, no motor, ~$120–$220. Useful as six trays if we ignore the lever. The riffle does not need the machine.

**Automatic** friction collators (MBM FC-10, Duplo DFC-100 class) are **high four figures** new (~$7k–$10k); used often ~$6k. Optional. Software does not drive the motor.

Caveats: feed reliability is stock-dependent; pre-jog and test a few sheets. Observers can watch the dealing. Lab PNG hopper stays Fisher–Yates. Default simulator \(n=10\).

Simulator (mixing check only): `python3 scripts/collator_shuffle.py --bins 10 --sheets 100`. Implementation: `services/capture/collator_shuffle.py`.

## Lab feeder (tests and laptop demos)

`LabHopperImagingDriver` (`services/capture/hopper.py`) permutes a list of PNG pages with SHA-256 Fisher–Yates (`seed:i`) and then `emit_image` pops them as `ZTE.ImageCapture`. CQRS: `LoadLabHopper`, `ShuffleLabHopper`, `ScanNext` with `source=lab`.

Why: there is no motor in this repo, and a laptop still needs to exercise capture without claiming the software shuffled live paper. Same seed, same order. The seed is a test knob, not a precinct secret.

The lab feeder **does not** replace hands at the ADF. It **does not** permute committed images for counters.

## Virtual (counting)

When we implement counters, **then** we shuffle in software: a **virtual shuffler** permutes the committed image set (or the `WireBallot` list) before each `CounterDriver` sees it.

Why: scan order is a side channel (time of day, batch, "first after lunch," inject cadence). A counter that special-cases position is cheating. A public permutation (beacon seed, or a seed per counter attested on the bulletin board) makes position uninformative. Each independent counter should get a permutation; they must still agree on **totals**, not on input order.

**Slice:** `services/counting/virtual_shuffle.py`. Fisher–Yates with `SHA-256(zte-count:{seed}:{i})` so a lab-hopper seed cannot collide. Record `ZTE.VirtualShuffle` (seed + order + `order_sha256`). Same seed, same order. Three counters, three seeds. NIST hashes still agree because CVR rows sort by sheet `U`. HTTP: `POST /commands/RecordVirtualShuffle`. Bulletin `_id` is `virtual-shuffle:{image_set_id}:{counter_id}`. `pytest tests/harness/test_virtual_shuffle.py tests/harness/test_counting_http.py tests/harness/test_bulletin_board.py`.

Virtual shuffle does **not** replace the physical hopper. Paper order in the box remains whatever hands did.
