"""Locate the hw-assets checkout and the per-user cache."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

REPO = "max-physical-lab/hw-assets"
CACHE = Path(os.environ.get("HW_ASSETS_CACHE", Path.home() / ".cache" / "hw-assets"))


def _is_root(p: Path) -> bool:
    return (p / "parts" / "pyproject.toml").is_file()


def _git(repo: Path, *args: str) -> str:
    """Run git on exactly `repo` and return what it printed; a failure carries git's own words."""
    repo = repo.resolve()
    # A git hook exports the repository it runs in, and git searches parent folders: both would answer for another repo.
    env = {k: v for k, v in os.environ.items() if k not in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE")}
    env["GIT_CEILING_DIRECTORIES"] = str(repo.parent)
    run = subprocess.run(["git", "-C", str(repo), *args], env=env, capture_output=True, text=True)
    if run.returncode:
        raise RuntimeError(f"`git {' '.join(args)}` in {repo} failed: {(run.stderr or run.stdout).strip()}")
    return run.stdout


def root() -> Path:
    """Repo root: $HW_ASSETS_DIR, else the checkout this package lives in
    (path/editable install), else a lazy clone in the cache dir."""
    env = os.environ.get("HW_ASSETS_DIR")
    if env:
        return Path(env).expanduser()
    here = Path(__file__).resolve().parents[3]
    if _is_root(here):
        return here
    clone = CACHE / "repo"
    if not clone.exists():
        clone.parent.mkdir(parents=True, exist_ok=True)
        env2 = {**os.environ, "GIT_LFS_SKIP_SMUDGE": "1"}
        subprocess.run(["git", "clone", "-q", "--depth", "1", f"https://github.com/{REPO}.git", str(clone)],
                       check=True, env=env2)
        subprocess.run(["git", "lfs", "install", "--local"], cwd=clone, check=True, stdout=subprocess.DEVNULL)
    return clone


def _materialised(path: Path) -> bool:
    if not path.is_file():
        return False
    with path.open("rb") as stream:
        return not stream.read(40).startswith(b"version https://git-lfs")


def fetch_lfs(path: Path) -> Path:
    """Make sure an LFS-tracked file is materialised (no-op if it already is)."""
    if _materialised(path):
        return path
    r = root()
    if not (r / ".git").exists():
        raise RuntimeError(f"{path} is missing or only a Git LFS pointer, and {r} is not a git clone "
                           f"to fetch it from; point HW_ASSETS_DIR at a clone of https://github.com/{REPO}")
    try:
        _git(r, "lfs", "version")
    except RuntimeError as e:
        raise RuntimeError(f"{path} has to be fetched and git-lfs is not installed; "
                           "`brew install git-lfs` or `apt install git-lfs`, then retry") from e
    # Without this filter `git lfs pull` downloads the object, leaves the pointer in place and exits 0.
    if not _git(r, "config", "--default", "", "--get", "filter.lfs.clean").strip():
        _git(r, "lfs", "install", "--local")
    _git(r, "lfs", "pull", f"--include={path.relative_to(r)}", "--exclude=")
    if not _materialised(path):
        raise RuntimeError(f"{path} is in the catalog but not in the commit checked out in {r}; "
                           "commit the file or correct its catalog entry")
    return path
