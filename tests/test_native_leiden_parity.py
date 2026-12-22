"""NativeGraph's Leiden entry point must use the same kernel as list-based Leiden."""
from __future__ import annotations

import pytest

from graphician._extract import graphician_native as native

pytestmark = pytest.mark.skipif(not True, reason='native extension unavailable')


def partition(labels):
    return {frozenset(str(node) for node, label in labels.items() if label == group)
            for group in labels.values()}


def graph_data():
    # Sparse IDs, disconnected components, a loop, and multiple edge kinds.
    ids = [4, 9, 17, 31, 48, 67, 99]
    edges = [(a, b, 'calls', 'extracted') for group in (ids[:3], ids[3:6])
             for a in group for b in group if a != b]
    edges += [(17, 31, 'imports', 'extracted'), (4, 4, 'defines', 'extracted')]
    return ids, edges


@pytest.mark.parametrize('options', [
    {'max_passes': 0, 'max_levels': 1},
    {'max_levels': 0},
    {'resolution': .5, 'max_passes': 5, 'max_levels': 3},
    {'resolution': 2, 'well_connectedness': 0, 'max_passes': 5},
    {},
])
def test_native_leiden_matches_list_entrypoint(options):
    ids, edges = graph_data()
    snapshot = native.NativeGraph(ids, edges)
    opts = native.CommunityOptions(**options)
    expected = native.community_detection_leiden([str(n) for n in ids],
        [(str(a), str(b), kind, confidence) for a, b, kind, confidence in edges], opts)
    observed = native.community_detection_leiden_from_native(snapshot, opts)
    assert set(observed) == set(ids)
    assert partition(observed) == partition(expected)


def test_native_leiden_keeps_disconnected_cliques_separate():
    ids = [2, 5, 11, 19, 23, 41]
    edges = [(a, b, 'calls', 'extracted') for group in (ids[:3], ids[3:])
             for a in group for b in group if a != b]
    labels = native.community_detection_leiden_from_native(native.NativeGraph(ids, edges), None)
    assert partition(labels) == {frozenset(map(str, ids[:3])), frozenset(map(str, ids[3:]))}


def test_sparse_large_native_leiden_completes_in_bounded_subprocess():
    import subprocess
    import sys

    # A subprocess deadline catches reintroduction of the unrelated quadratic
    # Infomap initializer without leaving a stuck native call in the test runner.
    program = '''from graphician._extract import graphician_native as native
ids = list(range(20000))
edges = [(i, (i+1) % len(ids), 'calls', 'extracted') for i in ids]
labels = native.community_detection_leiden_from_native(native.NativeGraph(ids, edges), None)
assert set(labels) == set(ids)
'''
    subprocess.run([sys.executable, '-c', program], check=True, capture_output=True, timeout=5)


def test_equal_gain_partitions_are_repeatable_across_entrypoints():
    ids = list(range(80))
    edges = [(i, (i+1) % len(ids), 'calls', 'extracted') for i in ids]
    snapshot = native.NativeGraph(ids, edges)
    expected = partition(native.community_detection_leiden_from_native(snapshot, None))
    for _ in range(8):
        assert partition(native.community_detection_leiden_from_native(snapshot, None)) == expected
        assert partition(native.community_detection_leiden([str(n) for n in ids],
            [(str(a), str(b), kind, confidence) for a, b, kind, confidence in edges], None)) == expected
