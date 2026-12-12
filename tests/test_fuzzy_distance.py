"""Compare optimized edit distances with an independent scalar DP oracle."""

import random
from itertools import product

from graphician.analysis.search.fuzzy import _levenshtein


def scalar_distance(a, b):
    row = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        previous, row = row, [i]
        for j, cb in enumerate(b, 1):
            row.append(min(previous[j] + 1, row[-1] + 1, previous[j - 1] + (ca != cb)))
    return row[-1]


def test_exhaustive_short_distances():
    strings = ["".join(chars) for n in range(5) for chars in product("abé", repeat=n)]
    for a in strings:
        for b in strings:
            assert _levenshtein(a, b) == scalar_distance(a, b)


def test_unicode_and_integer_word_boundaries():
    rng = random.Random(1827)
    alphabet = "abc_ é中😀\x00"
    for length in (1, 31, 32, 63, 64, 65, 127, 128, 129, 256):
        for _ in range(10):
            a = "".join(rng.choices(alphabet, k=length))
            b = "".join(rng.choices(alphabet, k=length + rng.randrange(-1, 10)))
            expected = scalar_distance(a, b)
            assert _levenshtein(a, b) == expected
            assert _levenshtein(b, a) == expected
            assert _levenshtein(a, a) == 0
