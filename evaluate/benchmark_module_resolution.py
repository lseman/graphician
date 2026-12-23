"""Compare exact module lookup with indexed versus scanned file candidates.

Run from the repository environment. Each sample constructs a fresh resolver,
then resolves one unique imported function per file. Lookup timing excludes
fixture and index construction; construction is reported separately. Samples
alternate order and check every resolved target. This is a synthetic scaling
benchmark, not an end-to-end extraction benchmark.
"""

import argparse
import json
import platform
import statistics
import time
import tracemalloc
from collections import Counter
from pathlib import Path

from graphician.core import Graph, Node, NodeKind
from graphician.extraction.import_resolution import ImportVisibility, ModuleResolver
from graphician.extraction.module_paths import ModulePathIndex, module_matches_source


class ScanModulePathIndex(ModulePathIndex):
    def __init__(self, paths):
        self.paths = list(paths)

    def candidates(self, module, caller):
        return [path for path in self.paths if module_matches_source(module, caller, path, exact=True)]


def benchmark(size, repetitions, language):
    graph = Graph()
    by_name = {}
    paths = []
    extension = "py" if language == "python" else "js"
    for index in range(size):
        path = f"src/pkg/m{index}.{extension}"
        paths.append(path)
        graph.add_node(Node.new(NodeKind.FILE, "file::" + path).with_source(path, 1, 1))
        node = Node.new(NodeKind.FUNCTION, f"file::{path}::f{index}").with_source(path, 1, 1)
        if extension == "js":
            node = node.with_property("exported_names", [f"f{index}"])
        by_name[f"f{index}"] = [graph.add_node(node)]
    samples = {"scan": [], "indexed": []}
    construction = []
    for repetition in range(repetitions):
        for strategy in (["scan", "indexed"] if repetition % 2 == 0 else ["indexed", "scan"]):
            started = time.perf_counter()
            resolver = ModuleResolver(ImportVisibility(graph, {}), by_name)
            construction.append(time.perf_counter() - started)
            if strategy == "scan":
                resolver.path_index = ScanModulePathIndex(paths)
            started = time.perf_counter()
            for index in range(size):
                module = f"pkg.m{index}" if extension == "py" else f"./src/pkg/m{index}.js"
                result = resolver.resolve(f"main.{extension}", module, f"f{index}")
                assert result == by_name[f"f{index}"], (strategy, index, result)
            samples[strategy].append(time.perf_counter() - started)
    tracemalloc.start()
    index_memory = ModulePathIndex(paths)
    current_bytes, peak_bytes = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    assert len(index_memory.order) == size
    median = {name: statistics.median(values) for name, values in samples.items()}
    return {"language": language, "files": size, "unique_queries": size,
            "repetitions": repetitions, "lookup_seconds": samples,
            "median_lookup_seconds": median,
            "median_speedup": median["scan"] / median["indexed"],
            "median_resolver_construction_seconds": statistics.median(construction),
            "index_allocated_bytes": current_bytes, "index_peak_allocated_bytes": peak_bytes,
            "all_targets_verified": True}


def benchmark_build(root, repetitions):
    from graphician.extraction import import_resolution
    from graphician.extraction.languages import LanguageRegistry
    from graphician.extraction.pipeline import ExtractionPipeline

    def topology(graph):
        return ({(node.qualified_name, node.kind.value, node.source_uri) for _, node in graph.nodes()},
                Counter((graph.node(src).qualified_name, graph.node(dst).qualified_name, edge.kind.value)
                        for _, src, dst, edge in graph.edges()))

    samples = {"scan": [], "indexed": []}
    reference = None
    try:
        for repetition in range(repetitions):
            for strategy in (["scan", "indexed"] if repetition % 2 == 0 else ["indexed", "scan"]):
                import_resolution.ModulePathIndex = ScanModulePathIndex if strategy == "scan" else ModulePathIndex
                started = time.perf_counter()
                graph = ExtractionPipeline(LanguageRegistry(), strict=True, workers=1).build(root)
                samples[strategy].append(time.perf_counter() - started)
                actual = topology(graph)
                if reference is None:
                    reference = actual
                assert actual == reference, strategy
    finally:
        import_resolution.ModulePathIndex = ModulePathIndex
    median = {name: statistics.median(values) for name, values in samples.items()}
    return {"source_root": str(root), "repetitions": repetitions,
            "seconds": samples, "median_seconds": median,
            "median_speedup": median["scan"] / median["indexed"],
            "identical_node_and_edge_topology": True}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--size", type=int, default=500)
    parser.add_argument("--repetitions", type=int, default=3)
    parser.add_argument("--language", choices=["python", "javascript"], default="python")
    parser.add_argument("--output", type=Path)
    parser.add_argument("--repo-path", type=Path, help="Measure full builds instead of synthetic lookup")
    args = parser.parse_args()
    if args.size < 1 or args.repetitions < 1:
        parser.error("size and repetitions must be positive")
    result = {"python": platform.python_version(), "platform": platform.platform(),
              "measurement": "cold unique lookups; fixture and index construction excluded; no warmup",
              **(benchmark_build(args.repo_path.resolve(), args.repetitions) if args.repo_path
                 else benchmark(args.size, args.repetitions, args.language))}
    if args.repo_path:
        result["measurement"] = "full source builds; one worker; alternating order; no explicit warmup"
    output = json.dumps(result, indent=2) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(output)
    print(output, end="")
