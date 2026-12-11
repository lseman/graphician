"""Module/source matching and an exact-match candidate index."""

import posixpath
from collections import defaultdict
from collections.abc import Iterable
from pathlib import Path

JS_SUFFIXES = {".js", ".jsx", ".mjs", ".cjs", ".ts", ".tsx", ".mts", ".cts"}
JS_DECLARATION_SUFFIXES = (".d.ts", ".d.mts", ".d.cts")


def _javascript_key(uri: str) -> str:
    normalized = posixpath.normpath(uri.replace("\\", "/"))
    for declaration_suffix in JS_DECLARATION_SUFFIXES:
        if normalized.endswith(declaration_suffix):
            return normalized[:-len(declaration_suffix)]
    suffix = Path(normalized).suffix.lower()
    return normalized[:-len(suffix)] if suffix in JS_SUFFIXES else normalized


def module_matches_source(
    module_path: str, caller_uri: str, candidate_uri: str, *, exact: bool = False,
) -> bool:
    """Match module paths using the caller's language and source location."""
    if Path(caller_uri).suffix.lower() in JS_SUFFIXES:
        if not module_path.startswith(("./", "../")):
            return False
        expected_js = _javascript_key(posixpath.join(posixpath.dirname(caller_uri.replace("\\", "/")), module_path))
        actual = _javascript_key(candidate_uri)
        return actual in {expected_js, expected_js + "/index"}
    candidate = Path(candidate_uri).with_suffix("")
    if candidate.name == "__init__":
        candidate = candidate.parent

    dots = len(module_path) - len(module_path.lstrip("."))
    module_parts = tuple(part for part in module_path.lstrip(".").split(".") if part)
    if dots:
        expected = Path(caller_uri).parent
        for _ in range(max(0, dots - 1)):
            expected = expected.parent
        expected = expected.joinpath(*module_parts)
        expected_parts = expected.parts
        if exact:
            return candidate.parts == expected_parts
        return candidate.parts[: len(expected_parts)] == expected_parts

    if not module_parts:
        return False
    candidate_parts = candidate.parts
    width = len(module_parts)
    if exact:
        return candidate_parts[-width:] == module_parts
    return any(
        candidate_parts[index : index + width] == module_parts
        for index in range(len(candidate_parts) - width + 1)
    )



class ModulePathIndex:
    """Index exact module identities without scanning all project files.

    Python absolute imports match path suffixes to support source roots such
    as ``src/``. Relative imports match full path components. JavaScript uses
    normalized relative paths and the existing extension/index conventions.
    Storage grows with source path depth rather than the number of queries.
    """

    def __init__(self, paths: Iterable[str]):
        self.python_exact: dict[tuple[str, ...], list[str]] = defaultdict(list)
        self.python_suffix: dict[tuple[str, ...], list[str]] = defaultdict(list)
        self.javascript: dict[str, list[str]] = defaultdict(list)
        self.order: dict[str, int] = {}
        for uri in paths:
            if uri in self.order:
                continue
            self.order[uri] = len(self.order)
            candidate = Path(uri).with_suffix("")
            if candidate.name == "__init__":
                candidate = candidate.parent
            parts = candidate.parts
            self.python_exact[parts].append(uri)
            for offset in range(len(parts)):
                self.python_suffix[parts[offset:]].append(uri)
            self.javascript[self._js_key(uri)].append(uri)

    @staticmethod
    def _js_key(uri: str) -> str:
        return _javascript_key(uri)

    @staticmethod
    def _python_candidates(matches: list[str]) -> list[str]:
        # A companion .pyi describes the same module as its implementation.
        # Keep standalone declarations, and preserve ambiguity across roots.
        implementations = {uri[:-3] for uri in matches if uri.endswith(".py")}
        return [uri for uri in matches if not (uri.endswith(".pyi") and uri[:-4] in implementations)]

    def candidates(self, module: str, caller: str) -> list[str]:
        if Path(caller).suffix.lower() in JS_SUFFIXES:
            if not module.startswith(("./", "../")):
                return []
            expected = self._js_key(posixpath.join(posixpath.dirname(caller.replace("\\", "/")), module))
            matches = self.javascript.get(expected, []) + self.javascript.get(expected + "/index", [])
            implementations = [uri for uri in matches if not uri.endswith(JS_DECLARATION_SUFFIXES)]
            # Declaration files describe an unavailable implementation; avoid
            # making a real implementation ambiguous with its companion types.
            return sorted(implementations or matches, key=self.order.__getitem__)
        dots = len(module) - len(module.lstrip("."))
        parts = tuple(part for part in module.lstrip(".").split(".") if part)
        if dots:
            expected_path = Path(caller).parent
            for _ in range(dots - 1):
                expected_path = expected_path.parent
            return self._python_candidates(self.python_exact.get(expected_path.joinpath(*parts).parts, []))
        return self._python_candidates(self.python_suffix.get(parts, [])) if parts else []
