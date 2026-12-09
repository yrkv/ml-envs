# ml-envs

Per-project, per-device `uv` environments kept separate from project code.

## Usage

Clone this repo into `<project>/.environments/` (add to project's `.gitignore`), then run from `<project>/`:

```bash
# Scaffold (if missing), create .venv, and symlink <project>/.venv
./.environments/scripts/setup.py <env>

# Scaffold only (skip venv creation and symlink)
./.environments/scripts/setup.py <env> --no-link
```

## Managing the venv

- **Option 1:** `cd` into the wrapper project at `<project>/.environments/projects/<env>`, and use `uv` like normal from there
- **Option 2:** Always pass `--project .environments/projects/<project>/<env>` to `uv`
    - Never run bare `uv sync` at the project root, or it will sync the root `pyproject.toml` into the symlinked `.venv`
- **Option 3:** Set environment variable `UV_PROJECT="$PWD/.environments/projects/<project>/<env>"`
    - With `direnv`: put `export UV_PROJECT="$PWD/.environments/projects/<project>/<env>"` in `.envrc`


