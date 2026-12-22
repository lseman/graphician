# Faster native community detection — 2026-12-21

The NativeGraph entry point named `community_detection_leiden_from_native`
contained the Infomap implementation. It initialized long random walks and
optimized map-equation description length rather than running Leiden. On a
17,492-node code graph, its random-walk initializer alone permitted roughly
1.53 billion steps per level. That explains the native call that previously
produced no result for approximately one minute.

Both Leiden entry points now call one shared implementation of the existing
local-move, refinement, and aggregation algorithm. The Python-list entry point
retains its algorithm; NativeGraph now uses that same kernel. Native edge
weights and confidence scores retain their existing semantics. Explicit Infomap
entry points are unchanged.

Equal-gain moves now prefer staying in the current community, then the smaller
community ID among equally beneficial moves. This removes hash-map iteration
order from Leiden's choices. Numeric output labels remain incidental; partition
comparisons normalize community membership.

This is an algorithm-routing correction, so NativeGraph Leiden partitions may
change from the previous erroneous Infomap results. Tests check parity against
the list-based Leiden implementation across options, sparse node IDs, loops,
and disconnected components. A 20,000-node ring runs under a subprocess deadline
to catch reintroduction of the unrelated quadratic initializer.

## Worker transfer

The deadline worker previously reconstructed Python Nodes, Edges, adjacency,
and ID mappings, then converted that graph into a NativeGraph. When the weighted
native API is available, it now constructs the native snapshot directly from the
parent's primitive node IDs, edge kinds, confidence classes, and scores.

The established Python reconstruction path remains available for missing or
older native backends. The subprocess deadline, cleanup, cache invalidation,
and complete-partition checks remain active. A regression test prohibits Python
Graph reconstruction on the native path and checks sparse IDs and inferred and
ambiguous confidence inputs.

## Measurement protocol

`benchmarks/community_speed.py` records the database, native artifact, native
source, worker source, and payload hashes, plus compiler, interpreter, and build
profile information. The local native extension was rebuilt with `maturin
develop --release`: Rust 1.97.1, Cargo release optimization level 3, thin LTO.
Community algorithms run serially; no thread-count increase was used.

The same saved index contains 17,492 nodes and 44,339 edges. Native calls use
fresh processes and warm OS page caches. The native timer excludes snapshot
construction. Five current-native calls are measured; three original-native
calls have two-second computation deadlines after snapshot preparation. Each
worker variant runs five times in alternating order, with the corrected native
extension on both sides, isolating transfer costs. Worker wall time includes
process startup, JSON transfer, native construction, computation, and response
transfer. Linux `VmHWM` measures worker process peak RSS.

The saved original extension is in
`/tmp/graphician-speed-before/graphician_native.abi3.so`; the report pins its
hash. Its source entry point is in the repository's pre-fix HEAD version of
`graphician-native/src/analysis/core.rs`. The old reconstruction worker is kept
as an explicit benchmark baseline under `benchmarks/baselines/`.

Reproduce against the same index and saved native artifact:

```sh
python -m benchmarks.community_speed \
  --database /tmp/graphician-goal-verification.db \
  --baseline-extension /tmp/graphician-speed-before/graphician_native.abi3.so \
  --output /tmp/community-speed.json
```

Without the old artifact, omit `--baseline-extension` to reproduce current-native
and worker-transfer measurements. Changing or rebuilding the input index changes
the workload; compare the recorded hashes and counts. The baseline's timeouts
are censored failures, not completed latencies or an exact speedup ratio.

The earlier timeout report remains historical evidence of the pre-fix behavior.
Full native `perf record` sampling was restricted by this host, so the diagnosis
uses the traced native call, implementation inspection, bounded baseline runs,
and repeated timing/partition checks rather than a claimed CPU flamegraph.

## Results

| Measurement | Before | After |
| --- | ---: | ---: |
| Native Leiden computation | All three calls exceeded 2,000 ms | 150.3 ms median |
| Worker wall time, corrected native code on both sides | 470.8 ms | 218.7 ms |
| Worker peak RSS | 107.3 MiB | 62.7 MiB |

Worker wall time fell by 53.5% and worker peak RSS by
41.6%. Complete normalized partitions matched across all five
native calls and all ten worker runs, with every input node present. No lower
pass limit, truncated graph, or timeout was used for successful samples.

Raw evidence: `benchmarks/results/community-speed-2026-12-21.json`.

These are local measurements on one saved graph, not universal latency or memory
claims. End-to-end tool requests also pay graph loading, snapshot serialization,
bridge scoring, and response costs. The old native results are not preserved
because they executed the wrong algorithm. The worker-only speedup compares the
same corrected computation and complete output on both sides.

## Validation

- 2,484 Python tests passed (`pytest -q --no-cov`).
- 39 Rust tests passed (`cargo test --no-default-features`). The local Python
  library directory was supplied in `LD_LIBRARY_PATH` for the Rust test binary.
- Targeted Ruff, mypy, Rust formatting, and `git diff --check` passed.
- The measured native artifact, Rust source, and worker source hashes match the
  final installed artifact and implementation.

The local native extension was rebuilt and installed in the project environment.
Existing uncommitted changes were preserved; nothing was committed or pushed.
