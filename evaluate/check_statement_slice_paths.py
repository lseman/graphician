"""Independent bounded-path origin checks for a generated lexical Python subset."""

from __future__ import annotations

import argparse
import hashlib
import inspect
import itertools
import json
import random
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from graphician.analysis import python_statement_slice
from graphician.analysis.python_statement_slice import statement_slice

Stmt = dict[str, Any]
State = dict[str, frozenset[str]]
# Each outcome carries the lexical environment, exit kind and returned origins.
Outcome = tuple[State, str, frozenset[str]]
PARAMETERS = ("first", "second", "third", "flags")
LOCALS = ("x", "y", "z")


class ReferenceLimitError(RuntimeError):
    """Independent path enumeration exhausted its explicit work budget."""


@dataclass
class _WorkBudget:
    remaining: int = 200000

    def tick(self) -> None:
        self.remaining -= 1
        if self.remaining < 0:
            raise ReferenceLimitError("reference path work budget exhausted")


def _unique(outcomes: list[Outcome], budget: _WorkBudget) -> list[Outcome]:
    """Merge only identical origin environments and exits, preserving observations."""
    seen = set()
    result = []
    for state, flow, value in outcomes:
        budget.tick()
        key = (tuple(sorted(state.items())), flow, value)
        if key not in seen:
            seen.add(key)
            result.append((state, flow, value))
    return result


def execute(block: list[Stmt], state: State, loop_bound: int,
            consumers: dict[str, set[int]] | None = None,
            budget: _WorkBudget | None = None) -> list[Outcome]:
    """Enumerate paths in the generated model, without importing/executing source."""
    outcomes: list[Outcome] = [(dict(state), "normal", frozenset())]
    if budget is None:
        budget = _WorkBudget()
    def observe(origins: frozenset[str], stmt: Stmt) -> None:
        if consumers is not None:
            for origin in origins:
                consumers.setdefault(origin, set()).add(stmt["line"])

    for stmt in block:
        following: list[Outcome] = []
        for current, exit_kind, returned in outcomes:
            budget.tick()
            if exit_kind != "normal":
                following.append((current, exit_kind, returned))
                continue
            kind = stmt["kind"]
            if kind == "assign":
                origins = frozenset().union(*(current[name] for name in stmt["reads"]))
                observe(origins, stmt)
                following.append(({**current, stmt["target"]: origins}, "normal", frozenset()))
            elif kind in {"unpack", "capture_unpack"}:
                updated = dict(current)
                operands = ([{"read": name} for name in stmt["reads"]]
                            if kind == "unpack" else stmt["operands"])
                values = []
                for operand in operands:
                    origins = updated[operand["read"]]
                    observe(origins, stmt)
                    if "capture" in operand:
                        updated[operand["capture"]] = origins
                    values.append(origins)
                if "star_index" in stmt:
                    index = stmt["star_index"]
                    stop = len(values) - (len(stmt["targets"]) - index - 1)
                    values = [*values[:index], frozenset().union(*values[index:stop]), *values[stop:]]
                for name, origins in zip(stmt["targets"], values, strict=True):
                    observe(origins, stmt)
                    updated[name] = origins
                following.append((updated, "normal", frozenset()))
            elif kind == "capture_choice":
                # Independent nondeterministic truth choice: one path skips the
                # capture; the other binds it before assigning the result.
                predicate = current[stmt["test"]]
                value = current[stmt["value"]]
                observe(predicate, stmt)
                observe(value, stmt)
                skipped = {**current, stmt["target"]: predicate}
                taken = {**current, stmt["capture"]: value, stmt["target"]: value}
                following.extend([(skipped, "normal", frozenset()), (taken, "normal", frozenset())])
            elif kind == "eager_capture":
                incoming = current[stmt["value"]]
                old = current[stmt["capture"]]
                result = incoming if stmt["order"] == "before" else old | incoming
                observe(result, stmt)
                updated = {**current, stmt["capture"]: incoming, stmt["target"]: result}
                following.append((updated, "normal", frozenset()))
            elif kind == "if":
                following.extend(execute(stmt["body"], current, loop_bound, consumers, budget))
                following.extend(execute(stmt["else"], current, loop_bound, consumers, budget))
            elif kind == "for":
                observe(current["flags"], stmt)
                for length in range(loop_bound + 1):
                    paths: list[Outcome] = [(dict(current), "normal", frozenset())]
                    for _ in range(length):
                        next_paths: list[Outcome] = []
                        for env, flow, value in paths:
                            budget.tick()
                            if flow in {"normal", "continue"}:
                                # The generated body never reads/rebinds flags.
                                env = {**env, "item": current["flags"]}
                                next_paths.extend(execute(stmt["body"], env, loop_bound, consumers, budget))
                            else:
                                next_paths.append((env, flow, value))
                        paths = _unique(next_paths, budget)
                    for env, flow, value in paths:
                        if flow == "break":
                            following.append((env, "normal", frozenset()))
                        elif flow in {"normal", "continue"}:
                            following.extend(execute(stmt["else"], env, loop_bound, consumers, budget))
                        else:
                            following.append((env, flow, value))
            elif kind == "return":
                observe(current[stmt["value"]], stmt)
                following.append((current, "return", current[stmt["value"]]))
            else:
                assert kind in {"break", "continue"}
                following.append((current, kind, frozenset()))
        outcomes = _unique(following, budget)
    return outcomes


def render(block: list[Stmt], indent: int = 1) -> str:
    lines = []

    def emit(statements: list[Stmt], depth: int) -> None:
        prefix = "    " * depth
        for stmt in statements:
            stmt["line"] = len(lines) + 2  # The function header occupies line one.
            kind = stmt["kind"]
            if kind == "assign":
                lines.append(prefix + stmt["target"] + " = " + (" + ".join(stmt["reads"]) or "0"))
            elif kind in {"unpack", "capture_unpack"}:
                targets = [("*" if index == stmt.get("star_index") else "") + name
                           for index, name in enumerate(stmt["targets"])]
                if kind == "unpack":
                    values = ", ".join(stmt["reads"])
                else:
                    values = ", ".join("(" + operand["capture"] + " := " + operand["read"] + ")"
                                       if "capture" in operand else operand["read"] for operand in stmt["operands"])
                    if stmt["rhs_form"] == "list":
                        values = "[" + values + "]"
                lines.append(prefix + ", ".join(targets) + " = " + values)
            elif kind == "capture_choice":
                capture = "(" + stmt["capture"] + " := " + stmt["value"] + ")"
                expression = (capture + " if " + stmt["test"] + " else " + stmt["test"]
                              if stmt["operator"] == "if" else stmt["test"] + " " + stmt["operator"] + " " + capture)
                lines.append(prefix + stmt["target"] + " = " + expression)
            elif kind == "eager_capture":
                capture = "(" + stmt["capture"] + " := " + stmt["value"] + ")"
                expression = (capture + " + " + stmt["capture"] if stmt["order"] == "before"
                              else stmt["capture"] + " + " + capture)
                lines.append(prefix + stmt["target"] + " = " + expression)
            elif kind in {"if", "for"}:
                lines.append(prefix + ("if choose():" if kind == "if" else "for item in flags:"))
                emit(stmt["body"], depth + 1)
                lines.append(prefix + "else:")
                emit(stmt["else"], depth + 1)
            elif kind == "return":
                lines.append(prefix + "return " + stmt["value"])
            else:
                lines.append(prefix + kind)

    emit(block, indent)
    return "\n".join(lines)


def generate(rng: random.Random, nested: bool = False, unpacking: bool = False,
             starred: bool = False, captures: bool = False, eager: bool = False,
             rhs_captures: bool = False) -> list[Stmt]:
    def assignment() -> Stmt:
        if rhs_captures and rng.randrange(4) == 0:
            use_star = starred and rng.randrange(2) == 0
            count = rng.randrange(2, 6) if use_star else 2
            operands = [{"read": rng.choice([*PARAMETERS[:3], *LOCALS])} for _ in range(count)]
            for operand in operands:
                if rng.randrange(2) == 0:
                    operand["capture"] = rng.choice(LOCALS)
            operands[rng.randrange(count)]["capture"] = rng.choice(LOCALS)
            return {"kind": "capture_unpack", "targets": [rng.choice(LOCALS) for _ in range(3 if use_star else 2)],
                    "operands": operands, "rhs_form": rng.choice(["tuple", "list"]),
                    **({"star_index": 1} if use_star else {})}
        if eager and rng.randrange(4) == 0:
            return {"kind": "eager_capture", "target": rng.choice(LOCALS), "capture": rng.choice(LOCALS),
                    "value": rng.choice([*PARAMETERS[:3], *LOCALS]), "order": rng.choice(["before", "after"])}
        if captures and rng.randrange(4) == 0:
            return {"kind": "capture_choice", "target": rng.choice(LOCALS), "capture": rng.choice(LOCALS),
                    "test": rng.choice([*PARAMETERS[:3], *LOCALS]),
                    "value": rng.choice([*PARAMETERS[:3], *LOCALS]), "operator": rng.choice(["and", "or", "if"])}
        if unpacking and rng.randrange(4) == 0:
            if starred and rng.randrange(2) == 0:
                return {"kind": "unpack", "targets": [rng.choice(LOCALS) for _ in range(3)],
                        "star_index": 1,
                        "reads": [rng.choice([*PARAMETERS[:3], *LOCALS]) for _ in range(rng.randrange(2, 6))]}
            return {"kind": "unpack", "targets": [rng.choice(LOCALS), rng.choice(LOCALS)],
                    "reads": [rng.choice([*PARAMETERS[:3], *LOCALS]) for _ in range(2)]}
        return {"kind": "assign", "target": rng.choice(LOCALS),
                "reads": rng.sample([*PARAMETERS[:3], *LOCALS], rng.randrange(3))}

    def arm() -> list[Stmt]:
        result = [assignment()]
        exit_kind = rng.choice(["normal", "normal", "break", "continue", "return"])
        if exit_kind != "normal":
            result.append({"kind": exit_kind, "value": rng.choice(LOCALS)})
        return result

    initial = [{"kind": "assign", "target": name, "reads": [parameter]}
               for name, parameter in zip(LOCALS, PARAMETERS[:3], strict=True)]
    body = [assignment(), {"kind": "if", "body": arm(), "else": arm()}, assignment()]
    if nested:
        body.insert(1, {"kind": "for", "body": [
            {"kind": "if", "body": arm(), "else": arm()}, assignment()], "else": [assignment()]})
    return [*initial, assignment(), {"kind": "for", "body": body, "else": [assignment()]},
            assignment(), {"kind": "return", "value": rng.choice(LOCALS)}]


def verify_reference() -> None:
    """Hand-check loop exits before using the independent interpreter as evidence."""
    def assignment(origin: str) -> Stmt:
        return {"kind": "assign", "target": "x", "reads": [origin]}

    initial = {name: frozenset({name}) for name in PARAMETERS}
    for exit_kind, expected in [("break", {"second", "third"}),
                                ("continue", {"third"}), ("return", {"second", "third"})]:
        model = [assignment("first"), {"kind": "for",
                 "body": [assignment("second"), {"kind": exit_kind, "value": "x"}, assignment("first")],
                 "else": [assignment("third")]}, {"kind": "return", "value": "x"}]
        origins = set().union(*(value for _, flow, value in execute(model, initial, 3) if flow == "return"))
        assert origins == expected, (exit_kind, origins)
    # Forward consumers include the first write but stop its origin at overwrite.
    model = [assignment("first"), assignment("second"), {"kind": "return", "value": "x"}]
    render(model)
    consumers: dict[str, set[int]] = {}
    execute(model, initial, 3, consumers)
    assert consumers == {"first": {2}, "second": {3, 4}}, consumers
    # An inner break is consumed by its loop, so the outer body continues.
    nested = [assignment("first"), {"kind": "for", "body": [
        {"kind": "for", "body": [assignment("second"), {"kind": "break"}], "else": []},
        assignment("third")], "else": []}, {"kind": "return", "value": "x"}]
    origins = set().union(*(value for _, flow, value in execute(nested, initial, 2) if flow == "return"))
    assert origins == {"first", "third"}, origins
    for targets, returned, expected in [(["x", "y"], "y", {"first"}),
                                        (["x", "x"], "x", {"first"})]:
        model = [assignment("first"), {"kind": "assign", "target": "y", "reads": ["second"]},
                 {"kind": "unpack", "targets": targets, "reads": ["y", "x"]},
                 {"kind": "return", "value": returned}]
        origins = set().union(*(value for _, flow, value in execute(model, initial, 2) if flow == "return"))
        assert origins == expected, (targets, origins)
    for target, expected in [("y", {"first", "second"}), ("x", {"second", "third"})]:
        model = [assignment("first"), {"kind": "capture_choice", "target": target,
                 "capture": "x", "test": "third", "value": "second", "operator": "and"},
                 {"kind": "return", "value": "x"}]
        origins = set().union(*(value for _, flow, value in execute(model, initial, 2) if flow == "return"))
        assert origins == expected, (target, origins)
    for order, expected in [("before", {"second"}), ("after", {"first", "second"})]:
        model = [assignment("first"), {"kind": "eager_capture", "target": "y", "capture": "x",
                 "value": "second", "order": order}, {"kind": "return", "value": "y"}]
        origins = set().union(*(value for _, flow, value in execute(model, initial, 2) if flow == "return"))
        assert origins == expected, (order, origins)
    for operands, targets, returned, expected in [
        ([{"read": "first", "capture": "x"}, {"read": "x"}], ["y", "z"], "z", {"first"}),
        ([{"read": "x"}, {"read": "second", "capture": "x"}], ["y", "z"], "y", {"first"}),
        ([{"read": "x"}, {"read": "second", "capture": "x"}], ["x", "z"], "x", {"first"}),
    ]:
        model = [assignment("first"), {"kind": "capture_unpack", "targets": targets,
                 "operands": operands, "rhs_form": "tuple"}, {"kind": "return", "value": returned}]
        origins = set().union(*(value for _, flow, value in execute(model, initial, 2) if flow == "return"))
        assert origins == expected, (operands, origins)
    for reads, targets, returned, expected in [
        (["first", "second", "third", "first"], ["x", "y", "z"], "y", {"second", "third"}),
        (["first", "second"], ["x", "y", "z"], "y", set()),
        (["first", "second", "third"], ["x", "y", "x"], "x", {"third"}),
    ]:
        model = [{"kind": "unpack", "targets": targets, "reads": reads, "star_index": 1},
                 {"kind": "return", "value": returned}]
        origins = set().union(*(value for _, flow, value in execute(model, initial, 2) if flow == "return"))
        assert origins == expected, (targets, origins)


def check(seed: int, cases: int, loop_bound: int, *, nested: bool = False,
          max_reference_steps: int = 200000, unpacking: bool = False, starred: bool = False,
          captures: bool = False, eager: bool = False, rhs_captures: bool = False) -> dict[str, Any]:
    verify_reference()
    rng = random.Random(seed)
    rows = []
    for case in range(cases):
        model = generate(rng, nested, unpacking, starred, captures, eager, rhs_captures)
        source = "def work(first, second, third, flags):\n" + render(model) + "\n"
        initial = {name: frozenset({name}) for name in PARAMETERS}
        consumers: dict[str, set[int]] = {}
        try:
            outcomes = execute(model, initial, loop_bound, consumers, _WorkBudget(max_reference_steps))
        except ReferenceLimitError:
            rows.append({"case": case, "reference_status": "budget_exhausted",
                         "source_sha256": hashlib.sha256(source.encode()).hexdigest(), "source": source,
                         "missing_origins": [], "missing_forward_lines": {},
                         "analysis_status": "not_run", "forward_statuses": []})
            continue
        expected = set(itertools.chain.from_iterable(value for _, flow, value in outcomes if flow == "return"))
        actual = statement_slice(source)
        missing = expected - set(actual["parameter_names"])
        missing_forward = {}
        forward_statuses = []
        for parameter in PARAMETERS:
            forward = statement_slice(source, criterion_parameter=parameter, direction="forward")
            forward_statuses.append(forward["analysis_status"])
            absent = consumers.get(parameter, set()) - set(forward["statement_start_lines"])
            if absent:
                missing_forward[parameter] = sorted(absent)
        rows.append({"case": case, "reference_status": "complete",
                     "source_sha256": hashlib.sha256(source.encode()).hexdigest(),
                     "path_outcomes": len(outcomes), "observed_parameter_origins": sorted(expected),
                     "analyzed_parameter_origins": actual["parameter_names"], "missing_origins": sorted(missing),
                     "analysis_status": actual["analysis_status"],
                     "missing_forward_lines": missing_forward,
                     "forward_statuses": forward_statuses,
                     **({"source": source, "model": model} if missing or missing_forward else {})})
    return {"purpose": "generated bounded-path development soundness checks, not general Python or repository accuracy",
            "reference_model": "independent lexical origin interpreter; nondeterministic choose() predicates; additive expressions union operand origins",
            "limitations": "one or two nested for-loops; independent iteration counts 0..loop_bound per invocation; no exceptions, heap, call effects or control dependencies; absence of misses does not prove unbounded soundness",
            "source_execution": False, "seed": seed, "cases": cases, "loop_bound": loop_bound,
            "reference_outcomes": "exact duplicate lexical-origin environments/exits merged after observations",
            "nested_loops": nested, "max_reference_steps_per_case": max_reference_steps,
            "literal_unpacking": unpacking,
            "starred_literal_unpacking": starred,
            "short_circuit_captures": captures,
            "eager_operator_captures": eager,
            "ordered_unpacking_rhs_captures": rhs_captures,
            "capture_truth_model": "both skip/taken possibilities; no numerical truth propagation",
            "reference_budget_exhausted_cases": sum(row["reference_status"] == "budget_exhausted" for row in rows),
            "reference_exit_self_checks_passed": True,
            "script_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            "analyzer_sha256": hashlib.sha256(Path(inspect.getfile(python_statement_slice)).read_bytes()).hexdigest(),
            "cases_with_missing_origins": sum(bool(row["missing_origins"]) for row in rows),
            "cases_with_missing_forward_flows": sum(bool(row["missing_forward_lines"]) for row in rows),
            "unexpected_partial_cases": sum(row["reference_status"] == "complete" and
                                            (row["analysis_status"] != "supported_subset"
                                             or any(status != "supported_subset" for status in row["forward_statuses"]))
                                            for row in rows),
            "results": rows}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--seed", type=int, default=20261110)
    parser.add_argument("--cases", type=int, default=200)
    parser.add_argument("--loop-bound", type=int, default=3)
    parser.add_argument("--nested", action="store_true")
    parser.add_argument("--unpacking", action="store_true")
    parser.add_argument("--starred", action="store_true", help="include starred captures; requires --unpacking")
    parser.add_argument("--captures", action="store_true", help="include boolean/conditional assignment captures")
    parser.add_argument("--eager-captures", action="store_true", help="include captures before/after eager operand reads")
    parser.add_argument("--unpacking-captures", action="store_true", help="include ordered RHS captures; requires --unpacking")
    parser.add_argument("--max-reference-steps", type=int, default=200000)
    args = parser.parse_args()
    if (not 1 <= args.cases <= 10000 or not 0 <= args.loop_bound <= 5
            or not 1 <= args.max_reference_steps <= 1000000):
        parser.error("cases must be 1..10000, loop-bound 0..5, and max-reference-steps 1..1000000")
    if args.starred and not args.unpacking:
        parser.error("--starred requires --unpacking")
    if args.unpacking_captures and not args.unpacking:
        parser.error("--unpacking-captures requires --unpacking")
    report = check(args.seed, args.cases, args.loop_bound, nested=args.nested,
                   max_reference_steps=args.max_reference_steps, unpacking=args.unpacking, starred=args.starred,
                   captures=args.captures, eager=args.eager_captures, rhs_captures=args.unpacking_captures)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({key: report[key] for key in ("seed", "cases", "loop_bound", "cases_with_missing_origins",
                                                 "cases_with_missing_forward_flows", "reference_budget_exhausted_cases")}))
    raise SystemExit(bool(report["cases_with_missing_origins"] or report["cases_with_missing_forward_flows"]
                         or report["unexpected_partial_cases"] or report["reference_budget_exhausted_cases"]))
