"""Locate the hw-assets checkout and the per-user cache."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

REPO = "max-physical-lab/hw-assets"
CACHE = Path(os.environ.get("HW_ASSETS_CACHE", Path.home() / ".cache" / "hw-assets"))


def _is_root(p: Path) -> bool:
    return (p / "parts" / "pyproject.toml").is_file()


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
    subprocess.run(["git", "lfs", "pull", f"--include={path.relative_to(r)}"], cwd=r, check=True,
                   stdout=subprocess.DEVNULL)
    if not _materialised(path):
        raise RuntimeError(f"LFS content for {path} could not be fetched (git lfs / repo access?)")
    return path
