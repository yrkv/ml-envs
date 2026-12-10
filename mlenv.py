#!/usr/bin/env python3
import argparse, os, re, shutil, subprocess, sys, tomllib
from pathlib import Path

PROFILES_DIR = Path(__file__).parent / "profiles"


def declared_packages(pyproject: dict, groups: list[str]) -> set[str]:
    deps = pyproject.get("project", {}).get("dependencies", [])
    for g in groups:
        deps.extend(pyproject.get("dependency-groups", {}).get(g, []))
    return {
        re.split(r"[<>=!~;\s\[]", d, maxsplit=1)[0].lower()
        for d in deps
        if isinstance(d, str)
    }

def build_uv_args(profile: dict, project_pkgs: set[str]) -> list[str]:
    packages = profile.get("packages", {})
    matched = [packages[p] for p in project_pkgs if p in packages]

    installs, indexes, prerelease = [], [], False
    for cfg in matched:
        installs.extend(cfg.get("install", []))
        if (idx := cfg.get("index")) and idx not in indexes:
            indexes.append(idx)
        prerelease |= bool(cfg.get("prerelease", False))

    args = list(dict.fromkeys(installs))
    for idx in indexes:
        args += ["--index", idx]
    if prerelease:
        args.append("--prerelease=allow")
    if matched and (strategy := profile.get("index_strategy")):
        args += ["--index-strategy", strategy]
    return args


def cmd_sync(args: argparse.Namespace) -> None:
    profile_name = args.profile or os.environ.get("MLENV_PROFILE")
    if not profile_name:
        sys.exit("Set MLENV_PROFILE or pass --profile <name>")

    pyproject = tomllib.loads(Path("pyproject.toml").read_text())
    profile = tomllib.loads((PROFILES_DIR / f"{profile_name}.toml").read_text())
    packages = declared_packages(pyproject, args.group)

    if args.clean and Path(".venv").exists():
        shutil.rmtree(".venv")
    if not Path(".venv").exists():
        subprocess.run(["uv", "venv"], check=True)

    cmd = ["uv", "pip", "install", "-e", "."]
    for g in args.group:
        cmd += ["--group", g]
    cmd += build_uv_args(profile, packages)

    print("Running:", " ".join(cmd))
    subprocess.run(cmd, check=True)


def main() -> None:
    p = argparse.ArgumentParser(prog="mlenv")
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("sync")
    s.add_argument("--profile", help="Override MLENV_PROFILE")
    s.add_argument("--group", action="append", default=[], help="Include dependency group (e.g. dev)")
    s.add_argument("--clean", action="store_true", help="Recreate .venv from scratch")

    a = sub.add_parser("add")
    a.add_argument("packages", nargs="+")

    ns = p.parse_args()
    if ns.cmd == "sync":
        cmd_sync(ns)
    elif ns.cmd == "add":
        subprocess.run(["uv", "add", "--no-sync", *ns.packages], check=True)
        cmd_sync(argparse.Namespace(profile=None, group=[], clean=False))


if __name__ == "__main__":
    main()
