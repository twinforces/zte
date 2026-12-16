"""6–12 bin collator; k drawn from 2..bins. Final order is printed IDs."""

from __future__ import annotations

import pytest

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
    piles = deal_random_bins([0, 1, 2, 3, 4], 6, [0, 1, 0, 1, 0])
    assert piles[0] == [0, 2, 4]
    assert piles[1] == [1, 3]
    assert restack(piles, [0, 1, 2, 3, 4, 5])[:5] == [0, 2, 4, 1, 3]


def test_cut_moves_top_packet_to_bottom() -> None:
    assert cut([0, 1, 2, 3, 4], 2) == [2, 3, 4, 0, 1]


def test_seed_is_reproducible_including_k() -> None:
    a = shuffle_stack(100, bins=10, seed=7)
    b = shuffle_stack(100, bins=10, seed=7)
    assert a.order == b.order
    assert a.passes == b.passes
    assert 2 <= a.passes <= 10


def test_k_is_in_2_through_bins() -> None:
    seen = {shuffle_stack(100, bins=6, seed=s).passes for s in range(80)}
    assert seen <= set(range(2, 7))
    assert len(seen) >= 3


def test_default_ten_bins_mixes() -> None:
    scores = [shuffle_stack(100, bins=10, seed=s).rising_sequences for s in range(40)]
    mean = sum(scores) / len(scores)
    assert 45 <= mean <= 55


def test_six_bin_machine_still_near_random() -> None:
    scores = [shuffle_stack(100, bins=6, seed=s).rising_sequences for s in range(40)]
    mean = sum(scores) / len(scores)
    assert 42 <= mean <= 55


def test_rejects_bin_counts_we_do_not_have() -> None:
    with pytest.raises(ValueError):
        shuffle_stack(100, bins=5)
    with pytest.raises(ValueError):
        shuffle_stack(100, bins=13)


def test_apply_to_ids_follows_permutation() -> None:
    ids = ["a", "b", "c"]
    assert apply_to_ids(ids, (2, 0, 1)) == ["c", "a", "b"]


def test_identity_keeps_all_adjacent_pairs() -> None:
    assert adjacent_preserved(list(range(10))) == 9
