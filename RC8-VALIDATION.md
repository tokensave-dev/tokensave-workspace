# rc.8 validation

> **Historical.** Written on 22 and 23 December 2026, before 8.0.0-rc.9, and not updated since. See the
> [releases](https://github.com/tokensave-dev/tokensave-cli/releases) for the current state.

Checks for 8.0.0-rc.8, for ROADMAP Phase 3. Results go in the last section.

## Release order

| Step | What publishes it | Needs approval |
|---|---|---|
| `tokensave-core` 0.1.11 | Published 2026-12-22 from `65d26582` | Done |
| `tokensave-mcp` 0.2.10 | Published 2026-12-23 from `8ad44d96` | Done |
| `tokensave-tui` 0.1.1 | Published 2026-12-23 from `011f031a`, by hand: the release token may not publish this crate | Done |
| `tokensave` 8.0.0-rc.8 | Prerelease `v8.0.0-rc.8` from `011f031a`, 2026-12-23. Crate published by the rerun workflow job | Done |

SignPath signing still has problems and is skipped for rc.8, as for rc.7. The release gets no Windows archive; Windows users install the crate with Cargo. A successful rerun of the Release workflow for the tag can add the archive later.

## Before publishing the CLI

- Full MCP and CLI test suites on the combined versions (local, Linux).
- Packaged release smoke. It runs on the release PR, on Linux x64 and ARM64, Intel macOS, and Windows x64 and ARM64.
- Linux upgrade from the released 7.19.1 binary, from the owning branch, a detached checkout and an untracked branch.
- First-open rebuild time and speed against 7.19.1, on Spring Framework v6.2.1 and Helix 25.01.

## Which upgrade each build can test

Release candidates keep their state in `.tokensave/beta/` and never open a stable index. Testing a 7.x index in place needs a build whose version has no suffix. Use rc.7 to test the rebuild with rc.8, and repeat step 3 below from 7.19.1 with the 8.0.0 build.

## macOS and Windows, after the rc.8 archives exist

Run on `macos-latest`, `macos-15-intel` and `windows-latest`. rc.8 has no Windows ARM64 archive, so ARM64 is covered by the packaged smoke only.

1. Download the rc.7 and rc.8 archives and their `SHA256SUMS`. On Windows, neither has an archive: install both versions with `cargo install tokensave --version <version> --locked`, and skip step 2.
2. Run `scripts/release-smoke/upgrade_smoke.py --previous v7.19.1 --candidate v8.0.0-rc.8 --latest-stable v7.19.1 --platform <platform>`.
3. In a repository with a space in its path, index with the released rc.7, record a decision and change a setting. Replace the binary and run `tokensave status`.
4. Check that:
   - the index is rebuilt once, and a second open does not rebuild it
   - the decision and the setting are kept
   - `tokensave verify` passes
5. Repeat step 3 on a detached checkout: the old graph is served with a warning, and the rebuild happens on the owning branch.
6. On Windows, repeat step 3 while an rc.7 `tokensave serve` still has the project open.

## Windows rerun for mcp#78

The original failure came from the Codex plugin test on `windows-latest`.

1. In `tokensave-plugins`, pin `codex/native` to core 0.1.11 and MCP 0.2.10.
2. In `tests/codex/test_plugin.py`, remove `"git_exclude": False` so that the test uses the default that timed out.
3. Run the `codex` workflow from a pull request.
4. Close mcp#78 if `tokensave_init` finishes within its 40-second limit in three runs.

This needs both crates on crates.io, but not the CLI.

## Results

Linux x64, on the published core 0.1.11 and MCP 0.2.10 code. The upgrade checks cover the main branch, a detached checkout and an untracked branch, in a path with a space.

| Check | Result |
|---|---|
| MCP suite with published core | 428 passed, 0 failed |
| CLI suite with the `test-transport` feature, as in CI | 4,581 passed, 0 failed at `66c94932` |
| Upgrade from released rc.7 to rc.8 | Pass: one rebuild, `verify` passes, decision and exclude setting kept |
| Upgrade from released 7.19.1 to an 8.0.0-labelled debug build | Pass, same checks |
| Older binary on the new index | Refuses with a clear message |
| First-open rebuild time and speed | See below |
| Windows rerun for mcp#78 | Pass, 3 of 3 runs with the default Git exclude handling ([plugins#33](https://github.com/tokensave-dev/tokensave-plugins/pull/33)) |
| Released Linux x64 archive | Pass: checksum, and `upgrade_smoke.py` from rc.7 |
| Install from crates.io, `lite` features, Linux | Pass: `install-package.py --registry-version 8.0.0-rc.8 --lite` |
| macOS and Windows upgrades | Not run yet; the macOS archives exist |

Speed, release builds, medians. Helix 25.01 has 1,231 files (5 runs), Spring v6.2.1 has 10,874 (3 runs).

| Measure | Helix 7.19.1 | Helix rc.8 | Spring 7.19.1 | Spring rc.8 |
|---|---|---|---|---|
| Fresh index | 4.03 s | 3.37 s | 166 s | 78 s |
| Sync after one edit | 1.28 s | 1.05 s | 469 s | 27 s |
| Sync with no changes | 0.21 s | 0.27 s | 7.0 s | 5.7 s |
| Symbol search | 0.01 s | 0.02 s | 0.04 s | 0.08 s |
| State on disk | 58.9 MB | 59.1 MB | 1,133 MB | 936 MB |
| First open after rc.7, with rebuild | | 3.2 s | | 69 s |

Finding: on a detached checkout with an old index, MCP responses warn that the index is from an older version. `tokensave tool search`, `tokensave sync` and `tokensave status` on the command line do not. Recorded as a follow-up.
