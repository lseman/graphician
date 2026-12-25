"""Resolve public symbols through module forwarding without recursive graph walks."""

from collections import deque
from pathlib import Path

from .._extract import ImportScopes
from ..core import EdgeKind, Graph, Node, NodeId, NodeKind
from .module_paths import JS_SUFFIXES, ModulePathIndex, module_matches_source
from .native_modules import NativeModules


class ImportVisibility:
    """Index local names and shadowing only for the current graph snapshot."""

    def __init__(self, graph: Graph, imports: dict[tuple[str, str], list[tuple[str, str]]]):
        self.graph = graph
        self.imports = imports
        self.cache: dict[tuple[int, str], tuple[list[tuple[str, str]], str | None]] = {}
        self.index = ImportScopes(list(imports))
        self.loaded: set[str] = set()

    def _load_scopes(self, caller: Node) -> None:
        # Incremental updates touch few callers. Stop at the first ancestor
        # whose complete chain was already indexed by another caller.
        scope = caller.qualified_name
        node: Node | None = caller
        while scope and scope not in self.loaded:
            self.loaded.add(scope)
            if node is not None:
                props = node.properties
                self.index.add_scope(
                    scope, node.source_uri if node.kind is NodeKind.FILE else None,
                    props.get("python_scope_type") == "class",
                    props.get("local_bindings", ()), props.get("reassigned_bindings", ()),
                )
            scope = scope.rpartition("::")[0]
            if not scope or scope in self.loaded:
                break
            nid = self.graph.find_by_qname(scope)
            node = self.graph.node(nid) if nid is not None else None

    def lookup(self, source: NodeId, name: str) -> tuple[list[tuple[str, str]], str | None]:
        key = (source.value, name)
        if key not in self.cache:
            self.cache[key] = self._find(source, name)
        return self.cache[key]

    def _find(self, source: NodeId, name: str) -> tuple[list[tuple[str, str]], str | None]:
        caller = self.graph.node(source)
        if caller is None:
            return [], None
        if caller.qualified_name not in self.loaded:
            self._load_scopes(caller)
        owner, shadowed = self.index.lookup(caller.qualified_name, caller.source_uri or "", name)
        return (self.imports[owner, name] if owner is not None else []), shadowed


class ModuleResolver:
    """One-resolution-pass index of module definitions and forwarding evidence.

    Worklist states include the importing file, module path and public name.
    Revisiting a state terminates cycles without dropping reachable exits.
    Cache only complete root queries, so cyclic intermediate results cannot
    poison a later query through another entry point.
    """

    def __init__(self, visibility: ImportVisibility, by_name: dict[str, list[NodeId]],
                 *, include_type_exports: bool = False):
        self.visibility = visibility
        self.graph = graph = visibility.graph
        self.by_name = by_name
        self.imports = visibility.imports
        self.include_type_exports = include_type_exports
        self.files = [node for _, node in graph.nodes() if node.kind is NodeKind.FILE and node.source_uri]
        known = {node.source_uri for node in self.files}
        for _, node in graph.nodes():
            if node.source_uri and node.source_uri not in known and node.qualified_name.startswith("file::"):
                self.files.append(Node.new(NodeKind.FILE, "file::" + node.source_uri).with_source(node.source_uri, 1, 1))
                known.add(node.source_uri)
        self.path_index = ModulePathIndex(node.source_uri for node in self.files if node.source_uri)
        self.files_by_uri: dict[str, list[Node]] = {}
        for file in self.files:
            if file.source_uri:
                self.files_by_uri.setdefault(file.source_uri, []).append(file)
        self.forwards: dict[str, list[tuple[str, dict[str, str], bool]]] = {}
        for _, source, _, edge in graph.edges_of_kind(EdgeKind.IMPORTS):
            owner = graph.node(source)
            module = edge.properties.get("module_path")
            if owner is None or not owner.source_uri or not isinstance(module, str):
                continue
            names = edge.properties.get("reexported_symbols", {})
            wildcard = bool(edge.properties.get("reexport_all"))
            if include_type_exports:
                type_names = edge.properties.get("type_reexported_symbols", {})
                if isinstance(type_names, dict):
                    names = {**(names if isinstance(names, dict) else {}), **type_names}
                wildcard |= bool(edge.properties.get("type_reexport_all"))
            if isinstance(names, dict) and (names or wildcard):
                self.forwards.setdefault(owner.source_uri, []).append((module, names, wildcard))
        self.native = NativeModules(graph)
        self.module_files: dict[tuple[str, str], list[Node]] = {}
        self.cache: dict[tuple[str, str, str], list[NodeId]] = {}

    def resolve(self, caller_uri: str, module: str, public: str) -> list[NodeId]:
        root = (caller_uri, module, public)
        if root in self.cache:
            return self.cache[root]
        pending = deque([root])
        visited: set[tuple[str, str, str]] = set()
        targets: set[NodeId] = set()
        while pending:
            state = pending.popleft()
            if state in visited:
                continue
            visited.add(state)
            source, reference, name = state
            module_key = (source, reference)
            if module_key not in self.module_files:
                self.module_files[module_key] = [file for uri in self.path_index.candidates(reference, source)
                                                for file in self.files_by_uri[uri]]
            python = Path(source).suffix in {".py", ".pyi"}
            head, _, member = name.partition(".")
            if python and not self.module_files[module_key]:
                native = self.native.find(reference, name)
                if native is not None:
                    targets.add(native)
                    continue
            if python and member and not self.module_files[module_key]:
                pending.append((source, reference.rstrip(".") + "." + head, member))
            for file in self.module_files[module_key]:
                uri = file.source_uri
                if uri is None:
                    continue
                javascript = Path(uri).suffix in JS_SUFFIXES
                direct = []
                namespace_id = self.graph.find_by_qname(file.qualified_name + "::" + head)
                namespace = self.graph.node(namespace_id) if namespace_id is not None else None
                if (javascript and member and namespace_id is not None and namespace is not None
                        and namespace.kind is NodeKind.MODULE and namespace.properties.get("is_namespace")
                        and (head in namespace.properties.get("exported_names", [])
                             or file.properties.get("implicit_exports"))):
                    direct.extend(self.namespace_members(namespace_id, member))
                lookup = name.rsplit(".", 1)[-1] if python else name
                for candidate in self.by_name.get(lookup, []):
                    node = self.graph.node(candidate)
                    if node is None or node.source_uri != uri:
                        continue
                    if ((javascript and (name in node.properties.get("exported_names", [])
                                         or (file.properties.get("implicit_exports")
                                             and node.qualified_name == file.qualified_name + "::" + name)))
                            or (not javascript and node.qualified_name == file.qualified_name + "::" + name.replace(".", "::"))):
                        direct.append(candidate)
                if direct:
                    targets.update(direct)
                    continue
                if not javascript:
                    bindings = self.imports.get((uri, head), [])
                    for target, original in bindings:
                        forwarded = (member if original == "*" else original + "." + member) if member else original
                        pending.append((uri, target, forwarded))
                    package_self_import = any(original == head and module_matches_source(target, uri, uri, exact=True)
                                              for target, original in bindings)
                    if member and (not bindings or package_self_import) and Path(uri).stem == "__init__":
                        pending.append((source, reference.rstrip(".") + "." + head, member))
                    continue
                explicit = False
                head, _, member = name.partition(".")
                local = self._exported_locals(file).get(head)
                if isinstance(local, str):
                    explicit = True
                    candidates = [candidate for candidate in self.by_name.get(local, []) if not member
                                  if (node := self.graph.node(candidate)) is not None
                                  and node.qualified_name == file.qualified_name + "::" + local]
                    if member and local not in file.properties.get("reassigned_bindings", []):
                        namespace_id = self.graph.find_by_qname(file.qualified_name + "::" + local)
                        if namespace_id is not None:
                            candidates.extend(self.namespace_members(namespace_id, member))
                    targets.update(candidates)
                    if not candidates and local not in file.properties.get("reassigned_bindings", []):
                        for target, original in self.imports.get((uri, local), []):
                            forwarded = (member if original == "*" else original + "." + member) if member else (
                                "default" if original == "*" else original)
                            pending.append((uri, target, forwarded))
                forwards = self.forwards.get(uri, [])
                for target, names, _ in forwards:
                    if head in names:
                        explicit = True
                        original = names[head]
                        if member:
                            pending.append((uri, target, member if original == "*" else original + "." + member))
                        elif original != "*":
                            pending.append((uri, target, original))
                if not explicit and name != "default":
                    pending.extend((uri, target, name) for target, _, wildcard in forwards if wildcard)
        # Different wildcard bindings (or duplicate module identities) must not
        # become a popularity contest in later resolution tiers.
        result = list(targets) if len(targets) == 1 else []
        self.cache[root] = result
        return result


    def selects_source(self, caller_uri: str, module: str, candidate_uri: str) -> bool:
        """Honor source/declaration precedence even for partial symbol graphs."""
        return candidate_uri in self.path_index.candidates(module, caller_uri)

    def _exported_locals(self, owner: Node) -> dict[str, str]:
        names = owner.properties.get("exported_locals", {})
        if self.include_type_exports:
            return {**names, **owner.properties.get("type_exported_locals", {})}
        return names

    def namespace_members(self, namespace_id: NodeId, member: str) -> list[NodeId]:
        """Follow only explicitly exported members of a source namespace."""
        current = namespace_id
        for part in member.split("."):
            owner = self.graph.node(current)
            if owner is None or owner.kind is not NodeKind.MODULE or not owner.properties.get("is_namespace"):
                return []
            local = self._exported_locals(owner).get(part, part)
            if not isinstance(local, str) or local in owner.properties.get("reassigned_bindings", []):
                return []
            target = self.graph.find_by_qname(owner.qualified_name + "::" + local)
            node = self.graph.node(target) if target is not None else None
            if node is None or (not owner.properties.get("implicit_exports")
                                and part not in node.properties.get("exported_names", [])
                                and part not in self._exported_locals(owner)):
                return []
            assert target is not None
            current = target
        return [current]

    def methods(self, class_id: NodeId, name: str, *, inherited: bool = False) -> list[NodeId]:
        """Find nearest methods along source-backed class identities.

        Imported classes must not lose their identity by becoming bare type
        names. Unresolved base names can use a local declaration or an explicit
        module binding, but never an unrelated same-named project class.
        ``inherited`` skips the class itself, as ``super()`` does.
        """
        pending = [class_id] if not inherited else self._bases(class_id)
        visited: set[NodeId] = set()
        while pending:
            level, pending = pending, []
            found: set[NodeId] = set()
            for current in level:
                if current in visited:
                    continue
                visited.add(current)
                node = self.graph.node(current)
                if node is None:
                    continue
                if current in self.native.methods:
                    method = self.native.methods[current].get(name)
                else:
                    method = self.graph.find_by_qname(node.qualified_name + "::" + name)
                if method is not None:
                    found.add(method)
                    continue
                pending.extend(self._bases(current))
            if found:
                return list(found) if len(found) == 1 else []
        return []

    def ancestry(self, class_id: NodeId) -> list[NodeId]:
        """List a class and its project base classes, nearest first."""
        found = {class_id: None}
        pending = deque([class_id])
        while pending:
            for base in self._bases(pending.popleft()):
                if base not in found:
                    found[base] = None
                    pending.append(base)
        return list(found)

    def _bases(self, class_id: NodeId) -> list[NodeId]:
        node = self.graph.node(class_id)
        if node is None:
            return []
        bases: list[NodeId] = []
        for target, edge in self.graph.out_neighbors(class_id):
            if edge.kind is not EdgeKind.INHERITS:
                continue
            base = self.graph.node(target)
            if base is None:
                continue
            if base.source_uri and not base.qualified_name.startswith("type::"):
                bases.append(target)
                continue
            if not node.source_uri:
                continue
            base_name = base.name.removeprefix("type::")
            root, _, member = base_name.partition(".")
            bindings = self.imports.get((node.source_uri, root), [])
            for module, original in bindings:
                public = (member if original == "*" else original + "." + member) if member else original
                bases.extend(self.resolve(node.source_uri, module, public))
            if not bindings:
                local = self.graph.find_by_qname(node.qualified_name.rsplit("::", 1)[0] + "::" + base_name)
                if local is not None:
                    bases.append(local)
        return bases
