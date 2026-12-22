//! Java source extraction.
//! Emits: File, Class, Interface, Method, Module

use pyo3::prelude::*;
use tree_sitter::{Query, QueryCursor, StreamingIterator};

use super::{children, result_to_dict, text};
use super::{CallPlaceholder, ExtractedEdge, ExtractedNode, ExtractionResult};
use crate::{is_test_file_path, is_test_name};

#[pyfunction]
#[pyo3(signature = (source, file_path="", file_qn=""))]
pub fn extract_java_file(
    py: Python,
    source: &[u8],
    file_path: &str,
    file_qn: &str,
) -> PyResult<PyObject> {
    let lang = tree_sitter_java::LANGUAGE.into();
    let mut parser = tree_sitter::Parser::new();
    parser.set_language(&lang).map_err(|e| {
        PyErr::new::<pyo3::exceptions::PyRuntimeError, _>(format!("language load failed: {}", e))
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

    let file_is_test = is_test_file_path(file_path);
    let file_name = std::path::Path::new(file_path)
        .file_stem()
        .map(|s| s.to_string_lossy().to_string())
        .unwrap_or_else(|| "unknown".to_string());

    let mut result = ExtractionResult {
        nodes: Vec::new(),
        edges: Vec::new(),
        calls: Vec::new(),
    };

    let lines = source.split(|&byte| byte == b'\n').count();
    result.nodes.push(ExtractedNode {
        kind: "file".to_string(),
        qualified_name: file_qn_full.clone(),
        name: file_name,
        source_uri: Some(file_path.to_string()),
        line_start: 0,
        line_end: lines,
        source_text: Some(source_str.clone()),
        properties: std::iter::once(("dialect".to_string(), "java".to_string()))
            .chain(crate::parse_quality_properties(root))
            .collect(),
    });

    // Walk root scope
    walk_scope(
        &root,
        &source_str,
        &file_qn_full,
        file_path,
        &[],
        file_is_test,
        source,
        &mut result,
    );

    // Imports
    let import_query = Query::new(&lang, r#"(import_declaration (scoped_identifier) @path)"#)
        .map_err(|e| {
            PyErr::new::<pyo3::exceptions::PyRuntimeError, _>(format!("invalid query: {}", e))
        })?;
    let mut cursor = QueryCursor::new();
    let mut matches = cursor.matches(&import_query, root, source.as_ref());
    while let Some(m) = matches.next() {
        for cap in m.captures {
            let path_text = text(&cap.node, source.as_ref());
            if path_text.is_empty() {
                continue;
            }
            let mod_qn = format!("module::{}", path_text);
            result.nodes.push(ExtractedNode {
                kind: "module".to_string(),
                qualified_name: mod_qn.clone(),
                name: path_text,
                source_uri: None,
                line_start: 0,
                line_end: 0,
                source_text: None,
                properties: vec![("dialect".to_string(), "java".to_string())],
            });
            result.edges.push(ExtractedEdge {
                src_qn: file_qn_full.clone(),
                dst_qn: mod_qn,
                kind: "imports".to_string(),
                conf_class: "extracted".to_string(),
                confidence: 1.0,
                properties: vec![],
            });
        }
    }

    result_to_dict(py, &result)
}

fn walk_scope(
    node: &tree_sitter::Node,
    source_str: &str,
    file_qn: &str,
    file_path: &str,
    scope: &[String],
    file_is_test: bool,
    source: &[u8],
    result: &mut ExtractionResult,
) {
    let mut cursor = node.walk();
    for child in node.children(&mut cursor) {
        match child.kind() {
            "class_declaration" | "enum_declaration" | "record_declaration" => {
                let Some(name_node) = child.child_by_field_name("name") else {
                    continue;
                };
                let name = text(&name_node, source);
                if name.is_empty() {
                    continue;
                }
                let qn = if scope.is_empty() {
                    format!("{}::{}", file_qn, name)
                } else {
                    format!("{}::{}::{}", file_qn, scope.join("::"), name)
                };
                let start = (child.start_position().row + 1) as usize;
                let end = (child.end_position().row + 1) as usize;
                let src_text = super::javascript::scope_source(child, source);

                let mut properties = vec![("dialect".to_string(), "java".to_string())];
                if matches!(child.kind(), "enum_declaration" | "record_declaration") {
                    properties.push((
                        "role".to_string(),
                        child.kind().trim_end_matches("_declaration").to_string(),
                    ));
                }
                result.nodes.push(ExtractedNode {
                    kind: "class".to_string(),
                    qualified_name: qn.clone(),
                    name: name.clone(),
                    source_uri: Some(file_path.to_string()),
                    line_start: start,
                    line_end: end,
                    source_text: src_text,
                    properties,
                });
                result.edges.push(ExtractedEdge {
                    src_qn: owner_qn(file_qn, scope),
                    dst_qn: qn.clone(),
                    kind: "defines".to_string(),
                    conf_class: "extracted".to_string(),
                    confidence: 1.0,
                    properties: vec![],
                });

                emit_heritage(child, &qn, source, result);

                // Recurse into body
                if let Some(body) = child.child_by_field_name("body") {
                    let mut child_scope = scope.to_vec();
                    child_scope.push(name);
                    walk_scope(
                        &body,
                        source_str,
                        file_qn,
                        file_path,
                        &child_scope,
                        file_is_test,
                        source,
                        result,
                    );
                }
            }
            "interface_declaration" => {
                let Some(name_node) = child.child_by_field_name("name") else {
                    continue;
                };
                let name = text(&name_node, source);
                if name.is_empty() {
                    continue;
                }
                let qn = if scope.is_empty() {
                    format!("{}::{}", file_qn, name)
                } else {
                    format!("{}::{}::{}", file_qn, scope.join("::"), name)
                };
                let start = (child.start_position().row + 1) as usize;
                let end = (child.end_position().row + 1) as usize;
                let src_text = super::javascript::scope_source(child, source);

                result.nodes.push(ExtractedNode {
                    kind: "trait".to_string(),
                    qualified_name: qn.clone(),
                    name: name.clone(),
                    source_uri: Some(file_path.to_string()),
                    line_start: start,
                    line_end: end,
                    source_text: src_text,
                    properties: vec![("dialect".to_string(), "java".to_string())],
                });
                result.edges.push(ExtractedEdge {
                    src_qn: owner_qn(file_qn, scope),
                    dst_qn: qn.clone(),
                    kind: "defines".to_string(),
                    conf_class: "extracted".to_string(),
                    confidence: 1.0,
                    properties: vec![],
                });

                emit_heritage(child, &qn, source, result);

                if let Some(body) = child.child_by_field_name("body") {
                    let mut child_scope = scope.to_vec();
                    child_scope.push(name);
                    walk_scope(
                        &body,
                        source_str,
                        file_qn,
                        file_path,
                        &child_scope,
                        file_is_test,
                        source,
                        result,
                    );
                }
            }
            "method_declaration" | "constructor_declaration" => {
                let Some(name_node) = child.child_by_field_name("name") else {
                    continue;
                };
                let name = text(&name_node, source);
                if name.is_empty() {
                    continue;
                }
                let qn = if scope.is_empty() {
                    format!("{}::{}", file_qn, name)
                } else {
                    format!("{}::{}::{}", file_qn, scope.join("::"), name)
                };
                let is_test = file_is_test || is_test_name(&name);
                let start = (child.start_position().row + 1) as usize;
                let end = (child.end_position().row + 1) as usize;
                let src_text = super::javascript::scope_source(child, source);

                let mut props = vec![("dialect".to_string(), "java".to_string())];
                if child.kind() == "constructor_declaration" {
                    props.push(("role".to_string(), "constructor".to_string()));
                }
                if child.kind() == "method_declaration"
                    && child.child_by_field_name("body").is_none()
                {
                    props.push(("is_declaration".to_string(), "true".to_string()));
                    let in_interface = child
                        .parent()
                        .is_some_and(|parent| parent.kind() == "interface_body");
                    let abstract_modifier =
                        child.named_children(&mut child.walk()).any(|modifier| {
                            modifier.kind() == "modifiers"
                                && modifier
                                    .children(&mut modifier.walk())
                                    .any(|token| token.kind() == "abstract")
                        });
                    if in_interface || abstract_modifier {
                        props.push(("is_abstract".to_string(), "true".to_string()));
                    }
                }
                if is_test {
                    props.push(("is_test".to_string(), "true".to_string()));
                }

                result.nodes.push(ExtractedNode {
                    kind: "method".to_string(),
                    qualified_name: qn.clone(),
                    name: name.clone(),
                    source_uri: Some(file_path.to_string()),
                    line_start: start,
                    line_end: end,
                    source_text: src_text,
                    properties: props,
                });
                result.edges.push(ExtractedEdge {
                    src_qn: owner_qn(file_qn, scope),
                    dst_qn: qn.clone(),
                    kind: "defines".to_string(),
                    conf_class: "extracted".to_string(),
                    confidence: 1.0,
                    properties: vec![],
                });

                if let Some(body) = child.child_by_field_name("body") {
                    emit_calls(&body, source, &qn, result);
                }
            }
            "enum_body_declarations" => {
                walk_scope(
                    &child,
                    source_str,
                    file_qn,
                    file_path,
                    scope,
                    file_is_test,
                    source,
                    result,
                );
            }
            _ => {}
        }
    }
}

fn emit_heritage(
    node: tree_sitter::Node,
    owner: &str,
    source: &[u8],
    result: &mut ExtractionResult,
) {
    for clause in node.named_children(&mut node.walk()) {
        if !matches!(
            clause.kind(),
            "superclass" | "super_interfaces" | "extends_interfaces"
        ) {
            continue;
        }
        let kind = if clause.kind() == "superclass" {
            "class"
        } else {
            "trait"
        };
        let edge_kind = if clause.kind() == "super_interfaces" {
            "implements"
        } else {
            "inherits"
        };
        let mut pending: Vec<_> = clause.named_children(&mut clause.walk()).collect();
        while let Some(mut target) = pending.pop() {
            if target.kind() == "type_list" {
                pending.extend(target.named_children(&mut target.walk()));
                continue;
            }
            while target.kind() == "generic_type" {
                let Some(base) = target.named_child(0) else {
                    break;
                };
                target = base;
            }
            if !matches!(target.kind(), "type_identifier" | "scoped_type_identifier") {
                continue;
            }
            let name = text(&target, source);
            let qn = format!("type::{}", name);
            if !result.nodes.iter().any(|node| node.qualified_name == qn) {
                result.nodes.push(ExtractedNode {
                    kind: kind.to_string(),
                    qualified_name: qn.clone(),
                    name,
                    source_uri: None,
                    line_start: 0,
                    line_end: 0,
                    source_text: None,
                    properties: vec![("dialect".to_string(), "java".to_string())],
                });
            }
            result.edges.push(ExtractedEdge {
                src_qn: owner.to_string(),
                dst_qn: qn,
                kind: edge_kind.to_string(),
                conf_class: "extracted".to_string(),
                confidence: 1.0,
                properties: vec![],
            });
        }
    }
}

fn owner_qn(file_qn: &str, scope: &[String]) -> String {
    if scope.is_empty() {
        file_qn.to_string()
    } else {
        format!("{}::{}", file_qn, scope.join("::"))
    }
}

fn emit_calls(
    node: &tree_sitter::Node,
    source: &[u8],
    caller_qn: &str,
    result: &mut ExtractionResult,
) {
    let mut stack: Vec<tree_sitter::Node> = children(node);
    while let Some(child) = stack.pop() {
        if matches!(
            child.kind(),
            "lambda_expression"
                | "class_declaration"
                | "interface_declaration"
                | "enum_declaration"
                | "record_declaration"
                | "method_declaration"
                | "constructor_declaration"
        ) {
            continue;
        }
        if child.kind() == "method_invocation" || child.kind() == "constructor_invocation" {
            let func_node = child
                .child_by_field_name("name")
                .or_else(|| child.child_by_field_name("function"));
            if let Some(func) = func_node {
                let mut name = None;
                match func.kind() {
                    "identifier" => {
                        name = Some(text(&func, source));
                    }
                    _ => {}
                }
                if let Some(n) = name {
                    if !n.is_empty() {
                        result.calls.push(CallPlaceholder {
                            caller_qn: caller_qn.to_string(),
                            callee_qn: format!("call::{}", n),
                            receiver: child
                                .child_by_field_name("object")
                                .map(|receiver| text(&receiver, source)),
                            scope: None,
                            shadowed_bindings: Vec::new(),
                        });
                    }
                }
            }
        }
        stack.extend(children(&child));
    }
}
