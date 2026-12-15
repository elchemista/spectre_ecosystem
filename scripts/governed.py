"""Replay the reviewed cross-repository recovery tests on pinned sources."""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
EXTRA = {"ex_gam", "ex_gip", "spectre_gip", "gam"}


def revisions():
    registry = json.loads((ROOT / "ecosystem.json").read_text())
    extra = json.loads((ROOT / "governed.json").read_text())
    if set(extra) != EXTRA:
        raise ValueError("Unexpected governed dependencies")
    ledger = next(x for x in registry["packages"] if x["name"] == "spectre_ledger")
    pins = dict(extra, spectre=registry["core"]["default_ref"], spectre_ledger=ledger["default_ref"])
    if not all(re.fullmatch(r"[a-f0-9]{40}", ref) for ref in pins.values()):
        raise ValueError("Every revision must be a full Git SHA")
    return pins


def checkout(root, local):
    for name, revision in revisions().items():
        target = root / name
        if not local:
            target.mkdir()
            for args in (["init", "-q"],
                         ["fetch", "--depth=1", f"https://github.com/elchemista/{name}.git", revision],
                         ["checkout", "--detach", "FETCH_HEAD"]):
                subprocess.run(["git", *args], cwd=target, check=True)
        head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=target, text=True).strip()
        if head != revision:
            raise ValueError(f"{name} expected {revision}, found {head}")
        print(f"{name} {head}", flush=True)


def verify(root, lean, profile):
    env = dict(os.environ, MIX_ENV="test", SPECTRE_PATH=str(root / "spectre"),
               SPECTRE_EX_GAM_PATH=str(root / "ex_gam"), GAM_FORMAL_PATH=str(root / "gam"),
               SPECTRE_GIP_PATH=str(root / "spectre_gip"),
               SPECTRE_GIP_EX_GIP_PATH=str(root / "ex_gip"))
    env.pop("SPECTRE_TEST_PROJECTION", None)

    def run(project, *args, **overrides):
        print(f"[{project}] {' '.join(args)}", flush=True)
        subprocess.run(args, cwd=root / project, env={**env, **overrides}, check=True)

    if lean:
        run("gam/lean", "lake", "build")
        run("gam", "python3", "conformance/run.py")
    for project in ("ex_gam", "spectre", "ex_gip", "spectre_gip",
                    "ex_gip/examples/spectre", "spectre_ledger"):
        run(project, "elixir", str(ROOT / "scripts/locked_deps.exs"))
        run(project, "mix", "compile", "--warnings-as-errors")
        tests = []
        if project == "spectre":
            tests = ["test/server/managed_limits_test.exs", "test/server/managed_reviewer_test.exs"]
        elif project == "ex_gip":
            # Keep the loopback timeout and registry restart tests isolated from other cases.
            tests = ["--max-cases", "1"]
        run(project, "mix", "test", "--warnings-as-errors", *tests)
        if project in ("spectre", "spectre_gip"):
            run(project, "mix", "test", "--warnings-as-errors", *tests, SPECTRE_TEST_PROJECTION="1")
    if profile:
        profile.mkdir(parents=True, exist_ok=True)
        run("spectre_ledger", "mix", "run", "bench/otp_profile.exs",
            PROFILE_OUTPUT=str(profile.resolve()), PROFILE_BATCHES="3",
            PROFILE_BATCH_SIZE="25", PROFILE_IDLE_MS="100")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--local", action="store_true", help="use sibling checkouts at the exact pinned commits")
    parser.add_argument("--lean", action="store_true", help="build and run the reference kernel with Lake")
    parser.add_argument("--profile", type=Path, help="directory for the PostgreSQL profile")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="spectre-governed-") as directory:
        root = ROOT.parent if args.local else Path(directory)
        checkout(root, args.local)
        verify(root, args.lean, args.profile)


if __name__ == "__main__":
    main()
