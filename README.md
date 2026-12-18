# TokenSave Workspace

Optional development and integration checkout for the TokenSave ecosystem. Each component retains its own repository, issues, CI and release process.

## Getting started

Install Git, Rust 1.100.1 or newer (use the latest stable release and respect component toolchain files), Python 3.11 or newer and the native build prerequisites documented by each component.

The current development baseline is Rust 1.100.1 (`20ddd0171`, 2026-11-25). Update the stable toolchain with `rustup update stable` and verify it with `rustc --version`.

```sh
git clone --recurse-submodules https://github.com/tokensave-dev/tokensave-workspace.git
cd tokensave-workspace
git submodule update --init --recursive
```

| Directory | Purpose |
| --- | --- |
| [cli](https://github.com/tokensave-dev/tokensave-cli) | CLI and distribution |
| [core](https://github.com/tokensave-dev/tokensave-core) | Indexing and graph engine |
| [mcp](https://github.com/tokensave-dev/tokensave-mcp) | MCP server and agent hooks |
| [plugins](https://github.com/tokensave-dev/tokensave-plugins) | Agent integrations |
| [benchmarks](https://github.com/tokensave-dev/tokensave-benchmarks) | Evaluation and benchmarks |
| [tui](https://github.com/tokensave-dev/tokensave-tui) | Interactive terminal interface |
| [lite-treesitters](https://github.com/tokensave-dev/tokensave-lite-treesitters) | Lite Tree-sitter grammar bundle |

## Local integration checks

From the workspace root:

```sh
python3 scripts/check.py
```

The check prints the recorded workspace pins and the checked-out revisions for Core, MCP and CLI. It copies their working sources into a temporary directory, converts the integration manifests to direct path dependencies, verifies Cargo selected those paths, and runs `cargo check` for MCP and CLI. The local crate versions can differ from the registry versions declared by the component manifests. The generated manifests and lockfiles live in the temporary directory. Use each repository's own test instructions for full test suites. CI builds the local CLI and runs its MCP stdio fixture tests (`python3 scripts/check.py --build-cli --test-mcp`). Those tests index temporary Rust projects and query their symbols through the server. CI also runs the Claude Code plugin contract and smoke tests with the built binary on PATH, plus the shared Node.js packaging tests. Agent validation may skip when the agent CLI is absent. Native plugin tests and benchmark runner tests execute in separate jobs using their own published dependency pins; benchmark Python infrastructure tests and the runner's `info` smoke command also run. These are correctness checks, not performance measurements or signed-in agent sessions.

### Dependency alignment

CLI 8.0.0-rc.6 uses Core 0.1.9 and MCP 0.2.6. Both match the workspace source pins. The native plugin uses published Core 0.1.3 and MCP 0.1.1. The benchmark runner uses published Core 0.1.5 and MCP 0.2.1. To enable local Rust overrides for either consumer, align its manifest and lockfile, verify API compatibility, and then advance its workspace pin.

The Lite grammar submodule pins the source checkout for coordinated development. Cargo builds resolve the published grammar version recorded in each component's lockfile.

We deliberately avoid a top-level Cargo workspace: the component manifests own their profiles, lockfiles and libsql patches. The integration build checks the API compatibility of the local sources.

## Contributing

Submodules are checked out at pinned commits, normally in detached HEAD state. Create a branch inside the component before editing, open a PR in that component, and update the workspace pin only after the component commit is available upstream.

```sh
git -C core switch -c feat/my-change
# Work and open a PR in tokensave-core.
# After merge, from the workspace:
git -C core fetch origin
git -C core switch --detach <reviewed-commit>
git add core
git commit -m "chore(workspace): update core integration pin"
```

Review pin changes in a workspace PR. Do not automatically advance all pins or commit credentials. Single-component contributors can clone that repository directly.
