//! C/C++ source extraction.
//! Emits: File, Namespace, Class, Struct, Function, Method, Module

use pyo3::prelude::*;

use super::{children, result_to_dict, text};
use super::{CallPlaceholder, ExtractedEdge, ExtractedNode, ExtractionResult};
use crate::{is_test_file_path, is_test_name};

#[pyfunction]
#[pyo3(signature = (source, file_path="", file_qn=""))]
pub fn extract_cpp_file(
    py: Python,
    source: &[u8],
    file_path: &str,
    file_qn: &str,
) -> PyResult<PyObject> {
    let lang = tree_sitter_cpp::LANGUAGE.into();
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
        properties: std::iter::once(("dialect".to_string(), "cpp".to_string()))
            .chain(crate::parse_quality_properties(root))
            .collect(),
    });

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

    // Literal includes are dependencies; namespace declarations are definitions.
    let mut pending = vec![root];
    while let Some(node) = pending.pop() {
        if node.kind() == "preproc_include" {
            let Some(path) = node.child_by_field_name("path") else {
                continue;
            };
            if !matches!(path.kind(), "string_literal" | "system_lib_string") {
                continue;
            }
            let name = text(&path, source)
                .trim_matches('"')
                .trim_matches(|c| c == '<' || c == '>')
                .to_string();
            if name.is_empty() {
                continue;
            }
            let qn = format!("include::{}", name);
            if !result.nodes.iter().any(|node| node.qualified_name == qn) {
                result.nodes.push(ExtractedNode {
                    kind: "module".to_string(),
                    qualified_name: qn.clone(),
                    name,
                    source_uri: None,
                    line_start: 0,
                    line_end: 0,
                    source_text: None,
                    properties: vec![("dialect".to_string(), "cpp".to_string())],
                });
            }
            result.edges.push(ExtractedEdge {
                src_qn: file_qn_full.clone(),
                dst_qn: qn,
                kind: "imports".to_string(),
                conf_class: "extracted".to_string(),
                confidence: 1.0,
                properties: vec![],
            });
        } else {
            pending.extend(node.named_children(&mut node.walk()));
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
            "class_specifier" | "struct_specifier" => {
                let kind = if child.kind() == "struct_specifier" {
                    "class"
                } else {
                    "class"
                };
                let name_node = child
                    .child_by_field_name("name")
                    .or_else(|| child.child_by_field_name("declarator"));
                let Some(name_node) = name_node else {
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
                    kind: kind.to_string(),
                    qualified_name: qn.clone(),
                    name: name.clone(),
                    source_uri: Some(file_path.to_string()),
                    line_start: start,
                    line_end: end,
                    source_text: src_text,
                    properties: vec![("dialect".to_string(), "cpp".to_string())],
                });
                result.edges.push(ExtractedEdge {
                    src_qn: owner_qn(file_qn, scope),
                    dst_qn: qn.clone(),
                    kind: "defines".to_string(),
                    conf_class: "extracted".to_string(),
                    confidence: 1.0,
                    properties: vec![],
                });

                // The grammar exposes an unnamed base_class_clause whose
                // named children are types interspersed with access specifiers.
                for clause in children(&child) {
                    if clause.kind() != "base_class_clause" {
                        continue;
                    }
                    for base in children(&clause) {
                        if !matches!(
                            base.kind(),
                            "type_identifier" | "qualified_identifier" | "template_type"
                        ) {
                            continue;
                        }
                        let base_name = text(&base, source);
                        let base_qn = format!("type::{}", base_name);
                        result.nodes.push(ExtractedNode {
                            kind: "class".to_string(),
                            qualified_name: base_qn.clone(),
                            name: base_name,
                            source_uri: None,
                            line_start: 0,
                            line_end: 0,
                            source_text: None,
                            properties: vec![("dialect".to_string(), "cpp".to_string())],
                        });
                        result.edges.push(ExtractedEdge {
                            src_qn: qn.clone(),
                            dst_qn: base_qn,
                            kind: "inherits".to_string(),
                            conf_class: "extracted".to_string(),
                            confidence: 1.0,
                            properties: vec![],
                        });
                    }
                }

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
            "function_definition" => {
                let Some(declarator) = child.child_by_field_name("declarator") else {
                    continue;
                };
                let mut name_node = declarator;
                while matches!(
                    name_node.kind(),
                    "function_declarator"
                        | "pointer_declarator"
                        | "reference_declarator"
                        | "parenthesized_declarator"
                        | "attributed_declarator"
                ) {
                    let nested = name_node.child_by_field_name("declarator").or_else(|| {
                        if matches!(
                            name_node.kind(),
                            "reference_declarator" | "parenthesized_declarator"
                        ) {
                            name_node.named_child(0)
                        } else {
                            None
                        }
                    });
                    let Some(nested) = nested else {
                        break;
                    };
                    name_node = nested;
                }
                let name = text(&name_node, source);
                if name.is_empty() {
                    continue;
                }
                let is_test = file_is_test || is_test_name(&name);
                let qn = if scope.is_empty() {
                    format!("{}::{}", file_qn, name)
                } else {
                    format!("{}::{}::{}", file_qn, scope.join("::"), name)
                };
                let start = (child.start_position().row + 1) as usize;
                let end = (child.end_position().row + 1) as usize;
                let src_text = super::javascript::scope_source(child, source);

                let mut props = vec![("dialect".to_string(), "cpp".to_string())];
                if is_test {
                    props.push(("is_test".to_string(), "true".to_string()));
                }

                result.nodes.push(ExtractedNode {
                    kind: if has_class_parent(&child) {
                        "method"
                    } else {
                        "function"
                    }
                    .to_string(),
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
            "namespace_definition" => {
                let name = child
                    .child_by_field_name("name")
                    .map(|name| text(&name, source))
                    .unwrap_or_else(|| "__anon".to_string());
                if name.is_empty() {
                    continue;
                }
                let ns_qn = if scope.is_empty() {
                    format!("{}::{}", file_qn, name)
                } else {
                    format!("{}::{}::{}", file_qn, scope.join("::"), name)
                };
                result.nodes.push(ExtractedNode {
                    kind: "module".to_string(),
                    qualified_name: ns_qn.clone(),
                    name: name.clone(),
                    source_uri: Some(file_path.to_string()),
                    line_start: child.start_position().row + 1,
                    line_end: child.end_position().row + 1,
                    source_text: super::javascript::scope_source(child, source),
                    properties: vec![("dialect".to_string(), "cpp".to_string())],
                });
                result.edges.push(ExtractedEdge {
                    src_qn: owner_qn(file_qn, scope),
                    dst_qn: ns_qn,
                    kind: "defines".to_string(),
                    conf_class: "extracted".to_string(),
                    confidence: 1.0,
                    properties: vec![],
                });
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
            "preproc_if"
            | "preproc_ifdef"
            | "preproc_elif"
            | "preproc_else"
            | "template_declaration"
            | "field_declaration" => {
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

fn owner_qn(file_qn: &str, scope: &[String]) -> String {
    if scope.is_empty() {
        file_qn.to_string()
    } else {
        format!("{}::{}", file_qn, scope.join("::"))
    }
}

fn has_class_parent(node: &tree_sitter::Node) -> bool {
    let mut current = node.parent();
    while let Some(parent) = current {
        if matches!(parent.kind(), "class_specifier" | "struct_specifier") {
            return true;
        }
        if matches!(parent.kind(), "translation_unit" | "namespace_definition") {
            return false;
        }
        current = parent.parent();
    }
    false
}

fn emit_calls(
    node: &tree_sitter::Node,
    source: &[u8],
    caller_qn: &str,
    result: &mut ExtractionResult,
) {
    let mut stack = children(node);
    while let Some(child) = stack.pop() {
        if child.kind() == "lambda_expression" {
            if let Some(captures) = child.child_by_field_name("captures") {
                stack.push(captures);
            }
            continue;
        }
        if matches!(
            child.kind(),
            "class_specifier" | "struct_specifier" | "function_definition"
        ) {
            continue;
        }
        if child.kind() == "call_expression" {
            let mut function = child.child_by_field_name("function");
            let mut qualifiers = Vec::new();
            while let Some(func) = function {
                function = match func.kind() {
                    "parenthesized_expression" => func.named_child(0),
                    "template_function" | "template_method" => func.child_by_field_name("name"),
                    "qualified_identifier" => {
                        if let Some(scope) = func.child_by_field_name("scope") {
                            qualifiers.push(text(&scope, source));
                        }
                        func.child_by_field_name("name")
                    }
                    _ => break,
                };
            }
            if let Some(func) = function {
                let mut receiver = if qualifiers.is_empty() {
                    None
                } else {
                    Some(qualifiers.join("::"))
                };
                let mut name = None;
                match func.kind() {
                    "identifier" | "field_identifier" => name = Some(text(&func, source)),
                    "field_expression" => {
                        let mut field = func.child_by_field_name("field");
                        while let Some(target) = field {
                            if !matches!(target.kind(), "template_method" | "template_function") {
                                break;
                            }
                            field = target.child_by_field_name("name");
                        }
                        if let Some(field) = field {
                            name = Some(text(&field, source));
                            receiver = func
                                .child_by_field_name("argument")
                                .map(|arg| text(&arg, source));
                        }
                    }
                    _ => {}
                }
                if let Some(name) = name.filter(|name| !name.is_empty()) {
                    result.calls.push(CallPlaceholder {
                        caller_qn: caller_qn.to_string(),
                        callee_qn: format!("call::{}", name),
                        scope: None,
                        receiver,
                        shadowed_bindings: Vec::new(),
                    });
                }
            }
        }
        stack.extend(children(&child));
    }
}
