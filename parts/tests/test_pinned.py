"""An installed hwparts on another machine: no checkout around it and no LFS filter in the git config."""

import json
import os
import shlex
import shutil
import subprocess
import sys
from hashlib import sha256
from importlib.metadata import version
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


def test_object_that_was_never_uploaded_arrives_after_the_command_the_refusal_gives(upstream, clone, tmp_path):
    author = tmp_path / "author"
    git(tmp_path, "clone", "-q", f"{URL}.git", str(author))
    assert hwparts("resolve", "library:widget", HW_ASSETS_DIR=author).returncode == 0
    shutil.rmtree(upstream / ".git/lfs/objects")
    refused = hwparts("resolve", "library:widget", HW_ASSETS_DIR=clone)
    commands = [part for part in refused.stderr.split("`") if part.startswith("git lfs push")]
    assert refused.returncode == 2 and len(commands) == 1, refused.stderr
    missing = sha256(b"second").hexdigest()
    assert missing in refused.stderr
    subprocess.run(shlex.split(commands[0].replace("<id>", missing)), cwd=author, check=True, capture_output=True)
    found = hwparts("resolve", "library:widget", HW_ASSETS_DIR=clone)
    assert found.returncode == 0 and Path(found.stdout.strip()).read_text() == "second", found.stderr


def test_tree_without_git_history_asks_for_a_clone(clone, tmp_path):
    tree = shutil.copytree(clone, tmp_path / "tree", ignore=shutil.ignore_patterns(".git"))
    result = hwparts("resolve", "library:widget", HW_ASSETS_DIR=tree)
    assert result.returncode == 2 and f"{tree} is not a git clone" in result.stderr


def test_entry_whose_file_was_never_committed_is_named(clone):
    catalog = clone / "library/catalog.json"
    catalog.write_text(catalog.read_text().replace("late.step", "absent.step"))
    result = hwparts("resolve", "library:late", HW_ASSETS_DIR=clone)
    assert result.returncode == 2 and "absent.step is in the catalog but not in the commit" in result.stderr


@pytest.fixture
def commits(upstream):
    return git(upstream, "rev-list", "--reverse", "HEAD").split()


@pytest.fixture
def installed(upstream, tmp_path):
    """hwparts copied away from any checkout, with the record installers keep of its origin (PEP 610)."""
    def install(commit=None):
        site = tmp_path / f"site-{commit}"
        shutil.copytree(SOURCE, site / "hwparts")
        info = site / "hwparts-0.dist-info"
        info.mkdir()
        (info / "METADATA").write_text("Metadata-Version: 2.1\nName: hwparts\nVersion: 0\n")
        if commit:
            (info / "direct_url.json").write_text(json.dumps(
                {"url": URL, "subdirectory": "parts", "vcs_info": {"vcs": "git", "commit_id": commit}}))
        return {"PYTHONPATH": site}
    return install


def test_each_pin_answers_from_its_own_commit(installed, commits):
    old, new = map(installed, commits)
    for site, commit, text in ((new, commits[1], "second"), (old, commits[0], "first"), (new, commits[1], "second")):
        found = hwparts("resolve", "library:widget", "--json", **site)
        assert found.returncode == 0, found.stderr
        answer = json.loads(found.stdout)
        assert Path(answer["path"]).read_text() == text and answer["catalog_rev"] == commit
    assert json.loads(hwparts("info", "library:late", **new).stdout)["catalog_rev"] == commits[1]
    unknown = hwparts("info", "library:late", **old)
    assert unknown.returncode == 2 and "library id not found" in unknown.stderr and commits[0] in unknown.stderr
    empty = hwparts("find", "late", "--library-only", "--json", **old)
    assert empty.returncode == 1 and json.loads(empty.stdout)["catalog_rev"] == commits[0]
    assert commits[0] in hwparts("find", "late", "--library-only", **old).stdout


def test_first_use_by_several_processes_at_once(installed, commits):
    subprocess.run(["git", "lfs", "install", "--skip-repo"], check=True, capture_output=True)  # a global LFS filter
    env = {**os.environ, "PYTHONPATH": str(installed(commits[0])["PYTHONPATH"])}
    runs = [subprocess.Popen([sys.executable, "-m", "hwparts.cli", "info", "library:widget"], env=env, text=True,
                             stdout=subprocess.PIPE, stderr=subprocess.PIPE) for _ in range(6)]
    for run in runs:
        out, err = run.communicate()
        assert run.returncode == 0 and json.loads(out)["catalog_rev"] == commits[0], err
    cache = Path(os.environ["HW_ASSETS_CACHE"])
    assert os.listdir(cache) == [f"repo-{commits[0]}"]
    model = cache / f"repo-{commits[0]}/library/widget.step"
    assert model.read_text().startswith("version https://git-lfs")  # a model is downloaded only when resolved


def test_pin_the_server_does_not_have_leaves_no_cache(installed):
    site = installed("f" * 40)
    for _ in range(2):
        result = hwparts("info", "library:widget", **site)
        assert result.returncode == 2 and "git fetch" in result.stderr and "f" * 40 in result.stderr
        assert f"`git ls-remote {URL}`" in result.stderr and "correct the commit" in result.stderr
    assert os.listdir(os.environ["HW_ASSETS_CACHE"]) == []


not_root = pytest.mark.skipif(os.geteuid() == 0, reason="root writes to a read-only folder")


@pytest.mark.parametrize("ref", ["library:widget", "library:widget?_fmt=stl", "part:washer"])
@pytest.mark.parametrize("fault", ["below a file", pytest.param("read-only", marks=not_root)])
def test_cache_that_cannot_be_written_names_the_setting_that_moves_it(installed, commits, clone, tmp_path, ref, fault):
    blocked = tmp_path / "blocked"
    if fault == "read-only":
        blocked.mkdir(mode=0o500)
    else:
        blocked.write_text("")
        blocked /= "cache"
    # A checkout keeps only converted and generated files in the cache; an installed hwparts keeps its catalog there too.
    source = installed(commits[1]) if ref == "library:widget" else {"HW_ASSETS_DIR": clone}
    refused = hwparts("resolve", ref, HW_ASSETS_CACHE=blocked, **source)
    assert refused.returncode == 2 and str(blocked) in refused.stderr and "HW_ASSETS_CACHE" in refused.stderr


@not_root
def test_cached_clone_that_cannot_be_written_still_answers_and_names_the_setting(installed, commits):
    site = installed(commits[1])
    assert hwparts("info", "library:widget", **site).returncode == 0
    cached = Path(os.environ["HW_ASSETS_CACHE"]) / f"repo-{commits[1]}"
    for folder in (cached, cached / ".git"):
        folder.chmod(0o500)
    assert hwparts("info", "library:widget", **site).returncode == 0
    refused = hwparts("resolve", "library:widget", **site)
    assert refused.returncode == 2 and str(cached) in refused.stderr and "HW_ASSETS_CACHE" in refused.stderr


def test_install_without_a_commit_says_how_to_choose_a_catalog(installed, clone):
    site = installed()
    refused = hwparts("find", "widget", "--library-only", **site)
    assert refused.returncode == 2 and "HW_ASSETS_DIR" in refused.stderr
    assert hwparts("find", "widget", "--library-only", HW_ASSETS_DIR=clone, **site).returncode == 0


def test_pinned_catalog_cannot_be_edited(installed, commits):
    site = installed(commits[1])
    refused = hwparts("edit", "widget", "--model", "X", **site)
    assert refused.returncode == 2 and "HW_ASSETS_DIR" in refused.stderr
    entry = json.loads(hwparts("info", "library:widget", **site).stdout)
    assert entry["catalog_rev"] == commits[1] and "model" not in entry


def test_checkout_reports_its_commit_and_local_edits(upstream, clone, commits):
    def rev(**env):
        return json.loads(hwparts("info", "library:widget", **env).stdout)["catalog_rev"]

    assert rev(HW_ASSETS_DIR=clone) == commits[1]
    (clone / "README.md").write_text("not the catalog")
    assert rev(HW_ASSETS_DIR=clone) == commits[1]
    assert hwparts("edit", "widget", "--model", "X", HW_ASSETS_DIR=clone).returncode == 0
    assert rev(HW_ASSETS_DIR=clone) == f"{commits[1]}-dirty"
    # An exported tree is not the commit of a repository that happens to surround it.
    tree = shutil.copytree(clone, upstream / "tree", ignore=shutil.ignore_patterns(".git"))
    assert rev(HW_ASSETS_DIR=tree) == "unknown"


def test_private_entry_does_not_claim_the_public_commit(clone, tmp_path):
    library = tmp_path / "private/library"
    library.mkdir(parents=True)
    (library / "own.step").write_text("own")
    (library / "catalog.json").write_text(json.dumps([
        {"id": "own", "name": "own", "file": "own.step", "format": "STEP", "bbox_mm": [1, 1, 1],
         "sha256": sha256(b"own").hexdigest(), "source": "test", "license": "test", "tags": []}]))
    for args in (("info", "library:own"), ("resolve", "library:own", "--json")):
        assert json.loads(hwparts(*args, HW_ASSETS_DIR=clone).stdout)["catalog_rev"] == "unknown"


def test_changed_file_is_refused_with_the_command_that_restores_it(clone):
    def resolve():
        return hwparts("resolve", "library:widget", HW_ASSETS_DIR=clone)

    file = Path(resolve().stdout.strip())
    file.write_text("second ")
    refused = resolve()
    assert refused.returncode == 2 and str(file) in refused.stderr
    subprocess.run(shlex.split(refused.stderr.split("`")[1]), check=True)
    assert Path(resolve().stdout.strip()).read_text() == "second"
    file.unlink()
    assert Path(resolve().stdout.strip()).read_text() == "second"


def edit_generator(site):
    file = site / "hwparts/fastener.py"
    file.write_text(file.read_text() + "\n\n@part\ndef washer(size: str = 'M3', kind: str = 'plain') -> Built:\n"
                    "    from build123d import Box\n    return Built(Box(1, 2, 3))\n")


def edit_import(site):
    file = site / "hwparts/core.py"
    file.write_text(file.read_text() + "\n")


def move_dependency(site):
    info = site / "py_gearworks-0.0.18.dist-info"
    info.mkdir()
    (info / "METADATA").write_text(f"Metadata-Version: 2.1\nName: py_gearworks\nVersion: {version('py_gearworks')}\n")
    (info / "direct_url.json").write_text(json.dumps({"url": URL, "vcs_info": {"vcs": "git", "commit_id": "f" * 40}}))


@pytest.mark.parametrize("change", [edit_generator, edit_import, move_dependency])
@pytest.mark.parametrize("ref", ["part:washer", "library:bearing-608zz-vendor?_fmt=stl"])
def test_same_version_of_different_code_does_not_share_a_cached_file(installed, commits, change, ref):
    def resolve(site):
        found = hwparts("resolve", ref, HW_ASSETS_DIR=SOURCE.parents[2], **site)
        assert found.returncode == 0, found.stderr
        return Path(found.stdout.strip())

    old, same, new = map(installed, [*commits, "f" * 40])
    change(new["PYTHONPATH"])
    before = resolve(old)
    assert resolve(same) == before  # another commit of the same code
    after = resolve(new)
    assert after != before and resolve(old) == before
    if change is edit_generator and ref == "part:washer":
        assert json.loads(after.with_suffix(".json").read_text())["bbox_mm"] == [1, 2, 3]
