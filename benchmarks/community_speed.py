"""Measure corrected native Leiden and primitive worker transfer on a fixed index.

Baseline timeouts are censored failures, not completed timing samples. Provide
--baseline-extension to compare the saved pre-fix native artifact. Worker transfer
comparisons use the corrected native artifact on both sides.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import statistics
import subprocess
import sys
import time
from pathlib import Path

from graphician._extract import graphician_native as native
from graphician.persistence.store import GraphStore

ROOT = Path(__file__).resolve().parents[1]
NATIVE_RUNNER = '''import hashlib,importlib.util,json,sys,time
spec=importlib.util.spec_from_file_location('graphician_native',sys.argv[1])
native=importlib.util.module_from_spec(spec); spec.loader.exec_module(native)
payload=json.load(sys.stdin)
if sys.argv[2] == 'baseline':
    snapshot=native.NativeGraph(payload['nodes'], [tuple(e[:4]) for e in payload['edges']], [e[4] for e in payload['edges']])
else:
    snapshot=native.NativeGraph(payload['nodes'], list(map(tuple, payload['edges'])))
print(json.dumps({'event':'ready'}),flush=True)
started=time.perf_counter()
labels=native.community_detection_leiden_from_native(snapshot,native.CommunityOptions(**payload['options']))
elapsed=(time.perf_counter()-started)*1000
groups={}
for node,label in labels.items(): groups.setdefault(label,[]).append(node)
partition=sorted(sorted(nodes) for nodes in groups.values())
partition_sha256=hashlib.sha256(json.dumps(partition).encode()).hexdigest()
print(json.dumps({'event':'complete','compute_ms':elapsed,'nodes':len(labels),
                 'all_nodes_present':set(labels)==set(payload['nodes']), 'communities':len(set(labels.values())), 'partition_sha256':partition_sha256}),flush=True)
'''
WORKER_RUNNER = '''import importlib.util,json,sys
spec=importlib.util.spec_from_file_location('graphician.analysis.communities.speed_worker',sys.argv[1])
worker=importlib.util.module_from_spec(spec); spec.loader.exec_module(worker); worker.main()
status=open('/proc/self/status').read()
print(json.dumps({'peak_rss_kib':int(next(line.split()[1] for line in status.splitlines() if line.startswith('VmHWM:')))}),file=sys.stderr)
'''


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run_native(extension, payload, timeout, variant="current"):
    process = subprocess.Popen([sys.executable, '-c', NATIVE_RUNNER, str(extension), variant],
        stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    try:
        process.stdin.write(payload)
        process.stdin.close()
        process.stdin = None
        # Snapshot preparation is small and separate from the measured native call.
        ready = process.stdout.readline()
        if not ready or json.loads(ready).get('event') != 'ready':
            raise RuntimeError('Native runner failed to initialize: ' + process.stderr.read())
        started = time.perf_counter()
        try:
            output, error = process.communicate(timeout=timeout)
        except subprocess.TimeoutExpired:
            process.kill()
            process.communicate()
            return {'status': 'timeout', 'compute_lower_bound_ms': timeout*1000}
        if process.returncode:
            return {'status': 'error', 'stderr': error}
        return {'status': 'complete', 'wall_after_ready_ms': (time.perf_counter()-started)*1000,
                **json.loads(output)}
    finally:
        if process.poll() is None:
            process.kill()
            process.communicate()


def run_worker(path, payload, expected):
    started = time.perf_counter()
    process = subprocess.run([sys.executable, '-c', WORKER_RUNNER, str(path)],
        input=payload, capture_output=True, text=True, timeout=10, check=True,
        env={**os.environ, 'PYTHONPATH': str(ROOT / 'src')})
    labels = dict(json.loads(process.stdout))
    assert set(labels) == expected
    elapsed = (time.perf_counter()-started)*1000
    groups = {}
    for node, label in labels.items():
        groups.setdefault(label, []).append(node)
    partition = sorted(sorted(nodes) for nodes in groups.values())
    return {'wall_ms': elapsed, 'all_nodes_present': True,
            'partition_sha256': hashlib.sha256(json.dumps(partition).encode()).hexdigest(),
            'communities': len(set(labels.values())), **json.loads(process.stderr)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--database', type=Path, required=True)
    parser.add_argument('--baseline-extension', type=Path)
    parser.add_argument('--repeats', type=int, default=5)
    parser.add_argument('--baseline-timeout', type=float, default=2)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    with GraphStore(args.database) as store:
        graph = store.load_graph()
    payload = {'nodes': [n.value for n, _ in graph.nodes()], 'options': {},
               'edges': [(a.value, b.value, edge.kind.value, edge.confidence.value, edge.score())
                         for _, a, b, edge in graph.edges()]}
    encoded = json.dumps(payload)
    baseline_worker = ROOT / 'benchmarks/baselines/community_worker_2026_12_21.py'
    current_worker = ROOT / 'src/graphician/analysis/communities/worker.py'
    report = {'database': str(args.database), 'database_sha256': digest(args.database),
              'nodes': graph.node_count(), 'edges': graph.edge_count(),
              'python': sys.version, 'platform': platform.platform(), 'logical_cpus': os.cpu_count(),
              'rustc': subprocess.check_output(['rustc', '--version'], text=True).strip(),
              'build_profile': 'release, opt-level=3, lto=thin (Cargo.toml)',
              'algorithm_threads': 1, 'payload_sha256': hashlib.sha256(encoded.encode()).hexdigest(),
              'native_sha256': digest(Path(native.__file__)),
              'baseline_worker_sha256': digest(baseline_worker), 'worker_sha256': digest(current_worker),
              'native_source_sha256': digest(ROOT / 'graphician-native/src/analysis/core.rs'),
              'native_current': [], 'native_baseline': [], 'workers': [],
              'limitations': ['The baseline native Leiden entry point actually ran Infomap; corrected partitions may differ',
                              'Worker comparisons isolate transfer overhead using corrected native code on both sides',
                              'Warm page caches, fresh processes; worker RSS is Linux process high water',
                              'Timeout lower bounds are not completed latencies or exact speedup ratios']}
    if args.baseline_extension:
        report['baseline_native_sha256'] = digest(args.baseline_extension)
    for iteration in range(args.repeats):
        report['native_current'].append(run_native(Path(native.__file__), encoded, 5))
        if args.baseline_extension and iteration < 3:
            report['native_baseline'].append(run_native(args.baseline_extension, encoded, args.baseline_timeout, "baseline"))
        for variant in (('baseline', 'current') if iteration % 2 == 0 else ('current', 'baseline')):
            row = run_worker(baseline_worker if variant == 'baseline' else current_worker,
                             encoded, set(payload['nodes']))
            report['workers'].append({'iteration': iteration, 'variant': variant, **row})
    partitions = {row['partition_sha256'] for row in report['native_current'] + report['workers']}
    report['complete_partition_equivalence'] = len(partitions) == 1
    if len(partitions) != 1:
        raise RuntimeError('Native and worker partitions differ')
    report['medians'] = {'native_ms': statistics.median(
        row['compute_ms'] for row in report['native_current'] if row['status'] == 'complete')}
    for variant in ('baseline', 'current'):
        rows = [r for r in report['workers'] if r['variant'] == variant]
        report['medians'][variant+'_worker_ms'] = statistics.median(r['wall_ms'] for r in rows)
        report['medians'][variant+'_worker_rss_kib'] = statistics.median(r['peak_rss_kib'] for r in rows)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2)+'\n')
    print(json.dumps(report['medians']))


if __name__ == '__main__':
    main()
