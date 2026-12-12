"""Linux sampled process memory, including detached descendants via env marker.

Run separately from latency benchmarks: sampling perturbs command execution.
Summed RSS double counts shared pages; samples can miss short-lived peaks.
"""
from __future__ import annotations

import subprocess
import time
import uuid
from pathlib import Path


def sampled_memory(command, artifact, environment):
    marker = ('GRAPHICIAN_BENCH_MARKER=' + uuid.uuid4().hex).encode()
    env = {**environment, 'GRAPHICIAN_BENCH_MARKER': marker.decode().split('=', 1)[1]}
    baseline = {p.name for p in Path('/proc').iterdir() if p.name.isdigit()}
    tracked = set()
    peak_rss = peak_pss = peak_processes = 0
    samples = 0
    with artifact.open('w') as out, artifact.with_suffix('.stderr').open('w') as err:
        process = subprocess.Popen(command, env=env, stdout=out, stderr=err, start_new_session=True)
        started = time.monotonic()
        while True:
            pids = {p.name for p in Path('/proc').iterdir() if p.name.isdigit()}
            for pid in pids - baseline - tracked:
                try:
                    if marker in (Path('/proc') / pid / 'environ').read_bytes().split(b'\0'):
                        tracked.add(pid)
                except (OSError, ProcessLookupError):
                    pass
            rss = pss = alive = 0
            for pid in tracked & pids:
                try:
                    data = (Path('/proc') / pid / 'smaps_rollup').read_text()
                    fields = {line.split(':', 1)[0]: line.split(':', 1)[1].strip().split()[0]
                              for line in data.splitlines()[1:] if ':' in line}
                    rss += int(fields['Rss'])
                    pss += int(fields['Pss'])
                    alive += 1
                except (OSError, KeyError, ProcessLookupError):
                    pass
            samples += 1
            peak_rss = max(peak_rss, rss)
            peak_pss = max(peak_pss, pss)
            peak_processes = max(peak_processes, alive)
            if process.poll() is not None and alive == 0:
                break
            if time.monotonic() - started > 300:
                process.kill()
                raise TimeoutError('memory workload exceeded 300 seconds')
            time.sleep(.01)
        code = process.wait()
    return {'command': command, 'returncode': code, 'peak_sum_rss_mib': peak_rss / 1024,
            'peak_sum_pss_mib': peak_pss / 1024, 'max_processes': peak_processes,
            'samples': samples, 'discovered_processes': len(tracked), 'stdout': str(artifact)}
