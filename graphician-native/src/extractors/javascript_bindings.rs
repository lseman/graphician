//! Static imports and lexical binding evidence, using the extraction AST.
use std::collections::{BTreeMap, BTreeSet};
use tree_sitter::Node;

use super::{children, text};

pub fn literal(node: Node, source: &[u8]) -> Option<String> {
    let value = text(&node, source);
    if node.kind() != "string" || value.len() < 2 || value.contains('\\') {
        return None;
    }
    Some(value[1..value.len() - 1].to_string())
}

fn bound_names(node: Option<Node>, source: &[u8]) -> Vec<String> {
    let Some(node) = node else {
        return vec![];
    };
    match node.kind() {
        "identifier" | "type_identifier" | "shorthand_property_identifier_pattern" => {
            vec![text(&node, source)]
        }
        "assignment_pattern" => bound_names(node.child_by_field_name("left"), source),
        "pair_pattern" => bound_names(node.child_by_field_name("value"), source),
        "required_parameter" | "optional_parameter" => {
            bound_names(node.child_by_field_name("pattern"), source)
        }
        "formal_parameters" | "object_pattern" | "array_pattern" | "rest_pattern" => {
            children(&node)
                .into_iter()
                .flat_map(|child| bound_names(Some(child), source))
                .collect()
        }
        _ => vec![],
    }
}

pub fn statement_import(node: Node, source: &[u8]) -> Option<(String, BTreeMap<String, String>)> {
    statement_bindings(node, source, false)
}

pub fn statement_type_import(
    node: Node,
    source: &[u8],
) -> Option<(String, BTreeMap<String, String>)> {
    statement_bindings(node, source, true)
}

fn statement_bindings(
    node: Node,
    source: &[u8],
    include_types: bool,
) -> Option<(String, BTreeMap<String, String>)> {
    let module = literal(node.child_by_field_name("source")?, source)?;
    let mut bindings = BTreeMap::new();
    let mut cursor = node.walk();
    if !include_types && node.children(&mut cursor).any(|part| part.kind() == "type") {
        return Some((module, bindings));
    }
    let mut stack = children(&node);
    while let Some(child) = stack.pop() {
        match child.kind() {
            "import_specifier" | "export_specifier" => {
                let mut cursor = child.walk();
                if !include_types
                    && child
                        .children(&mut cursor)
                        .any(|part| part.kind() == "type")
                {
                    continue;
                }
                if let Some(name) = child.child_by_field_name("name") {
                    let alias = child.child_by_field_name("alias").unwrap_or(name);
                    bindings.insert(
                        text(&alias, source),
                        literal(name, source).unwrap_or_else(|| text(&name, source)),
                    );
                }
            }
            "namespace_import" | "namespace_export" => {
                if let Some(name) = child.named_child(0) {
                    bindings.insert(text(&name, source), "*".to_string());
                }
            }
            "identifier" if child.parent().is_some_and(|p| p.kind() == "import_clause") => {
                bindings.insert(text(&child, source), "default".to_string());
            }
            _ => stack.extend(children(&child)),
        }
    }
    Some((module, bindings))
}

pub fn declaration_import(node: Node, source: &[u8]) -> Option<(String, BTreeMap<String, String>)> {
    let pattern = node.child_by_field_name("name")?;
    let mut value = node.child_by_field_name("value")?;
    let mut original = "*".to_string();
    if value.kind() == "member_expression" {
        let property = value.child_by_field_name("property")?;
        if property.kind() != "property_identifier" {
            return None;
        }
        original = text(&property, source);
        value = value.child_by_field_name("object")?;
    }
    let function = value.child_by_field_name("function")?;
    let arguments = value.child_by_field_name("arguments")?;
    if value.kind() != "call_expression"
        || function.kind() != "identifier"
        || text(&function, source) != "require"
        || arguments.named_child_count() != 1
    {
        return None;
    }
    let module = literal(arguments.named_child(0)?, source)?;
    let mut bindings = BTreeMap::new();
    if pattern.kind() == "identifier" {
        bindings.insert(text(&pattern, source), original);
    } else if pattern.kind() == "object_pattern" && original == "*" {
        for child in children(&pattern) {
            if child.kind() == "shorthand_property_identifier_pattern" {
                bindings.insert(text(&child, source), text(&child, source));
            } else if child.kind() == "pair_pattern" {
                if let (Some(key), Some(local)) = (
                    child.child_by_field_name("key"),
                    child.child_by_field_name("value"),
                ) {
                    if local.kind() == "identifier" {
                        bindings.insert(
                            text(&local, source),
                            literal(key, source).unwrap_or_else(|| text(&key, source)),
                        );
                    }
                }
            }
        }
    }
    Some((module, bindings))
}

pub fn scope_bindings(node: Node, source: &[u8]) -> Vec<String> {
    let mut names: BTreeSet<_> = bound_names(node.child_by_field_name("parameters"), source)
        .into_iter()
        .collect();
    names.extend(bound_names(node.child_by_field_name("parameter"), source));
    let mut stack = children(&node);
    while let Some(child) = stack.pop() {
        match child.kind() {
            "internal_module" | "module" => {
                if let Some(name) = child.child_by_field_name("name") {
                    if matches!(name.kind(), "identifier" | "nested_identifier") {
                        names.insert(
                            text(&name, source)
                                .split('.')
                                .next()
                                .unwrap_or_default()
                                .to_string(),
                        );
                    }
                }
                continue;
            }
            "import_statement" => {
                if let Some((_, bindings)) = statement_bindings(child, source, true) {
                    names.extend(bindings.into_keys());
                }
                continue;
            }
            "function_declaration"
            | "generator_function_declaration"
            | "class_declaration"
            | "abstract_class_declaration" => {
                names.extend(bound_names(child.child_by_field_name("name"), source));
                continue;
            }
            "function_expression"
            | "arrow_function"
            | "generator_function"
            | "method_definition"
            | "method_signature"
            | "abstract_method_signature"
            | "class" => continue,
            "variable_declarator" => {
                names.extend(bound_names(child.child_by_field_name("name"), source))
            }
            "assignment_expression" => {
                if let Some(left) = child.child_by_field_name("left") {
                    if left.kind() == "identifier" {
                        names.insert(text(&left, source));
                    }
                }
            }
            _ => {}
        }
        stack.extend(children(&child));
    }
    names.into_iter().collect()
}

pub fn exported_names(node: Node, name: &str, module_scope: bool) -> Vec<String> {
    let mut parent = node.parent();
    if parent.is_some_and(|parent| parent.kind() == "variable_declarator") {
        parent = parent.and_then(|parent| parent.parent());
        if parent.is_some_and(|parent| {
            matches!(
                parent.kind(),
                "lexical_declaration" | "variable_declaration"
            )
        }) {
            parent = parent.and_then(|parent| parent.parent());
        }
    }
    while parent.is_some_and(|node| node.kind() == "ambient_declaration") {
        parent = parent.and_then(|node| node.parent());
    }
    if let Some(parent) = parent {
        if parent.kind() == "export_statement" {
            return vec![if children(&parent)
                .iter()
                .any(|child| child.kind() == "default")
            {
                "default".to_string()
            } else {
                name.to_string()
            }];
        }
    }
    if module_scope {
        if name == "module::exports" {
            return vec!["default".to_string()];
        }
        if name.starts_with("exports::") || name.starts_with("module::exports::") {
            return vec![name.rsplit("::").next().unwrap_or(name).to_string()];
        }
    }
    vec![]
}

pub fn scope_reassignments(node: Node, source: &[u8]) -> Vec<String> {
    let mut names = BTreeSet::new();
    let mut stack = children(&node);
    while let Some(child) = stack.pop() {
        if matches!(
            child.kind(),
            "internal_module"
                | "module"
                | "function_declaration"
                | "generator_function_declaration"
                | "function_expression"
                | "arrow_function"
                | "generator_function"
                | "method_definition"
                | "method_signature"
                | "abstract_method_signature"
                | "class_declaration"
                | "abstract_class_declaration"
                | "class"
        ) {
            continue;
        }
        if child.kind() == "assignment_expression" {
            if let Some(left) = child.child_by_field_name("left") {
                if left.kind() == "identifier" {
                    names.insert(text(&left, source));
                }
            }
        }
        stack.extend(children(&child));
    }
    names.into_iter().collect()
}

pub fn exported_locals(node: Node, source: &[u8]) -> BTreeMap<String, String> {
    exported_local_bindings(node, source, false)
}

pub fn exported_type_locals(node: Node, source: &[u8]) -> BTreeMap<String, String> {
    exported_local_bindings(node, source, true)
}

fn exported_local_bindings(
    node: Node,
    source: &[u8],
    include_types: bool,
) -> BTreeMap<String, String> {
    let mut names = BTreeMap::new();
    let mut cursor = node.walk();
    if node.child_by_field_name("source").is_some()
        || (!include_types && node.children(&mut cursor).any(|part| part.kind() == "type"))
    {
        return names;
    }
    if let Some(value) = node.child_by_field_name("value") {
        if value.kind() == "identifier" {
            names.insert("default".to_string(), text(&value, source));
            return names;
        }
    }
    for clause in children(&node) {
        if clause.kind() == "export_clause" {
            for specifier in children(&clause) {
                let mut cursor = specifier.walk();
                if !include_types
                    && specifier
                        .children(&mut cursor)
                        .any(|part| part.kind() == "type")
                {
                    continue;
                }
                if let Some(name) = specifier.child_by_field_name("name") {
                    let alias = specifier.child_by_field_name("alias").unwrap_or(name);
                    names.insert(
                        literal(alias, source).unwrap_or_else(|| text(&alias, source)),
                        text(&name, source),
                    );
                }
            }
        }
    }
    names
}

pub fn leading_comments(mut node: Node, source: &[u8]) -> String {
    while let Some(parent) = node.parent() {
        if !matches!(
            parent.kind(),
            "assignment_expression"
                | "expression_statement"
                | "parenthesized_expression"
                | "variable_declarator"
                | "lexical_declaration"
                | "variable_declaration"
                | "export_statement"
        ) {
            break;
        }
        node = parent;
    }
    let mut previous = node.prev_named_sibling();
    let mut boundary = node.start_position().row;
    let mut comments = Vec::new();
    while let Some(comment) = previous {
        if comment.kind() != "comment"
            || comments.len() >= 16
            || boundary.saturating_sub(comment.end_position().row) > 1
        {
            break;
        }
        let before = comment.prev_named_sibling();
        if before.is_some_and(|before| before.end_position().row == comment.start_position().row) {
            break;
        }
        comments.push(text(&comment, source));
        boundary = comment.start_position().row;
        previous = before;
    }
    comments.reverse();
    comments.join("\n").chars().take(4096).collect()
}
