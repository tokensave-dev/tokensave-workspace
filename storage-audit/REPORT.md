# TokenSave storage architecture audit

22 December 2026 · Independent review and isolated experiments · No production changes

## Decision

**Keep libSQL and the MCP contract. Change the physical identity of graph facts.** On four fresh indexes the database cost 7.38–10.67 bytes per indexed source byte. That observation holds even without embeddings or a populated persistent read cache. The ratio alone is a poor efficiency test. A small edit can require answering questions about callers in thousands of untouched files. The useful question is how much redundant representation that capability requires.

On core, raw reference occurrences and four secondary indexes cost **29,966,336 bytes**, over half the database. Those rows include successfully resolved calls. Erasing them would break incremental recovery of incoming edges. The cheaper design interns names and candidate lists and uses integer keys internally while preserving public identifiers, occurrences and reverse lookups. A standalone physical rewrite cut core from 58,933,248 to 29,212,672 bytes and Python from 83,951,616 to 48,185,344. This includes compaction.

**Release verdict: experiment only.** Reconstructed rows matched exactly. Leaf lookup slowed, no modified engine served MCP, and no new write path has passed performance or recovery tests. No percentage is established *without regressions*. A call target also changed in the existing system after undoing edits. Establish correctness before optimizing the resolver.

## Evidence boundary and reproducibility

Workspace 05b3d9bcb3ce496497185b84a96816bd97e984fb. Code citations below use the workspace pins, relative to each component's src/ unless stated otherwise. Existing checkouts were ahead or divergent, and the workspace MCP graph reported an active rebuild. Historical files and isolated git archives were used to avoid mixing revisions. No pin changes, production patches or live-index operations were required for the experiments.

| Component | Pinned revision | Role examined |
|---|---|---|
| tokensave-core | c06311af1888d8ede4be52b642c0f3694e2bcd48 | discovery through storage, sync and query |
| tokensave-cli | d7cf0330d943f05e1b0e9560b5f3efe26fc8a286 | init, sync, process boundary |
| tokensave-mcp | cc116f057e3756b81d1af7c43585ae696d986725 | readiness, tools, reads |
| tokensave-benchmarks | 29a9ce1f6f0a2c4760be90533ca67d69f3b1f892 | measurement path and mixed-language input |
| tokensave-plugins | 83d01af9d9fbe572f20c1503de7986484ee27e79 | small integration input |

Runtime was the installed tokensave 8.0.0-rc.6, SHA-256 de68c6237ddb41bbe52045ab50e65992c522c49579e3dafd66f8c2242e38db7b. Its build commit and feature set were unavailable. Results characterize that binary. Schema and statements were cross-checked against the pins, without claiming a bit-identical build. No organization-wide inventory of private deployments, editor caches or remote services was available. Rust 1.100.1 installed. Linux x86-64, i5-8350U, balanced CPU, fresh git init in archive trees, isolated HOME, upload disabled, local beta state, /tmp tmpfs. Python 3.14, SQLite 3.46.1 with FTS5 and dbstat for offline work. Python corpus is the installed /usr/lib/python3.14 tree of regular .py files, Ubuntu packages 3.14.4-1ubuntu0.2, manifest digest in python.txt. It broadens language coverage but does not simulate a monorepo.

From the workspace root with the pinned component commits available locally, run `bash storage-audit/reproduce.sh`. Requires the same CLI on PATH, git, GNU time/tar/coreutils, /proc, Python, libzstd and liblz4 shared libraries and the matching stdlib. Use an empty, unindexed scratch location with several GB free via AUDIT_TMP when needed. The wrapper prints fixture paths and keeps rerun output separate. Review those paths for cleanup. Use only disposable fixtures. The scripts change source files in them and create deliberately incompatible SQLite copies. Initial experiments used in-place VACUUM on the first three copies and VACUUM INTO on Python after a tmpfs quota error, with Python compaction and paired lookup on local disk. The wrapper uses VACUUM INTO uniformly. Original measurements are retained here.

## Data lifecycle

~~~mermaid
flowchart TD
  A[CLI init or MCP readiness] --> B[Discover code and artifacts]
  B --> C[Read and parse source by language]
  B --> F[File manifest and hashes]
  C --> N[Nodes, spans, metrics and terms]
  C --> R[Raw reference occurrences]
  C --> D[Executable line slices]
  R --> X[Resolve against node inventory]
  N --> X
  X --> E[Edges, dispatch and ambiguity]
  N --> S[SQLite graph and external content node FTS]
  R --> S
  E --> S
  F --> S
  D --> H[Content storing body FTS]
  S --> Q[MCP search, context, callers and impact]
  H --> Q
  Q --> T[Stale file check]
  T --> U[Invalidate changed files and replay affected references]
  U --> S
  U --> H
~~~

1. CLI commands.rs:1109,1185 init_and_index and main.rs:1077 dispatch to core. Core tokensave/indexing.rs:708,749,2406–2487 chooses a supported-file walk with ignore handling. Artifacts get manifest rows. extraction/mod.rs:280,432–462 and tokensave/extract.rs:66 select extractors and isolate work. At indexing.rs:777,881,901–974 extraction outputs are accumulated, references resolved, edges sorted and deduplicated with provenance, then inserted in batches. The CLI's progress edge count can differ from stored edges. All counts here use SQL.
2. Core types.rs:953 generate_node_id hashes path, kind, name and line, retaining kind plus 32 hex characters. A line shift can change identity. db/migrations.rs:147ff,774–785,1043–1077,1139–1154,1291–1426,1491–1569,1809–1883 define successive tables, uniqueness, FTS, triggers, index repairs and reference leaf backfill. Live schema wins over old migrations. Standalone edge source and target indexes in historical SQL were absent in measured fresh databases.
3. Core db/connection.rs:519–541 uses 8 KiB pages, WAL, foreign keys, NORMAL synchronous, in-memory temp storage and adaptive caches. begin_bulk_load and end_bulk_load at 546–640 drop and restore selected indexes and FTS triggers. needs_bulk_load_finalization at 475 checks the unique edge index. checkpoint at 384 truncates WAL when invoked. A completed command need not leave an empty WAL.
4. MCP mcp/server.rs:1544–1629 checks staleness. Core tokensave/indexing.rs:1433–1613 and 1774–2235 handle targeted and scan-based sync. db/queries/nodes.rs:1146–1228 deletes file bodies, ambiguities, incident edges, source references, vectors and nodes. Re-extraction precedes global resolution-node loading, touched-key filtering, paged replay and ambiguity replacement. indexing.rs:574,1150,1299–1304 supports full replay for differential testing. Resolution still has a whole-graph component.
5. MCP mcp/tools/handlers/graph.rs:84,1062 handles search and context. info.rs:1689–1819 reads file material and computes digests. Core db/queries/search.rs:116–184,331–411,482 combines body candidate verification, weighted node FTS and exact-name paths. db/queries/edges.rs:294,349 covers both traversal directions. The paths examined use the core database. No second MCP graph store was identified.

## Baseline

Source means SUM(files.size) for kind='code', including indexed documentation and configuration. Artifacts add 1,799, 3,335,151 and 43,891 manifest-tracked bytes respectively for plugins, benchmarks and core. Dividing by all tracked bytes would lower benchmarks to 2.00× despite identical storage. Whole-checkout denominators can obscure expansion. Each database size is after init, excluding sidecars. Project state including config and branch metadata was 1,173,009 / 8,906,260 / 58,934,798 / 83,953,168 bytes. Isolated home files added 78,235 bytes each at init, shared in a normal installation.

| Sample | Code files | Source B | Database B | Ratio | Nodes | Edges | Raw refs | Ambiguous |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Plugins, MD/JS/Rust/Python |24|122,999|1,171,456|9.52×|402|145|1,069|1|
| Benchmarks, Python/Rust/MD |143|1,122,866|8,904,704|7.93×|2,498|2,662|19,132|279|
| Core, 226 Rust files |243|5,523,344|58,933,248|10.67×|11,242|18,985|122,246|13,834|
| Python |637|11,379,064|83,951,616|7.38×|25,527|33,941|136,949|15,321|

| Sample | DB B/file | DB B/node | DB B/edge | Edge table + indexes B/edge | Named and automatic index B |
|---|---:|---:|---:|---:|---:|
| Plugins |48,811|2,914|8,079|508|548,864|
| Benchmarks |62,271|3,565|3,345|342|4,120,576|
| Core |242,524|5,242|3,104|325|25,575,424|
| Python |131,792|3,289|2,473|319|31,170,560|

The first three columns are alternative whole-DB normalizations. Nodes include imports, annotations and file-like entities. Neither a node nor a reference necessarily represents a user-defined function. Index totals count idx_* and sqlite_autoindex_* separately from FTS internals.

### Physical bytes by subsystem

| Table family including indexes | Plugins | Benchmarks | Core | Python |
|---|---:|---:|---:|---:|
| unresolved_refs |319,488|4,669,440|29,966,336|28,401,664|
| ambiguous_calls |24,576|122,880|7,168,000|13,541,376|
| edges |73,728|909,312|6,168,576|10,821,632|
| nodes |327,680|1,597,440|7,110,656|14,786,560|
| nodes_fts |65,536|253,952|1,343,488|2,859,008|
| executable_body_fts |131,072|1,064,960|6,864,896|12,935,168|
| Other allocated |229,376|286,720|311,296|335,872|
| Free pages in bytes |0|0|0|270,336|

[Core](core.json), [Python](stdlib.json), [benchmarks](benchmarks.json) and [plugins](plugins.json) provide every table, shadow table and index. Each initial/post/projection array gives allocated bytes, payload bytes, unused bytes and overflow page count. Logical columns sum byte lengths after BLOB casting, so integer lengths there are decimal representations. Projection includes mutually exclusive experimental tables. Avoid summing it wholesale. See [model.py](model.py) and [physical.py](physical.py).

Core has 22.1 references per indexed kB against Python's 12.0. Python has more references but shorter repeated paths and names. Core's raw-reference family costs 245 B/occurrence against 207 B in Python. This supports a combination of information density and encoding overhead. Four heterogeneous points cannot establish scaling exponents.

### Runtime and retrieval

| Sample | Init median s | Peak init RSS KiB | Max sampled init state B | No-op s | Edited sync median s | Peak sync RSS KiB | Max sampled sync state B |
|---|---:|---:|---:|---:|---:|---:|---:|
| Plugins |0.186|24,128|3,279,649|0.115|0.115|24,716|9,758,414|
| Benchmarks |0.756|36,876|14,935,511|0.104|0.274|40,764|18,410,993|
| Core |3.493|130,600|75,449,041|0.190|1.930|113,068|75,096,181|
| Python |5.999|202,364|95,827,921|0.746|1.166|97,596|94,636,687|

Three fresh processes per project except Python once. Wall time includes startup and polling at 10 ms. No OS cache flush. GNU time peak RSS, project file lengths sampled recursively. Peak state includes persistent files. Sampled init excess over final state reached 2.11, 6.03, 16.51 and 11.87 MB. These are lower bounds on transient demand, excluding unlinked files, external temporary directories and short spikes. tmpfs results cannot predict SSD durability cost.

| Warm MCP search | p50 ms | p95 ms | p99 ms | Expected path and spelling present |
|---|---:|---:|---:|---:|
| Plugins |9.051|10.536|12.810|300/300|
| Benchmarks |10.048|16.764|19.478|300/300|
| Core |8.460|10.392|14.573|267/300|
| Python |13.303|50.401|69.018|240/300|

[query.py](query.py) starts a real stdio server after six edit/revert pairs. Ten warmups then 300 sequential tokensave_search requests, nearest ranks, client serialization included. Seed 42 samples up to 100 source declarations by regex from indexed files, 63 on plugins. This measures a response substring proxy with repeated cases. The two strings need not occur on the same line. Common names such as extract and __init__ collide under default limits. This cannot establish semantic accuracy, recall over skipped files, top-one relevance or agent task success.

### Write pressure and convergence

[cycles.txt](cycles.txt) and [python.txt](python.txt) record a no-op and twelve alternating appends/removals of one function in the largest indexed Rust or Python file. Core's file was 190,869 B. Python's 581,422 B topics.py is mostly data. [writes.txt](writes.txt) repeats twelve edits after MCP shutdown on the three git samples, polling process wchar and sidecars at 2 ms. [small.txt](small.txt) adds four edits each in 1,041–1,279 B files.

| Sample | Median large-file wchar B | Small-file wchar B | Max non-main state during large edits B | Main DB after tests B | Final free pages |
|---|---:|---:|---:|---:|---:|
| Plugins |1,547,411|1,068,478|1,579,046|1,294,336|4|
| Benchmarks |12,209,551|2,913,394|8,907,782|9,396,224|13|
| Core |62,193,691|3,315,488|11,019,290|61,562,880|94|
| Python |unmeasured|unmeasured|unmeasured|85,827,584|276|

wchar is process-wide bytes passed to write-like syscalls including progress output, sampled before exit. It misses final writes and does not isolate database traffic or device writes. GNU time output blocks were zero on tmpfs. Core's no-op sample was 198,682 B. Editing a small file still cost megabytes. The strong file-size effect merits tracing invalidated rows, page splits and checkpoints independently. Do not equate growth with bytes written.

The first cycle harness opened SQLite for counts between runs. Read connections can keep WAL state alive. Plugins reached 9.76 MB project state yet settled at 1.29 MB main DB. Core grew 4.46% after all edits. Largest additional allocated objects included the reference source index (+393,216 B), ambiguity table (+344,064) and name index (+335,872). No unbounded growth demonstrated. All quick checks passed. Parent, body-owner and JSON candidate probes found no missing node IDs before or after. Reference, ambiguity and body multisets converged for every sample. These checks cover selected invariants only.

## Findings and requirements review

Severity measures impact. Confidence refers to observations. Proposed gates below are engineering recommendations, not existing service commitments. All source locations are in core unless qualified.

### 1 · High impact, high confidence — replay facts are the main cost

tokensave/indexing.rs:943–960 explicitly saves all raw occurrences so a changed target can recover callers from untouched files. db/queries/unresolved.rs:81–125,185,237,281,318–358 writes and reads occurrences by cursor, source, site and call leaf. migrations v19 materializes the leaf. Core's table costs 14,131,200 B plus source 5,971,968, path 4,358,144, full name 3,186,688 and leaf 2,318,336. The table alone repeats 4,860,753 B of source IDs and 3,255,604 B of paths. 122,246 occurrences use 19,440 spellings and 4,126 leaves. In 68,795 rows the two strings coincide.

Keep every occurrence including line, column and kind. Replace source and path with local keys, intern spelling and its derived leaf once, and keep a covering lookup for hot leaves if needed. If one spelling can yield multiple leaves across extractors, key the dictionary by both or by extraction version. The prototype's unique spelling constraint tests this assumption on the four inputs only. Replay must preserve cursor order. Gate on exact row bags, untouched inbound calls after target edits, deletes and renames, and the latency budget below. Main risk is join fanout on common leaves. Measure a narrow integer leaf posting index against the extra storage before choosing.

### 2 · High impact, high confidence — candidate arrays repeat

db/queries/nodes.rs:698–784 replaces per-file or per-site ambiguity rows and stores candidate_node_ids. Lines 898–934 enumerate candidate arrays and look up sites. Core stores 3,608,004 JSON bytes across 13,834 sites with only 87 different lists. Python stores 9,410,293 across 15,321 sites with 830 lists. Missing these candidates can hide possible dependencies. Intern the exact ordered array first and retain the original site key. Deduplicate by equality and reclaim unreferenced sets transactionally. Consider ordered integer members for reverse lookup only if measured. WITHOUT ROWID saves a second primary tree but propagates a wide composite key into secondary indexes. On plugins the ambiguity-only prototype grew 8 KiB. Gate on exact list order, candidate reverse membership, empty-set behavior, bounded garbage after edits and net aggregate savings. Conservative results below include the path-index change.

### 3 · High impact, high confidence — string identity multiplies edge cost

db/queries/edges.rs:204–233,294,349 and db/connection.rs:607–610. Core's 1,916,928 B edge table needs 1,892,352 B for uniqueness, 1,048,576 and 1,040,384 B for directional indexes and 270,336 B for kind. Public IDs support cross-call identity. Internally allocate explicit INTEGER PRIMARY KEY values. Keep both directions, provenance, null-line uniqueness via COALESCE(line,-1) and deterministic tie ordering by public ID. Avoid implicit mutable rowids as exported keys. Rebuilding numeric keys across generations must invalidate caches. Gate on exact incoming/outgoing, call-site counts, recursive traversals and query plans after warm and cold opens. See measured combined savings below.

### 4 · High impact, high confidence on cost, medium on cause — incremental churn

db/queries/nodes.rs:1164–1228 deletes by file and then per-node incident edges and references. Body file_path is UNINDEXED in db/migrations.rs:1141, so a plain equality delete cannot exploit token postings. tokensave/indexing.rs:2190–2235 loads all resolution nodes even with selective replay. db/queries/nodes.rs:1073 excludes large text, already a useful optimization. Body document replacement, FTS triggers, changed IDs and indexes are plausible contributors. The write samples do not apportion responsibility.

First trace transaction count, pages dirtied per B-tree, checkpoint bytes, FTS merges, active readers and attempted versus changed facts. Try body rowid deletion through an indexed file-to-document mapping and compare staging incoming file facts then applying only real differences. Preserve atomic reader snapshots, including removals and incoming links. Avoid stale facts from matching merely by name. Target ≥30% lower median small-edit logical writes with no new orphan, crash or latency failures. Measure device bytes separately on SSD. Do not trade durability for this goal.

### 5 · High impact, reproduced discrepancy, cause open — same counts can hide different targets

[drift.txt](drift.txt) identifies the benchmarks fixture benchmarks/db-compat/src/bin/fts_compare/functional.rs, run_one, stored line 721, Val::from with a string literal. Fresh builds chose db.rs start_line 44 (From<&str>), while restored incremental state chose 50 (From<String>). Both have resolved_by 3. Exact target changed in two sequences despite identical counters. Core resolution/resolver.rs:991,1280–1357,1498 and tokensave/indexing.rs:881,1150,2220 are comparison points. Neither insertion order nor a particular resolver branch has been proved causal.

Before changing key ordering, isolate this example with shuffled extraction order, full rebuild, TOKENSAVE_FULL_RESOLVE=1 and normal sync. Log candidate ordering and scores, require a correct binding or explicit ambiguity under the language contract. Require zero unexplained target deltas across edit/undo sequences. A deterministic wrong target still fails. This protects retrieval quality independently of size.

### 6 · Medium impact, high confidence — body search stores source slices

tokensave/indexing.rs:4275–4305 copies complete executable line spans, including potentially overlapping ranges. db/queries/search.rs:82,157–184 retrieves body text to validate candidates. Core's body content shadow table is 5,341,184 B. Python's is 9,609,216 B. This is substantial source retention even when legacy read_cache is empty. No evidence of a separate complete source mirror. nodes_fts already uses external content. text.rs:87 derives camel-case terms and db/queries/search.rs:364–411 weights five fields. Removing terms, signatures, docs or FTS position data risks ranking and phrase quality.

[probe.py](probe.py) compressed independent UTF-8 bodies. Core 4,340,263 B became 1,776,711 with Zstd level 3 or 2,344,042 with LZ4. Python 7,664,773 became 3,649,427 or 4,707,887. These are payload sizes before mappings, FTS and maintenance. Compressing a second copy while retaining FTS content saves nothing. Consider a versioned external document mapping and compressed cold blocks, or source spans only when hash-verified immutable source is accessible. FTS deletion must still have old tokens or supported contentless-delete semantics. Check the shipped libSQL build. Unavailable branch files, changes between checks and reads, CRLF and nested declarations require fallback. Gate on identical phrase, prefix, body, snippet and ranking results during file removal and offline branch access. Require ≥5% additional whole-DB savings to justify an extra codec.

### 7 · Medium impact, high confidence — indexes, cold state and compaction

db/connection.rs:546–640 and db/migrations.rs:1491–1569 maintain both file_path and (file_path,start_line). The latter can serve left-prefix filters. Trial removal of the smaller index saves 368,640 B on core. Verify plan selection and ordering on every supported open/migration path. Keep lower(name) and normal name until their distinct queries are tested. Secondary indexes maintained during bulk insertion, including the v19 leaf index, merit timing deferred construction with recovery tests. Current VACUUM results below reject periodic compaction as a primary fix. Trigger maintenance only with measured reclaimable bytes and adequate scratch. Gate on ≥90% reclamation of identified free pages when explicitly compacting and no automatic foreground stalls.

| Remaining data | Source and value | Decision and falsification test |
|---|---|---|
| File hash, path, size, timestamps, kind, sync metadata | indexing.rs:925–942, db/migrations.rs:220,688. Avoid full parsing and preserve artifact membership | Keep one canonical path and content identity. Test timestamp collisions and same-size edits. Removing hashes risks stale results. |
| Node spans, kinds, parents, names, flags and metrics | db/migrations.rs:147ff,1043, db/queries/nodes.rs:394. Scope, navigation and quality queries | Keep spans and kinds. Intern parents. Core docs and signatures total 1,043,384 logical B. Deriving these on every request needs source snapshots. Test lazy metrics against quality queries before removing any. |
| Dispatch, fingerprints, vectors | db/queries/edges.rs:404–434, queries/fingerprints.rs:22, db/migrations.rs:212,1076,1147 | Preserve dispatch semantics (66 rows on core). Fingerprints and vectors were empty. No baseline savings from quantization. If activated, key by model/version and compare float, int8 and product quantization on recall@k, CPU and total footprint. |
| Decisions, areas, read cache | tokensave/memory.rs:101,282, db/connection.rs:264,660–678 | Decisions and areas may be irrecoverable. Preserve them on rebuild. Legacy read bodies are purged on writable open. Assert zero legacy entries and exact user-data parity. |
| Branch copies and global files | branch.rs:26–129 copy_branch_db, observed beta/global.db and monitor/memory mmap files | Branch snapshots may multiply storage. Prevalence unmeasured. Inventory per-root and per-branch physical blocks before sharing anything. Gate optional sharing on access isolation, offline operation, safe GC and measurable multi-worktree benefit. |

## Physical experiments

[physical.txt](physical.txt) records actual file sizes. Control compacts unchanged schema. Conservative factors candidate arrays, clusters sites by primary key and removes the narrower path index. Balanced keeps existing nodes, files, their original indexes, both FTS families and the narrow path index. It adds separate public ID and path dictionaries, replaces edge endpoints, reference sources, paths and spellings with integers and interns candidate JSON. All variants compacted. Savings are relative to the original fresh DB.

| Sample | Control B (% saved) | Conservative B (% saved) | Balanced B (% saved) |
|---|---:|---:|---:|
| Plugins |1,171,456 (0)|1,155,072 (1.40)|1,089,536 (6.99)|
| Benchmarks |8,863,744 (0.46)|8,724,480 (2.02)|5,447,680 (38.82)|
| Core |57,851,904 (1.83)|53,624,832 (9.01)|29,212,672 (50.43)|
| Python |82,534,400 (1.69)|71,925,760 (14.32)|48,185,344 (42.60)|

All four balanced sizes repeated exactly in [rerun.txt](rerun.txt). The last supplemental fresh-init repetition hit the scratch quota after all paired checks completed and was excluded. The initial three-run series is intact. Python MCP p99 on rerun was 26.369 ms versus 69.018 initially, with unchanged hits. Treat timing as directional.

[verify.py](verify.py) reconstructs all columns and compares multisets including duplicate occurrences, IDs, JSON order and provenance. All passed. quick_check passed, existing node rowids did not drift. These are storage mockups. They lack production constraints, triggers for new tables, writable API compatibility and verified foreign key lifecycle. No live database should be replaced with them.

Paired immutable SQLite reads on compacted control versus physical alternative, 1,000 observations after ten warmups per case, alternating execution order, seed 44, identical returned bags. Times in µs, p50 / p95 / p99. Full matrix in [verify.txt](verify.txt). These replace preliminary attached-database timings in results.txt.

| Lookup | Control | Alternative |
|---|---|---|
| Core call leaf |17 / 169 / 1,900|23 / 214 / 2,036|
| Core incoming edge |8.6 / 27.6 / 94.8|7.4 / 25.2 / 73.6|
| Python call leaf |14 / 67 / 291|21 / 94 / 462|
| Python incoming edge |10 / 26 / 54|12 / 30 / 60|
| Core file IDs, conservative |70 / 224 / 409|69 / 228 / 392|

**Thresholds.** 30% is credible for the three larger samples. 50% is borderline even on core, only 49.50% against compacted control. 70% on core requires ≤17,679,974 B, another 11.53 MB beyond balanced. Unchanged node and two FTS families alone consume 15.32 MB before compaction. Even eliminating the entire body index would be insufficient by itself. No evidence supports promising 70%, especially on small projects.

## Architectural alternatives

### Transferable lessons

- [SQLite query planning](https://sqlite.org/queryplanner.html) explains prefix reuse and covering indexes. [FTS5](https://www.sqlite.org/fts5.html) distinguishes external content, contentless deletion and detail modes. Match application semantics before experimenting with detail or columnsize. The body verifier needs content and the node scorer needs ranking data.
- [SCIP's protobuf schema](https://github.com/scip-code/scip/blob/main/scip.proto) separates document occurrences from symbol information. [Kythe's schema](https://kythe.io/docs/schema/) defines node identities, facts and typed edges. Use portable semantics at the MCP boundary and local keys in storage. Neither interchange model requires duplicating full names in every physical edge.
- [rust-analyzer architecture](https://rust-analyzer.github.io/book/contributing/architecture.html) separates syntax and semantic analysis. Keep path-independent extraction reusable while recomputing project-specific bindings. Scope caches by language, grammar, extraction settings and content.
- [Tantivy's store](https://docs.rs/tantivy/latest/tantivy/store/index.html) separates compressed stored fields from postings. [Lucene postings](https://lucene.apache.org/core/9_6_0/core/org/apache/lucene/codecs/lucene90/Lucene90PostingsFormat.html) illustrate packed blocks and variable-length tails. Test sorted local-ID deltas and skip offsets only for large stable adjacency lists. A single high-degree update must not rewrite the whole graph.
- [Git pack format](https://git-scm.com/docs/pack-format) illustrates delta representations. For code, prefer exact blob reuse before delta chains, with a bounded decode depth. [RocksDB compaction](https://github.com/facebook/rocksdb/wiki/Compaction) exposes the read, space and rewrite trade-offs of sorted runs. No measured engine-specific blocker justifies a second native engine or a sidecar service.

### Decision matrix

| Dimension | Conservative | Balanced, recommended experiment | Radical, research only |
|---|---|---|---|
| Structure | Current graph, shared candidate table, one fewer path index | Single SQLite graph with numeric foreign keys and interned names | Immutable per-content extraction blocks, versioned workspace overlays, compressed forward/reverse adjacency and search segments |
| Space | Measured 1.4–14.3% | Measured 7.0–50.4%, including compaction | Unknown. To reach 70% on Python requires another 23.0 MB after balanced. Exact shared copies only pay off with reuse. |
| Reads | File probes similar, candidate lookup adds join | Mixed, common leaves slower. Resolve public IDs once per request | Fast sequential expansion possible, extra decoding and overlay merges on random reads |
| Writes | Slightly less index maintenance, new dictionary conflicts | Smaller keys versus lookup, remap and GC costs. Unmeasured | Cheap appends, background compaction and tombstones may increase writes |
| Quality | Preserve arrays and ordering | Exact tested bags, ranking and tie parity pending | Snapshot mismatch, stale overlays, lost positional information possible |
| Memory | Small set cache | Bound dictionaries and resolver inventory, no measured RSS win | Block cache, mmap and concurrent merge buffers |
| Engineering and migration | Low–medium, local rebuild | Medium–high, change every graph query and migration | Very high, versioned codec, manifest, GC and repair tooling |
| Maintenance and platforms | Existing Rust/libSQL | Existing Rust/libSQL, test SQLite features across builds | More file-handle, locking, endianness and Windows replacement cases |
| Integrity | Transactional set references | FK enforcement, atomic generation swap, explicit IDs | Checksums, pinned reader generations, crash-safe publish and per-user access isolation |

The radical design would use sorted, bounded binary records with versioned headers, delta-coded line offsets, varints for low cardinalities and explicit reverse postings. Only extracted, path-independent facts share a content key. Paths, branch scopes, compiler settings, imports and dependency revisions influence resolution. A workspace referencing two identical files can still require distinct symbols. Share within an opt-in trust domain only. Never pool source text across tenants by default. For B identical branch indexes with shareable fraction f, an idealized saving is f × (B−1)/B before manifest and GC costs. No measured f is available.

### Recommended target

~~~mermaid
flowchart LR
 M[MCP public IDs and scoped paths] --> L[Generation-bound key lookup]
 L --> N[Nodes with explicit integer PK and unique public ID]
 F[File ID, unique path, hash and generation] --> N
 N --> R[Raw occurrences by source, spelling and site]
 D[Spelling dictionary with leaf index] --> R
 R --> A[Ambiguous sites and set IDs]
 A --> C[Ordered candidate sets]
 N --> E[Edges by source and target plus kind]
 N --> T[External content node FTS]
 F --> B[Body document IDs and verified content]
 B --> H[Body FTS]
~~~

1. Keep tool schemas and public identifiers unchanged. Map public IDs at entry and project only returned rows back to strings. Traverse local keys in batches. Integrate the prototype's separate dictionaries into nodes and files once explicit key lifecycle is proven. Preserve immutable public keys through parent links and trait dispatch. Scope every internal key to a database generation.
2. Stage a changed file's old and new facts in one transaction. Reuse unchanged mappings, install new nodes before incident edges, replay all necessary raw sites, then remove obsolete mappings. Deletion of a target must not cascade away replay inputs owned by unchanged sources. Use explicit foreign keys and an edit journal or generation boundary for deferred resolution. Reconcile FTS in the same commit or publish a complete new generation. A no-op must leave graph and FTS unchanged.
3. Keep body FTS unchanged initially. Validate the slowest leaf queries with EXPLAIN QUERY PLAN, high-frequency terms and explicit indexed integer leaf IDs. Budget the extra B-tree before committing to it. Bound any MCP dictionary cache by bytes, clear on generation change and verify results without a warm cache.

## Migration, roadmap and regression prevention

**P0 — establish invariants first.** Reproduce the changed target in a focused fixture and capture outputs of search, context, callers, callees, impact, references and branch reads. Record key ordering, negatives, ambiguity and provenance. Compare full versus incremental after rename, delete, same-name overloads, line shifts, config changes and reverted edits. Include worktrees and files outside the current checkout.

**P1 — instrumentation and conservative test.** tokensave-benchmarks src/index_bench.rs:73–116 currently records aggregate db_size_bytes and memory samples. Line 155 generates a Rust incremental change. src/compat.rs:93 and report.rs:236 expose totals. The supplied companion harness runs on that pinned repository without altering its dirty checkout. Integrate behind an optional storage mode after review. Collect read-only dbstat where available, separate fresh/live/post-checkpoint sizes, record WAL and temporary peaks, version the report schema and emit source bytes by kind, row counts, feature flags, commit, OS and seed. Fail visibly when dbstat is unavailable. Use language-appropriate edits.

**P2 — isolated balanced build.** Build a new versioned DB beside each old branch under the writer lock. Preflight space for both generations plus measured WAL and scratch. A quota failure in this audit makes that a concrete concern. Open the old DB consistently with WAL applied, checkpoint only under coordinated ownership. Never copy a live main file alone. Preserve user decisions, areas, settings, branch metadata and otherwise non-reconstructible data. Use a snapshot conversion when branch source is absent. Batch-fill mappings, facts and FTS, rebuild indexes, then run integrity_check, foreign_key_check, FTS integrity, relation equality and sampled MCP reads.

**P3 — safe cutover.** Fence mixed-version writers. Flush files and containing directories as supported, publish a generation manifest atomically, pin old generations for readers and reopen connections on Windows before retirement. Retain the old generation until verified. A failed stage leaves it authoritative. Rollback after user writes requires replay of those writes or an explicit write freeze. Test interruption at every boundary, full disk, busy WAL, downgrade and interrupted bulk-load recovery. Never silently rebuild away memory data.

**P4 — conditional work.** Only pursue compressed bodies or shared segments after measured incremental savings justify the complexity. No production change is authorized by this audit.

### Suggested release gates

- Zero lost user records, dangling references, unexplained target changes or tool schema changes. Exact result and ranking parity for deterministic cases. For relevance, freeze human-labeled tasks with negatives and compare paired recall@10, MRR, context evidence and completed-agent tasks. Require a 95% confidence lower bound above −1 percentage point for recall and success.
- For a storage rollout seek ≥30% median fresh and steady-state reduction on larger projects and ≤5% growth on tiny ones, reporting all individual cases. Track bytes per raw occurrence and per edge independently of corpus growth. Require a measured reason for every retained new index.
- With matched builds, ≥10 independent initializations and ≥10,000 calls per tool/workload, target ≤5% regression for median indexing, sync and MCP p95, ≤10% for MCP p99, peak RSS and peak scratch. Report paired intervals, cold/warm caches, concurrency and hardware. Regressions in common-leaf probes require mitigation or evidence of negligible end-to-end effect.
- Run 1,000 edit/revert cycles with and without long readers, checkpoint under controlled conditions, compare logical relations every ten pairs, and bound final settled size to 110% of its post-warmup plateau. Report peak WAL independently. Test SSD and constrained-memory hosts, Windows, Linux and macOS, multi-million-node repositories, large C++/Java/TypeScript trees, generated code and multiple retained branches.

The largest unknowns are production query mix, branch reuse, device write amplification, resolver tie behavior and how often agents rely on body-only hits. Nothing in these experiments supports dropping raw references, disabling body search, replacing libSQL or claiming equal end-to-end performance yet.
