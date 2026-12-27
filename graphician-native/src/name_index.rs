//! Exact symbol lookup without building an adjacency snapshot.
use pyo3::intern;
use pyo3::prelude::*;
use pyo3::types::PyDict;
use std::collections::HashMap;

#[pyclass(frozen)]
pub struct NameIndex {
    // Most names occur once. Keep the first ID inline.
    entries: HashMap<String, (u64, Vec<u64>)>,
}

#[pymethods]
impl NameIndex {
    #[new]
    fn new(nodes: &Bound<'_, PyDict>) -> PyResult<Self> {
        let name = intern!(nodes.py(), "name");
        let mut entries = HashMap::with_capacity(nodes.len());
        for (id, node) in nodes.iter() {
            let id = id.extract::<u64>()?;
            let key = node.getattr(name)?.extract::<String>()?;
            match entries.entry(key) {
                std::collections::hash_map::Entry::Vacant(entry) => {
                    entry.insert((id, Vec::new()));
                }
                std::collections::hash_map::Entry::Occupied(mut entry) => {
                    entry.get_mut().1.push(id);
                }
            }
        }
        Ok(Self { entries })
    }

    fn lookup(&self, name: &str) -> Vec<u64> {
        let Some((first, rest)) = self.entries.get(name) else {
            return Vec::new();
        };
        let mut ids = Vec::with_capacity(1 + rest.len());
        ids.push(*first);
        ids.extend_from_slice(rest);
        ids
    }
}
