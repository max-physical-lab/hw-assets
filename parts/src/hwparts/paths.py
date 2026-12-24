"""Locate the hw-assets checkout and the per-user cache."""

from __future__ import annotations

import json
import os
import subprocess
from collections.abc import Iterator
from contextlib import contextmanager
from hashlib import sha256
from importlib.metadata import distribution
from pathlib import Path
from tempfile import TemporaryDirectory, TemporaryFile

REPO = "max-physical-lab/hw-assets"
CACHE = Path(os.environ.get("HW_ASSETS_CACHE", Path.home() / ".cache" / "hw-assets"))


def _is_root(p: Path) -> bool:
    return (p / "parts" / "pyproject.toml").is_file()


def _git(repo: Path, *args: str, **extra_env: str) -> str:
    """Run git on exactly `repo` and return what it printed; a failure carries git's own words."""
    repo = repo.resolve()
    # A git hook exports the repository it runs in, and git searches parent folders: both would answer for another repo.
    env = {k: v for k, v in os.environ.items() if k not in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE")}
    env |= {"GIT_CEILING_DIRECTORIES": str(repo.parent), **extra_env}
    run = subprocess.run(["git", "-C", str(repo), *args], env=env, capture_output=True, text=True)
    if run.returncode:
        raise RuntimeError(f"`git {' '.join(args)}` in {repo} failed: {(run.stderr or run.stdout).strip()}")
    return run.stdout


def writable(folder: Path) -> Path:
    """This folder of the cache, made if it is not there and refused unless a file can be written to it."""
    try:
        folder.mkdir(parents=True, exist_ok=True)
        TemporaryFile(dir=folder).close()
    except OSError as e:
        raise RuntimeError(f"the cache cannot be written: {e}; set HW_ASSETS_CACHE to a folder that can be") from e
    return folder


@contextmanager
def staged(out: Path) -> Iterator[Path]:
    """A path beside `out` to write to; the file takes the name `out` only once the block has finished."""
    with TemporaryDirectory(dir=out.parent) as folder:
        tmp = Path(folder) / out.name
        yield tmp
        tmp.replace(out)


def fingerprint() -> str:
    """Hash of what shapes a cached file besides the request: this package's code and the CAD packages it runs on."""
    package = Path(__file__).parent
    code = [[str(p.relative_to(package)), sha256(p.read_bytes()).hexdigest()] for p in sorted(package.rglob("*.py"))]
    cad = [distribution(name) for name in ("build123d", "cadquery-ocp-novtk", "bd-warehouse", "py-gearworks")]
    # A package installed from git can change its commit and keep its version; direct_url.json names the commit.
    inputs = [code, [[d.name, d.version, d.read_text("direct_url.json")] for d in cad]]
    return sha256(json.dumps(inputs).encode()).hexdigest()


def root() -> Path:
    """Repo root: $HW_ASSETS_DIR, else the checkout this package lives in (editable install),
    else a cached clone of the commit this package was installed from."""
    env = os.environ.get("HW_ASSETS_DIR")
    if env:
        return Path(env).expanduser()
    here = Path(__file__).resolve().parents[3]
    if _is_root(here):
        return here
    origin = json.loads(distribution("hwparts").read_text("direct_url.json") or "{}")
    commit = origin.get("vcs_info", {}).get("commit_id")
    if not commit:
        raise RuntimeError("this hwparts was not installed from a git commit, so it has no catalog of its own; set "
                           "HW_ASSETS_DIR to a clone of hw-assets, or install "
                           f"'hwparts @ git+https://github.com/{REPO}@<commit>#subdirectory=parts'")
    clone = CACHE / f"repo-{commit}"
    if not clone.exists():
        # Built aside and renamed, so an interrupted download never passes for a catalog.
        with TemporaryDirectory(dir=writable(CACHE)) as folder:
            staged = Path(folder) / "repo"
            staged.mkdir()
            _git(staged, "init", "-q")
            _git(staged, "remote", "add", "origin", origin["url"])
            try:
                _git(staged, "fetch", "-q", "--depth", "1", "origin", commit)
            except RuntimeError as e:
                raise RuntimeError(f"{e}; if `git ls-remote {origin['url']}` works, that repository does not have the "
                                   "commit: correct the commit hwparts is pinned to; if it fails too, the address, "
                                   "the network or your read access is at fault") from e
            _git(staged, "checkout", "-q", commit, GIT_LFS_SKIP_SMUDGE="1")
            try:
                staged.rename(clone)
            except OSError:
                if not clone.exists():  # else another process finished the same commit first
                    raise
    return clone


def revision(base: Path) -> str:
    """The commit `base` has checked out, with `-dirty` when its catalog.json differs; `unknown` without git history."""
    try:
        edited = _git(base, "status", "--porcelain", "--", "library/catalog.json")
        return _git(base, "rev-parse", "HEAD").strip() + ("-dirty" if edited else "")
    except (OSError, RuntimeError):
        return "unknown"


def materialised(path: Path) -> bool:
    if not path.is_file():
        return False
    with path.open("rb") as stream:
        return not stream.read(40).startswith(b"version https://git-lfs")


def fetch_lfs(path: Path) -> Path:
    """Make sure an LFS-tracked file is materialised (no-op if it already is)."""
    if materialised(path):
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
    if r.is_relative_to(CACHE):
        writable(r)
    # Without this filter `git lfs pull` downloads the object, leaves the pointer in place and exits 0.
    if not _git(r, "config", "--default", "", "--get", "filter.lfs.clean").strip():
        _git(r, "lfs", "install", "--local")
    try:
        _git(r, "lfs", "pull", f"--include={path.relative_to(r)}", "--exclude=")
    except RuntimeError as e:
        raise RuntimeError(f"{e}; if the server does not have the object, whoever committed the file has to run "
                           "`git lfs push --object-id origin <id>` with the id above, in a clone that has it") from e
    if not materialised(path):
        raise RuntimeError(f"{path} is in the catalog but not in the commit checked out in {r}; "
                           "commit the file or correct its catalog entry")
    return path
