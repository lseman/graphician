"""Check experimental statement slices against frozen semantic development labels."""

import argparse
import hashlib
import inspect
import json
from pathlib import Path

from graphician.analysis.python_statement_slice import backward_return_slice


def benchmark(config_path: Path, output: Path) -> None:
    payload = config_path.read_bytes()
    rows = []
    for case in json.loads(payload)["cases"]:
        if hashlib.sha256(case["source"].encode()).hexdigest() != case["source_sha256"]:
            raise ValueError("fixture source differs from frozen hash")
        result = backward_return_slice(case["source"], case["owner"])
        actual = set(result["statement_start_lines"])
        missing = set(case["required_statement_start_lines"]) - actual
        excluded = set(case["excluded_statement_start_lines"]) & actual
        parameter_match = set(result["parameter_names"]) == set(case["expected_parameter_names"])
        rows.append({"name": case["name"], "parameter_set_matches": parameter_match,
                     "missing_required_lines": sorted(missing), "included_excluded_lines": sorted(excluded),
                     "labeled_constraints_satisfied": parameter_match and not missing and not excluded,
                     "slice": result})
    result = {
        "evaluation_kind": "statement_slice_semantic_development_constraints",
        "fixture_sha256": hashlib.sha256(payload).hexdigest(),
        "analyzer_sha256": hashlib.sha256(Path(inspect.getfile(backward_return_slice)).read_bytes()).hexdigest(),
        "benchmark_script_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "cases": rows,
        "note": "Manually authored development constraints, not held-out or repository accuracy. Partial/unsupported cases remain visible and are not silently filtered. No fixture source is executed.",
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2) + "\n")
    for row in rows:
        print(row["name"], row["labeled_constraints_satisfied"], row["slice"]["analysis_status"],
              row["slice"]["unsupported"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("config", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    benchmark(args.config, args.output)
