# Community 95

## Overview

- **Size**: 13 nodes
- **Cohesion**: 0.0000
- **Dominant Language**: rs

## Members

| Name | Kind | File | Lines |
|------|------|------|-------|
| unique_sorted_tokens | function | graphician-native/src/analysis/search.rs | 130-136 |
| ratio | function | graphician-native/src/analysis/search.rs | 63-70 |
| partial_ratio | function | graphician-native/src/analysis/search.rs | 72-91 |
| subsequence_ratio | function | graphician-native/src/analysis/search.rs | 146-159 |
| scores_exact_partial_and_acronym_matches | function | graphician-native/src/analysis/search.rs | 166-170 |
| token_sort_ratio | function | graphician-native/src/analysis/search.rs | 106-111 |
| token_set_ratio | function | graphician-native/src/analysis/search.rs | 113-128 |
| sorted_tokens | function | graphician-native/src/analysis/search.rs | 100-104 |
| compact | function | graphician-native/src/analysis/search.rs | 93-98 |
| chars | function | graphician-native/src/analysis/search.rs | 38-40 |
| fuzzy_score | function | graphician-native/src/analysis/search.rs | 19-36 |
| acronym_ratio | function | graphician-native/src/analysis/search.rs | 138-144 |

## Execution Flows

- **flow::file::graphician-native/src/analysis/search.rs::tests::scores_exact_partial_and_acronym_matches** (criticality: 0.85, depth: 4)

## Dependencies

### Outgoing

- `stub::rust::Iterator` (6 edge(s))
- `stub::rust::Vec` (6 edge(s))
- `stub::rust::Option` (4 edge(s))
- `call::max` (4 edge(s))
- `call::into_iter` (2 edge(s))
- `file::graphician-native/src/analysis/search.rs::levenshtein` (2 edge(s))
- `call::fold` (2 edge(s))
- `stub::rust::Path` (2 edge(s))
- `call::iter` (2 edge(s))
- `call::split_whitespace` (2 edge(s))
- `call::chars` (2 edge(s))
- `call::windows` (1 edge(s))
- `call::sort_unstable` (1 edge(s))
