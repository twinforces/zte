"""Prime-step collator shuffle is a physical procedure with a checkable log."""

from __future__ import annotations

from collator_shuffle import (
    cut,
    deal_round_robin,
    rising_sequences,
    shuffle_stack,
    usable_primes,
)


def test_identity_has_one_rising_sequence() -> None:
    assert rising_sequences(list(range(100))) == 1


def test_reverse_has_n_rising_sequences() -> None:
    n = 100
    assert rising_sequences(list(range(n - 1, -1, -1))) == n


def test_deal_pile_zero_on_top() -> None:
    # Top is 0. Three piles: 0,3 / 1,4 / 2 restack pile 0 on top → 0,3 | 1,4 | 2
    assert deal_round_robin([0, 1, 2, 3, 4], 3) == [0, 3, 1, 4, 2]


def test_cut_moves_top_packet_to_bottom() -> None:
    assert cut([0, 1, 2, 3, 4], 2) == [2, 3, 4, 0, 1]


def test_seed_is_reproducible() -> None:
    a = shuffle_stack(100, 5, seed=7)
    b = shuffle_stack(100, 5, seed=7)
    assert a.order == b.order
    assert [p.prime for p in a.pass_logs] == [p.prime for p in b.pass_logs]
    assert [p.cut for p in a.pass_logs] == [p.cut for p in b.pass_logs]


def test_five_passes_reaches_random_rising_sequences() -> None:
    scores = [shuffle_stack(100, 5, seed=s).rising_sequences for s in range(40)]
    mean = sum(scores) / len(scores)
    assert 45 <= mean <= 56
    assert min(scores) >= 30


def test_one_pass_is_still_structured() -> None:
    scores = [shuffle_stack(100, 1, seed=s).rising_sequences for s in range(40)]
    mean = sum(scores) / len(scores)
    assert 8 <= mean <= 22


def test_usable_primes_skip_bigger_than_n() -> None:
    assert usable_primes(10, 40) == (2, 3, 5, 7)
