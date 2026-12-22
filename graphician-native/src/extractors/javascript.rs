//! JavaScript extraction (.js/.mjs/.cjs; .jsx via TSX grammar)
//! Emits: File, Class, Function, Method, Module

use super::javascript_bindings::{
    declaration_import, exported_locals, exported_names, leading_comments, literal, scope_bindings,
    scope_reassignments, statement_import,
};
use pyo3::prelude::*;
use std::collections::BTreeMap;

use super::{children, result_to_dict, text};
use super::{CallPlaceholder, ExtractedEdge, ExtractedNode, ExtractionResult};
use crate::{extract_decorators, is_test_file_path, is_test_name};

#[pyfunction]
#[pyo3(signature = (source, file_path="", file_qn=""))]
pub fn extract_javascript_file(
    py: Python,
    source: &[u8],
    file_path: &str,
    file_qn: &str,
) -> PyResult<PyObject> {
    let is_jsx = file_path.ends_with(".jsx");
    let lang = if is_jsx {
        tree_sitter_typescript::LANGUAGE_TSX.into()
    } else {
        tree_sitter_typescript::LANGUAGE_TYPESCRIPT.into()
    };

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
        properties: vec![
            (
                "reassigned_bindings".to_string(),
                serde_json::json!(scope_reassignments(root, source)).to_string(),
            ),
            ("dialect".to_string(), "javascript".to_string()),
            (
                "local_bindings".to_string(),
                serde_json::json!(scope_bindings(root, source)).to_string(),
            ),
        ]
        .into_iter()
        .chain(crate::parse_quality_properties(root))
        .collect(),
    });

    emit_calls(
        &root,
        source,
        &file_qn_full,
        file_path,
        file_is_test,
        &mut result,
    );

    result_to_dict(py, &result)
}

pub(super) fn scope_source(node: tree_sitter::Node, source: &[u8]) -> Option<String> {
    let raw = node.utf8_text(source).ok()?;
    let mut end = raw.len().min(10_000);
    while !raw.is_char_boundary(end) {
        end -= 1;
    }
    Some(raw[..end].to_string())
}

fn emit_class(
    node: &tree_sitter::Node,
    file_qn: &str,
    file_path: &str,
    file_is_test: bool,
    source: &[u8],
    result: &mut ExtractionResult,
) {
    let name = node
        .child_by_field_name("name")
        .map(|name| text(&name, source))
        .unwrap_or_else(|| {
            format!(
                "class_{}_{}",
                node.start_position().row + 1,
                node.start_position().column + 1
            )
        });
    if name.is_empty() {
        return;
    }
    let qn = format!("{}::{}", file_qn, name);
    let start = (node.start_position().row + 1) as usize;
    let end = (node.end_position().row + 1) as usize;
    let src_text = scope_source(*node, source);

    let mut props = vec![
        ("dialect".to_string(), "javascript".to_string()),
        (
            "leading_comments".to_string(),
            leading_comments(*node, source),
        ),
    ];
    props.push((
        "reassigned_bindings".to_string(),
        serde_json::json!(scope_reassignments(*node, source)).to_string(),
    ));
    props.push((
        "local_bindings".to_string(),
        serde_json::json!(scope_bindings(*node, source)).to_string(),
    ));
    props.push((
        "exported_names".to_string(),
        serde_json::json!(exported_names(*node, &name, false)).to_string(),
    ));
    let decs = extract_decorators(node, source);
    if !decs.is_empty() {
        if !decs.is_empty() {
            use serde_json::json;
            props.push(("decorators".to_string(), json!(decs).to_string()));
        }
    }

    result.nodes.push(ExtractedNode {
        kind: "class".to_string(),
        qualified_name: qn.clone(),
        name,
        source_uri: Some(file_path.to_string()),
        line_start: start,
        line_end: end,
        source_text: src_text,
        properties: props,
    });
    result.edges.push(ExtractedEdge {
        src_qn: file_qn.to_string(),
        dst_qn: qn.clone(),
        kind: "defines".to_string(),
        conf_class: "extracted".to_string(),
        confidence: 1.0,
        properties: vec![],
    });

    // Heritage belongs to the class declaration, not its body.
    let base = children(node)
        .into_iter()
        .find(|child| child.kind() == "class_heritage")
        .and_then(|heritage| {
            children(&heritage)
                .into_iter()
                .find(|child| child.kind() == "extends_clause")
        })
        .and_then(|extends| extends.child_by_field_name("value"));
    if let Some(base) =
        base.filter(|base| matches!(base.kind(), "identifier" | "member_expression"))
    {
        let name = text(&base, source);
        let base_qn = format!("type::{}", name);
        if !result
            .nodes
            .iter()
            .any(|node| node.qualified_name == base_qn)
        {
            result.nodes.push(ExtractedNode {
                kind: "class".to_string(),
                qualified_name: base_qn.clone(),
                name,
                source_uri: None,
                line_start: 0,
                line_end: 0,
                source_text: None,
                properties: vec![],
            });
        }
        result.edges.push(ExtractedEdge {
            src_qn: qn.clone(),
            dst_qn: base_qn,
            kind: "inherits".to_string(),
            conf_class: "extracted".to_string(),
            confidence: 1.0,
            properties: vec![],
        });
    }
    if let Some(body) = node.child_by_field_name("body") {
        emit_calls(&body, source, &qn, file_path, file_is_test, result);
    }
}

fn emit_fn(
    node: &tree_sitter::Node,
    file_qn: &str,
    file_path: &str,
    file_is_test: bool,
    source: &[u8],
    result: &mut ExtractionResult,
) {
    let Some(name_node) = node.child_by_field_name("name") else {
        return;
    };
    let name = text(&name_node, source);
    if name.is_empty() {
        return;
    }
    let qn = format!("{}::{}", file_qn, name);
    let is_test = file_is_test || is_test_name(&name);
    let start = (node.start_position().row + 1) as usize;
    let end = (node.end_position().row + 1) as usize;
    let src_text = scope_source(*node, source);

    let mut props = vec![
        ("dialect".to_string(), "javascript".to_string()),
        (
            "leading_comments".to_string(),
            leading_comments(*node, source),
        ),
    ];
    props.push((
        "reassigned_bindings".to_string(),
        serde_json::json!(scope_reassignments(*node, source)).to_string(),
    ));
    props.push((
        "local_bindings".to_string(),
        serde_json::json!(scope_bindings(*node, source)).to_string(),
    ));
    props.push((
        "exported_names".to_string(),
        serde_json::json!(exported_names(*node, &name, false)).to_string(),
    ));
    if is_test {
        props.push(("is_test".to_string(), "true".to_string()));
    }

    result.nodes.push(ExtractedNode {
        kind: "function".to_string(),
        qualified_name: qn.clone(),
        name,
        source_uri: Some(file_path.to_string()),
        line_start: start,
        line_end: end,
        source_text: src_text,
        properties: props,
    });
    result.edges.push(ExtractedEdge {
        src_qn: file_qn.to_string(),
        dst_qn: qn.clone(),
        kind: "defines".to_string(),
        conf_class: "extracted".to_string(),
        confidence: 1.0,
        properties: vec![],
    });
    if node.child_by_field_name("body").is_some() {
        emit_calls(node, source, &qn, file_path, file_is_test, result);
    }
}

fn emit_method(
    node: &tree_sitter::Node,
    parent_qn: &str,
    file_path: &str,
    file_is_test: bool,
    source: &[u8],
    result: &mut ExtractionResult,
) {
    let name_node = node
        .child_by_field_name("name")
        .or_else(|| node.child_by_field_name("property"));
    let Some(name_node) = name_node else {
        return;
    };
    let name = text(&name_node, source);
    if name.is_empty() {
        return;
    }
    let qn = format!("{}::{}", parent_qn, name);
    let is_test = file_is_test || is_test_name(&name);
    let start = (node.start_position().row + 1) as usize;
    let end = (node.end_position().row + 1) as usize;
    let src_text = scope_source(*node, source);

    let mut props = vec![
        ("dialect".to_string(), "javascript".to_string()),
        (
            "leading_comments".to_string(),
            leading_comments(*node, source),
        ),
    ];
    props.push((
        "reassigned_bindings".to_string(),
        serde_json::json!(scope_reassignments(*node, source)).to_string(),
    ));
    props.push((
        "local_bindings".to_string(),
        serde_json::json!(scope_bindings(*node, source)).to_string(),
    ));
    props.push((
        "exported_names".to_string(),
        serde_json::json!(exported_names(*node, &name, false)).to_string(),
    ));
    if is_test {
        props.push(("is_test".to_string(), "true".to_string()));
    }

    result.nodes.push(ExtractedNode {
        kind: "method".to_string(),
        qualified_name: qn.clone(),
        name,
        source_uri: Some(file_path.to_string()),
        line_start: start,
        line_end: end,
        source_text: src_text,
        properties: props,
    });
    result.edges.push(ExtractedEdge {
        src_qn: parent_qn.to_string(),
        dst_qn: qn.clone(),
        kind: "defines".to_string(),
        conf_class: "extracted".to_string(),
        confidence: 1.0,
        properties: vec![],
    });
    if node.child_by_field_name("body").is_some() {
        emit_calls(node, source, &qn, file_path, file_is_test, result);
    }
}

fn assignment_name(node: tree_sitter::Node, source: &[u8]) -> Option<String> {
    match node.kind() {
        "identifier" | "this" | "property_identifier" => Some(text(&node, source)),
        "member_expression" => {
            let owner = assignment_name(node.child_by_field_name("object")?, source)?;
            let property = node.child_by_field_name("property")?;
            if property.kind() != "property_identifier" {
                return None;
            }
            Some(format!("{}::{}", owner, text(&property, source)))
        }
        _ => None,
    }
}

fn is_callable(node: tree_sitter::Node) -> bool {
    matches!(
        node.kind(),
        "arrow_function" | "function_expression" | "generator_function"
    )
}

pub(super) fn immediate_callable(mut node: tree_sitter::Node) -> Option<tree_sitter::Node> {
    while node.kind() == "parenthesized_expression" {
        if node.named_child_count() != 1 {
            return None;
        }
        node = node.named_child(0)?;
    }
    is_callable(node).then_some(node)
}

fn emit_assignment(
    node: &tree_sitter::Node,
    file_qn: &str,
    file_path: &str,
    file_is_test: bool,
    source: &[u8],
    result: &mut ExtractionResult,
) -> bool {
    let mut value = *node;
    let mut names = Vec::new();
    while value.kind() == "assignment_expression" {
        if let Some(name) = value
            .child_by_field_name("left")
            .and_then(|left| assignment_name(left, source))
        {
            names.push(name);
        }
        let Some(right) = value.child_by_field_name("right") else {
            return false;
        };
        value = right;
    }
    let consumed = is_callable(value) && !names.is_empty();
    if consumed {
        for name in names {
            emit_assigned_function(
                &value,
                &name,
                file_qn,
                file_path,
                file_is_test,
                source,
                result,
            );
        }
    }
    consumed
}

fn emit_assigned_function(
    value: &tree_sitter::Node,
    name: &str,
    file_qn: &str,
    file_path: &str,
    file_is_test: bool,
    source: &[u8],
    result: &mut ExtractionResult,
) {
    let qn = format!("{}::{}", file_qn, name);
    let start = value.start_position().row + 1;
    let end = value.end_position().row + 1;
    let mut properties = vec![
        ("dialect".to_string(), "javascript".to_string()),
        (
            "leading_comments".to_string(),
            leading_comments(*value, source),
        ),
    ];
    properties.push((
        "lexical_this".to_string(),
        (value.kind() == "arrow_function").to_string(),
    ));
    properties.push((
        "reassigned_bindings".to_string(),
        serde_json::json!(scope_reassignments(*value, source)).to_string(),
    ));
    properties.push((
        "local_bindings".to_string(),
        serde_json::json!(scope_bindings(*value, source)).to_string(),
    ));
    let module_scope = result
        .nodes
        .first()
        .is_some_and(|node| node.qualified_name == file_qn);
    properties.push((
        "exported_names".to_string(),
        serde_json::json!(exported_names(*value, name, module_scope)).to_string(),
    ));
    if let Some(declared) = value.child_by_field_name("name") {
        properties.push(("declared_name".to_string(), text(&declared, source)));
    }
    if file_is_test || is_test_name(name) {
        properties.push(("is_test".to_string(), "true".to_string()));
    }
    result.nodes.push(ExtractedNode {
        kind: if name.contains("::") {
            "method"
        } else {
            "function"
        }
        .to_string(),
        qualified_name: qn.clone(),
        name: name.rsplit("::").next().unwrap_or(name).to_string(),
        source_uri: Some(file_path.to_string()),
        line_start: start,
        line_end: end,
        source_text: scope_source(*value, source),
        properties,
    });
    result.edges.push(ExtractedEdge {
        src_qn: file_qn.to_string(),
        dst_qn: qn.clone(),
        kind: "defines".to_string(),
        conf_class: "extracted".to_string(),
        confidence: 1.0,
        properties: vec![],
    });
    emit_calls(value, source, &qn, file_path, file_is_test, result);
}

fn emit_import_edge(
    module: &str,
    bindings: BTreeMap<String, String>,
    owner: &str,
    result: &mut ExtractionResult,
) {
    let qname = format!("module::{}", module);
    if !result.nodes.iter().any(|node| node.qualified_name == qname) {
        result.nodes.push(ExtractedNode {
            kind: "module".to_string(),
            qualified_name: qname.clone(),
            name: module.to_string(),
            source_uri: None,
            line_start: 0,
            line_end: 0,
            source_text: None,
            properties: vec![],
        });
    }
    result.edges.push(ExtractedEdge {
        src_qn: owner.to_string(),
        dst_qn: qname,
        kind: "imports".to_string(),
        conf_class: "extracted".to_string(),
        confidence: 1.0,
        properties: vec![
            ("module_path".to_string(), module.to_string()),
            (
                "imported_symbols".to_string(),
                serde_json::json!(bindings).to_string(),
            ),
        ],
    });
}

fn emit_calls(
    node: &tree_sitter::Node,
    source: &[u8],
    caller_qn: &str,
    file_path: &str,
    file_is_test: bool,
    result: &mut ExtractionResult,
) {
    let locals = scope_bindings(*node, source);
    let mut stack: Vec<tree_sitter::Node> = children(node);
    while let Some(child) = stack.pop() {
        match child.kind() {
            "function_declaration" | "generator_function_declaration" => {
                emit_fn(&child, caller_qn, file_path, file_is_test, source, result);
                continue;
            }
            "class_declaration" | "class" | "class_expression" => {
                emit_class(&child, caller_qn, file_path, file_is_test, source, result);
                continue;
            }
            "method_definition" => {
                emit_method(&child, caller_qn, file_path, file_is_test, source, result);
                continue;
            }
            "import_statement" => {
                if let Some((module, bindings)) = statement_import(child, source) {
                    emit_import_edge(&module, bindings, caller_qn, result);
                }
                continue;
            }
            "export_statement" => {
                let names = exported_locals(child, source);
                if !names.is_empty() {
                    if let Some(owner) = result
                        .nodes
                        .iter_mut()
                        .find(|node| node.qualified_name == caller_qn)
                    {
                        let mut combined: BTreeMap<String, String> = owner
                            .properties
                            .iter()
                            .find(|(key, _)| key == "exported_locals")
                            .and_then(|(_, value)| serde_json::from_str(value).ok())
                            .unwrap_or_default();
                        combined.extend(names);
                        owner.properties.retain(|(key, _)| key != "exported_locals");
                        owner.properties.push((
                            "exported_locals".to_string(),
                            serde_json::json!(combined).to_string(),
                        ));
                    }
                }
                if let Some((module, bindings)) = statement_import(child, source) {
                    emit_import_edge(&module, BTreeMap::new(), caller_qn, result);
                    if let Some(edge) = result.edges.last_mut() {
                        edge.properties.push((
                            "reexported_symbols".to_string(),
                            serde_json::json!(bindings).to_string(),
                        ));
                        let mut cursor = child.walk();
                        let wildcard = child.children(&mut cursor).any(|part| part.kind() == "*");
                        edge.properties.push((
                            "reexport_all".to_string(),
                            serde_json::json!(wildcard).to_string(),
                        ));
                    }
                }
            }
            "assignment_expression" => {
                if emit_assignment(&child, caller_qn, file_path, file_is_test, source, result) {
                    continue;
                }
            }
            "variable_declarator" => {
                if !locals.iter().any(|name| name == "require") {
                    if let Some((module, bindings)) = declaration_import(child, source) {
                        emit_import_edge(&module, bindings, caller_qn, result);
                    }
                }
                if let (Some(name), Some(value)) = (
                    child.child_by_field_name("name"),
                    child.child_by_field_name("value"),
                ) {
                    if name.kind() == "identifier" && is_callable(value) {
                        emit_assigned_function(
                            &value,
                            &text(&name, source),
                            caller_qn,
                            file_path,
                            file_is_test,
                            source,
                            result,
                        );
                        continue;
                    }
                }
            }
            "function_expression" | "arrow_function" | "generator_function" => {
                let position = child.start_position();
                let name = format!("callback_{}_{}", position.row + 1, position.column + 1);
                emit_assigned_function(
                    &child,
                    &name,
                    caller_qn,
                    file_path,
                    file_is_test,
                    source,
                    result,
                );
                continue;
            }
            _ => {}
        }
        if child.kind() == "call_expression" {
            let func_node = child
                .child_by_field_name("function")
                .or_else(|| child.child_by_field_name("callee"));
            if let Some(func) = func_node {
                if func.kind() == "identifier"
                    && text(&func, source) == "require"
                    && !locals.iter().any(|name| name == "require")
                {
                    if let Some(arguments) = child.child_by_field_name("arguments") {
                        if arguments.named_child_count() == 1 {
                            if let Some(module) = arguments
                                .named_child(0)
                                .and_then(|argument| literal(argument, source))
                            {
                                let qname = format!("module::{}", module);
                                if !result.edges.iter().any(|edge| {
                                    edge.kind == "imports"
                                        && edge.src_qn == caller_qn
                                        && edge.dst_qn == qname
                                }) {
                                    emit_import_edge(&module, BTreeMap::new(), caller_qn, result);
                                }
                            }
                        }
                    }
                    stack.extend(children(&child));
                    continue;
                }
                let mut name = None;
                let mut receiver = None;
                if let Some(immediate) = immediate_callable(func) {
                    let position = immediate.start_position();
                    result.edges.push(ExtractedEdge {
                        src_qn: caller_qn.to_string(),
                        dst_qn: format!(
                            "{}::callback_{}_{}",
                            caller_qn,
                            position.row + 1,
                            position.column + 1
                        ),
                        kind: "calls".to_string(),
                        conf_class: "extracted".to_string(),
                        confidence: 1.0,
                        properties: vec![],
                    });
                }
                match func.kind() {
                    "identifier" => {
                        name = Some(text(&func, source));
                    }
                    "member_expression" => {
                        if let Some(prop) = func.child_by_field_name("property") {
                            name = Some(text(&prop, source));
                        }
                        if let Some(obj) = func.child_by_field_name("object") {
                            receiver = Some(text(&obj, source));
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
