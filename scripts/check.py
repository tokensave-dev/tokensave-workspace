"""Check CLI and MCP against the source in the local component checkouts."""

import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import tomllib

ROOT = Path(__file__).resolve().parents[1]
LOCAL_DEPENDENCIES = {
    "mcp": {"tokensave-core": "core"},
    "cli": {"tokensave-core": "core", "tokensave-mcp": "mcp"},
}


def stage_checkout(name, destination):
    source = ROOT / name
    if not (source / "Cargo.toml").is_file() or not (source / ".git").exists():
        raise SystemExit(f"{name}: initialize the submodule with git submodule update --init {name}")

    pin = subprocess.check_output(["git", "rev-parse", f":{name}"], cwd=ROOT, text=True).strip()
    head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=source, text=True).strip()
    print(f"{name}: workspace pin {pin}, checkout {head}", flush=True)

    # Include working-tree edits and new source files while leaving ignored
    # build artifacts and local state behind.
    for options in (["--cached", "--recurse-submodules"], ["--others", "--exclude-standard"]):
        paths = subprocess.check_output(["git", "ls-files", "-z", *options], cwd=source)
        for filename in filter(None, os.fsdecode(paths).split("\0")):
            path = source / filename
            target = destination / filename
            if path.is_file() or path.is_symlink():
                target.parent.mkdir(parents=True, exist_ok=True)
                if not target.is_symlink():
                    shutil.copy2(path, target, follow_symlinks=False)

    # Keep the source revision available to the CLI's build provenance reader.
    vcs_info = {"git": {"sha1": head, "dirty": True}, "path_in_vcs": ""}
    (destination / ".cargo_vcs_info.json").write_text(json.dumps(vcs_info), encoding="utf-8")


def use_local_dependencies(manifest, dependencies):
    contents = manifest.read_text(encoding="utf-8")
    expected = tomllib.loads(contents)
    for crate, component in dependencies.items():
        dependency = expected["dependencies"][crate]
        if isinstance(dependency, str):
            dependency = {}
        else:
            dependency = {
                key: value
                for key, value in dependency.items()
                if key not in {"version", "path", "git", "branch", "tag", "rev", "registry"}
            }

        path = f"../{component}"
        dependency["path"] = path
        expected["dependencies"][crate] = dependency

        # The component manifests use simple string or single-line inline
        # dependencies. Preserve inline feature settings and validate the
        # entire parsed manifest before writing the generated copy.
        entry = re.compile(
            rf'(?m)^({re.escape(crate)}[ \t]*=[ \t]*)("[^"\n]*"|\{{[^\n]*\}})'
        )
        match = entry.search(contents)
        if match is None:
            raise SystemExit(f"{manifest}: cannot locate the {crate} dependency declaration")
        fields = ", ".join(
            f"{key} = {json.dumps(value, ensure_ascii=False)}"
            for key, value in dependency.items()
        )
        contents = contents[:match.start(2)] + "{ " + fields + " }" + contents[match.end(2):]

    if tomllib.loads(contents) != expected:
        raise SystemExit(f"{manifest}: local dependency edits changed unrelated manifest settings")
    manifest.unlink()
    manifest.write_text(contents, encoding="utf-8")


def run(build_cli=False, test_mcp=False):
    with tempfile.TemporaryDirectory(prefix="tokensave-integration-") as directory:
        staged = Path(directory).resolve()
        for component in ("core", *LOCAL_DEPENDENCIES):
            stage_checkout(component, staged / component)
        for name, dependencies in LOCAL_DEPENDENCIES.items():
            use_local_dependencies(staged / name / "Cargo.toml", dependencies)

        for name, dependencies in LOCAL_DEPENDENCIES.items():
            cwd = staged / name
            raw = subprocess.check_output(["cargo", "metadata", "--format-version", "1"], cwd=cwd)
            packages = json.loads(raw)["packages"]
            for crate, component in dependencies.items():
                manifest = staged / component / "Cargo.toml"
                matches = [p for p in packages if p["name"] == crate]
                if not matches or any(Path(p["manifest_path"]) != manifest for p in matches):
                    raise SystemExit(f"{name}: {crate} did not resolve exclusively to the local checkout")
                print(f"{name}: using local {crate} {matches[0]['version']}", flush=True)

            target = (ROOT / name / os.environ.get("CARGO_TARGET_DIR", "target")).resolve()
            options = ["--target-dir", str(target)]
            subprocess.run(["cargo", "check", "--all-targets", *options], cwd=cwd, check=True)
            if name == "cli" and build_cli:
                subprocess.run(["cargo", "build", "--bin", "tokensave", *options], cwd=cwd, check=True)
            if name == "cli" and test_mcp:
                # The CLI's existing integration tests start the real binary,
                # index Rust fixtures and query their symbols over MCP stdio.
                subprocess.run(
                    [
                        "cargo", "test", "--profile", "dev", *options,
                        "--test", "integration", "serve_without_project_test::",
                    ],
                    cwd=cwd,
                    check=True,
                )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--build-cli", action="store_true")
    parser.add_argument("--test-mcp", action="store_true", help="run the CLI's MCP stdio fixture tests")
    args = parser.parse_args()
    run(build_cli=args.build_cli, test_mcp=args.test_mcp)
