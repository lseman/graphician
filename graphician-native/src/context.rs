//! Bounded discovery over live Python adjacency. No O(E) snapshot per query.
use pyo3::intern;
use pyo3::prelude::*;
use pyo3::types::{PyDict, PySet};
use std::collections::HashSet;

type Neighbor = (u64, Py<PyAny>, Py<PyAny>, bool);

#[pyclass]
pub struct ContextTraversal {
    visited: HashSet<u64>,
    limit: usize,
    directions: Vec<bool>,
    prefer_calls: bool,
}

#[pymethods]
impl ContextTraversal {
    #[new]
    fn new(seeds: Vec<u64>, limit: usize, mode: &str, direction: &str) -> Self {
        let directions = match direction {
            "out" => vec![true],
            "in" => vec![false],
            _ if mode == "debug" => vec![false, true],
            _ => vec![true, false],
        };
        Self {
            visited: seeds.into_iter().collect(),
            limit,
            directions,
            prefer_calls: mode == "implement",
        }
    }

    /// Discover only the next frontier. Python decides whether a returned
    /// node fits the serialized budget before requesting its descendants.
    #[pyo3(signature = (graph, source, at_max_depth, kinds, node_filter))]
    fn expand(
        &mut self,
        graph: &Bound<'_, PyAny>,
        source: &Bound<'_, PyAny>,
        at_max_depth: bool,
        kinds: Option<&Bound<'_, PySet>>,
        node_filter: Option<&Bound<'_, PyAny>>,
    ) -> PyResult<(Vec<Neighbor>, bool)> {
        let py = graph.py();
        let mut result = Vec::new();
        let get_node = graph.getattr(intern!(py, "node"))?;
        // Read each direction once, including on lazy SQLite projections.
        // One spare entry per tier lets us detect truncation even if higher
        // priority edges to the same neighbor are encountered later.
        let remaining = self.limit.saturating_sub(self.visited.len());
        let mut tiers: [Vec<Neighbor>; 3] = Default::default();
        let mut seen: [HashSet<u64>; 3] = Default::default();
        let first = if self.prefer_calls { 0 } else { 1 };
        'directions: for outgoing in &self.directions {
            let method = if *outgoing {
                intern!(py, "out_neighbors")
            } else {
                intern!(py, "in_neighbors")
            };
            let rows = graph.call_method1(method, (source,))?;
            for row in rows.try_iter()? {
                let row = row?;
                let neighbor = row.get_item(0)?;
                let id = neighbor.getattr(intern!(py, "value"))?.extract::<u64>()?;
                if self.visited.contains(&id) {
                    continue;
                }
                let edge = row.get_item(1)?;
                let kind = edge.getattr(intern!(py, "kind"))?;
                if let Some(allowed) = kinds {
                    if !allowed.contains(&kind)? {
                        continue;
                    }
                }
                let node = get_node.call1((&neighbor,))?;
                if node.is_none() {
                    continue;
                }
                let qname = node.getattr(intern!(py, "qualified_name"))?;
                let qname = qname.extract::<&str>()?;
                let props = node
                    .getattr(intern!(py, "properties"))?
                    .downcast_into::<PyDict>()?;
                let boundary = qname.starts_with("call::")
                    || qname.starts_with("type::")
                    || qname.starts_with("stub::")
                    || props
                        .get_item(intern!(py, "_stub"))?
                        .map(|v| v.is_truthy())
                        .transpose()?
                        .unwrap_or(false)
                    || props
                        .get_item(intern!(py, "is_stub"))?
                        .map(|v| v.is_truthy())
                        .transpose()?
                        .unwrap_or(false);
                let rank = if boundary {
                    2
                } else if self.prefer_calls && *outgoing && kind.eq("calls")? {
                    0
                } else {
                    1
                };
                if tiers[rank].len() > remaining || !seen[rank].insert(id) {
                    continue;
                }
                if let Some(filter) = node_filter {
                    if !filter.call1((&node,))?.is_truthy()? {
                        continue;
                    }
                }
                if at_max_depth || remaining == 0 {
                    return Ok((result, true));
                }
                tiers[rank].push((id, node.unbind(), edge.unbind(), *outgoing));
                if tiers[first].len() > remaining {
                    break 'directions;
                }
            }
        }
        for entry in tiers.into_iter().flatten() {
            if self.visited.insert(entry.0) {
                if result.len() == remaining {
                    return Ok((result, true));
                }
                result.push(entry);
            }
        }
        Ok((result, false))
    }
}
