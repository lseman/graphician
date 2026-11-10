//! Go source extraction.
//! Emits: File, Function, Method, Struct, Interface, TypeAlias, Constant, Variable, Module, Test
//! Edges: Defines, Calls, Imports, Implements, Receiver

use pyo3::prelude::*;
use tree_sitter::{Query, QueryCursor, StreamingIterator};

use super::{result_to_dict, text};
use super::{CallPlaceholder, ExtractedEdge, ExtractedNode, ExtractionResult};

#[pyfunction]
#[pyo3(signature = (source, file_path="", file_qn=""))]
pub fn extract_go_file(
    py: Python,
    source: &[u8],
    file_path: &str,
    file_qn: &str,
) -> PyResult<PyObject> {
    let mut parser = tree_sitter::Parser::new();
    parser
        .set_language(&tree_sitter_go::LANGUAGE.into())
        .map_err(|e| {
            PyErr::new::<pyo3::exceptions::PyRuntimeError, _>(format!(
                "language load failed: {}",
                e
            ))
        })?;
    let source_str = String::from_utf8_lossy(source).into_owned();
    let tree = parser
        .parse(source, None)
        .ok_or_else(|| PyErr::new::<pyo3::exceptions::PyRuntimeError, _>("parse failed"))?;
    let root = tree.root_node();

    let file_qn_full = if file_qn.is_empty() {
        let stem = std::path::Path::new(file_path)
            .file_stem()
            .map(|s| s.to_string_lossy().to_string())
            .unwrap_or_else(|| "unknown".to_string());
        format!("file::{}", stem)
    } else {
        file_qn.to_string()
    };

    let file_is_test = file_path.ends_with("_test.go");
    let file_name = std::path::Path::new(file_path)
        .file_stem()
        .map(|s| s.to_string_lossy().to_string())
        .unwrap_or_else(|| "unknown".to_string());

    let mut result = ExtractionResult {
        nodes: Vec::new(),
        edges: Vec::new(),
        calls: Vec::new(),
    };

    // File node
    let lines = source.split(|&byte| byte == b'\n').count();
    result.nodes.push(ExtractedNode {
        kind: "file".to_string(),
        qualified_name: file_qn_full.clone(),
        name: file_name,
        source_uri: Some(file_path.to_string()),
        line_start: 0,
        line_end: lines,
        source_text: Some(source_str.clone()),
        properties: std::iter::once(("dialect".to_string(), "go".to_string()))
            .chain(crate::parse_quality_properties(root)).collect(),
    });

    // Primary extraction query
    let query = Query::new(
        &tree_sitter_go::LANGUAGE.into(),
        r#"
        [
            (function_declaration) @function
            (method_declaration) @method
            (type_spec) @type_decl
            (type_alias) @type_decl
            (var_spec name: (identifier) @var)
            (const_spec name: (identifier) @const)
        ]
    "#,
    )
    .map_err(|e| {
        PyErr::new::<pyo3::exceptions::PyRuntimeError, _>(format!("invalid query: {}", e))
    })?;
    let mut cursor = QueryCursor::new();
    let mut matches = cursor.matches(&query, root, source.as_ref());

    // Visit declarations before methods so inferred receiver nodes cannot hide
    // a real type declared later in the file.
    let mut captures = Vec::new();
    while let Some(m) = matches.next() {
        captures.extend(m.captures.iter().copied());
    }
    captures.sort_by_key(|cap| query.capture_names()[cap.index as usize] != "type_decl");
    for cap in captures {
            let cn = query.capture_names()[cap.index as usize];
            let node = cap.node;
            if matches!(cn, "type_decl" | "var" | "const")
                && std::iter::successors(node.parent(), |parent| parent.parent()).any(|parent| {
                    matches!(parent.kind(), "function_declaration" | "method_declaration" | "func_literal")
                }) {
                continue;
            }
            let declaration = if matches!(cn, "var" | "const") {
                node.parent().unwrap_or(node)
            } else {
                node
            };
            let start = declaration.start_position().row + 1;
            let end = declaration.end_position().row + 1;
            let src_text = super::javascript::scope_source(declaration, source.as_ref());

            match cn {
                "function" | "method" => {
                    let Some(name_node) = node.child_by_field_name("name") else {
                        continue;
                    };
                    let name = text(&name_node, source.as_ref());
                    if name.is_empty() || name == "_" {
                        continue;
                    }

                    let is_test = file_is_test;
                    let is_method = cn == "method";
                    let kind = if is_method { "method" } else { "function" };

                    let mut props = vec![("dialect".to_string(), "go".to_string())];
                    if is_test {
                        props.push(("is_test".to_string(), "true".to_string()));
                    }

                    // For methods, extract receiver type
                    let receiver_type = if is_method {
                        extract_go_receiver(&node, source.as_ref())
                    } else {
                        None
                    };

                    let qn = if is_method {
                        match &receiver_type {
                            Some(rt) => format!("{}::{}::{}", file_qn_full, rt, name),
                            None => format!("{}::{}", file_qn_full, name),
                        }
                    } else {
                        format!("{}::{}", file_qn_full, name)
                    };

                    result.nodes.push(ExtractedNode {
                        kind: kind.to_string(),
                        qualified_name: qn.clone(),
                        name: name.clone(),
                        source_uri: Some(file_path.to_string()),
                        line_start: start,
                        line_end: end,
                        source_text: src_text.clone(),
                        properties: props,
                    });
                    result.edges.push(ExtractedEdge {
                        src_qn: file_qn_full.clone(),
                        dst_qn: qn.clone(),
                        kind: "defines".to_string(),
                        conf_class: "extracted".to_string(),
                        confidence: 1.0,
                        properties: vec![],
                    });

                    // Calls
                    if let Some(body) = node.child_by_field_name("body") {
                        emit_calls(&body, source.as_ref(), &qn, &mut result);
                    }

                    // If we extracted a receiver type, add it as a node
                    if let Some(rt) = receiver_type {
                        let type_qn = format!("{}::{}", file_qn_full, rt);
                        if !result.nodes.iter().any(|n| n.qualified_name == type_qn) {
                            result.nodes.push(ExtractedNode {
                                kind: "class".to_string(),
                                qualified_name: type_qn.clone(),
                                name: rt.clone(),
                                source_uri: None,
                                line_start: 0,
                                line_end: 0,
                                source_text: None,
                                properties: vec![("dialect".to_string(), "go".to_string())],
                            });
                            result.edges.push(ExtractedEdge {
                                src_qn: file_qn_full.clone(),
                                dst_qn: type_qn,
                                kind: "defines".to_string(),
                                conf_class: "extracted".to_string(),
                                confidence: 1.0,
                                properties: vec![],
                            });
                        }
                    }
                }
                "type_decl" => {
                    let Some(name_node) = node.child_by_field_name("name") else {
                        continue;
                    };
                    let name = text(&name_node, source.as_ref());
                    if name.is_empty() || name == "_" {
                        continue;
                    }
                    let qn = format!("{}::{}", file_qn_full, name);
                    let mut properties = vec![("dialect".to_string(), "go".to_string())];
                    if node.kind() == "type_alias" {
                        properties.push(("role".to_string(), "type_alias".to_string()));
                    }
                    result.nodes.push(ExtractedNode {
                        kind: if node.kind() == "type_spec" && node.child_by_field_name("type").is_some_and(|kind| kind.kind() == "struct_type") { "class" } else { "type" }.to_string(),
                        qualified_name: qn.clone(),
                        name: name.clone(),
                        source_uri: Some(file_path.to_string()),
                        line_start: start,
                        line_end: end,
                        source_text: src_text,
                        properties,
                    });
                    result.edges.push(ExtractedEdge {
                        src_qn: file_qn_full.clone(),
                        dst_qn: qn,
                        kind: "defines".to_string(),
                        conf_class: "extracted".to_string(),
                        confidence: 1.0,
                        properties: vec![],
                    });
                }
                "var" => {
                    let name = text(
                        &node.child_by_field_name("spec").unwrap_or(node),
                        source.as_ref(),
                    );
                    if name.is_empty() || name == "_" {
                        continue;
                    }
                    let qn = format!("{}::{}", file_qn_full, name);
                    result.nodes.push(ExtractedNode {
                        kind: "variable".to_string(),
                        qualified_name: qn.clone(),
                        name: name.clone(),
                        source_uri: Some(file_path.to_string()),
                        line_start: start,
                        line_end: end,
                        source_text: src_text,
                        properties: vec![("dialect".to_string(), "go".to_string())],
                    });
                    result.edges.push(ExtractedEdge {
                        src_qn: file_qn_full.clone(),
                        dst_qn: qn,
                        kind: "defines".to_string(),
                        conf_class: "extracted".to_string(),
                        confidence: 1.0,
                        properties: vec![],
                    });
                }
                "const" => {
                    let name = text(
                        &node.child_by_field_name("spec").unwrap_or(node),
                        source.as_ref(),
                    );
                    if name.is_empty() || name == "_" {
                        continue;
                    }
                    let qn = format!("{}::{}", file_qn_full, name);
                    result.nodes.push(ExtractedNode {
                        kind: "variable".to_string(),
                        qualified_name: qn.clone(),
                        name: name.clone(),
                        source_uri: Some(file_path.to_string()),
                        line_start: start,
                        line_end: end,
                        source_text: src_text,
                        properties: vec![("dialect".to_string(), "go".to_string())],
                    });
                    result.edges.push(ExtractedEdge {
                        src_qn: file_qn_full.clone(),
                        dst_qn: qn,
                        kind: "defines".to_string(),
                        conf_class: "extracted".to_string(),
                        confidence: 1.0,
                        properties: vec![],
                    });
                }
                _ => {}
            }
    }

    // Extract imports
    extract_imports(
        &root,
        &file_qn_full,
        file_path,
        source.as_ref(),
        &mut result,
    );

    result_to_dict(py, &result)
}

/// Extract Go imports (package imports and aliased imports)
fn extract_imports(
    root: &tree_sitter::Node,
    file_qn: &str,
    _file_path: &str,
    source: &[u8],
    result: &mut ExtractionResult,
) {
    let mut stack = vec![*root];
    while let Some(node) = stack.pop() {
        if node.kind() == "import_spec" {
            let Some(path) = node.child_by_field_name("path") else {
                continue;
            };
            let path_text = text(&path, source);
            let module = path_text.trim_matches('"').trim_matches('`');
            if module.is_empty() {
                continue;
            }
            let module_qn = format!("module::{}", module);
            if !result.nodes.iter().any(|node| node.qualified_name == module_qn) {
                result.nodes.push(ExtractedNode {
                    kind: "module".to_string(),
                    qualified_name: module_qn.clone(),
                    name: module.to_string(),
                    source_uri: None,
                    line_start: 0,
                    line_end: 0,
                    source_text: None,
                    properties: vec![("dialect".to_string(), "go".to_string())],
                });
            }
            result.edges.push(ExtractedEdge {
                src_qn: file_qn.to_string(),
                dst_qn: module_qn,
                kind: "imports".to_string(),
                conf_class: "extracted".to_string(),
                confidence: 1.0,
                properties: vec![],
            });
        } else if matches!(node.kind(), "source_file" | "import_declaration" | "import_spec_list") {
            stack.extend(node.named_children(&mut node.walk()));
        }
    }
}

/// Extract receiver type from a method declaration
fn extract_go_receiver(node: &tree_sitter::Node, source: &[u8]) -> Option<String> {
    let receiver = node.child_by_field_name("receiver")?;
    for child in receiver.named_children(&mut receiver.walk()) {
        if child.kind() == "parameter_declaration" {
            let mut kind = child.child_by_field_name("type")?;
            loop {
                kind = match kind.kind() {
                    "pointer_type" => kind.named_child(0)?,
                    "generic_type" => kind.child_by_field_name("type")?,
                    "type_identifier" => return Some(text(&kind, source)),
                    _ => return None,
                };
            }
        }
    }
    None
}

/// Emit call placeholders from a node
fn emit_calls(
    node: &tree_sitter::Node,
    source: &[u8],
    caller_qn: &str,
    result: &mut ExtractionResult,
) {
    let mut stack: Vec<tree_sitter::Node> = node.children(&mut node.walk()).collect();
    while let Some(child) = stack.pop() {
        if child.kind() == "call_expression" {
            let mut func_node = child.child_by_field_name("function");
            while func_node.is_some_and(|func| func.kind() == "parenthesized_expression") {
                func_node = func_node.and_then(|func| func.named_child(0));
            }
            if let Some(func) = func_node {
                let mut name = None;
                let mut receiver = None;
                match func.kind() {
                    "identifier" => {
                        name = Some(text(&func, source));
                    }
                    "selector_expression" => {
                        if let Some(sel_name) = func.child_by_field_name("field") {
                            name = Some(text(&sel_name, source));
                            receiver = func.child_by_field_name("operand").map(|operand| text(&operand, source));
                        }
                    }
                    _ => {}
                }
                if let Some(n) = name {
                    if !n.is_empty() {
                        result.calls.push(CallPlaceholder {
                            caller_qn: caller_qn.to_string(),
                            callee_qn: format!("call::{}", n),
                            receiver,
                            shadowed_bindings: Vec::new(),
                        });
                    }
                }
            }
        }
        stack.extend(child.children(&mut child.walk()).collect::<Vec<_>>());
    }
}

#[cfg(test)]
mod tests {
    use crate::{is_test_file_path, is_test_name, should_suppress_call_placeholder};

    #[test]
    fn test_is_test_file() {
        assert!(is_test_file_path("foo_test.go"));
        assert!(!is_test_file_path("foo.go"));
    }

    #[test]
    fn test_is_test_name() {
        assert!(is_test_name("TestFoo"));
        // Go benchmarks are identified by their required *_test.go file;
        // a production symbol with this name is not globally a test.
        assert!(!is_test_name("BenchmarkBar"));
        assert!(!is_test_name("Foo"));
    }

    #[test]
    fn test_suppression() {
        assert!(should_suppress_call_placeholder("print"));
        // Stub resolution handles len without dropping the call at extraction.
        assert!(!should_suppress_call_placeholder("len"));
        assert!(!should_suppress_call_placeholder("login"));
    }
}
