"""An installed hwparts on another machine: no checkout around it and no LFS filter in the git config."""

import json
import os
import shutil
import subprocess
import sys
from hashlib import sha256
from pathlib import Path

import pytest

URL = "https://github.com/max-physical-lab/hw-assets"
SOURCE = Path(__file__).resolve().parents[1] / "src/hwparts"


def git(repo, *args):
    return subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True, text=True).stdout.strip()


def publish(upstream, **models):
    """Commit a catalog with these models, id=content."""
    entries = []
    for key, text in models.items():
        (upstream / "library" / f"{key}.step").write_text(text)
        entries.append({"id": key, "name": key, "file": f"{key}.step", "format": "STEP", "bbox_mm": [1, 1, 1],
                        "sha256": sha256(text.encode()).hexdigest(), "source": "test", "license": "test", "tags": []})
    (upstream / "library/catalog.json").write_text(json.dumps(entries))
    git(upstream, "add", "-A")
    git(upstream, "commit", "-q", "-m", "catalog")


@pytest.fixture
def upstream(tmp_path, monkeypatch):
    """The GitHub repo, played by a local one with two revisions of the catalog."""
    repo = tmp_path / "upstream"
    config = tmp_path / "gitconfig"
    config.write_text(f'[user]\n name = t\n email = t@example.invalid\n'
                      f'[url "file://{repo}"]\n insteadOf = {URL}\n insteadOf = {URL}.git\n')
    for name, value in {"GIT_CONFIG_GLOBAL": config, "GIT_CONFIG_NOSYSTEM": 1, "HW_ASSETS_CACHE": tmp_path / "cache",
                        "HW_ASSETS_PRIVATE_DIR": tmp_path / "private"}.items():
        monkeypatch.setenv(name, str(value))
    monkeypatch.delenv("HW_ASSETS_DIR", raising=False)
    for folder in ("library", "parts"):
        (repo / folder).mkdir(parents=True)
    (repo / "parts/pyproject.toml").touch()
    (repo / ".gitattributes").write_text("*.step filter=lfs diff=lfs merge=lfs -text\n")
    git(repo, "init", "-q")
    git(repo, "lfs", "install", "--local")
    publish(repo, widget="first")
    publish(repo, widget="second", late="late")
    return repo


@pytest.fixture
def clone(upstream, tmp_path):
    target = tmp_path / "clone"
    git(tmp_path, "clone", "-q", f"{URL}.git", str(target))
    assert (target / "library/widget.step").read_text().startswith("version https://git-lfs")
    return target


def hwparts(*args, **env):
    return subprocess.run([sys.executable, "-m", "hwparts.cli", *args], capture_output=True, text=True,
                          env={**os.environ, **{k: str(v) for k, v in env.items()}})


def test_checkout_without_lfs_filter_delivers_the_file(clone, tmp_path, monkeypatch):
    other = tmp_path / "other"
    git(tmp_path, "init", "-q", str(other))
    git(clone, "config", "lfs.fetchexclude", "*")
    monkeypatch.setenv("GIT_DIR", str(other / ".git"))  # as in a git hook of another repo
    result = hwparts("resolve", "library:widget", HW_ASSETS_DIR=clone)
    assert result.returncode == 0, result.stderr
    assert Path(result.stdout.strip()).read_text() == "second"
    monkeypatch.delenv("GIT_DIR")
    assert git(clone, "status", "--porcelain") == ""
    assert "lfs" not in (other / ".git/config").read_text()


def test_missing_git_lfs_is_named_with_its_fix(clone, tmp_path):
    (tmp_path / "bin").mkdir()
    (tmp_path / "bin/git").symlink_to(shutil.which("git"))
    result = hwparts("resolve", "library:widget", HW_ASSETS_DIR=clone, PATH=tmp_path / "bin")
    assert result.returncode == 2
    assert "git-lfs is not installed" in result.stderr and "brew install git-lfs" in result.stderr


def test_failed_download_repeats_what_git_lfs_said(upstream, clone):
    shutil.rmtree(upstream / ".git/lfs/objects")
    result = hwparts("resolve", "library:widget", HW_ASSETS_DIR=clone)
    assert result.returncode == 2
    error = result.stderr.partition("error: ")[2]
    assert "git lfs pull" in error and sha256(b"second").hexdigest() in error


def test_tree_without_git_history_asks_for_a_clone(clone, tmp_path):
    tree = shutil.copytree(clone, tmp_path / "tree", ignore=shutil.ignore_patterns(".git"))
    result = hwparts("resolve", "library:widget", HW_ASSETS_DIR=tree)
    assert result.returncode == 2 and f"{tree} is not a git clone" in result.stderr


def test_entry_whose_file_was_never_committed_is_named(clone):
    catalog = clone / "library/catalog.json"
    catalog.write_text(catalog.read_text().replace("late.step", "absent.step"))
    result = hwparts("resolve", "library:late", HW_ASSETS_DIR=clone)
    assert result.returncode == 2 and "absent.step is in the catalog but not in the commit" in result.stderr
