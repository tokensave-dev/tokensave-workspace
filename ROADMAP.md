# Roadmap to TokenSave 8.0.0

> **Historical.** Written on 22 and 23 December 2026, before 8.0.0-rc.9, and not updated since. Some
> sections were updated after rc.8 was published, others still describe the time before it. See the
> [releases](https://github.com/tokensave-dev/tokensave-cli/releases) for the current state.

Status as of 2026-12-22, from the open issues and PRs in the `tokensave-dev` organization. The next major release is 8.0.0 stable. The latest candidate is 8.0.0-rc.7 and the current stable release is 7.19.1.

This is a proposed scope. No repository has a milestone for 8.0.0 yet, and items marked **Decision** need a maintainer's call.

## Goal

Ship 8.0.0 with correct graph answers, a tested upgrade from 7.x, and efficiency claims that match the benchmarks. New features wait for later 8.x releases.

## Where things stand

- **Core fixes have not reached the CLI.** CLI `main` and MCP 0.2.9 both pin core 0.1.9. Core 0.1.10 is published, and core `main` is 21 commits past it (merge commits included). The Java, Rust and sync fixes since 0.1.9 are therefore missing from every release candidate.
- **Taking those fixes changes the database schema.** 7.19.1 and core 0.1.9 use schema 19, core 0.1.10 uses 20, and core `main` uses 21. Core rebuilds an index from before schema 20 when a command or MCP server first opens it, and that open waits for the rebuild. 7.x users will get one rebuild per project after upgrading. [cli#1512](https://github.com/tokensave-dev/tokensave-cli/pull/1512) (draft) corrects `TOKENSAVE-VERSIONING.md`, which says that indexes are kept.
- **Savings depend on the task.** In the isolated Helix runs, caller search cost 0.58 (Haiku 4.5) and 0.67 (Sonnet 5.6) of the native cost. The two-file feature task cost 1.01 and 1.10. TokenSave added about 2,900 to 3,900 tokens of context to the first model call ([cli#1367](https://github.com/tokensave-dev/tokensave-cli/issues/1367)).

## Phase 1: Fix the release blockers

Exit: every item is fixed with a regression test, or explicitly deferred with a known-issue note.

| Item | Work | State |
|---|---|---|
| [core#57](https://github.com/tokensave-dev/tokensave-core/issues/57) | Stop publishing a detached commit's symbols under the default branch | [core#123](https://github.com/tokensave-dev/tokensave-core/pull/123) merged |
| [cli#1440](https://github.com/tokensave-dev/tokensave-cli/issues/1440) | Stop branch-selected literal search from returning text of another commit (fix in MCP) | [mcp#81](https://github.com/tokensave-dev/tokensave-mcp/pull/81) merged |
| [cli#1441](https://github.com/tokensave-dev/tokensave-cli/issues/1441) | Stop read-only searches from writing fallback state (fix in MCP) | [mcp#81](https://github.com/tokensave-dev/tokensave-mcp/pull/81) merged |
| [mcp#78](https://github.com/tokensave-dev/tokensave-mcp/issues/78) | Find the Windows `tokensave_init` timeout with default Git exclude handling | Fixes merged in [mcp#82](https://github.com/tokensave-dev/tokensave-mcp/pull/82) and [core#122](https://github.com/tokensave-dev/tokensave-core/pull/122). Rerun the original scenario after both are released |
| Resolver drift, no issue yet | A call target differed between a fresh index and one restored by edit and undo. Reproduce it in a small fixture, then fix it or report the call as ambiguous. See the drift finding of the storage audit in [workspace#19](https://github.com/tokensave-dev/tokensave-workspace/pull/19) | Fixed: [core#124](https://github.com/tokensave-dev/tokensave-core/pull/124) merged |
| Lost rebuild after the schema migration, no issue yet | If the first open could not rebuild (detached or untracked checkout, busy sync lock, reading another branch), the old graph stayed for good | [core#125](https://github.com/tokensave-dev/tokensave-core/pull/125) merged |
| Sync drift in C#, Swift and Go, no issue yet | After some edits, a sync left missing or stale edges that a full index gets right | [core#126](https://github.com/tokensave-dev/tokensave-core/pull/126) merged |
| [cli#1501](https://github.com/tokensave-dev/tokensave-cli/issues/1501) | Keep all changelog entries during release preparation | [cli#1505](https://github.com/tokensave-dev/tokensave-cli/pull/1505) merged |

Also merge these before the core release:

- [core#114](https://github.com/tokensave-dev/tokensave-core/pull/114): Java field and type name conflict. Merged.
- [core#120](https://github.com/tokensave-dev/tokensave-core/pull/120): batched stale-edge invalidation. Merged. Now check what remains of [core#81](https://github.com/tokensave-dev/tokensave-core/issues/81) (P0); its main change merged in core#107.
- [core#121](https://github.com/tokensave-dev/tokensave-core/pull/121): Java classes in initializers. Merged.

## Phase 2: Ship the dependency train as rc.8

Exit: rc.8 is published on the new core, and the original bug reports pass against it.

1. Release the next core version, including the Phase 1 core fixes. Done: core 0.1.11, from `65d26582`.
2. Release MCP pinned to that core, including the Phase 1 MCP fixes. Done: MCP 0.2.10, from `8ad44d96`.
3. Update both pins in the CLI and publish 8.0.0-rc.8. Done: [v8.0.0-rc.8](https://github.com/tokensave-dev/tokensave-cli/releases/tag/v8.0.0-rc.8), without a Windows archive.
4. Update the workspace submodule pins in a workspace PR. Merge [workspace#16](https://github.com/tokensave-dev/tokensave-workspace/pull/16) and [workspace#17](https://github.com/tokensave-dev/tokensave-workspace/pull/17) first; both are green and test the components together.
5. Rerun the reproductions and close what passes:
   - [cli#1437](https://github.com/tokensave-dev/tokensave-cli/issues/1437): Java calls. The reporter confirmed the fixes on core `main`.
   - [cli#1442](https://github.com/tokensave-dev/tokensave-cli/issues/1442): `path_include` in callees. Fixed in mcp#63, already in the MCP version that CLI `main` pins.
   - [core#45](https://github.com/tokensave-dev/tokensave-core/issues/45): Windows graph roots. Needs an end-to-end run on Windows.
   - [cli#1465](https://github.com/tokensave-dev/tokensave-cli/issues/1465): `anyOf` schema. Confirmed fixed in rc.6; it can close now.

**Decision:** freeze features at rc.8. Vue Options API and Rattle support are already on core `main`, so they ship with the train once they meet the workspace's grammar rules.

## Phase 3: Validate the candidate

Exit: all checks pass on the exact build that will become 8.0.0.

- **Upgrade:** run real 7.19.1 binaries through the upgrade on Linux, macOS and Windows, for each supported install method. The final "7.x to 8.0.0" checks in [cli#1319](https://github.com/tokensave-dev/tokensave-cli/issues/1319) are still unticked although the issue is closed.
- **Schema 19 to 21:** migrate existing 7.x databases, check that the rebuild completes and how long the first open waits on a large project, and check that settings, memory and agent integrations survive. Merge cli#1512 and state the rebuild in the release notes.
- **Graph correctness:** compare a fresh index with incremental sync after renames, deletes, overloads and reverted edits.
- **Performance:** compare rc.8 with 7.19.1 on indexing, sync and query latency.
- **Agent benchmark:** repeat the Helix caller search and feature task on rc.8 with the existing harness and a fixed budget ([benchmarks#52](https://github.com/tokensave-dev/tokensave-benchmarks/issues/52)).
- **Packaging:** run the packaged release smoke tests, the security audit and the SignPath signing path for x64 and ARM64.

**Decision:** should 8.0.0 wait for a further cut in fixed context overhead (cli#1367)? Recommendation: no. Publish the measured results with their limits, and trim the `tokensave_context` schema and server instructions in 8.x.

If a blocker appears, fix it and publish rc.9. Do not promote a build that differs from the validated one by more than the version bump.

## Phase 4: Release 8.0.0

1. Publish the crate, the signed archives and `SHA256SUMS`, then update Homebrew and Scoop.
2. Reconcile and merge the features page ([website#51](https://github.com/tokensave-dev/tokensave-dev.github.io/pull/51)). Label unshipped features as planned.
3. Limit efficiency claims to the measured tasks. Publish the benchmark post ([website#62](https://github.com/tokensave-dev/tokensave-dev.github.io/issues/62)) with the neutral and negative results.
4. Update the docs for behavior that changed: read-only verification ([docs#21](https://github.com/tokensave-dev/tokensave-docs/issues/21)), worktree isolation ([docs#19](https://github.com/tokensave-dev/tokensave-docs/issues/19)) and sync ([docs#24](https://github.com/tokensave-dev/tokensave-docs/issues/24)).

## Follow-ups from the rc.8 reviews

None of these blocked a merge. They are candidates for rc.9 or 8.x.

| Area | Follow-up |
|---|---|
| Branches | `tokensave branch add` on an index created on a detached HEAD labels it as the default branch. The CLI should refuse or ask for a sync first |
| Branches | Tracking a branch again while another process has its old database open can corrupt that database (`copy_branch_db`, also in 0.1.10) |
| Branches | `init` can stop with a misleading message when another process tracks the same branch while it runs |
| Branches | A detached-to-detached checkout does not refresh a running session |
| Search | Known issue in rc.8: after a session moves into another indexed project outside the client's roots, a miss there no longer unlocks one native search ([cli#1352](https://github.com/tokensave-dev/tokensave-cli/issues/1352)). Keep the grant without writing into that project |
| Search | A search with `graph_root` asks for the client's roots even when it finds something, and can wait 5 seconds for a silent client. Ask only after a miss |
| CLI | On a detached checkout with an index from an older version, command-line searches, `sync` and `status` do not show the warning that MCP responses show |
| Sync | A changed intermediate C# base class, and a new `util.ts` next to an imported `util.js`, are not resolved again until a full index |
| Sync | A rebuild postponed because the lock file cannot be created gives no reason. A reader can see a partly rebuilt graph |
| Java | Calls in types nested inside a local enum or interface are lost. A static lambda field in a record inside an initializer is recorded twice |
| Java | Interface constants are not indexed as fields. `import static` with a tab is not recognized. Fields brought in by a static import are not used for lowercase receivers |
| Java | Unresolved calls on inherited uppercase fields search twice. Check indexing time on a large Java project |
| Resolution | Two Go modules can match the same import suffix |
| Search | JSON search results give no warning while the index is being built. A new untracked file is missing from the `unscanned` report |
| Release | `CARGO_REGISTRY_TOKEN` in the CLI repository may not publish `tokensave-tui`. Fix it before the next TUI version |
| Release | SignPath refuses the workflow ("Could not authorize against SignPath API"). Fix it before 8.0.0, then rerun the Release workflow for the rc.8 tag to add the Windows archive |
| Release script | Some unusual code fences (unclosed in a list item, or inline triple backticks at the start of a line) can hide a heading. A version link with another URL is added twice |
| Docs | Startup fallbacks need a version boundary in `reference/mcp.md` and `architecture/overview.md`. The settings examples should say that they are keys to add, not whole files |

## After 8.0.0

In proposed order:

1. **Lower fixed overhead:** [cli#1367](https://github.com/tokensave-dev/tokensave-cli/issues/1367), [cli#1376](https://github.com/tokensave-dev/tokensave-cli/issues/1376) (Lite and Full editions), [mcp#58](https://github.com/tokensave-dev/tokensave-mcp/issues/58).
2. **Regression policy:** [benchmarks#47](https://github.com/tokensave-dev/tokensave-benchmarks/issues/47) and weekly runs ([benchmarks#13](https://github.com/tokensave-dev/tokensave-benchmarks/issues/13)). Extend agent tasks beyond Helix ([benchmarks#71](https://github.com/tokensave-dev/tokensave-benchmarks/issues/71)).
3. **Sync and MCP performance:** core#79, #80 and #84; mcp#50, #54 and #55; cli#1450. Measure each before and after.
4. **Submodule indexing and Smarty:** core PRs #116, #117 and #119.
5. **Native plugins:** Claude Code ([plugins#31](https://github.com/tokensave-dev/tokensave-plugins/pull/31), currently conflicting), then the zero-touch setup in plugins#20. Previews can continue separately from the CLI release.
6. **Compact storage:** [workspace#20](https://github.com/tokensave-dev/tokensave-workspace/issues/20). The prototype halved the core database, but no modified engine has been tested. It would need another schema change.
7. **Later:** issue tracker integration (workspace#13), further TUI work (cli#1444), SCIP (core#90), model routing (cli#1253, #1298) and semantic search (cli#844).

## Main risks

| Risk | Response |
|---|---|
| rc.8 brings many core changes at once | Freeze features and run the full Phase 3 checks |
| 7.x users see an unexpected reindex | Test it on large projects and announce it |
| Resolver drift turns out to be a wider problem | Investigate it first, because it can change the core release |
| Windows problems surface late | Do the mcp#78 and core#45 runs before rc.8 validation |
