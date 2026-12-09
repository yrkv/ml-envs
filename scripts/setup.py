#!/usr/bin/env python3
"""Initialize and link a per-project, per-device uv environment."""

from __future__ import annotations

import argparse
import string
import subprocess
import sys
import tomllib
from pathlib import Path


def render_template(template_dir: Path, dst_dir: Path, subs: dict[str, str]) -> None:
    for src in template_dir.rglob("*"):
        dst = dst_dir / src.relative_to(template_dir)
        if src.is_dir():
            dst.mkdir(parents=True, exist_ok=True)
            continue
        dst.parent.mkdir(parents=True, exist_ok=True)
        rendered = string.Template(src.read_text(encoding="utf-8")).safe_substitute(subs)
        dst.write_text(rendered, encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("env_label", help="Environment label (e.g. rocm1151, cuda12, cpu)")
    parser.add_argument("--no-link", action="store_true", help="Stop after copying the template; do not create or link .venv")
    args = parser.parse_args()

    project_root = Path.cwd().resolve()
    envs_root = Path(__file__).resolve().parent.parent

    pyproject = project_root / "pyproject.toml"
    if not pyproject.is_file():
        sys.exit(f"error: no pyproject.toml found in {project_root}")

    with pyproject.open("rb") as f:
        project_name = tomllib.load(f)["project"]["name"]

    env_dir = envs_root / "projects" / project_name / args.env_label
    if not env_dir.exists():
        template_dir = envs_root / "templates" / args.env_label
        if not template_dir.is_dir():
            sys.exit(f"error: template not found: {template_dir}")
        subs = {
            "PROJECT_NAME": project_name,
            "ENV_LABEL": args.env_label,
            "PROJECT_RELPATH": project_root.relative_to(env_dir, walk_up=True).as_posix(),
        }
        render_template(template_dir, env_dir, subs)

    if args.no_link:
        return

    if not (env_dir / ".venv").exists():
        subprocess.run(["uv", "venv", "--directory", str(env_dir)], check=True)

    venv_link = project_root / ".venv"
    if venv_link.exists() and not venv_link.is_symlink():
        sys.exit(f"error: {venv_link} exists and is not a symlink; remove it first")
    if venv_link.is_symlink():
        venv_link.unlink()
    venv_link.symlink_to((env_dir / ".venv").relative_to(project_root, walk_up=True))


if __name__ == "__main__":
    main()
