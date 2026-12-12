from itertools import combinations
import unittest

from kl3_lab.metrics import distinguishable_pairs, mutual_information, relation_counts


class MetricsTests(unittest.TestCase):
    def test_information_in_bits(self):
        """A balanced bit can be hidden, fully visible or visible on half the rows."""
        labels = "aabb"
        self.assertEqual(mutual_information(labels, "xyxy"), 0.0)
        self.assertEqual(mutual_information(labels, "xxyy"), 1.0)
        self.assertAlmostEqual(mutual_information(iter(labels), iter("x?y?")), 0.5)

    def test_counts_match_explicit_pairs(self):
        """Every unordered pair contributes once, including pairs of duplicate rows."""
        source = [4, 4, 4, 4, 5, 5, 6]
        packet = [50, 50, 52, 52, 50, 53, 50]
        tp = fp = fn = 0
        for i, j in combinations(range(len(source)), 2):
            same_source = source[i] == source[j]
            same_packet = packet[i] == packet[j]
            tp += same_source and same_packet
            fp += not same_source and same_packet
            fn += same_source and not same_packet
        self.assertEqual(relation_counts(iter(source), iter(packet)), (tp, fp, fn))
        self.assertEqual(distinguishable_pairs(source, packet), (fn, tp + fn))

    def test_small_samples(self):
        """Empty and singleton samples have no pairs."""
        for values in ([], [1]):
            self.assertEqual(relation_counts(values, values), (0, 0, 0))
            self.assertEqual(distinguishable_pairs(values, values), (0, 0))
        self.assertEqual(mutual_information([1], [1]), 0.0)
        with self.assertRaises(ValueError):
            mutual_information([], [])

    def test_unmatched_rows_raise(self):
        """Length mismatches must never silently discard rows from either column."""
        for metric in (mutual_information, distinguishable_pairs, relation_counts):
            with self.subTest(metric=metric.__name__):
                with self.assertRaises(ValueError):
                    metric([1], [1, 2])
                with self.assertRaises(ValueError):
                    metric([1, 2], [1])


if __name__ == "__main__":
    unittest.main()
