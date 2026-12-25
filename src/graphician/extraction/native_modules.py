"""Python modules implemented in Rust, joined from per-file PyO3 evidence."""

from __future__ import annotations

from pathlib import PurePosixPath

from ..core.graph import Graph
from ..core.id import NodeId
from ..core.node import NodeKind


class NativeModules:
    """Look up what a compiled module gives Python, by the names Python uses.

    Names defined by two crates, or registered but not found, are left out.
    """

    def __init__(self, graph: Graph) -> None:
        self.graph = graph
        self.exports: dict[str, dict[str, NodeId]] = {}
        self.methods: dict[NodeId, dict[str, NodeId]] = {}
        files = [(PurePosixPath(node.source_uri), node.properties["pyo3"])
                 for _, node in graph.nodes()
                 if node.kind is NodeKind.FILE and node.source_uri and isinstance(node.properties.get("pyo3"), dict)]
        ambiguous = set()
        for path, evidence in files:
            for module, registered in evidence.get("modules", {}).items():
                if module in self.exports:
                    ambiguous.add(module)
                crate = [(file, item) for file, item in files if file.is_relative_to(path.parent)]
                self.exports[module] = self._module(crate, registered)
        for module in ambiguous:
            del self.exports[module]

    def _module(self, crate: list[tuple[PurePosixPath, dict]], registered: list[str]) -> dict[str, NodeId]:
        items: dict[str, list[tuple[PurePosixPath, str, str]]] = {}
        methods: dict[str, dict[str, set[str]]] = {}
        paths = dict.fromkeys(registered)
        for file, evidence in crate:
            paths.update(dict.fromkeys(evidence.get("registered", ())))
            for kind in ("functions", "classes"):
                for qualified, public in evidence.get(kind, {}).items():
                    items.setdefault(qualified.rsplit("::", 1)[-1], []).append((file, qualified, public))
            for owner, members in evidence.get("methods", {}).items():
                for public, qualified in members.items():
                    methods.setdefault(owner, {}).setdefault(public, set()).add(qualified)
        found: dict[str, NodeId] = {}
        for path in paths:
            *scope, name = path.split("::")
            candidates = items.get(name, [])
            if len(candidates) > 1 and scope:
                candidates = [item for item in candidates if scope[-1] in {item[0].stem, item[0].parent.name}]
            if len(candidates) != 1:
                continue
            _, qualified, public = candidates[0]
            target = self.graph.find_by_qname(qualified)
            if target is None:
                continue
            found[public] = target
            node = self.graph.node(target)
            if node is not None and node.kind is NodeKind.CLASS:
                self.methods[target] = {
                    member: method for member, names in methods.get(name, {}).items()
                    if len(names) == 1 and (method := self.graph.find_by_qname(next(iter(names)))) is not None
                }
        return found

    def find(self, module: str, name: str) -> NodeId | None:
        """Find ``name`` or ``Class.method`` in the module a reference ends with."""
        exports = self.exports.get(module.rpartition(".")[2])
        if not exports:
            return None
        head, _, member = name.partition(".")
        target = exports.get(head)
        return self.methods.get(target, {}).get(member) if member and target is not None else target

    def called(self, target: NodeId) -> NodeId:
        """Return the Rust code a Python call to ``target`` runs.

        A type stub stands for the compiled code it describes, and calling a
        class runs its ``#[new]`` function.
        """
        node = self.graph.node(target)
        if node is not None and (node.source_uri or "").endswith(".pyi"):
            path = PurePosixPath(node.source_uri or "")
            module = path.parent.name if path.stem == "__init__" else path.stem
            names = node.qualified_name.partition(path.name + "::")[2].split("::")
            implementation = self.find(module, ".".join(names)) if names != [""] else None
            if implementation is None:
                return target
            target = implementation
        return self.methods.get(target, {}).get("__new__", target)

    def is_native(self, target: NodeId) -> bool:
        node = self.graph.node(target)
        return node is not None and (node.source_uri or "").endswith(".rs")
