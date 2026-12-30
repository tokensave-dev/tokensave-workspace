# Agent instructions

## Conventional Commits

All commits created by agents in this workspace and its component repositories must follow the [Conventional Commits 1.0.0 specification](https://www.conventionalcommits.org/en/v1.0.0/).

Use the format `type(scope): description`, with an optional scope. Choose the appropriate type (`feat`, `fix`, `docs`, `refactor`, `perf`, `test`, `build`, `ci`, `chore` or `revert`). Write a concise, imperative description. Indicate breaking changes with `!` or a `BREAKING CHANGE:` footer.

Examples:

- `feat(cli): add indexing options`
- `fix(core): handle invalid paths`
- `docs: update agent instructions`
- `chore(workspace): update core submodule pin`

Respect any additional component-specific contribution requirements. Do not rewrite existing commit history solely to enforce this convention.

## Submodule pins

Start workspace work from the recorded submodule revisions. Do not automatically advance submodules to their latest commits. Update only the pins required for the task, after the target commits are available upstream, and review those pin changes in a workspace PR.

## Upstream source dependencies

For development and integration testing in this workspace, you may use source from a component's upstream repository in place of its published crates.io package, including fixes that have merged ahead of a crate release. Use the component's submodule checkout with a workspace-local Cargo override. For CLI and MCP integration, run `python3 scripts/check.py` to apply the local overrides and verify that Cargo resolved them.

Keep local overrides and any lockfile changes caused by switching dependency sources out of component commits. Component release builds follow their own dependency and publishing rules.

## New language grammar support

1. Define a minimum viable scope before implementation. Pick the language's most common constructs that matter to TokenSave's code graph. Start with named declarations, calls or references to them, and imports or equivalent cross-file links where the language has them. Record the supported constructs and known gaps in the PR.
2. Verify that scope with small, representative fixtures through the normal indexing path. Assert the expected symbols and the exact targets of resolved references. Include a reference that should stay unresolved to catch false matches. Every in-scope case must pass.
3. Before marking the language implemented, run a repeatable indexing benchmark on a pinned, representative sample of that language using a build that includes the proposed grammar. Reuse the `tokensave-benchmarks` runner and follow its reproducibility rules. Report the sample revision, build revision and features, exact command, run count, indexing time, and any failures in the PR.

Once the fixtures pass and the benchmark run succeeds, describe support in terms of the verified scope. Until then, report it as experimental or incomplete.

## Rust toolchain

Use the latest stable Rust toolchain for development, compilation, tests and linting. Verify the installed version with `rustc --version` before running Rust checks and update with `rustup update stable` when necessary. The current documented development baseline is Rust 1.100.1.

Respect explicit component toolchain pins and CI compatibility checks. If a pin prevents using the latest stable release, report the discrepancy rather than silently changing the pin or using nightly. Keep the workspace README aligned with the verified development baseline.

## Organization-wide pull request reviews

When asked to review pull requests across `tokensave-dev`, enumerate open
pull requests in every repository in the organization and apply any filters
the requester specified. Submit reviews through GitHub's built-in pull
request review feature.

Submit each GitHub pull request review using an authorized session for the
requester's GitHub account. Before submission, verify that GitHub reports the
requester's login for the credentials that will submit the review. With GitHub
CLI, check `gh api user --jq .login` using the same credentials and host.
For example, a review requested by `atontini` must appear on GitHub as a
review from `atontini`.

If the requester's login is unknown or an authorized session for that account
is unavailable, provide the review findings privately to the requester and
leave the GitHub review unsubmitted. Never submit the review under a bot,
GitHub App, or another person's account as a fallback.

## Organization-wide GitHub issue label colors

When creating, applying or maintaining issue labels in any `tokensave-dev`
repository, use the same label names and colors throughout the organization.

| Canonical label | Color (hex) | Meaning |
| --- | --- | --- |
| `P0-critical` | `#8B0000` | Critical, release-blocking or urgent |
| `P1-high` | `#B60205` | High priority |
| `P2-medium` | `#FBCA04` | Medium priority |
| `P3-low` | `#0E8A16` | Low priority |
| `pending-verification` | `#BFD4F2` | Awaiting reporter feedback or reproduction |

- Apply one canonical priority label to each open issue based on evidence,
  impact and urgency. Keep type and topic labels (such as `bug`,
  `enhancement`, `performance`, `database` and `testing`) separate.
- Check existing label names and hex colors before applying or creating them.
  If a shared label is missing, create it with its standardized color instead
  of allowing GitHub to create a gray label implicitly. If its color differs,
  correct the existing label in place; preserve descriptions and assignments.
- Treat `P0` and `priority: medium` as legacy names: if present, use the matching
  P0 and P2 colors respectively. Prefer the canonical names for new work.
- For other shared labels, match the existing `tokensave-cli` label of the
  same name. Preserve repository-specific labels, existing issue status and
  unrelated metadata. Never delete or rename labels solely to change a color.
- If the integration cannot edit label definitions, report the discrepancy
  and request an authorized GitHub CLI/API or UI action rather than marking it
  as fixed.
