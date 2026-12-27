//! Shared bounded traversal, path enumeration, and impact walking.

use crate::graph::{NativeEdge, NativeGraph};
use pyo3::exceptions::PyKeyError;
use pyo3::{FromPyObject, PyResult};
use std::cmp::Ordering;
use std::collections::{BinaryHeap, HashMap, VecDeque};

pub(crate) type RankedPath = (Vec<u64>, f64, Vec<(String, f64)>);
pub(crate) type ImpactRow = (u64, f32, usize, Vec<String>);

// Decode the Python dataclasses once before releasing the GIL.
#[derive(FromPyObject)]
struct NodeId {
    value: u64,
}

#[derive(FromPyObject)]
pub(crate) struct PathQuery {
    from_id: NodeId,
    to_id: Option<NodeId>,
    max_hops: usize,
    edge_kinds: Option<Vec<String>>,
    min_confidence: f32,
}

impl PathQuery {
    fn allows(&self, edge: &NativeEdge) -> bool {
        edge.confidence >= self.min_confidence
            && self
                .edge_kinds
                .as_ref()
                .is_none_or(|kinds| kinds.iter().any(|kind| kind == edge.kind.as_ref()))
    }
}

fn start_index(graph: &NativeGraph, id: u64) -> PyResult<usize> {
    graph
        .node_index
        .get(&id)
        .copied()
        .ok_or_else(|| PyKeyError::new_err(format!("node {id} is not present")))
}

pub(crate) fn traverse(
    graph: &NativeGraph,
    start: u64,
    edge_kind: Option<&str>,
    reverse: bool,
    max_hops: usize,
    min_confidence: f32,
) -> PyResult<Vec<u64>> {
    let mut result = Vec::new();
    breadth_first(
        graph,
        start,
        reverse,
        max_hops,
        |edge| {
            edge_kind.is_none_or(|kind| edge.kind.as_ref() == kind)
                && edge.confidence >= min_confidence
        },
        |index| result.push(graph.node_ids[index]),
    )?;
    Ok(result)
}

pub(crate) fn max_depth(graph: &NativeGraph, start: u64, max_hops: usize) -> PyResult<usize> {
    breadth_first(graph, start, false, max_hops, |_| true, |_| {})
}

// First discovery gives the shortest distance. Report the last layer without
// queueing it, which keeps one-hop queries independent of frontier width in queue space.
fn breadth_first(
    graph: &NativeGraph,
    start: u64,
    reverse: bool,
    max_hops: usize,
    allows: impl Fn(&NativeEdge) -> bool,
    mut visit: impl FnMut(usize),
) -> PyResult<usize> {
    let start = start_index(graph, start)?;
    if max_hops == 0 {
        return Ok(0);
    }
    let adjacency = if reverse {
        &graph.reverse_adjacency
    } else {
        &graph.adjacency
    };
    let mut visited = vec![false; graph.node_ids.len()];
    visited[start] = true;
    let mut queue = VecDeque::from([start]);
    let mut maximum = 0;
    for depth in 1..=max_hops {
        if queue.is_empty() {
            break;
        }
        for _ in 0..queue.len() {
            let node = queue.pop_front().expect("current BFS layer");
            for edge in &adjacency[node] {
                if visited[edge.target] || !allows(edge) {
                    continue;
                }
                visited[edge.target] = true;
                maximum = depth;
                visit(edge.target);
                if depth < max_hops {
                    queue.push_back(edge.target);
                }
            }
        }
    }
    Ok(maximum)
}

pub(crate) fn paths(graph: &NativeGraph, query: PathQuery) -> PyResult<Vec<Vec<u64>>> {
    let start = start_index(graph, query.from_id.value)?;
    let target = query
        .to_id
        .as_ref()
        .map(|id| start_index(graph, id.value))
        .transpose()?;
    let mut queue = VecDeque::from([vec![start]]);
    let mut result = Vec::new();
    while let Some(path) = queue.pop_front() {
        let hops = path.len() - 1;
        let node = *path.last().expect("paths are never empty");
        if hops > 0 && target.is_none_or(|target| target == node) {
            result.push(path.iter().map(|&index| graph.node_ids[index]).collect());
        }
        if hops >= query.max_hops || target == Some(node) {
            continue;
        }
        for edge in &graph.adjacency[node] {
            if !query.allows(edge) || path.contains(&edge.target) {
                continue;
            }
            let mut next = path.clone();
            next.push(edge.target);
            queue.push_back(next);
        }
    }
    Ok(result)
}

// Dijkstra-style top-k path search with diversity scoring.
// Returns weighted paths as (node_ids, cost, edge_info) tuples.
pub(crate) fn top_paths(
    graph: &NativeGraph,
    query: PathQuery,
    limit: usize,
    expansion_budget: usize,
) -> PyResult<Vec<RankedPath>> {
    if limit == 0 || expansion_budget == 0 {
        return Ok(Vec::new());
    }
    let max_hops = query.max_hops;
    let start = start_index(graph, query.from_id.value)?;
    let target = query
        .to_id
        .as_ref()
        .map(|id| start_index(graph, id.value))
        .transpose()?;

    let mut heap = BinaryHeap::from([TopPathCandidate {
        cost: 0.0,
        nodes: vec![start],
        edge_indices: Vec::new(),
    }]);

    let mut chosen: Vec<RankedPath> = Vec::new();
    let mut node_expansions: HashMap<usize, usize> = HashMap::new();
    let mut expansions = 0usize;

    while chosen.len() < limit.saturating_mul(3) {
        let Some(cand) = heap.pop() else { break };

        if cand.nodes.len() - 1 > max_hops {
            continue;
        }

        let last = *cand.nodes.last().expect("non-empty");

        let should_record = cand.nodes.len() > 1 && (target.is_none() || target == Some(last));

        if should_record {
            // Diversity compares public IDs on both sides, never dense indices
            // against persisted IDs (which can have gaps after deletions).
            let node_ids: Vec<u64> = cand.nodes.iter().map(|&idx| graph.node_ids[idx]).collect();
            let is_diverse = chosen
                .iter()
                .all(|(chosen_nodes, _, _)| jaccard_overlap(&node_ids, chosen_nodes) <= 0.7);

            if is_diverse || chosen.len() < 3 {
                let edges: Vec<(String, f64)> = (0..cand.nodes.len() - 1)
                    .map(|i| {
                        let src = cand.nodes[i];
                        let edge = &graph.adjacency[src][cand.edge_indices[i]];
                        (edge.kind.to_string(), edge.confidence as f64)
                    })
                    .collect();

                chosen.push((node_ids, cand.cost, edges));

                continue;
            }
        }

        // A boundary path can be recorded, but its successors cannot qualify.
        if cand.nodes.len() > max_hops {
            continue;
        }

        if expansions >= expansion_budget {
            continue;
        }
        let count = node_expansions.entry(last).or_default();
        if *count >= limit {
            continue;
        }
        *count += 1;
        expansions += 1;

        if heap.len() > expansion_budget.saturating_mul(4) {
            break;
        }

        for (edge_index, edge) in graph.adjacency[last].iter().enumerate() {
            if !query.allows(edge) || cand.nodes.contains(&edge.target) {
                continue;
            }
            let new_cost = cand.cost + path_edge_cost(&edge.kind, edge.confidence) as f64;
            let mut next_nodes = cand.nodes.clone();
            next_nodes.push(edge.target);
            let mut edge_indices = cand.edge_indices.clone();
            edge_indices.push(edge_index);
            heap.push(TopPathCandidate {
                cost: new_cost,
                nodes: next_nodes,
                edge_indices,
            });
        }
    }

    chosen.sort_by(|a, b| a.1.total_cmp(&b.1));
    chosen.truncate(limit);
    Ok(chosen)
}

fn path_edge_cost(kind: &str, confidence: f32) -> f32 {
    let base = match kind {
        "defines" | "Defines" => 0.35,
        "calls" | "Calls" => 1.0,
        "imports" | "Imports" | "depends_on" | "DependsOn" => 1.35,
        "inherits" | "Inherits" | "implements" | "Implements" => 0.8,
        "data_flow" | "DataFlow" => 0.5,
        "reads_writes" | "ReadsWrites" => 0.9,
        "tested_by" | "TestedBy" => 1.8,
        "member_of" | "MemberOf" | "entry_of" | "EntryOf" => 3.0,
        "describes" | "Describes" => 1.1,
        "documented_by" | "DocumentedBy" => 1.1,
        "mentions" | "Mentions" => 1.7,
        "illustrates" | "Illustrates" => 1.7,
        "similar_to" | "SimilarTo" => 2.0,
        "rationale_for" | "RationaleFor" => 2.0,
        _ => 1.5,
    };
    base / confidence.max(0.05)
}

#[derive(Clone)]
struct TopPathCandidate {
    cost: f64,
    nodes: Vec<usize>,
    edge_indices: Vec<usize>,
}

impl Eq for TopPathCandidate {}
impl PartialEq for TopPathCandidate {
    fn eq(&self, other: &Self) -> bool {
        (self.cost - other.cost).abs() < 1e-15 && self.nodes == other.nodes
    }
}
impl Ord for TopPathCandidate {
    fn cmp(&self, other: &Self) -> Ordering {
        other
            .cost
            .total_cmp(&self.cost)
            .then_with(|| self.nodes.len().cmp(&other.nodes.len()))
    }
}
impl PartialOrd for TopPathCandidate {
    fn partial_cmp(&self, other: &Self) -> Option<Ordering> {
        Some(self.cmp(other))
    }
}

fn jaccard_overlap(a: &[u64], b: &[u64]) -> f64 {
    if a.is_empty() || b.is_empty() {
        return 0.0;
    }
    let set_a: std::collections::HashSet<u64> = a.iter().copied().collect();
    let set_b: std::collections::HashSet<u64> = b.iter().copied().collect();
    let intersection = set_a.intersection(&set_b).count();
    let union = set_a.union(&set_b).count();
    if union == 0 {
        return 0.0;
    }
    intersection as f64 / union as f64
}
#[derive(Clone)]
struct ImpactState {
    cost: f32,
    distance: usize,
    node: usize,
    via: Vec<String>,
}

impl Eq for ImpactState {}
impl PartialEq for ImpactState {
    fn eq(&self, other: &Self) -> bool {
        self.cost == other.cost && self.node == other.node
    }
}
impl Ord for ImpactState {
    fn cmp(&self, other: &Self) -> Ordering {
        other
            .cost
            .total_cmp(&self.cost)
            .then_with(|| other.distance.cmp(&self.distance))
            .then_with(|| other.node.cmp(&self.node))
    }
}
impl PartialOrd for ImpactState {
    fn partial_cmp(&self, other: &Self) -> Option<Ordering> {
        Some(self.cmp(other))
    }
}

pub(crate) fn impact(graph: &NativeGraph, seed: u64, max_hops: usize) -> PyResult<Vec<ImpactRow>> {
    let seed = start_index(graph, seed)?;
    let mut heap = BinaryHeap::from([ImpactState {
        cost: 0.0,
        distance: 0,
        node: seed,
        via: Vec::new(),
    }]);
    let mut best: HashMap<usize, (f32, usize, Vec<String>)> = HashMap::new();
    while let Some(state) = heap.pop() {
        if state.distance > max_hops
            || best
                .get(&state.node)
                .is_some_and(|(cost, _, _)| *cost <= state.cost)
        {
            continue;
        }
        best.insert(state.node, (state.cost, state.distance, state.via.clone()));
        if state.distance == max_hops {
            continue;
        }
        for edge in &graph.reverse_adjacency[state.node] {
            push_impact(&mut heap, &state, edge, impact_cost(edge));
        }
        for edge in &graph.adjacency[state.node] {
            if let Some(cost) = forward_impact_cost(edge) {
                push_impact(&mut heap, &state, edge, cost);
            }
        }
    }
    best.remove(&seed);
    let mut result: Vec<_> = best
        .into_iter()
        .map(|(node, (cost, distance, via))| (graph.node_ids[node], cost, distance, via))
        .collect();
    result.sort_by(|a, b| a.1.total_cmp(&b.1).then_with(|| a.2.cmp(&b.2)));
    Ok(result)
}

fn push_impact(
    heap: &mut BinaryHeap<ImpactState>,
    state: &ImpactState,
    edge: &NativeEdge,
    cost: f32,
) {
    let mut via = state.via.clone();
    via.push(edge.kind.to_string());
    heap.push(ImpactState {
        cost: state.cost + cost,
        distance: state.distance + 1,
        node: edge.target,
        via,
    });
}

fn impact_cost(edge: &NativeEdge) -> f32 {
    let base = match edge.kind.as_ref() {
        "calls" => 1.0,
        "defines" => 1.25,
        "imports" | "depends_on" => 1.6,
        "inherits" | "implements" => 0.75,
        "data_flow" => 0.8,
        "reads_writes" => 0.9,
        "tested_by" => 1.1,
        "member_of" | "entry_of" => 5.0,
        "describes" | "documented_by" => 1.2,
        "mentions" | "illustrates" => 1.8,
        "similar_to" | "rationale_for" => 2.0,
        _ => 1.5,
    };
    base / edge.confidence.max(0.05)
}

fn forward_impact_cost(edge: &NativeEdge) -> Option<f32> {
    let base = match edge.kind.as_ref() {
        "calls" => 2.25,
        "imports" | "depends_on" => 2.5,
        "inherits" | "implements" => 1.75,
        "data_flow" | "reads_writes" => 2.0,
        _ => return None,
    };
    Some(base / edge.confidence.max(0.05))
}
