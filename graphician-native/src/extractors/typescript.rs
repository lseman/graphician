//! TypeScript/TSX extraction.
//! Emits: File, Class, Interface, TypeAlias, Enum, Function, Method, Module

use super::javascript::scope_source;
use super::javascript_bindings::{
    exported_locals, exported_names, exported_type_locals, leading_comments, scope_bindings,
    scope_reassignments, statement_import, statement_type_import,
};
use pyo3::prelude::*;

use super::{children, result_to_dict, text};
use super::{CallPlaceholder, ExtractedEdge, ExtractedNode, ExtractionResult};
use crate::{extract_decorators, is_test_file_path, is_test_name};

#[pyfunction]
#[pyo3(signature = (source, file_path="", file_qn=""))]
pub fn extract_typescript_file(
    py: Python,
    source: &[u8],
    file_path: &str,
    file_qn: &str,
) -> PyResult<PyObject> {
    let is_tsx = file_path.ends_with(".tsx") || file_path.ends_with(".jsx");
    let lang = if is_tsx {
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

    let file_name = std::path::Path::new(file_path)
        .file_stem()
        .map(|s| s.to_string_lossy().to_string())
        .unwrap_or_else(|| "unknown".to_string());

    let mut result = ExtractionResult {
        nodes: Vec::new(),
        edges: Vec::new(),
        calls: Vec::new(),
    };

    let declaration_only = [".d.ts", ".d.mts", ".d.cts"]
        .iter()
        .any(|suffix| file_path.ends_with(suffix));
    let mut file_properties = binding_properties(root, &file_name, source);
    file_properties.extend(crate::parse_quality_properties(root));
    let implicit = implicit_exports(root, declaration_only)
        && children(&root)
            .iter()
            .any(|child| matches!(child.kind(), "import_statement" | "export_statement"));
    file_properties.push(("implicit_exports".to_string(), implicit.to_string()));
    // File node
    let lines = source.split(|&byte| byte == b'\n').count();
    result.nodes.push(ExtractedNode {
        kind: "file".to_string(),
        qualified_name: file_qn_full.clone(),
        name: file_name.clone(),
        source_uri: Some(file_path.to_string()),
        line_start: 0,
        line_end: lines,
        source_text: Some(source_str.clone()),
        properties: file_properties,
    });

    // Module initialization uses the same lexical-scope ownership rules.
    emit_scope(&root, source, &file_qn_full, declaration_only, &mut result);

    result_to_dict(py, &result)
}

fn implicit_exports(node: tree_sitter::Node, declaration_only: bool) -> bool {
    declaration_only
        && !children(&node).iter().any(|child| {
            child.kind() == "export_statement" && child.child_by_field_name("declaration").is_none()
        })
}

fn binding_properties(node: tree_sitter::Node, name: &str, source: &[u8]) -> Vec<(String, String)> {
    let mut locals = std::collections::BTreeMap::new();
    let mut type_locals = std::collections::BTreeMap::new();
    for child in children(&node) {
        if child.kind() == "export_statement" {
            locals.extend(exported_locals(child, source));
            type_locals.extend(exported_type_locals(child, source));
        }
    }
    vec![
        (
            "type_exported_locals".to_string(),
            serde_json::json!(type_locals).to_string(),
        ),
        ("dialect".to_string(), "typescript".to_string()),
        (
            "leading_comments".to_string(),
            leading_comments(node, source),
        ),
        (
            "exported_names".to_string(),
            serde_json::json!(exported_names(node, name, false)).to_string(),
        ),
        (
            "local_bindings".to_string(),
            serde_json::json!(scope_bindings(node, source)).to_string(),
        ),
        (
            "reassigned_bindings".to_string(),
            serde_json::json!(scope_reassignments(node, source)).to_string(),
        ),
        (
            "exported_locals".to_string(),
            serde_json::json!(locals).to_string(),
        ),
    ]
}

fn heritage_reference(node: tree_sitter::Node, source: &[u8]) -> Option<String> {
    match node.kind() {
        "generic_type" => heritage_reference(node.child_by_field_name("name")?, source),
        "identifier" | "type_identifier" | "nested_type_identifier" => Some(text(&node, source)),
        "member_expression" => {
            let owner = heritage_reference(node.child_by_field_name("object")?, source)?;
            let member = node.child_by_field_name("property")?;
            (member.kind() == "property_identifier")
                .then(|| format!("{}.{}", owner, text(&member, source)))
        }
        _ => None,
    }
}

fn emit_heritage(
    node: &tree_sitter::Node,
    owner: &str,
    source: &[u8],
    result: &mut ExtractionResult,
) {
    for heritage in children(node) {
        let clauses = if heritage.kind() == "class_heritage" {
            children(&heritage)
        } else {
            vec![heritage]
        };
        for clause in clauses {
            let (bases, kind) = match clause.kind() {
                "extends_clause" => (
                    clause
                        .child_by_field_name("value")
                        .into_iter()
                        .collect::<Vec<_>>(),
                    "inherits",
                ),
                "implements_clause" => (children(&clause), "implements"),
                "extends_type_clause" => (children(&clause), "inherits"),
                _ => continue,
            };
            for base in bases {
                if let Some(name) = heritage_reference(base, source) {
                    let qname = format!("type::{}", name);
                    result.nodes.push(ExtractedNode {
                        kind: "class".to_string(),
                        qualified_name: qname.clone(),
                        name,
                        source_uri: None,
                        line_start: 0,
                        line_end: 0,
                        source_text: None,
                        properties: vec![
                            ("dialect".to_string(), "typescript".to_string()),
                            ("role".to_string(), "base_class".to_string()),
                        ],
                    });
                    result.edges.push(ExtractedEdge {
                        src_qn: owner.to_string(),
                        dst_qn: qname,
                        kind: kind.to_string(),
                        conf_class: "extracted".to_string(),
                        confidence: 1.0,
                        properties: vec![],
                    });
                }
            }
        }
    }
}

fn emit_class(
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
    let start = (node.start_position().row + 1) as usize;
    let end = (node.end_position().row + 1) as usize;
    let src_text = scope_source(*node, source);

    let mut props = binding_properties(*node, &name, source);
    props.push((
        "is_abstract".to_string(),
        (node.kind() == "abstract_class_declaration").to_string(),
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
        name: name.clone(),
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

    emit_heritage(node, &qn, source, result);
    // Methods
    if let Some(body) = node.child_by_field_name("body") {
        let mut cursor = body.walk();
        for child in body.children(&mut cursor) {
            if matches!(
                child.kind(),
                "method_definition" | "method_signature" | "abstract_method_signature"
            ) {
                emit_method(&child, &qn, file_path, file_is_test, source, result, &[]);
            }
        }
    }
}

fn emit_interface(
    node: &tree_sitter::Node,
    file_qn: &str,
    file_path: &str,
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
    let start = (node.start_position().row + 1) as usize;
    let end = (node.end_position().row + 1) as usize;
    let src_text = scope_source(*node, source);

    result.nodes.push(ExtractedNode {
        kind: "trait".to_string(),
        qualified_name: qn.clone(),
        name: name.clone(),
        source_uri: Some(file_path.to_string()),
        line_start: start,
        line_end: end,
        source_text: src_text,
        properties: binding_properties(*node, &name, source),
    });
    result.edges.push(ExtractedEdge {
        src_qn: file_qn.to_string(),
        dst_qn: qn.clone(),
        kind: "defines".to_string(),
        conf_class: "extracted".to_string(),
        confidence: 1.0,
        properties: vec![],
    });
    emit_heritage(node, &qn, source, result);
}

fn emit_type_alias(
    node: &tree_sitter::Node,
    file_qn: &str,
    file_path: &str,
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
    let start = (node.start_position().row + 1) as usize;
    let end = (node.end_position().row + 1) as usize;
    let src_text = scope_source(*node, source);

    result.nodes.push(ExtractedNode {
        kind: "type".to_string(),
        qualified_name: qn.clone(),
        name: name.clone(),
        source_uri: Some(file_path.to_string()),
        line_start: start,
        line_end: end,
        source_text: src_text,
        properties: {
            let mut props = binding_properties(*node, &name, source);
            props.push(("role".to_string(), "type_alias".to_string()));
            props
        },
    });
    result.edges.push(ExtractedEdge {
        src_qn: file_qn.to_string(),
        dst_qn: qn.clone(),
        kind: "defines".to_string(),
        conf_class: "extracted".to_string(),
        confidence: 1.0,
        properties: vec![],
    });
}

fn emit_enum(
    node: &tree_sitter::Node,
    file_qn: &str,
    file_path: &str,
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
    let start = (node.start_position().row + 1) as usize;
    let end = (node.end_position().row + 1) as usize;
    let src_text = scope_source(*node, source);

    result.nodes.push(ExtractedNode {
        kind: "class".to_string(),
        qualified_name: qn.clone(),
        name: name.clone(),
        source_uri: Some(file_path.to_string()),
        line_start: start,
        line_end: end,
        source_text: src_text,
        properties: vec![("dialect".to_string(), "typescript".to_string())],
    });
    result.edges.push(ExtractedEdge {
        src_qn: file_qn.to_string(),
        dst_qn: qn.clone(),
        kind: "defines".to_string(),
        conf_class: "extracted".to_string(),
        confidence: 1.0,
        properties: vec![],
    });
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

    let mut props = binding_properties(*node, &name, source);
    if is_test {
        props.push(("is_test".to_string(), "true".to_string()));
    }

    result.nodes.push(ExtractedNode {
        kind: "function".to_string(),
        qualified_name: qn.clone(),
        name: name.clone(),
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
        emit_calls(node, source, &qn, result);
    }
}

fn emit_method(
    node: &tree_sitter::Node,
    parent_qn: &str,
    file_path: &str,
    file_is_test: bool,
    source: &[u8],
    result: &mut ExtractionResult,
    _scope: &[String],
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

    let mut props = binding_properties(*node, &name, source);
    props.push((
        "is_abstract".to_string(),
        (node.kind() == "abstract_method_signature").to_string(),
    ));
    props.push((
        "is_declaration".to_string(),
        matches!(
            node.kind(),
            "method_signature" | "abstract_method_signature"
        )
        .to_string(),
    ));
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
        src_qn: parent_qn.to_string(),
        dst_qn: qn.clone(),
        kind: "defines".to_string(),
        conf_class: "extracted".to_string(),
        confidence: 1.0,
        properties: vec![],
    });
    if node.child_by_field_name("body").is_some() {
        emit_calls(node, source, &qn, result);
    }
}

fn emit_callable(
    value: tree_sitter::Node,
    name: &str,
    owner: &str,
    file_path: &str,
    source: &[u8],
    result: &mut ExtractionResult,
) -> String {
    let qname = format!("{}::{}", owner, name);
    result.nodes.push(ExtractedNode {
        kind: "function".to_string(),
        qualified_name: qname.clone(),
        name: name.to_string(),
        source_uri: Some(file_path.to_string()),
        line_start: value.start_position().row + 1,
        line_end: value.end_position().row + 1,
        source_text: super::javascript::scope_source(value, source),
        properties: {
            let mut props = binding_properties(value, name, source);
            props.push((
                "lexical_this".to_string(),
                (value.kind() == "arrow_function").to_string(),
            ));
            props
        },
    });
    result.edges.push(ExtractedEdge {
        src_qn: owner.to_string(),
        dst_qn: qname.clone(),
        kind: "defines".to_string(),
        conf_class: "extracted".to_string(),
        confidence: 1.0,
        properties: vec![],
    });
    emit_calls(&value, source, &qname, result);
    qname
}

fn emit_lexical(
    node: &tree_sitter::Node,
    owner: &str,
    file_path: &str,
    source: &[u8],
    result: &mut ExtractionResult,
) {
    for declaration in children(node) {
        if let (Some(name), Some(value)) = (
            declaration.child_by_field_name("name"),
            declaration.child_by_field_name("value"),
        ) {
            if name.kind() == "identifier"
                && matches!(
                    value.kind(),
                    "arrow_function" | "function_expression" | "generator_function"
                )
            {
                emit_callable(
                    value,
                    &text(&name, source),
                    owner,
                    file_path,
                    source,
                    result,
                );
            }
        }
    }
}

fn emit_import(
    node: &tree_sitter::Node,
    owner: &str,
    source: &[u8],
    result: &mut ExtractionResult,
) {
    let Some((module, bindings)) = statement_import(*node, source) else {
        return;
    };
    let qname = format!("module::{}", module);
    if !result.nodes.iter().any(|node| node.qualified_name == qname) {
        result.nodes.push(ExtractedNode {
            kind: "module".to_string(),
            qualified_name: qname.clone(),
            name: module.clone(),
            source_uri: None,
            line_start: 0,
            line_end: 0,
            source_text: None,
            properties: vec![],
        });
    }
    let mut properties = vec![("module_path".to_string(), module)];
    if node.kind() == "import_statement" {
        if let Some((_, type_bindings)) = statement_type_import(*node, source) {
            if type_bindings != bindings {
                properties.push((
                    "type_imported_symbols".to_string(),
                    serde_json::json!(type_bindings).to_string(),
                ));
            }
        }
        properties.push((
            "imported_symbols".to_string(),
            serde_json::json!(bindings).to_string(),
        ));
    } else {
        if let Some((_, type_bindings)) = statement_type_import(*node, source) {
            if type_bindings != bindings {
                properties.push((
                    "type_reexported_symbols".to_string(),
                    serde_json::json!(type_bindings).to_string(),
                ));
            }
        }
        properties.push((
            "reexported_symbols".to_string(),
            serde_json::json!(bindings).to_string(),
        ));
        let mut cursor = node.walk();
        let wildcard = node.children(&mut cursor).any(|part| part.kind() == "*");
        let type_only = node
            .children(&mut node.walk())
            .any(|part| part.kind() == "type");
        if wildcard && type_only {
            properties.push(("type_reexport_all".to_string(), "true".to_string()));
        }
        properties.push((
            "reexport_all".to_string(),
            serde_json::json!(wildcard && !type_only).to_string(),
        ));
    }
    result.edges.push(ExtractedEdge {
        src_qn: owner.to_string(),
        dst_qn: qname,
        kind: "imports".to_string(),
        conf_class: "extracted".to_string(),
        confidence: 1.0,
        properties,
    });
}

fn emit_namespace(
    node: tree_sitter::Node,
    owner: &str,
    file_path: &str,
    source: &[u8],
    declaration_only: bool,
    result: &mut ExtractionResult,
) {
    let (Some(name), Some(body)) = (
        node.child_by_field_name("name"),
        node.child_by_field_name("body"),
    ) else {
        return;
    };
    if !matches!(name.kind(), "identifier" | "nested_identifier") {
        return;
    }
    let mut parent = owner.to_string();
    let namespace_name = text(&name, source);
    let parts: Vec<_> = namespace_name.split('.').collect();
    for (index, &part) in parts.iter().enumerate() {
        let qname = format!("{}::{}", parent, part);
        let mut properties = binding_properties(body, part, source);
        properties.retain(|(key, _)| key != "exported_names" && key != "leading_comments");
        properties.push((
            "exported_names".to_string(),
            serde_json::json!(if index > 0 {
                vec![part.to_string()]
            } else {
                exported_names(node, part, false)
            })
            .to_string(),
        ));
        properties.push((
            "leading_comments".to_string(),
            leading_comments(node, source),
        ));
        properties.push(("is_namespace".to_string(), "true".to_string()));
        let implicit_exports = if index + 1 < parts.len() {
            properties.retain(|(key, _)| {
                !matches!(
                    key.as_str(),
                    "local_bindings" | "reassigned_bindings" | "exported_locals"
                )
            });
            properties.push((
                "local_bindings".to_string(),
                serde_json::json!([parts[index + 1]]).to_string(),
            ));
            properties.push(("reassigned_bindings".to_string(), "[]".to_string()));
            properties.push(("exported_locals".to_string(), "{}".to_string()));
            declaration_only
        } else {
            implicit_exports(body, declaration_only)
        };
        properties.push(("implicit_exports".to_string(), implicit_exports.to_string()));
        properties.push(("is_declaration".to_string(), declaration_only.to_string()));
        result.nodes.push(ExtractedNode {
            kind: "module".to_string(),
            qualified_name: qname.clone(),
            name: part.to_string(),
            source_uri: Some(file_path.to_string()),
            line_start: node.start_position().row + 1,
            line_end: node.end_position().row + 1,
            source_text: super::javascript::scope_source(node, source),
            properties,
        });
        result.edges.push(ExtractedEdge {
            src_qn: parent,
            dst_qn: qname.clone(),
            kind: "defines".to_string(),
            conf_class: "extracted".to_string(),
            confidence: 1.0,
            properties: vec![],
        });
        parent = qname;
    }
    emit_scope(&body, source, &parent, declaration_only, result);
}

fn emit_calls(
    node: &tree_sitter::Node,
    source: &[u8],
    caller_qn: &str,
    result: &mut ExtractionResult,
) {
    emit_scope(node, source, caller_qn, false, result);
}

fn emit_scope(
    node: &tree_sitter::Node,
    source: &[u8],
    caller_qn: &str,
    declaration_only: bool,
    result: &mut ExtractionResult,
) {
    let file_path = result
        .nodes
        .iter()
        .find(|node| node.qualified_name == caller_qn)
        .and_then(|node| node.source_uri.clone())
        .unwrap_or_default();
    let file_is_test = is_test_file_path(&file_path);
    let mut stack = children(node);
    let mut namespaces = Vec::new();
    while let Some(child) = stack.pop() {
        match child.kind() {
            "import_statement" => {
                emit_import(&child, caller_qn, source, result);
                continue;
            }
            "export_statement" | "export_declaration" => {
                emit_import(&child, caller_qn, source, result)
            }
            "ambient_declaration" => {
                emit_scope(&child, source, caller_qn, true, result);
                continue;
            }
            "module" => continue, // Do not flatten external string-named module declarations.
            "internal_module" => {
                namespaces.push(child);
                continue;
            }
            "function_signature" if declaration_only => {
                emit_fn(&child, caller_qn, &file_path, file_is_test, source, result);
                if let Some(node) = result.nodes.last_mut() {
                    node.properties
                        .push(("is_declaration".to_string(), "true".to_string()));
                }
                continue;
            }
            "function_declaration" => {
                emit_fn(&child, caller_qn, &file_path, file_is_test, source, result);
                continue;
            }
            "class_declaration" | "abstract_class_declaration" => {
                emit_class(&child, caller_qn, &file_path, file_is_test, source, result);
                continue;
            }
            "interface_declaration" => {
                emit_interface(&child, caller_qn, &file_path, source, result);
                continue;
            }
            "type_alias_declaration" => {
                emit_type_alias(&child, caller_qn, &file_path, source, result);
                continue;
            }
            "enum_declaration" => {
                emit_enum(&child, caller_qn, &file_path, source, result);
                continue;
            }
            "lexical_declaration" | "variable_declaration" => {
                emit_lexical(&child, caller_qn, &file_path, source, result)
            }
            "variable_declarator" => {
                if child.child_by_field_name("value").is_some_and(|value| {
                    matches!(
                        value.kind(),
                        "arrow_function" | "function_expression" | "generator_function"
                    )
                }) {
                    continue;
                }
            }
            "arrow_function"
            | "function_expression"
            | "generator_function"
            | "method_definition" => {
                let position = child.start_position();
                let name = format!("callback_{}_{}", position.row + 1, position.column + 1);
                emit_callable(child, &name, caller_qn, &file_path, source, result);
                continue;
            }
            "call_expression" | "new_expression" => {
                if declaration_only {
                    continue;
                }
                let function = child
                    .child_by_field_name("function")
                    .or_else(|| child.child_by_field_name("constructor"));
                if let Some(function) = function {
                    if let Some(immediate) = super::javascript::immediate_callable(function) {
                        let position = immediate.start_position();
                        let name = format!("callback_{}_{}", position.row + 1, position.column + 1);
                        let target =
                            emit_callable(immediate, &name, caller_qn, &file_path, source, result);
                        result.edges.push(ExtractedEdge {
                            src_qn: caller_qn.to_string(),
                            dst_qn: target,
                            kind: "calls".to_string(),
                            conf_class: "extracted".to_string(),
                            confidence: 1.0,
                            properties: vec![],
                        });
                        if let Some(arguments) = child.child_by_field_name("arguments") {
                            stack.extend(children(&arguments));
                        }
                        continue;
                    }
                    let (name, receiver) = match function.kind() {
                        "identifier" => (Some(text(&function, source)), None),
                        "member_expression" => (
                            function
                                .child_by_field_name("property")
                                .map(|node| text(&node, source)),
                            function
                                .child_by_field_name("object")
                                .map(|node| text(&node, source)),
                        ),
                        _ => (None, None),
                    };
                    if let Some(name) = name.filter(|name| !name.is_empty()) {
                        result.calls.push(CallPlaceholder {
                            caller_qn: caller_qn.to_string(),
                            callee_qn: format!("call::{}", name),
                            receiver,
                            scope: None,
                            shadowed_bindings: Vec::new(),
                        });
                    }
                }
            }
            _ => {}
        }
        stack.extend(children(&child));
    }
    // Runtime declarations keep their kind when augmented by a namespace.
    for namespace in namespaces {
        emit_namespace(
            namespace,
            caller_qn,
            &file_path,
            source,
            declaration_only,
            result,
        );
    }
}
