//! Bounded selection over contiguous float32 score blocks produced by NumPy.
use pyo3::buffer::PyBuffer;
use pyo3::exceptions::PyValueError;
use pyo3::prelude::*;
use std::cmp::Ordering;

type Hit = (usize, f32);

fn best_first(a: &Hit, b: &Hit) -> Ordering {
    // Rows arrive in qualified-name order. Keep earlier rows on a score tie,
    // even when the cutoff splits a tie across two blocks.
    b.1.total_cmp(&a.1).then_with(|| a.0.cmp(&b.0))
}

#[pyclass]
pub struct SemanticTopK {
    limit: usize,
    threshold: f64,
    offset: usize,
    hits: Vec<Hit>,
}

impl SemanticTopK {
    fn trim(&mut self) {
        if self.hits.len() > self.limit {
            self.hits.select_nth_unstable_by(self.limit, best_first);
            self.hits.truncate(self.limit);
        }
    }

    fn extend(&mut self, scores: impl Iterator<Item = f32>) {
        for score in scores {
            if score.is_finite() && f64::from(score) >= self.threshold {
                self.hits.push((self.offset, score));
            }
            self.offset += 1;
        }
        // Amortize selection across small blocks for large limits.
        if self.hits.len() > self.limit.saturating_mul(2) {
            self.trim();
        }
    }
}

#[pymethods]
impl SemanticTopK {
    #[new]
    fn new(limit: usize, threshold: f64) -> Self {
        Self {
            limit,
            threshold,
            offset: 0,
            hits: Vec::new(),
        }
    }

    fn push(&mut self, py: Python<'_>, scores: PyBuffer<f32>) -> PyResult<()> {
        let values = scores
            .as_slice(py)
            .filter(|_| scores.dimensions() == 1)
            .ok_or_else(|| PyValueError::new_err("expected contiguous one-dimensional scores"))?;
        self.extend(values.iter().map(|cell| cell.get()));
        Ok(())
    }

    fn finish(&mut self) -> Vec<Hit> {
        self.trim();
        self.hits.sort_unstable_by(best_first);
        std::mem::take(&mut self.hits)
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn selection_matches_stable_sort_for_every_block_size() {
        let scores = [
            0.2,
            0.7,
            0.7,
            f32::NAN,
            0.1,
            0.7,
            f32::INFINITY,
            0.9,
            0.7,
            0.8,
        ];
        let expected = [
            (7, 0.9),
            (9, 0.8),
            (1, 0.7),
            (2, 0.7),
            (5, 0.7),
            (8, 0.7),
            (0, 0.2),
        ];
        for limit in 0..=scores.len() {
            for size in 1..=scores.len() {
                let mut top = SemanticTopK::new(limit, 0.2);
                for block in scores.chunks(size) {
                    top.extend(block.iter().copied());
                }
                assert_eq!(top.finish(), expected[..limit.min(expected.len())]);
            }
        }
    }
}
