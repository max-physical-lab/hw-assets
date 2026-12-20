"""Incremental review of local reference models. Only jobdesk runs CAD and rendering."""

import argparse
import fcntl
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time
import tomllib
from contextlib import contextmanager

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = Path("out")
REPORT = OUT / "mechanism.json"
SHEET = OUT / "review.png"
STATE = OUT / "review.json"
LOG = OUT / "review.log"


def hashes(paths):
    result = {}
    for p in sorted(set(paths)):
        with p.open("rb") as stream:
            result[str(p)] = hashlib.file_digest(stream, "sha256").hexdigest()
    return result


def tool(name):
    path = shutil.which(name)
    if not path:
        return None
    p = Path(path).resolve()
    return [str(p), p.stat().st_mtime_ns, p.stat().st_size]


def inputs(config, lab):
    files = [Path(__file__), Path("Makefile"), lab, *Path().rglob("*.py")]
    files.extend(map(Path, config.get("inputs", [])))
    if config.get("parts"):
        parts = ROOT / "parts"
        files.extend(
            [
                parts / "uv.lock",
                parts / "pyproject.toml",
                *(parts / "src").rglob("*.py"),
            ]
        )
    receipt = Path.home() / ".local/share/uv/tools/cad-khana/uv-receipt.toml"
    if receipt.exists():
        files.append(receipt)
    return [hashes(files), tool("khana"), config, os.getenv("HW_ASSETS_DIR")]


def views():
    default = (
        Path.home() / "Library/Application Support/cadgen"
        if sys.platform == "darwin"
        else Path(os.getenv("XDG_STATE_HOME", Path.home() / ".local/state")) / "cadgen"
    )
    installs = Path(os.getenv("CADGEN_STATE_DIR", default)) / "installations"
    return [
        hashes(
            [Path("snapshots.sh"), HERE / "board-views.sh", *installs.glob("*.json")]
        ),
        tool("cadgen"),
        os.getenv("CADGEN_VERSION"),
        tool("magick"),
    ]


def diagnostics():
    data = json.loads(REPORT.read_text())
    checks = data["assertions"]
    if (
        data["status"] != "ok"
        or data["selection"]
        or data["interferences"]
        or data["warnings"]
        or any(data["skipped_counts"].values())
        or not checks
        or any(c["passed"] is not True for c in checks)
    ):
        raise ValueError(f"Incomplete or failed CAD checks: {REPORT}")
    total = sum(p["solid_count"] for p in data["parts"].values())
    if not total:
        raise ValueError("No solids")
    return f"{total} solids, {len(checks)} checks"


def save(state):
    tmp = STATE.with_suffix(".tmp")
    tmp.write_text(json.dumps(state, indent=2) + "\n")
    tmp.replace(STATE)


def run(*args):
    with LOG.open("a") as stream:
        print("+", *args, file=stream, flush=True)
        result = subprocess.run(args, stdout=stream, stderr=subprocess.STDOUT)
    if result.returncode:
        print(
            "\n".join(LOG.read_text(errors="replace").splitlines()[-16:]),
            file=sys.stderr,
        )
        raise ValueError(f"Command failed ({result.returncode})")


@contextmanager
def fresh(paths):
    before = {p: p.stat() for p in paths if p.exists()}
    yield
    for p in paths:
        if (
            not p.is_file()
            or not p.stat().st_size
            or (p in before and before[p].st_ctime_ns == p.stat().st_ctime_ns)
        ):
            raise ValueError(f"Missing or stale output: {p}")


def review(name, stage, force):
    config = tomllib.loads((HERE / "review.toml").read_text()).get(name)
    reusable = config is not None and Path.cwd() == HERE / name
    config = config or {}
    lab = Path(
        os.getenv("LAB", HERE.parent.parent.parent / "cad-sim-validation/lab")
    ).resolve()
    steps = [OUT / f"{s}.step" for s in [name, *config.get("extra_steps", [])]]
    images = [
        Path(v + ".png") for v in ["preview", "section", *config.get("views", [])]
    ]
    try:
        state = json.loads(STATE.read_text())
        if not isinstance(state, dict):
            state = {}
    except (FileNotFoundError, json.JSONDecodeError):
        state = {}
    # The fallback directory mode permits one-off projects but never skips CAD.
    source = inputs(config, lab) if reusable else None
    if os.getenv("PYTHONOPTIMIZE") not in (None, "", "0"):
        raise ValueError("CAD checks require Python assertions")

    def actual():
        return hashes([REPORT, *OUT.glob("*.step")])

    cad_ok = (
        not force
        and (reusable or stage == "views")
        and state.get("source") == source
        and REPORT.exists()
        and all(p.exists() for p in steps)
        and state.get("cad") == actual()
    )
    sheets = [*images, *([SHEET] if shutil.which("magick") else [])]
    ready = (
        cad_ok
        and state.get("views") == views()
        and all(p.exists() for p in sheets)
        and state.get("images") == hashes(sheets)
    )
    if stage == "plan":
        if ready:
            return f"reused | {diagnostics()} | {len(images)} views | {(SHEET if SHEET in sheets else images[0]).absolute()}"
        return "views" if cad_ok else "cad"
    if stage == "views" and not cad_ok:
        raise ValueError("CAD changed since validation. Run ./review again.")
    if not ready:
        SHEET.unlink(missing_ok=True)
    if not cad_ok:
        STATE.unlink(missing_ok=True)
        LOG.write_text("")
        start = time.monotonic()
        with fresh([REPORT, *steps]):
            run(lab, "cad", Path.cwd())
        diagnostics()
        if reusable and inputs(config, lab) != source:
            raise ValueError("CAD inputs changed during review")
        state = dict(
            source=source, cad=actual(), cad_seconds=round(time.monotonic() - start, 2)
        )
        save(state)
    summary = diagnostics()
    if stage == "cad":
        return "cad ready"
    if not ready:
        view_inputs = views()
        start = time.monotonic()
        with fresh(images):
            run("sh", "snapshots.sh")
        for p in images:
            with p.open("rb") as stream:
                if stream.read(8) != b"\x89PNG\r\n\x1a\n":
                    raise ValueError(f"Invalid PNG: {p}")
        if SHEET in sheets:
            run(
                "magick",
                "montage",
                *images,
                "-background",
                "#f0f4fa",
                "-tile",
                "2x",
                "-geometry",
                "420x275+4+4",
                SHEET,
            )
        if (
            actual() != state["cad"]
            or views() != view_inputs
            or (reusable and inputs(config, lab) != source)
        ):
            SHEET.unlink(missing_ok=True)
            raise ValueError("Inputs changed during snapshots")
        state.update(
            views=view_inputs,
            images=hashes(sheets),
            view_seconds=round(time.monotonic() - start, 2),
        )
        save(state)
    return (
        f"{summary} | {len(images)} views | {SHEET if SHEET in sheets else images[0]}"
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("models", nargs="+")
    parser.add_argument(
        "--stage", choices=["cad", "views", "all"], help=argparse.SUPPRESS
    )
    parser.add_argument("--fresh", action="store_true", help="ignore local results")
    parser.add_argument("--plan", action="store_true", help="only show what needs work")
    args = parser.parse_args()
    base = Path.cwd()
    for model in dict.fromkeys(args.models):
        project = base / model if (base / model).is_dir() else HERE / model
        if not (project / "snapshots.sh").is_file():
            parser.error(f"Missing snapshots.sh in {project}")
        os.chdir(project)
        name = Path.cwd().name
        OUT.mkdir(exist_ok=True)
        try:
            with (OUT / ".review.lock").open("a") as lock:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                status = review(name, args.stage or "plan", args.fresh)
            if args.stage or args.plan or status not in ("cad", "views"):
                print(f"{name} | {status}")
                continue
            for phase in ["cad", "views"] if status == "cad" else ["views"]:
                cmd = ["jobdesk", "review-" + phase, str(Path.cwd())]
                if args.fresh and phase == "cad":
                    cmd.append("--fresh")
                result = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
                if result.returncode:
                    print(result.stdout + result.stderr, file=sys.stderr)
                    return 1
            if project == HERE / name and name in tomllib.loads(
                (HERE / "review.toml").read_text()
            ):
                final = review(name, "plan", False)
                if not final.startswith("reused"):
                    raise ValueError(f"Review incomplete: {final} required")
                print(f"{name} | {status} rebuilt | {final.removeprefix('reused | ')}")
            else:
                print(f"{name} | reviewed | {LOG.absolute()}")
        except (OSError, ValueError, KeyError) as exc:
            print(f"{name}: {exc} | {LOG.absolute()}", file=sys.stderr)
            return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
