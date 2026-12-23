//! Receiver evidence and lexical import lookup for a single resolution pass.
use pyo3::prelude::*;
use regex::Regex;
use std::collections::{HashMap, HashSet};
use std::sync::LazyLock;

// Match Python re's Unicode alphanumerics and whitespace. Rust's default
// word class also accepts combining marks and connector punctuation.
fn binding_pattern(pattern: &str) -> Regex {
    Regex::new(
        &pattern
            .replace(r"\w", r"[\pL\pN_]")
            .replace(r"\s", r"[\s\x1c-\x1f]"),
    )
    .unwrap()
}

// Pattern priority matters: an explicit annotation wins over a constructor,
// even if the constructor appears earlier in the source.
static LET_BINDINGS: LazyLock<[Regex; 3]> = LazyLock::new(|| {
    [
        r"let\s+(?:mut\s+)?(\w+)\s*:\s*([A-Z]\w+)",
        r"let\s+(?:mut\s+)?(\w+)\s*=\s*([A-Z]\w+)::",
        r"let\s+(?:mut\s+)?(\w+)\s*=\s*([A-Z]\w+)\s*\{",
    ]
    .map(binding_pattern)
});
static ASSIGNMENTS: LazyLock<[Regex; 2]> = LazyLock::new(|| {
    [
        r"(\w+)\s*:\s*([A-Z]\w+)\s*=",
        r"(\w+)\s*=\s*([A-Z]\w+)(?:\.\w+)*\s*[(\{]",
    ]
    .map(binding_pattern)
});

#[pyfunction]
pub fn receiver_bindings(source: &str) -> HashMap<&str, &str> {
    let mut result = HashMap::new();
    let rust: &[Regex] = if source.contains("let") {
        &*LET_BINDINGS
    } else {
        &[]
    };
    for pattern in rust.iter().chain(ASSIGNMENTS.iter()) {
        for captures in pattern.captures_iter(source) {
            let (_, [name, ty]) = captures.extract();
            result.entry(name).or_insert(ty);
        }
    }
    result
}

struct Scope {
    file: Option<String>,
    python_class: bool,
    locals: HashSet<String>,
    reassigned: HashSet<String>,
}

#[pyclass]
pub struct ImportScopes {
    scopes: HashMap<String, Scope>,
    imports: HashMap<String, HashSet<String>>,
}

#[pymethods]
impl ImportScopes {
    #[new]
    fn new(bindings: Vec<(String, String)>) -> Self {
        let mut imports: HashMap<String, HashSet<String>> = HashMap::new();
        for (owner, name) in bindings {
            imports.entry(owner).or_default().insert(name);
        }
        Self {
            scopes: HashMap::new(),
            imports,
        }
    }

    #[pyo3(signature = (name, file, python_class, locals, reassigned))]
    fn add_scope(
        &mut self,
        name: String,
        file: Option<String>,
        python_class: bool,
        locals: Vec<String>,
        reassigned: Vec<String>,
    ) {
        self.scopes.insert(
            name,
            Scope {
                file,
                python_class,
                locals: locals.into_iter().collect(),
                reassigned: reassigned.into_iter().collect(),
            },
        );
    }

    /// Return the binding owner or the shadowing scope. Python methods skip
    /// class namespaces when resolving free names in enclosing scopes.
    fn lookup(&self, caller: &str, uri: &str, local: &str) -> (Option<String>, Option<String>) {
        let python = matches!(
            std::path::Path::new(uri)
                .extension()
                .and_then(|e| e.to_str()),
            Some("py" | "pyi")
        );
        let mut scope = caller;
        while !scope.is_empty() {
            let owner = self.scopes.get(scope);
            if !(python && scope != caller && owner.is_some_and(|s| s.python_class)) {
                if owner.is_some_and(|s| s.reassigned.contains(local)) {
                    return (None, Some(scope.into()));
                }
                let key = owner.and_then(|s| s.file.as_deref()).unwrap_or(scope);
                if self
                    .imports
                    .get(key)
                    .is_some_and(|names| names.contains(local))
                {
                    return (Some(key.into()), None);
                }
                if owner.is_some_and(|s| s.locals.contains(local)) {
                    return (None, Some(scope.into()));
                }
            }
            let Some((parent, _)) = scope.rsplit_once("::") else {
                break;
            };
            scope = parent;
        }
        if !uri.is_empty()
            && self
                .imports
                .get(uri)
                .is_some_and(|names| names.contains(local))
        {
            return (Some(uri.into()), None);
        }
        (None, None)
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn explicit_bindings_win_and_repeated_names_keep_the_first_match() {
        let bindings = receiver_bindings(
            "x = Early(); let mut x: Later; y = First.new(); y = Second(); let z = Other::new(); β = Résumé()",
        );
        assert_eq!(bindings["x"], "Later");
        assert_eq!(bindings["y"], "First");
        assert_eq!(bindings["z"], "Other");
        assert_eq!(bindings["β"], "Résumé");
    }

    #[test]
    fn nested_class_visibility_and_reassignment() {
        let mut scopes =
            ImportScopes::new(vec![("a.py".into(), "x".into()), ("C".into(), "x".into())]);
        scopes.add_scope("C".into(), None, true, vec![], vec![]);
        assert_eq!(
            scopes.lookup("C::f", "a.py", "x"),
            (Some("a.py".into()), None)
        );
        assert_eq!(scopes.lookup("C", "a.py", "x"), (Some("C".into()), None));
        assert_eq!(scopes.lookup("C::f", "a.ts", "x"), (Some("C".into()), None));
        scopes.add_scope("C::f".into(), None, false, vec![], vec!["x".into()]);
        assert_eq!(
            scopes.lookup("C::f", "a.py", "x"),
            (None, Some("C::f".into()))
        );
    }
}
