"""Tool-independent, hand-written structural coverage cases.

The source and expected facts are defined together, before any tool is run.
This is a small development suite, not a representative accuracy benchmark.
"""

from __future__ import annotations


def corpus() -> dict:
    files: dict[str, str] = {}
    symbols: list[dict] = []
    edges: list[dict] = []

    def add(language, path, source, definitions, calls=(), inheritance=(), group="shared"):
        files[path] = source
        for name, needle in definitions:
            lines = [i for i, line in enumerate(source.splitlines(), 1) if needle in line]
            if len(lines) != 1:
                raise ValueError((path, name, lines))
            symbols.append({"id": path + "::" + name, "path": path, "name": name,
                            "line": lines[0], "language": language, "group": group})
        for kind, pairs in (("calls", calls), ("inherits", inheritance)):
            for caller, callee in pairs:
                edges.append({"source": path + "::" + caller,
                              "target": path + "::" + callee, "kind": kind})

    add("python", "python/basic.py", '''def py_leaf(value):
    return value + 1
def py_root():
    return py_leaf(1)
def py_unused():
    return 0
class PyBase:
    pass
class PyChild(PyBase):
    pass
''', [("py_leaf", "def py_leaf"), ("py_root", "def py_root"), ("py_unused", "def py_unused"),
      ("PyBase", "class PyBase:"), ("PyChild", "class PyChild(")],
        [("py_root", "py_leaf")], [("PyChild", "PyBase")])
    for language, extension, prefix in [("javascript", "js", "js"), ("typescript", "ts", "ts")]:
        add(language, f"{language}/basic.{extension}", f'''export function {prefix}_leaf(value) {{ return value + 1; }}
export function {prefix}_root() {{ return {prefix}_leaf(1); }}
export function {prefix}_unused() {{ return 0; }}
export class {prefix.upper()}Base {{}}
export class {prefix.upper()}Child extends {prefix.upper()}Base {{}}
''', [(prefix + "_" + name, "function " + prefix + "_" + name) for name in ("leaf", "root", "unused")]
            + [(prefix.upper() + "Base", "class " + prefix.upper() + "Base"),
               (prefix.upper() + "Child", "class " + prefix.upper() + "Child")],
            [(prefix + "_root", prefix + "_leaf")], [(prefix.upper() + "Child", prefix.upper() + "Base")])
    add("go", "go/basic.go", '''package coverage
func GoLeaf(value int) int { return value + 1 }
func GoRoot() int { return GoLeaf(1) }
func GoUnused() int { return 0 }
type GoBase struct {}
type GoChild struct { GoBase }
''', [("GoLeaf", "func GoLeaf"), ("GoRoot", "func GoRoot"), ("GoUnused", "func GoUnused"),
      ("GoBase", "type GoBase"), ("GoChild", "type GoChild")], [("GoRoot", "GoLeaf")])
    add("rust", "rust/basic.rs", '''pub fn rs_leaf(value: i32) -> i32 { value + 1 }
pub fn rs_root() -> i32 { rs_leaf(1) }
pub fn rs_unused() -> i32 { 0 }
pub struct RsBase;
pub struct RsChild;
''', [("rs_leaf", "fn rs_leaf"), ("rs_root", "fn rs_root"), ("rs_unused", "fn rs_unused"),
      ("RsBase", "struct RsBase"), ("RsChild", "struct RsChild")], [("rs_root", "rs_leaf")])
    add("java", "java/JavaBench.java", '''class JavaBase {}
class JavaChild extends JavaBase {}
class JavaBench {
    static int javaLeaf(int value) { return value + 1; }
    static int javaRoot() { return javaLeaf(1); }
    static int javaUnused() { return 0; }
}
''', [("JavaBase", "class JavaBase"), ("JavaChild", "class JavaChild"), ("JavaBench", "class JavaBench"),
      ("javaLeaf", "int javaLeaf"), ("javaRoot", "int javaRoot"), ("javaUnused", "int javaUnused")],
        [("javaRoot", "javaLeaf")], [("JavaChild", "JavaBase")])
    add("cpp", "cpp/basic.cpp", '''int cpp_leaf(int value) { return value + 1; }
int cpp_root() { return cpp_leaf(1); }
int cpp_unused() { return 0; }
struct CppBase {};
struct CppChild : public CppBase {};
''', [("cpp_leaf", "int cpp_leaf"), ("cpp_root", "int cpp_root"), ("cpp_unused", "int cpp_unused"),
      ("CppBase", "struct CppBase"), ("CppChild", "struct CppChild")],
        [("cpp_root", "cpp_leaf")], [("CppChild", "CppBase")])
    add("ruby", "ruby/basic.rb", '''def rb_leaf(value)
  value + 1
end
def rb_root
  rb_leaf(1)
end
def rb_unused
  0
end
class RbBase
end
class RbChild < RbBase
end
''', [("rb_leaf", "def rb_leaf"), ("rb_root", "def rb_root"), ("rb_unused", "def rb_unused"),
      ("RbBase", "class RbBase"), ("RbChild", "class RbChild")],
        [("rb_root", "rb_leaf")], [("RbChild", "RbBase")], group="breadth")
    add("php", "php/basic.php", '''<?php
function php_leaf($value) { return $value + 1; }
function php_root() { return php_leaf(1); }
function php_unused() { return 0; }
class PhpBase {}
class PhpChild extends PhpBase {}
''', [("php_leaf", "function php_leaf"), ("php_root", "function php_root"), ("php_unused", "function php_unused"),
      ("PhpBase", "class PhpBase"), ("PhpChild", "class PhpChild")],
        [("php_root", "php_leaf")], [("PhpChild", "PhpBase")], group="breadth")
    add("csharp", "csharp/Basic.cs", '''class CsBase {}
class CsChild : CsBase {}
class CsBench {
    static int CsLeaf(int value) { return value + 1; }
    static int CsRoot() { return CsLeaf(1); }
    static int CsUnused() { return 0; }
}
''', [("CsBase", "class CsBase"), ("CsChild", "class CsChild"), ("CsBench", "class CsBench"),
      ("CsLeaf", "int CsLeaf"), ("CsRoot", "int CsRoot"), ("CsUnused", "int CsUnused")],
        [("CsRoot", "CsLeaf")], [("CsChild", "CsBase")], group="breadth")
    add("kotlin", "kotlin/Basic.kt", '''fun ktLeaf(value: Int): Int { return value + 1 }
fun ktRoot(): Int { return ktLeaf(1) }
fun ktUnused(): Int { return 0 }
open class KtBase
class KtChild : KtBase()
''', [("ktLeaf", "fun ktLeaf"), ("ktRoot", "fun ktRoot"), ("ktUnused", "fun ktUnused"),
      ("KtBase", "class KtBase"), ("KtChild", "class KtChild")],
        [("ktRoot", "ktLeaf")], [("KtChild", "KtBase")], group="breadth")
    add("swift", "swift/Basic.swift", '''func swiftLeaf(_ value: Int) -> Int { return value + 1 }
func swiftRoot() -> Int { return swiftLeaf(1) }
func swiftUnused() -> Int { return 0 }
class SwiftBase {}
class SwiftChild: SwiftBase {}
''', [("swiftLeaf", "func swiftLeaf"), ("swiftRoot", "func swiftRoot"), ("swiftUnused", "func swiftUnused"),
      ("SwiftBase", "class SwiftBase"), ("SwiftChild", "class SwiftChild")],
        [("swiftRoot", "swiftLeaf")], [("SwiftChild", "SwiftBase")], group="breadth")
    add("lua", "lua/basic.lua", '''function lua_leaf(value)
  return value + 1
end
function lua_root()
  return lua_leaf(1)
end
function lua_unused()
  return 0
end
''', [("lua_leaf", "function lua_leaf"), ("lua_root", "function lua_root"), ("lua_unused", "function lua_unused")],
        [("lua_root", "lua_leaf")], group="breadth")

    files["python/__init__.py"] = ""
    for language, path, source, name, target in [
        ("python", "python/imported.py", "from .basic import py_leaf\ndef py_imported():\n    return py_leaf(1)\n", "py_imported", "python/basic.py::py_leaf"),
        ("javascript", "javascript/imported.js", "import {js_leaf} from './basic.js';\nexport function js_imported() { return js_leaf(1); }\n", "js_imported", "javascript/basic.js::js_leaf"),
        ("typescript", "typescript/imported.ts", "import {ts_leaf} from './basic';\nexport function ts_imported() { return ts_leaf(1); }\n", "ts_imported", "typescript/basic.ts::ts_leaf"),
    ]:
        add(language, path, source, [(name, "def " + name if language == "python" else "function " + name)])
        edges.append({"source": path + "::" + name, "target": target, "kind": "calls"})
    for extension in ("mts", "cts"):
        add("typescript", f"variants/basic.{extension}",
            f"export function {extension}_leaf() {{ return 1; }}\nexport const {extension}_root = () => {extension}_leaf();\n",
            [(extension + "_leaf", "function " + extension + "_leaf"), (extension + "_root", "const " + extension + "_root")],
            [(extension + "_root", extension + "_leaf")], group="variants")
    add("javascript", "variants/view.jsx", "export function JsxLeaf() { return <span/>; }\nexport function JsxRoot() { return JsxLeaf(); }\n",
        [("JsxLeaf", "function JsxLeaf"), ("JsxRoot", "function JsxRoot")], [("JsxRoot", "JsxLeaf")], group="variants")
    add("python", "variants/stubs.pyi", "def stub_api(value: int) -> int: ...\n", [("stub_api", "def stub_api")], group="variants")
    return {"files": files, "symbols": symbols, "edges": edges,
            "closed_call_universe": True,
            "description": "Hand-written development cases; calls among labeled symbols are exhaustive."}
