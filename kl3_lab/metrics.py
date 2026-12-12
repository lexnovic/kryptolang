"""Discrete measurements on equally weighted rows of the KL3 experiment."""

from collections import Counter
from collections.abc import Hashable, Iterable
from math import fsum, log2


def _counts(labels, observations):
    """Build the contingency table and its margins, consuming each input once."""
    joint = Counter(zip(labels, observations, strict=True))
    rows, columns = Counter(), Counter()
    for (label, observation), count in joint.items():
        rows[label] += count
        columns[observation] += count
    return joint, rows, columns


def mutual_information(labels: Iterable[Hashable], observations: Iterable[Hashable]) -> float:
    """Return empirical I(label, observation) in bits for a nonempty sample."""
    joint, rows, columns = _counts(labels, observations)
    n = joint.total()
    if not n:
        raise ValueError("Mutual information requires at least one observation.")
    return fsum(
        count * log2(count * n / (rows[label] * columns[observation]))
        for (label, observation), count in joint.items()
    ) / n


def _pairs(counts):
    """Count unordered pairs of different rows within each group."""
    return sum(n * (n - 1) // 2 for n in counts.values())


def relation_counts(
    labels: Iterable[Hashable], observations: Iterable[Hashable]
) -> tuple[int, int, int]:
    """Return TP, FP, FN when equal observations predict equal labels in a pair."""
    joint, rows, columns = _counts(labels, observations)
    tp = _pairs(joint)
    return tp, _pairs(columns) - tp, _pairs(rows) - tp


def distinguishable_pairs(
    source_lengths: Iterable[Hashable], packet_lengths: Iterable[Hashable]
) -> tuple[int, int]:
    """Among equal-source-length pairs, return how many differ in packet size and the total."""
    same, _, different = relation_counts(source_lengths, packet_lengths)
    return different, same + different
