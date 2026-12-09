#!/usr/bin/env python3
"""Initialize and optionally link a per-project, per-device uv environment."""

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


def ensure_envrc_line(envrc: Path, line: str) -> None:
    content = envrc.read_text(encoding="utf-8") if envrc.exists() else ""
    if line in content.splitlines():
        return
    prefix = "\n" if content and not content.endswith("\n") else ""
    with envrc.open("a", encoding="utf-8") as f:
        f.write(f"{prefix}{line}\n")


def main() -> None:
    envs_root = Path(__file__).resolve().parent.parent
    templates_dir = envs_root / "templates"
    templates = (
        sorted(p.name for p in templates_dir.iterdir() if p.is_dir())
        if templates_dir.is_dir()
        else []
    )

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("env_label", choices=templates, help="Environment template name")
    parser.add_argument("--link", action="store_true", help="Create .venv and symlink it into the project root")
    parser.add_argument("--envrc", action="store_true", help="Add UV_PROJECT to .envrc if not already present")
    args = parser.parse_args()

    project_root = Path.cwd().resolve()
    pyproject = project_root / "pyproject.toml"
    if not pyproject.is_file():
        sys.exit(f"error: no pyproject.toml found in {project_root}")

    with pyproject.open("rb") as f:
        project_name = tomllib.load(f)["project"]["name"]

    env_dir = envs_root / "projects" / project_name / args.env_label
    if not env_dir.exists():
        subs = {
            "PROJECT_NAME": project_name,
            "ENV_LABEL": args.env_label,
            "PROJECT_RELPATH": project_root.relative_to(env_dir, walk_up=True).as_posix(),
        }
        render_template(templates_dir / args.env_label, env_dir, subs)

    if args.link:
        if not (env_dir / ".venv").exists():
            subprocess.run(["uv", "venv", "--directory", str(env_dir)], check=True)

        venv_link = project_root / ".venv"
        if venv_link.exists() and not venv_link.is_symlink():
            sys.exit(f"error: {venv_link} exists and is not a symlink; remove it first")
        if venv_link.is_symlink():
            venv_link.unlink()
        venv_link.symlink_to((env_dir / ".venv").relative_to(project_root, walk_up=True))

    if args.envrc:
        env_expr = (
            f"$PWD/{env_dir.relative_to(project_root).as_posix()}"
            if env_dir.is_relative_to(project_root)
            else str(env_dir)
        )
        ensure_envrc_line(project_root / ".envrc", f'export UV_PROJECT="{env_expr}"')


if __name__ == "__main__":
    main()
