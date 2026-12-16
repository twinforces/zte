"""2- or 3-bin random riffle. Final order is the printed IDs."""

from __future__ import annotations

from collator_shuffle import (
    adjacent_preserved,
    apply_to_ids,
    cut,
    deal_random_bins,
    restack,
    rising_sequences,
    shuffle_stack,
)


def test_identity_has_one_rising_sequence() -> None:
    assert rising_sequences(list(range(100))) == 1


def test_reverse_has_n_rising_sequences() -> None:
    n = 100
    assert rising_sequences(list(range(n - 1, -1, -1))) == n


def test_deal_preserves_order_inside_a_pile() -> None:
    piles = deal_random_bins([0, 1, 2, 3, 4], 2, [0, 1, 0, 1, 0])
    assert piles == [[0, 2, 4], [1, 3]]
    assert restack(piles, [0, 1]) == [0, 2, 4, 1, 3]


def test_cut_moves_top_packet_to_bottom() -> None:
    assert cut([0, 1, 2, 3, 4], 2) == [2, 3, 4, 0, 1]


def test_seed_is_reproducible() -> None:
    a = shuffle_stack(100, 6, bins=2, seed=7)
    b = shuffle_stack(100, 6, bins=2, seed=7)
    assert a.order == b.order
    assert a.rising_after_pass == b.rising_after_pass


def test_six_passes_reach_random_rising_sequences() -> None:
    scores = [shuffle_stack(100, 6, bins=2, seed=s).rising_sequences for s in range(40)]
    mean = sum(scores) / len(scores)
    assert 45 <= mean <= 56


def test_one_pass_is_still_structured() -> None:
    scores = [shuffle_stack(100, 1, bins=2, seed=s).rising_sequences for s in range(40)]
    mean = sum(scores) / len(scores)
    assert mean < 35


def test_three_bins_also_mix() -> None:
    scores = [shuffle_stack(100, 6, bins=3, seed=s).rising_sequences for s in range(20)]
    mean = sum(scores) / len(scores)
    assert 45 <= mean <= 56


def test_apply_to_ids_follows_permutation() -> None:
    ids = ["a", "b", "c"]
    assert apply_to_ids(ids, (2, 0, 1)) == ["c", "a", "b"]


def test_identity_keeps_all_adjacent_pairs() -> None:
    assert adjacent_preserved(list(range(10))) == 9
