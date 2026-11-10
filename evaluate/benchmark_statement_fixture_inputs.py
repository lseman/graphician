"""Baseline entity input sets against stricter statement-slicing development fixtures."""

import argparse
import hashlib
import inspect
import json
from pathlib import Path

from graphician.core import Graph, Node, NodeKind
from graphician.extraction.data_flow import extract_data_flow
from graphician.extraction.fingerprint import extraction_fingerprint
from graphician.interfaces.cli.response import _data_flow_slice, _minimal_context


def benchmark(config_path: Path, output: Path) -> None:
    payload = config_path.read_bytes()
    config = json.loads(payload)
    rows = []
    for case in config["cases"]:
        source = case["source"]
        if hashlib.sha256(source.encode()).hexdigest() != case["source_sha256"]:
            raise ValueError("fixture source differs from its frozen hash")
        graph = Graph()
        owner_name = "file::fixture.py::" + case["owner"]
        owner = graph.add_node(Node.new(NodeKind.FUNCTION, owner_name)
                               .with_source("fixture.py", 1, len(source.splitlines()))
                               .with_source_text(source))
        extract_data_flow(graph, owner, source, source_path="fixture.py")
        context = _data_flow_slice(graph, {
            "target": owner_name, "variable": case["criterion"]["entity"],
            "direction": case["criterion"]["direction"], "max_hops": 8,
            "limit": 100, "token_budget": 32000, "include_evidence": True,
        })
        if context.get("error") or context["truncated"]:
            raise ValueError("fixture trace failed or was truncated: " + case["name"])
        actual = {node["name"] for node in context["nodes"]
                  if node["qualified_name"].startswith("param::" + owner_name + "::")}
        expected = set(case["expected_parameter_names"])
        rows.append({
            "name": case["name"], "expected_parameters": sorted(expected),
            "actual_parameters": sorted(actual), "missing_parameters": sorted(expected - actual),
            "extra_parameters": sorted(actual - expected),
            "input_set_matches": actual == expected, "context": context,
        })
    result = {
        "fixture_sha256": hashlib.sha256(payload).hexdigest(),
        "extraction_fingerprint": extraction_fingerprint(),
        "query_function_sha256": hashlib.sha256(inspect.getsource(_data_flow_slice).encode()).hexdigest(),
        "context_function_sha256": hashlib.sha256(inspect.getsource(_minimal_context).encode()).hexdigest(),
        "benchmark_script_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "evaluation_kind": "entity_input_set_development_baseline", "cases": rows,
        "statement_metrics": None,
        "note": "Entity may-flow is compared with version-sensitive input expectations. Statement line labels are not scored because this engine has no statement/definition versions. No target source is executed.",
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2) + "\n")
    for row in rows:
        print(row["name"], "missing", row["missing_parameters"], "extra", row["extra_parameters"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("config", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    benchmark(args.config, args.output)
