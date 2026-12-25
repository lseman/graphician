"""Find which functions a called Python parameter can be.

``helper(work)`` followed by ``fn()`` inside ``helper(fn)`` runs ``work``. Both
ends must be certain: the callee and the argument each evaluate to one project
function. A parameter that receives many functions is a general-purpose hook,
where linking every one of them would say little, so it gets no links.
"""

from __future__ import annotations

from ..core.graph import Graph
from ..core.id import NodeId
from ..core.node import NodeKind
from .python_receivers import PythonReceivers
from .test_detect import is_test_file_path

MAX_PASSED_FUNCTIONS = 10
_Parameter = tuple[NodeId, str]


class PythonCallbacks:
    """Join passed functions to called parameters for one graph snapshot."""

    def __init__(self, graph: Graph, receivers: PythonReceivers) -> None:
        self.graph = graph
        self.receivers = receivers
        self.passed: dict[_Parameter, dict[NodeId, None]] = {}
        forwarded: dict[_Parameter, set[_Parameter]] = {}
        for caller, node in graph.nodes():
            own = node.properties.get("called_parameters", {})
            for callee, key, value in node.properties.get("passes", ()):
                for target, position in ([(caller, key)] if callee == "" else self._callees(caller, callee, key)):
                    name = self._parameter(target, position)
                    if name is None:
                        continue
                    if callee and value in own:
                        forwarded.setdefault((caller, value), set()).add((target, name))
                        continue
                    scope = receivers.parent(caller) if callee == "" else caller
                    function = receivers.callable_value(scope, value) if scope is not None else None
                    if function is not None and self._relevant(target, function):
                        self.passed.setdefault((target, name), {})[function] = None
        pending = list(self.passed)
        while pending:
            source = pending.pop()
            for destination in forwarded.get(source, ()):
                known = self.passed.setdefault(destination, {})
                before = len(known)
                known.update({item: None for item in self.passed[source] if self._relevant(destination[0], item)})
                if len(known) != before:
                    pending.append(destination)

    def targets(self, caller: NodeId, name: str) -> list[NodeId]:
        """List the functions that calling ``name`` in ``caller`` can run."""
        if not self.passed:
            return []
        current: NodeId | None = caller
        while current is not None:
            node = self.graph.node(current)
            if node is None or node.kind not in {NodeKind.FUNCTION, NodeKind.METHOD}:
                return []
            if name in node.properties.get("called_parameters", {}):
                found = self.passed.get((current, name), {})
                # Order must not depend on which file was read first.
                return (sorted(found, key=self._qualified) if len(found) <= MAX_PASSED_FUNCTIONS else [])
            if name in node.properties.get("local_bindings", ()) and name in node.properties.get("reassigned_bindings", ()):
                return []
            current = self.receivers.parent(current)
        return []

    def _qualified(self, target: NodeId) -> str:
        node = self.graph.node(target)
        return node.qualified_name if node is not None else ""

    def _callees(self, caller: NodeId, callee: str, key: str | int) -> list[tuple[NodeId, str | int]]:
        found = self.receivers.called(caller, callee)
        if found is None:
            return []
        target, unbound = found
        return [(target, key - 1 if unbound and isinstance(key, int) else key)]

    def _parameter(self, function: NodeId, key: str | int) -> str | None:
        node = self.graph.node(function)
        parameters = node.properties.get("called_parameters", {}) if node is not None else {}
        if isinstance(key, str):
            return key if key in parameters else None
        return next((name for name, position in parameters.items() if position == key), None)

    def _relevant(self, callee: NodeId, function: NodeId) -> bool:
        """Leave out test doubles, which would make project code depend on tests."""
        uses, passed = self.graph.node(callee), self.graph.node(function)
        if uses is None or passed is None:
            return False
        return (not is_test_file_path(passed.source_uri or "")) or is_test_file_path(uses.source_uri or "")
