"""Extraction pipeline.

Orchestrates file discovery, tree-sitter parsing, symbol extraction,
and edge building to populate the graph.

Respects .gitignore, .graphicianignore, and common generated-directory
conventions. File discovery uses walkdir-like traversal with ignore support.
"""

from __future__ import annotations

import fnmatch
import hashlib
import logging
import os
import re
from collections import defaultdict, deque
from collections.abc import Iterator
from concurrent.futures import BrokenExecutor, ThreadPoolExecutor
from functools import partial
from pathlib import Path
from pickle import PicklingError
from typing import Any

from .._extract import HAS_RUST
from .._extract.python import extract_data_flow as _native_extract_data_flow
from ..core.edge import Edge, EdgeKind
from ..core.gc_pause import gc_paused
from ..core.graph import Graph
from ..core.id import NodeId
from ..core.node import Node, NodeKind
from .call_resolution import _module_matches_source, resolve_call_placeholders
from .data_flow import extract_data_flow as _python_extract_data_flow
from .documents import extract_html, extract_markdown, resolve_mentions
from .documents.svg import extract_svg
from .fragments import FragmentCache, encode_fragment
from .languages import Language, LanguageRegistry
from .languages.tsconfig_resolver import resolve_ts_path_aliases
from .library_stubs import resolve_library_stubs_batch
from .manifests import extract_manifest
from .parallel import MIN_FILES, extract_in_processes, worker_count
from .type_resolution import resolve_type_placeholders

extract_data_flow = _native_extract_data_flow if HAS_RUST else _python_extract_data_flow

logger = logging.getLogger(__name__)


_GLOB_CHARS = frozenset("*?[")


def _path_glob(pattern: str) -> re.Pattern[str]:
    """Compile slash-aware ignore globs; only a whole ** crosses directories."""
    parts = pattern.split("/")
    translated = []
    for position, part in enumerate(parts):
        last = position == len(parts) - 1
        if part == "**":
            translated.append(".*" if last else "(?:[^/]+/)*")
            continue
        index = 0
        while index < len(part):
            char = part[index]
            if char == "*":
                translated.append("[^/]*")
            elif char == "?":
                translated.append("[^/]")
            elif char == "[":
                end = index + 1
                if end < len(part) and part[end] in "!^":
                    end += 1
                if end < len(part) and part[end] == "]":
                    end += 1
                end = part.find("]", end)
                if end == -1:
                    translated.append(r"\[")
                else:
                    # Let fnmatch handle ranges, negation and malformed classes.
                    translated.append(fnmatch.translate(part[index:end + 1])[4:-3])
                    index = end
            elif char == "\\" and index + 1 < len(part):
                index += 1
                translated.append(re.escape(part[index]))
            else:
                translated.append(re.escape(char))
            index += 1
        if not last:
            translated.append("/")
    return re.compile("(?s:" + "".join(translated) + r")\Z")


class _IgnoreRule:
    """A precompiled gitignore-style pattern.

    Literal patterns compare strings directly; compiled glob patterns preserve
    directory boundaries and distinguish root-anchored and basename rules.
    """

    __slots__ = ("anchored", "directory_only", "full_re", "literal", "negated", "part_re", "under_re")

    def __init__(
        self,
        negated: bool,
        literal: str | None,
        full_re: re.Pattern[str] | None,
        under_re: re.Pattern[str] | None,
        part_re: re.Pattern[str] | None,
        *,
        anchored: bool = False,
        directory_only: bool = False,
    ) -> None:
        self.negated = negated
        self.literal = literal
        self.full_re = full_re
        self.under_re = under_re
        self.part_re = part_re
        self.anchored = anchored
        self.directory_only = directory_only

    def matches(self, value: str, parts: tuple[str, ...], *, is_dir: bool = False) -> bool:
        if self.directory_only and not is_dir:
            parts = parts[:-1]
            value = "/".join(parts)
        full_re = self.full_re
        if full_re is None:
            literal = self.literal
            if literal is None:
                return False
            if value == literal or value.startswith(literal + "/"):
                return True
            return not self.anchored and literal in parts
        under_re = self.under_re
        if under_re is not None and (full_re.match(value) or under_re.match(value)):
            return True
        part_re = self.part_re
        if part_re is not None:
            return any(part_re.match(part) for part in parts)
        return False


def _compile_ignore_patterns(patterns: list[str]) -> list[_IgnoreRule]:
    """Compile raw .gitignore/.graphicianignore lines into matchers."""
    rules: list[_IgnoreRule] = []
    for raw in patterns:
        negated = raw.startswith("!")
        pattern = raw[1:] if negated else raw
        anchored = pattern.startswith("/")
        directory_only = pattern.endswith("/")
        pattern = pattern.lstrip("/").rstrip("/")
        if not pattern:
            continue
        pattern = os.path.normcase(pattern)
        if not any(c in _GLOB_CHARS for c in pattern):
            rules.append(_IgnoreRule(negated, pattern, None, None, None,
                                     anchored=anchored, directory_only=directory_only))
            continue
        part_re = None
        if not anchored and "/" not in pattern:
            part_re = _path_glob(pattern)
        rules.append(
            _IgnoreRule(
                negated,
                None,
                _path_glob(pattern),
                _path_glob(f"{pattern}/**"),
                part_re,
                anchored=anchored,
                directory_only=directory_only,
            )
        )
    return rules


def _split_exclude_patterns(patterns: set[str]) -> tuple[frozenset[str], tuple[re.Pattern[str], ...]]:
    """Split directory-exclude patterns into literals and compiled globs."""
    literals: set[str] = set()
    globs: list[re.Pattern[str]] = []
    for pattern in patterns:
        if not any(c in _GLOB_CHARS for c in pattern):
            literals.add(os.path.normcase(pattern))
        else:
            globs.append(re.compile(fnmatch.translate(os.path.normcase(pattern))))
    return frozenset(literals), tuple(globs)


def _is_ignored(path: Path | str, rules: list[_IgnoreRule], *, is_dir: bool = False) -> bool:
    """Apply compiled gitignore-style patterns, including later negation."""
    value = os.path.normcase(path.as_posix() if isinstance(path, Path) else path)
    parts = tuple(value.split("/"))
    ignored = False
    for rule in rules:
        if rule.matches(value, parts, is_dir=is_dir):
            ignored = not rule.negated
    return ignored


def _is_test_symbol(path: Path, name: str) -> bool:
    normalized = path.as_posix().lower()
    stem = path.stem.lower()
    return (
        name.lower().startswith("test")
        or stem.startswith("test_")
        or stem.endswith("_test")
        or "/tests/" in f"/{normalized}"
        or "/test/" in f"/{normalized}"
        or ".spec." in normalized
        or ".test." in normalized
    )

# Directories to skip by default
DEFAULT_EXCLUDES = {
    "__pycache__", ".git", ".hg", ".svn", "node_modules", ".venv", "venv",
    "env", ".env", "build", "dist", "target", "out", "bin", "obj",
    ".next", ".nuxt", ".svelte-kit", ".cache", ".tox", ".mypy_cache",
    ".pytest_cache", ".ruff_cache", ".eggs", "*.egg-info",
}
DOCUMENT_SUFFIXES = {".md", ".markdown", ".html", ".htm", ".svg"}
MANIFEST_NAMES = {"package.json", "pyproject.toml", "cargo.toml", "setup.py", "setup.cfg"}
# Language interop families for cross-language phantom edge filtering.
# Families group by real interop (JS/TS share a module graph; C/C++ share headers;
# JVM langs share bytecode), so a legitimate TS→JS import survives, while a
# Python `import time` binding to a `time.ts` is dropped.
_LANG_FAMILY: dict[str, str] = {
    ".py": "py", ".pyi": "py",
    ".js": "js", ".mjs": "js", ".cjs": "js", ".jsx": "js",
    ".ts": "js", ".tsx": "js", ".mts": "js", ".cts": "js",
    ".go": "go", ".rs": "rs",
    ".java": "jvm", ".kt": "jvm", ".scala": "jvm", ".groovy": "jvm",
    ".c": "c", ".h": "c", ".cc": "c", ".cpp": "c", ".hpp": "c",
    ".cxx": "c", ".hh": "c", ".hxx": "c",
    ".cs": "cs", ".swift": "swift", ".lua": "lua", ".rb": "rb", ".php": "php",
}
# Relations that need phantom filtering: unresolved targets can bind to same-
# named nodes in other languages, creating false connectivity.
_PHANTOM_RELATIONS = frozenset({"calls", "imports", "imports_from", "mentions"})
# Generic relations that should lose to specific ones (e.g. calls > references).
_GENERIC_RELATIONS = frozenset({"mentions", "describes"})


def _dedicated_extractors() -> dict[Language, Any]:
    """Grammar-correct per-language extractors, replacing the generic walker."""
    from .languages.parsers.cpp import extract_file as extract_cpp
    from .languages.parsers.go import extract_file as extract_go
    from .languages.parsers.java import extract_file as extract_java
    from .languages.parsers.javascript import extract_file as extract_javascript
    from .languages.parsers.python import extract_file as extract_python
    from .languages.parsers.rust import extract_file as extract_rust
    from .languages.parsers.structural import GRAMMARS
    from .languages.parsers.structural import extract_file as extract_structural
    from .languages.parsers.typescript import extract_file as extract_typescript

    python_extractors = {
        Language.PYTHON: extract_python,
        Language.JAVASCRIPT: extract_javascript,
        Language.TYPESCRIPT: extract_typescript,
        Language.JAVA: extract_java,
        Language.CPP: extract_cpp,
        Language.RUST: extract_rust,
        Language.GO: extract_go,
    }

    python_extractors.update({Language(name): extract_structural for name in GRAMMARS})

    if not HAS_RUST or os.environ.get("GRAPHICIAN_NATIVE_EXTRACTORS", "1") == "0":
        return python_extractors

    from .._extract.extractors import extract_cpp_file as native_cpp
    from .._extract.extractors import extract_go_file as native_go
    from .._extract.extractors import extract_java_file as native_java
    from .._extract.extractors import extract_javascript_file as native_javascript
    from .._extract.extractors import extract_rust_file as native_rust
    from .._extract.extractors import extract_typescript_file as native_typescript
    native_extractors = {
        Language.JAVASCRIPT: native_javascript,
        Language.TYPESCRIPT: native_typescript,
        Language.JAVA: native_java,
        Language.CPP: native_cpp,
        Language.RUST: native_rust,
        Language.GO: native_go,
    }

    def with_fallback(language: Language):
        native = native_extractors[language]
        fallback = python_extractors[language]

        def extract(path, graph, **kwargs):
            fragment = Graph()
            try:
                native(path, fragment, **kwargs)
            except Exception as exc:  # noqa: BLE001 -- native extractor raises backend-specific errors
                logger.warning(
                    "Native %s extraction failed for %s; using Python fallback: %s",
                    language.value,
                    path,
                    exc,
                )
                fallback(path, graph, **kwargs)
            else:
                graph.merge(fragment)

        return extract

    return {
        language: (
            python_extractors[language]
            if language not in native_extractors
            else with_fallback(language)
        )
        for language in python_extractors
    }


_DEDICATED_EXTRACTORS: dict[Language, Any] = _dedicated_extractors()


class ExtractionPipeline:
    """Main extraction pipeline.

    Walks a source tree, parses files with tree-sitter, extracts symbols
    and relationships, and populates a Graph.
    """

    def __init__(
        self,
        registry: LanguageRegistry,
        *,
        strict: bool = False,
        workers: int | None = None,
        processes: bool = False,
    ) -> None:
        """``processes`` extracts large file sets in worker processes.

        Leave it off when the calling program cannot safely be re-imported by a
        child process, such as a script without a ``__main__`` guard.
        """
        self.registry = registry
        self.strict = strict
        # Tree-sitter releases enough native work for a small thread-level
        # gain, but larger pools lose time to fragment merging and scheduling.
        self.workers = 2 if workers is None else max(1, workers)
        # An explicit ``workers=1`` always means serial extraction.
        self.processes = processes and workers != 1
        self._requested_workers = workers
        self.graph = Graph()
        self._file_hashes: dict[str, str] = {}  # path → sha256
        self._cache: FragmentCache | None = None

    # ── File discovery ───────────────────────────────────────────────

    def discover_files(
        self,
        root: Path,
        exclude: set[str] | None = None,
    ) -> list[Path]:
        """Discover source files under root.

        Respects .gitignore and .graphicianignore. Skips generated directories.
        """
        explicit_exclude = exclude or set()
        explicit_literals, _ = _split_exclude_patterns(explicit_exclude)
        exclude = explicit_exclude | DEFAULT_EXCLUDES
        root = root.resolve()
        files: list[Path] = []
        ignore_patterns: list[str] = []

        # Graphician-specific rules override the repository's Git defaults.
        for ignore_file in (root / ".gitignore", root / ".graphicianignore"):
            if not ignore_file.exists():
                continue
            for line in ignore_file.read_text(errors="replace").splitlines():
                line = line.strip()
                if line and not line.startswith("#"):
                    ignore_patterns.append(line)

        # Prune default build/dependency directories before descending.
        # os.walk still descends into excluded trees such as target/ and
        # node_modules/, which can dominate discovery time even though none
        # of their files are retained.
        exclude_literals, exclude_globs = _split_exclude_patterns(exclude)
        rules = _compile_ignore_patterns(ignore_patterns)
        can_prune_ignored = not any(rule.negated for rule in rules)
        supported_extensions = self.registry.supported_extensions() | DOCUMENT_SUFFIXES
        for directory, dirnames, filenames in os.walk(root, topdown=True):
            relative_dir = os.path.relpath(directory, root).replace(os.sep, "/")
            prefix = "" if relative_dir == "." else relative_dir + "/"
            dirnames[:] = [
                name
                for name in dirnames
                if (os.path.normcase(name) not in exclude_literals
                    or (name in {"venv", "env"} and os.path.normcase(name) not in explicit_literals
                        and os.path.isfile(os.path.join(directory, name, "__init__.py"))
                        and not os.path.isfile(os.path.join(directory, name, "pyvenv.cfg"))
                        and not os.path.isdir(os.path.join(directory, name, "conda-meta"))))
                and not any(glob.match(os.path.normcase(name)) for glob in exclude_globs)
                and not (can_prune_ignored and _is_ignored(prefix + name, rules, is_dir=True))
            ]
            directory_path = Path(directory)
            for filename in filenames:
                if (os.path.splitext(filename)[1].lower() not in supported_extensions
                        and filename.lower() not in MANIFEST_NAMES):
                    continue
                if _is_ignored(prefix + filename, rules):
                    continue
                files.append(directory_path / filename)

        return sorted(files)

    def is_supported(self, path: Path) -> bool:
        return (
            path.suffix.lower() in self.registry.supported_extensions() | DOCUMENT_SUFFIXES
            or path.name.lower() in MANIFEST_NAMES
        )

    # ── Main extraction ──────────────────────────────────────────────

    @gc_paused()
    def build(self, root: Path, fragments: FragmentCache | None = None) -> Graph:
        """Full graph build from a project root.

        With ``fragments``, files whose content has not changed are replayed
        from it instead of parsed, and newly parsed files are added to it.
        Every repository-wide pass still runs, so the graph matches a build
        without it.

        1. Discover files
        2. Parse each file with tree-sitter
        3. Extract nodes (files, functions, classes, etc.)
        4. Extract edges (defines, calls, imports, etc.)
        5. Resolve calls
        6. Build flows
        """
        root = root.resolve()
        self.graph = Graph()
        self._file_hashes = {}
        self._cache = fragments
        files = self.discover_files(root)
        logger.info("Discovered %d source files in %s", len(files), root)

        self._process_files(files, root)
        self._cache = None

        # Post-extraction: resolve calls, resolve types, detect patterns, build flows
        self._resolve_calls()
        self._resolve_type_placeholders()
        self._derive_tested_by_edges()
        resolve_ts_path_aliases(self.graph, root)
        resolve_mentions(self.graph)
        # Edge quality filtering
        self._filter_cross_language_phantoms()
        self._dedup_generic_relations()
        self._create_stub_nodes()

        logger.info(
            "Graph built: %d nodes, %d edges",
            self.graph.node_count(),
            self.graph.edge_count(),
        )
        return self.graph

    def resolve_contribution(self, graph: Graph) -> None:
        """Run the passes whose results an unchanged interface leaves open.

        For comparing two versions of a file against the other files'
        interfaces: type, path-alias and mention results cannot differ then.
        """
        self.graph = graph
        self._resolve_calls()
        # Placeholders of the other files, whose calls are left out here.
        graph.remove_nodes([
            nid for nid, node in graph.nodes()
            if node.qualified_name.startswith("call::")
            and not any(graph.in_neighbors(nid)) and not any(graph.out_neighbors(nid))
        ])
        self._derive_tested_by_edges()
        self._filter_cross_language_phantoms()
        self._dedup_generic_relations()

    def _process_files(self, files: list[Path], root: Path) -> None:
        """Merge each file's fragment in discovery order, reusing saved ones.

        The order keeps node IDs and serialized output deterministic, however
        the fragments were obtained. Merging drops repeated edges.
        """
        cache = self._cache
        saved: dict[Path, tuple[str, str]] = {}
        if cache is not None:
            for path in files:
                name = path.relative_to(root).as_posix()
                try:
                    digest = hashlib.sha256(path.read_bytes()).hexdigest()
                except OSError:
                    continue
                if cache.has(name, digest):
                    saved[path] = (name, digest)
        fresh = self._extract_all([path for path in files if path not in saved], root)
        for path in files:
            if path in saved:
                name, digest = saved[path]
                fragment = cache.get(name, digest) if cache is not None else None
                assert fragment is not None
                self._file_hashes[name] = digest
            else:
                fragment, file_hashes = next(fresh)
                self._file_hashes.update(file_hashes)
                # An empty fragment may be a failed extraction; try it again later.
                if cache is not None and fragment.node_count():
                    payload = encode_fragment(fragment)
                    for name, digest in file_hashes.items():
                        cache.put(name, digest, payload)
            self.graph.merge(fragment)

    def _extract_all(
        self, files: list[Path], root: Path,
    ) -> Iterator[tuple[Graph, dict[str, str]]]:
        """Yield one fragment and its file hash per file, in order."""
        workers = self._requested_workers or worker_count()
        if self.processes and workers > 1 and len(files) >= MIN_FILES:
            done = 0
            try:
                for result in extract_in_processes(
                    files, root, self.registry.languages, strict=self.strict, workers=workers,
                ):
                    yield result
                    done += 1
                return
            except (BrokenExecutor, OSError, PicklingError) as exc:
                logger.warning("Worker processes failed (%s); extracting in this process", exc)
                files = files[done:]
        if self.workers == 1 or len(files) < 2:
            for file_path in files:
                yield self.extract_file(file_path, root)
            return

        extract = partial(self._extract_fragment, root=root)
        with ThreadPoolExecutor(max_workers=min(self.workers, len(files))) as executor:
            yield from executor.map(extract, files)

    def extract_file(self, file_path: Path, root: Path) -> tuple[Graph, dict[str, str]]:
        """Extract one file with this pipeline into a separate fragment."""
        graph, self.graph = self.graph, Graph()
        hashes, self._file_hashes = self._file_hashes, {}
        try:
            self._process_file(file_path, root)
        finally:
            fragment, self.graph = self.graph, graph
            file_hashes, self._file_hashes = self._file_hashes, hashes
        return fragment, file_hashes

    def _extract_fragment(self, file_path: Path, *, root: Path) -> tuple[Graph, dict[str, str]]:
        fragment = ExtractionPipeline(self.registry, strict=self.strict, workers=1)
        fragment._process_file(file_path, root)
        return fragment.graph, fragment._file_hashes

    def _node_file(self, node: Node, root: Path) -> str | None:
        """Recover file ownership for definitions and synthetic local nodes."""
        if node.kind == NodeKind.FLOW:
            return None
        if node.source_uri and node.source_uri != ".":
            path = Path(node.source_uri.replace("\\", "/"))
            if path.is_absolute():
                try:
                    return path.relative_to(root).as_posix()
                except ValueError:
                    return None
            return path.as_posix()
        # Data-flow variables have no source URI, but embed their owner qname.
        if "file::" in node.qualified_name:
            return node.qualified_name.split("file::", 1)[1].split("::", 1)[0]
        return None

    @gc_paused()
    def update(
        self,
        root: Path,
        existing: Graph,
        changed: list[str],
        deleted: list[str],
        *,
        file_hashes: dict[str, str] | None = None,
    ) -> Graph:
        """Replace changed files and their transitive reverse dependencies.

        Re-extract dependents before resolution: removing a callee also removes
        incoming edges from unchanged callers. Reuse hashes already collected
        by the CLI to avoid a second repository-wide filesystem scan.
        """
        root = root.resolve()
        self.graph = existing
        self._cache = None
        if not changed and not deleted:
            if file_hashes is not None:
                self._file_hashes = dict(file_hashes)
            return existing

        def relative(value: str) -> str:
            path = Path(value.replace("\\", "/"))
            return path.relative_to(root).as_posix() if path.is_absolute() else path.as_posix()

        deleted_paths = {relative(path) for path in deleted}
        touched = {relative(path) for path in changed} | deleted_paths
        owners = {nid: self._node_file(node, root) for nid, node in existing.nodes()}
        dependents: dict[str, set[str]] = defaultdict(set)
        for _, src, dst, edge in existing.edges():
            if edge.kind == EdgeKind.TESTED_BY:
                continue  # This is the reverse of a call dependency.
            source, target = owners.get(src), owners.get(dst)
            if source is not None and target is not None and source != target:
                dependents[target].add(source)
        # Import nodes are symbolic and often have no file ownership. Resolve
        # their module paths separately so changing a forwarding file also
        # invalidates consumers whose call edges skip straight to a definition.
        import_references: set[tuple[str, str]] = set()
        for _, src, _, edge in existing.edges():
            source = owners.get(src)
            module = edge.properties.get("module_path")
            if edge.kind is not EdgeKind.IMPORTS or source is None or not isinstance(module, str):
                continue
            references = {module}
            loaded = edge.properties.get("loaded_module")
            if isinstance(loaded, str):
                references.add(loaded)
            if Path(source).suffix == ".py":
                symbols = edge.properties.get("imported_symbols", {})
                if isinstance(symbols, dict):
                    references.update(module.rstrip(".") + "." + original for original in symbols.values()
                                      if isinstance(original, str) and original != "*")
            import_references.update((source, reference) for reference in references)
        affected = set(touched)
        queue = deque(sorted(touched))
        while queue:
            target = queue.popleft()
            # Match only reached paths, rather than all imports against every
            # repository file. Most updates affect a small dependency closure.
            dependents[target].update(source for source, reference in import_references
                                      if source != target
                                      and _module_matches_source(reference, source, target, exact=True))
            for dependent in sorted(dependents.get(target, ())):
                if dependent not in affected:
                    affected.add(dependent)
                    queue.append(dependent)

        # Shared document/package nodes require a clean rebuild.
        if any(Path(path).suffix.lower() in DOCUMENT_SUFFIXES
               or Path(path).name.lower() in MANIFEST_NAMES for path in affected):
            return self.build(root)

        self._file_hashes = dict(file_hashes) if file_hashes is not None else {
            path.relative_to(root).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
            for path in self.discover_files(root)
        }
        # Older databases store flows and framework patterns; both summarize the
        # whole graph and would go stale, so drop them.
        remove_ids = [nid for nid, node in existing.nodes()
                      if node.kind == NodeKind.FLOW or owners[nid] in affected
                      or node.qualified_name.startswith("pattern::")]
        self.graph.remove_nodes(remove_ids)

        # Removal can isolate shared synthetic import/call nodes. Keeping them
        # would retain obsolete module names that a clean build no longer has.
        isolated = [nid for nid, node in self.graph.nodes()
                    if node.qualified_name.startswith(("module::", "call::", "type::", "stub::"))
                    and not any(self.graph.in_neighbors(nid)) and not any(self.graph.out_neighbors(nid))]
        self.graph.remove_nodes(isolated)

        files = [root / path for path in sorted(affected)
                 if path not in deleted_paths
                 and (root / path).is_file() and self.is_supported(root / path)]
        self._process_files(files, root)
        self._resolve_calls()
        self._resolve_type_placeholders()
        self._derive_tested_by_edges()
        resolve_ts_path_aliases(self.graph, root)
        resolve_mentions(self.graph)
        self._filter_cross_language_phantoms()
        self._dedup_generic_relations()
        self._create_stub_nodes()
        return self.graph

    def _process_file(self, file_path: Path, root: Path) -> None:
        """Parse a single file and extract symbols."""
        rel_path = file_path.relative_to(root)
        try:
            raw = file_path.read_bytes()
        except (OSError, UnicodeError):
            if self.strict:
                raise
            return
        self._file_hashes[rel_path.as_posix()] = hashlib.sha256(raw).hexdigest()

        suffix = file_path.suffix.lower()
        if file_path.name.lower() in MANIFEST_NAMES:
            extract_manifest(file_path, self.graph)
            return
        if suffix in DOCUMENT_SUFFIXES:
            try:
                if suffix in {".md", ".markdown"}:
                    extract_markdown(file_path, self.graph)
                elif suffix in {".html", ".htm"}:
                    extract_html(file_path, self.graph)
                else:
                    extract_svg(file_path, self.graph)
            except (ImportError, OSError, UnicodeError) as exc:
                if self.strict:
                    raise
                logger.warning("Could not extract document %s: %s", file_path, exc)
            return

        spec = self.registry.get_spec(file_path)
        if spec is None:
            return

        file_key = f"file::{rel_path}"
        file_hash = self._file_hashes[rel_path.as_posix()]

        # Each language has a dedicated tree-sitter extractor with grammar-
        # correct symbol, call, import, and inheritance handling. Pass the
        # pipeline's path-qualified file key so equal stems in different
        # directories cannot collide when fragments are merged. The
        # extractor reads the file itself, so the shared bytes above are
        # used only for hashing and the generic fallback below.
        extractor = _DEDICATED_EXTRACTORS.get(spec.name)
        if extractor is not None:
            extractor(file_path, self.graph, file_qn=file_key, source_path=rel_path)
            return

        source = raw.decode("utf-8") if self.strict else raw.decode("utf-8", errors="replace")

        # Fallback generic walker for languages without a dedicated extractor.
        file_node = Node.new(NodeKind.FILE, file_key)
        file_node = file_node.with_source(
            str(rel_path), 0, source.count("\n") + 1
        )
        file_node = file_node.with_source_text(source)
        file_node = file_node.with_property("hash", file_hash)
        file_node = file_node.with_property("language", spec.name)
        self.graph.add_node(file_node)

        # Parse with tree-sitter
        parser = spec.parser_factory()
        tree = parser.parse(source.encode("utf-8"))

        # Extract symbols based on language spec
        self._extract_symbols(
            tree, source, file_path, rel_path, spec, file_key
        )

        # Extract imports
        if spec.extract_imports:
            self._extract_imports(tree, source, file_key, spec)

        # Extract calls
        if spec.extract_calls:
            self._extract_calls(tree, source, file_key, spec)

        # Extract inheritance
        if spec.extract_inheritance:
            self._extract_inheritance(tree, source, file_key, spec)

    # ── Symbol extraction ────────────────────────────────────────────

    def _extract_symbols(
        self,
        tree: Any,
        source: str,
        file_path: Path,
        rel_path: Path,
        spec: Any,
        file_key: str,
    ) -> None:
        """Extract function, class, and type symbols from AST."""
        root = tree.root_node
        self._walk_symbols(root, source, rel_path, spec, file_key, depth=0)

    def _walk_symbols(
        self,
        node: Any,
        source: str,
        rel_path: Path,
        spec: Any,
        file_key: str,
        depth: int,
        parent_qname: str | None = None,
    ) -> None:
        """Recursively walk AST nodes to extract symbols."""
        node_type = node.type
        # Determine module path from qualified name
        module_path = self._module_path(rel_path)

        method_types = (
            "method_definition",
            "method_declaration",
            "constructor_declaration",
        )
        if node_type in ("function_definition", "function_declaration", *method_types):
            name_node = None
            for child in node.children:
                if child.type in ("identifier", "name", "property_identifier"):
                    name_node = child
                    break
            if name_node is None and hasattr(node, "field_dict"):
                name_node = node.field_dict.get("name")

            if name_node is not None:
                prefix = parent_qname or f"{file_key}::{module_path}"
                qname = f"{prefix}::{name_node.text.decode()}"
                kind = (
                    NodeKind.METHOD
                    if parent_qname or node_type in method_types
                    else NodeKind.FUNCTION
                )
                func_node = Node.new(kind, qname)
                func_node = func_node.with_source(
                    str(rel_path),
                    node.start_point[0] + 1,
                    node.end_point[0] + 1,
                )
                func_node = func_node.with_source_text(
                    self._extract_body(source, node)
                )
                func_node = func_node.with_property(
                    "line_count", node.end_point[0] - node.start_point[0]
                )
                if _is_test_symbol(rel_path, func_node.name):
                    func_node = func_node.with_property("is_test", True)
                self.graph.add_node(func_node)

                # Add defines edge from file
                self.graph.add_edge(
                    self.graph.find_by_qname(file_key) or NodeId(-1),
                    self.graph.find_by_qname(qname) or NodeId(-1),
                    Edge.extracted(EdgeKind.DEFINES),
                )

                # Add member_of edge if parent is a class
                if parent_qname:
                    self.graph.add_edge(
                        self.graph.find_by_qname(qname) or NodeId(-1),
                        self.graph.find_by_qname(parent_qname) or NodeId(-1),
                        Edge.extracted(EdgeKind.MEMBER_OF),
                    )

        elif node_type in ("class_definition", "class_declaration"):
            name_node = None
            for child in node.children:
                if child.type in ("identifier", "name"):
                    name_node = child
                    break
            if name_node is None and hasattr(node, "field_dict"):
                name_node = node.field_dict.get("name")

            if name_node is not None:
                prefix = parent_qname or f"{file_key}::{module_path}"
                qname = f"{prefix}::{name_node.text.decode()}"
                class_node = Node.new(NodeKind.CLASS, qname)
                class_node = class_node.with_source(
                    str(rel_path),
                    node.start_point[0] + 1,
                    node.end_point[0] + 1,
                )
                class_node = class_node.with_source_text(
                    self._extract_body(source, node)
                )
                self.graph.add_node(class_node)

                self.graph.add_edge(
                    self.graph.find_by_qname(file_key) or NodeId(-1),
                    self.graph.find_by_qname(qname) or NodeId(-1),
                    Edge.extracted(EdgeKind.DEFINES),
                )

                # Walk children for methods
                for child in node.children:
                    if child.type in (
                        "body",
                        "block",
                        "member_declarations",
                        "class_body",
                        "fields",
                    ):
                        self._walk_symbols(
                            child, source, rel_path, spec, file_key,
                            depth + 1, parent_qname=qname,
                        )
                        break

        elif node_type in ("module", "program", "source_file"):
            # Top-level node — walk children
            for child in node.children:
                self._walk_symbols(
                    child, source, rel_path, spec, file_key, depth,
                    parent_qname=parent_qname,
                )
        else:
            for child in node.children:
                if child.is_named:
                    self._walk_symbols(
                        child,
                        source,
                        rel_path,
                        spec,
                        file_key,
                        depth,
                        parent_qname=parent_qname,
                    )

    def _module_path(self, rel_path: Path) -> str:
        """Convert file path to module path.

        Python: file.py → file
        TypeScript: src/foo/bar.ts → src.foo.bar
        """
        parts = list(rel_path.parts)
        # Remove extension from last part
        if parts:
            parts[-1] = parts[-1].rsplit(".", 1)[0]

        # Determine separator based on directory structure
        if parts[0] in ("src", "lib"):
            return ".".join(parts[1:]) if len(parts) > 1 else parts[0]
        return ".".join(parts)

    def _extract_body(self, source: str, node: Any) -> str:
        """Extract the body text of an AST node."""
        start = node.start_byte
        end = node.end_byte
        if start >= end:
            return ""
        return source[start:end]

    # ── Import extraction ────────────────────────────────────────────

    def _extract_imports(
        self,
        tree: Any,
        source: str,
        file_key: str,
        spec: Any,
    ) -> None:
        """Extract import statements and create Import edges."""
        self._walk_imports(tree.root_node, source, file_key, spec)

    def _walk_imports(self, node: Any, source: str, file_key: str, spec: Any) -> None:
        """Recursively find import nodes."""
        node_type = node.type

        # Python: import X, from X import Y
        if node_type in ("import_statement", "import_from_statement"):
            self._parse_import_node(node, file_key)

        # TypeScript/JS: import X from 'Y', require('Y')
        elif node_type in ("import_declaration", "call_expression"):
            if node_type == "call_expression":
                # Check for require()
                func = node.child_by_field_name("function")
                if func and func.text.decode() == b"require":
                    self._parse_require_node(node, file_key)
            else:
                self._parse_ts_import_node(node, file_key)

        for child in node.children:
            self._walk_imports(child, source, file_key, spec)

    def _parse_import_node(self, node: Any, file_key: str) -> None:
        """Parse a Python-style import node."""
        # from X import Y
        if node.type == "import_from_statement":
            module = node.child_by_field_name("module")
            if module:
                module_name = module.text.decode()
                import_qname = f"import::{module_name}"
                import_node = Node.new(NodeKind.MODULE, import_qname)
                self.graph.add_node(import_node)
                self.graph.add_edge(
                    self.graph.find_by_qname(file_key) or NodeId(-1),
                    self.graph.find_by_qname(import_qname) or NodeId(-1),
                    Edge.extracted(EdgeKind.IMPORTS),
                )

        # import X
        elif node.type == "import_statement":
            name_node = node.child_by_field_name("name")
            if name_node:
                module_name = name_node.text.decode()
                import_qname = f"import::{module_name}"
                import_node = Node.new(NodeKind.MODULE, import_qname)
                self.graph.add_node(import_node)
                self.graph.add_edge(
                    self.graph.find_by_qname(file_key) or NodeId(-1),
                    self.graph.find_by_qname(import_qname) or NodeId(-1),
                    Edge.extracted(EdgeKind.IMPORTS),
                )

    def _parse_ts_import_node(self, node: Any, file_key: str) -> None:
        """Parse a TypeScript/JS import declaration."""
        # Extract module specifier
        for child in node.children:
            if child.type == "string" or child.type == "module_specifier":
                module = child.text.decode().strip("'\"")
                import_qname = f"import::{module}"
                import_node = Node.new(NodeKind.MODULE, import_qname)
                self.graph.add_node(import_node)
                self.graph.add_edge(
                    self.graph.find_by_qname(file_key) or NodeId(-1),
                    self.graph.find_by_qname(import_qname) or NodeId(-1),
                    Edge.extracted(EdgeKind.IMPORTS),
                )
                break

    def _parse_require_node(self, node: Any, file_key: str) -> None:
        """Parse a require() call."""
        args = node.child_by_field_name("arguments")
        if args:
            for child in args.children:
                if child.type == "string":
                    module = child.text.decode().strip("'\"")
                    import_qname = f"import::{module}"
                    import_node = Node.new(NodeKind.MODULE, import_qname)
                    self.graph.add_node(import_node)
                    self.graph.add_edge(
                        self.graph.find_by_qname(file_key) or NodeId(-1),
                        self.graph.find_by_qname(import_qname) or NodeId(-1),
                        Edge.extracted(EdgeKind.IMPORTS),
                    )
                    break

    # ── Call extraction ──────────────────────────────────────────────

    def _extract_calls(
        self,
        tree: Any,
        source: str,
        file_key: str,
        spec: Any,
    ) -> None:
        """Extract function calls from AST."""
        file_id = self.graph.find_by_qname(file_key)
        if file_id is not None:
            self._walk_calls(tree.root_node, source, file_key, file_id)

    def _walk_calls(
        self,
        node: Any,
        source: str,
        file_key: str,
        caller_id: NodeId,
    ) -> None:
        """Recursively find call expressions."""
        node_type = node.type

        if node_type in (
            "function_definition",
            "function_declaration",
            "method_definition",
            "method_declaration",
            "constructor_declaration",
        ):
            definition_id = self._definition_id(node, file_key)
            if definition_id is not None:
                caller_id = definition_id

        if node_type in ("call_expression", "call"):
            self._parse_call_node(node, caller_id)
        for child in node.children:
            self._walk_calls(child, source, file_key, caller_id)

    def _definition_id(self, node: Any, file_key: str) -> NodeId | None:
        name_node = node.child_by_field_name("name")
        if name_node is None:
            return None
        name = name_node.text.decode("utf-8", errors="replace")
        line = node.start_point[0] + 1
        for node_id, candidate in self.graph.nodes():
            if (
                candidate.qualified_name.startswith(f"{file_key}::")
                and candidate.name == name
                and candidate.line_start == line
                and candidate.kind in (NodeKind.FUNCTION, NodeKind.METHOD)
            ):
                return node_id
        return None

    def _parse_call_node(self, node: Any, caller_id: NodeId) -> None:
        """Parse a call expression and record the call."""
        func = node.child_by_field_name("function")
        if func is None:
            return

        call_text = func.text.decode("utf-8", errors="replace")
        name = call_text.rsplit(".", 1)[-1]
        from .call_resolution import should_suppress_call_placeholder

        if not name or should_suppress_call_placeholder(name):
            return

        target_qname = f"call::{name}"
        call_node = Node.new(NodeKind.FUNCTION, target_qname)
        target_id = self.graph.add_node(call_node)
        edge = Edge.ambiguous(EdgeKind.CALLS)
        if "." in call_text:
            edge = edge.with_property("call_receiver", call_text.rsplit(".", 1)[0])
        self.graph.add_edge(caller_id, target_id, edge)

    # ── Inheritance extraction ───────────────────────────────────────

    def _extract_inheritance(
        self,
        tree: Any,
        source: str,
        file_key: str,
        spec: Any,
    ) -> None:
        """Extract class inheritance relationships."""
        self._walk_inheritance(tree.root_node, source, file_key)

    def _walk_inheritance(
        self, node: Any, source: str, file_key: str, class_qname: str | None = None,
    ) -> None:
        """Find inheritance declarations.

        Tracks the current class node so that INHERITS edges point from
        the class to its bases (matching ariadne-rust's emit_python_bases
        behaviour), instead of from the file node.
        """
        node_type = node.type

        # Python: class Foo(Bar, Baz)
        if node_type == "class_definition":
            # First, find the class name node
            class_name = None
            for child in node.children:
                if child.type in ("identifier", "name"):
                    class_name = child.text.decode()
                    break
            if class_name is not None:
                class_qname = f"{file_key}::{class_name}"

            # Now extract bases
            for child in node.children:
                if child.type == "parameters":
                    for base in child.children:
                        if base.type == "identifier" or base.type == "dotted_name":
                            base_name = base.text.decode()
                            # Use type:: prefix for base classes (matches ariadne-rust)
                            base_qname = f"type::{base_name}"
                            base_node = Node.new(NodeKind.CLASS, base_qname)
                            self.graph.add_node(base_node)
                            # Edge goes from the class, not the file
                            class_id = (
                                self.graph.find_by_qname(class_qname)
                                if class_qname is not None else None
                            )
                            base_id = self.graph.find_by_qname(base_qname)
                            if class_id is not None and base_id is not None:
                                self.graph.add_edge(
                                    class_id,
                                    base_id,
                                    Edge.extracted(EdgeKind.INHERITS),
                                )
                    break

        # TypeScript: class Foo extends Bar
        elif node_type == "class_declaration":
            # First, find the class name node
            class_name = None
            for child in node.children:
                if child.type in ("identifier", "name"):
                    class_name = child.text.decode()
                    break
            if class_name is not None:
                class_qname = f"{file_key}::{class_name}"

            for child in node.children:
                if child.type == "heritage_clause":
                    for base in child.children:
                        if base.type == "identifier":
                            base_name = base.text.decode()
                            base_qname = f"type::{base_name}"
                            base_node = Node.new(NodeKind.CLASS, base_qname)
                            self.graph.add_node(base_node)
                            class_id = (
                                self.graph.find_by_qname(class_qname)
                                if class_qname is not None else None
                            )
                            base_id = self.graph.find_by_qname(base_qname)
                            if class_id is not None and base_id is not None:
                                self.graph.add_edge(
                                    class_id,
                                    base_id,
                                    Edge.extracted(EdgeKind.INHERITS),
                                )

        for child in node.children:
            self._walk_inheritance(child, source, file_key, class_qname)

    # ── Post-extraction ──────────────────────────────────────────────

    def _resolve_calls(self) -> None:
        """Resolve call:: placeholders via 7-tier heuristic resolver + cross-language (Tier 8)."""
        resolved = resolve_call_placeholders(self.graph)
        logger.info("Call resolution: %d resolved", resolved)
        # Tier 7: library stubs — resolve remaining call:: placeholders
        # against known library type methods (Vec, HashMap, list, dict, etc.)
        stub_stats = resolve_library_stubs_batch(self.graph)
        if stub_stats["resolved"]:
            logger.info(
                "Library stub resolution: %d resolved, %d remaining",
                stub_stats["resolved"],
                stub_stats["unresolved_remaining"],
            )

        # Tier 8: Cross-language call resolution
        try:
            cross_stats = self._enrich_cross_language()
            if cross_stats.get("resolved", 0):
                logger.info(
                    "Cross-language resolution: %d resolved, %d remaining",
                    cross_stats["resolved"],
                    cross_stats.get("unresolved_remaining", 0),
                )
        except Exception:
            logger.warning("Cross-language resolution failed", exc_info=True)

    def _resolve_type_placeholders(self) -> None:
        """Resolve type:: placeholders left by supertype extraction."""
        resolved = resolve_type_placeholders(self.graph)
        if resolved:
            logger.info("Type resolution: %d edges rewired", resolved)

    def _enrich_cross_language(self) -> dict[str, int]:
        """Run cross-language call resolution (Tier 8)."""
        from .cross_language import enrich_with_cross_language_data
        return enrich_with_cross_language_data(self.graph)

    def _derive_tested_by_edges(self) -> None:
        """Reverse every test_fn -[CALLS]-> production_fn edge into a
        production_fn -[TESTED_BY]-> test_fn edge.

        "Test" is the *calling* node having is_test=true. Placeholder
        targets (qualified names starting with "call::") are ignored —
        they're never real definitions. Idempotent: an existing TESTED_BY
        edge between the same pair is left alone.
        """
        existing = {
            (source_id, target_id)
            for _, source_id, target_id, edge in self.graph.edges()
            if edge.kind == EdgeKind.TESTED_BY
        }

        seen: set[tuple[NodeId, NodeId]] = set()
        for _, source_id, target_id, edge in list(self.graph.edges()):
            if edge.kind != EdgeKind.CALLS:
                continue
            source = self.graph.node(source_id)
            target = self.graph.node(target_id)
            if source is None or target is None:
                continue
            if not source.properties.get("is_test"):
                continue
            if target.properties.get("is_test"):
                continue
            if target.qualified_name.startswith("call::"):
                continue
            pair = (target_id, source_id)
            if pair in existing or pair in seen:
                continue
            seen.add(pair)
            self.graph.add_edge(target_id, source_id, Edge.extracted(EdgeKind.TESTED_BY))

    # ── Edge quality filtering ──────────────────────────────────────

    def _filter_cross_language_phantoms(self) -> None:
        """Remove cross-language phantom edges.

        Unresolved `call::name` targets can accidentally bind to same-named
        nodes in other languages (e.g. Python `import time` → `time.ts`).
        We drop `calls`, `imports`, and `mentions` edges when both
        endpoints are from different language families.

        Edges survive when both endpoints are in the same family (JS/TS
        imports, C/C++ header calls), are between a code node and a
        non-code node (e.g. file → document), or when one endpoint has no
        language (documents, concepts).
        """
        def _family(nid: NodeId) -> str | None:
            node = self.graph.node(nid)
            if node is None:
                return None
            src = node.source_uri or ""
            ext = src.rsplit(".", 1)[-1] if "." in src else ""
            return _LANG_FAMILY.get(ext)

        for _, src_id, dst_id, edge in list(self.graph.edges()):
            if edge.kind.value not in _PHANTOM_RELATIONS:
                continue
            fam_src = _family(src_id)
            fam_dst = _family(dst_id)
            if fam_src is None or fam_dst is None:
                continue
            if fam_src == fam_dst:
                continue
            self.graph.remove_edge_by_kind(src_id, dst_id, edge.kind)
        kept = sum(
            1
            for _, _, _, e in self.graph.edges()
            if e.kind.value in _PHANTOM_RELATIONS
        )
        logger.info(
            "Cross-language phantom filter: %d edges remain after filtering",
            kept,
        )

    def _dedup_generic_relations(self) -> None:
        """Deduplicate edges where generic relations lose to specific ones.

        When the same node pair has both a specific relation (e.g. `calls`)
        and a generic one (e.g. `mentions`, `describes`), keep only the
        specific relation and drop the generic one.
        """
        pair_edges: dict[tuple[NodeId, NodeId], list[Edge]] = {}
        for _, src_id, dst_id, edge in self.graph.edges():
            key = (src_id, dst_id)
            pair_edges.setdefault(key, []).append(edge)

        for (src_id, dst_id), edges in pair_edges.items():
            has_specific = any(
                e.kind.value not in _GENERIC_RELATIONS for e in edges
            )
            if has_specific:
                for edge in edges:
                    if edge.kind.value in _GENERIC_RELATIONS:
                        self.graph.remove_edge_by_kind(src_id, dst_id, edge.kind)

    def _create_stub_nodes(self) -> int:
        """Create stub nodes for edges that point to non-existent targets.

        Import and call edges may reference symbols not extracted from the
        project (stdlib, third-party, external). Instead of dropping these
        edges, we mint lightweight stub nodes so connectivity is preserved.
        """
        stub_count = 0

        for _, src_id, dst_id, edge in list(self.graph.edges()):
            dst = self.graph.node(dst_id)
            if dst is not None:
                continue
            # Dangling edge: remove it and create a stub node instead
            stub_name = f"{edge.kind.value}::{dst_id}"
            stub = Node.new(
                NodeKind.MODULE if edge.kind == EdgeKind.IMPORTS
                else NodeKind.FUNCTION,
                stub_name,
            ).with_property("_stub", True)
            stub_id = self.graph.add_node(stub)
            self.graph.remove_edge_by_kind(src_id, dst_id, edge.kind)
            self.graph.add_edge(src_id, stub_id, Edge(edge.kind, edge.confidence))
            stub_count += 1

        if stub_count:
            logger.info("Created %d stub nodes for dangling import/call edges", stub_count)
        return stub_count
