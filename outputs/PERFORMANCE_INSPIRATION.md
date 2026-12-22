# Performance ideas grounded in repos/

Implemented in [the five-improvement follow-up](../benchmarks/FIVE_IMPROVEMENTS_2026_12_12.md).
The analysis below records the pre-implementation snapshot.

Prioritize bounded database retrieval, then incremental declaration changes.
These mechanisms were verified in the local source checkouts. Their benefits for
Graphician remain hypotheses until implemented and measured; the earlier
five-tool measurements identify the bottlenecks, not the cause of every timing
 difference.

| Priority | Source mechanism | Graphician application | Main correctness condition |
|---|---|---|---|
| 1 | CodeGraph bounds FTS candidates before constructing node objects | Persist normalized search fields, retrieve candidate IDs, hydrate only candidate metadata/source | Preserve exact-name supplements, Unicode, IDF, fuzzy/short queries and content/semantic ranking |
| 2 | CodeGraph stores unresolved references and selectively reopens them | Resolve changed files and affected import/name dependencies instead of rebuilding for any public-interface change | Additions must also retry unresolved calls in unchanged files; removals and import/root changes require wider invalidation |
| 3 | Graphify and GitNexus separate cache identity by stage | Distinct parser, resolver and search fingerprints | Actual parser/grammar/native-output changes must still invalidate parsing |
| 4 | CBM builds shared resolver registries and applies per-file overlays | Reuse immutable symbol/import/type indexes between old/new delta resolution | Changed-file bindings, ambiguity and definition winners must not leak between snapshots |
| 5 | Graphify reuses file hashes and read bytes | Read each changed file once per refresh, pass the same bytes to hashing and parsing | Maintain race detection; a naive mtime/size cache can miss edits |
| 6 | GitNexus scans primitive edge columns without reconstructing objects | Extend edge-kind filtering with internal primitive/native batch scans where profiles justify it | Preserve edge identity, multiplicity, ordering, confidence and properties |

## 1. Bounded retrieval: strongest search opportunity

CodeGraph's `searchNodesFTS` at
`repos/codegraph/src/db/queries.ts:2403` fetches at most
`max(limit * 5, 100)` candidates, joins FTS to nodes by integer rowid at line 2413,
and constructs result objects at line 2444. Exact names are supplemented through
an indexed `lower(name) = lower(?)` query at line 2081.

Graphician's `src/graphician/persistence/store.py:845` loads every node through
`SELECT * ... ORDER BY id` at line 856. Its scorer then constructs the full
projection in `src/graphician/analysis/search/trigram_index.py:125`.
The preceding stdlib comparison measured 248 ms versus CodeGraph's 68 ms for
fresh queries. This is the most direct architectural match to that gap.

Use database candidates as a safe superset of the current scorer's possible
matches. Replacing hybrid search with FTS-only lookup would change behavior.
Candidate caps must not bury exact identifiers, and normalized SQL index
expressions must match the expressions used by queries.

## 2. Selective reopening: strongest incremental opportunity

CodeGraph scopes resolution to changed files at `repos/codegraph/src/index.ts:1445`,
then retries failed references from unchanged files when new definitions could
satisfy them at line 1466. Workspace and module configuration changes trigger
broader reopening around lines 1368 and 1412.

Graphician already caches raw per-file fragments and supports body-preserving
deltas. However, `src/graphician/interfaces/cli/refresh.py:140` rejects changed
interfaces and falls back to rebuilding. The prior experiment measured about
4.33 seconds for an added definition versus CodeGraph's 0.68 seconds.

Persist unresolved-name and definition/import dependencies, then compute the
affected closure. Merely resolving changed files is insufficient. Retain full
rebuild fallback for cases whose dependency boundary cannot be proven.

## 3. Narrower cache invalidation: smaller, lower-scope experiment

Graphify separates AST extractor/schema/grammar namespaces from semantic cache
namespaces at `repos/graphify/graphify/cache.py:1434`. GitNexus's parser-key
contract at `repos/GitNexus/gitnexus/src/storage/parse-cache.ts:174` excludes
later graph-emission settings that cannot change worker output.

Graphician's `src/graphician/extraction/fingerprint.py:39` hashes all sources
under core, extraction, native-loading and analysis. Consequently, changing
search scoring can invalidate parser fragments even when extraction is unchanged.
Split the identities by dependency boundary: parser changes reparse, resolver
changes re-resolve raw fragments, search changes update retrieval state only.
Do not weaken grammar or native-artifact invalidation to obtain cache hits.

## 4–6. Additional opportunities

- **Shared resolver indexes:** CBM's contracts are in
  `repos/codebase-memory-mcp/src/pipeline/pass_lsp_cross.h:220`, with construction
  in `pass_lsp_cross.c:3936` and integration at line 4460. Graphician's
  `extraction/incremental.py:177` builds old/new graphs and resolves both;
  `extraction/call_resolution.py:734` reconstructs name/import/parent indexes.
  Reuse an immutable base plus changed-file overlays rather than mutable global
  caches. Measure this separately from dependency-aware incremental updates.
- **Read once:** Graphify's `cache.py:609` uses conservative stat-based hash reuse;
  its timestamp-race guard is at line 302, and real reads retain parsing bytes at
  line 715. Graphician hashes discovered files in `interfaces/cli/refresh.py:194`
  and in the pipeline's cache-selection loop at `extraction/pipeline.py:485`.
  Begin with per-refresh byte reuse; persistent stat caching needs more tests
  for rapid same-size changes, timestamp restoration and symlinks.
- **Primitive scans:** GitNexus's column representation is in
  `core/lbug/graph-emit-sink.ts:270`, with an allocation-free field callback at
  line 684. Graphician already has integer graph IDs, native resolution and
  filtered edge iteration. Target remaining Python object construction at the
  native boundary; do not copy string-based edge identities or assume a new
  representation automatically saves time.

Graphify's eager trigram index is not an obvious improvement: Graphician already
uses lazy scoring postings. More parser workers, unconditional caching and
rewriting everything in Rust are not substitutes for these narrower experiments.

## Evaluation gates

1. Compare complete search responses, including score/order/evidence, across
   exact identifiers, descriptions, typos, Unicode, short and missing queries.
2. Compare incremental graphs to clean builds for added/removed definitions,
   changed imports/exports, duplicate declarations, callbacks and document links.
3. Time fresh CLI, warm persistent operations, clean builds and one-file updates
   separately. Sample the full process group/marked descendants for memory.
4. Report preserved functionality and failures alongside latency. No speedup for
   any proposed mechanism above has been measured in this source review.
