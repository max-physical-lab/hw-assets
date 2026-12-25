"""Turn `library:<id>` / `part:<name>?k=v&...` references into local files.

Optional reserved key `_fmt` (step|stl) picks the output format:
    library:rpi4-model-b            -> the catalogued STEP (LFS-fetched on demand)
    library:rpi4-model-b?_fmt=stl   -> STEP converted to STL, cached by (sha256, code)
    part:screw?size=M3&length=10    -> generated STEP, cached by (part, params, code)

`code` is `paths.fingerprint()`: the hwparts source and the CAD packages it runs on.
"""

from __future__ import annotations

from pathlib import Path
from urllib.parse import parse_qsl

from . import library
from .paths import CACHE, fingerprint, writable


def parse(ref: str) -> tuple[str, str, dict[str, str]]:
    scheme, _, rest = ref.partition(":")
    if scheme not in ("library", "part") or not rest:
        raise ValueError(f"bad ref {ref!r}; use library:<id> or part:<name>?k=v&...")
    name, _, query = rest.partition("?")
    return scheme, name, dict(parse_qsl(query, keep_blank_values=True))


def resolve(ref: str, fmt: str | None = None) -> Path:
    scheme, name, q = parse(ref)
    fmt = (q.pop("_fmt", None) or fmt)
    source = library.get(name)["format"].lower() if scheme == "library" else None
    offered = ("stl",) if source == "stl" else ("step", "stl")  # a mesh cannot be turned back into STEP
    if fmt not in (None, *offered):
        raise ValueError(f"{ref!r} cannot be delivered as {fmt!r}; available: {', '.join(offered)}")
    if scheme == "library":
        src = library.path(name)
        if fmt in (None, source):
            return src
        out = CACHE / "converted" / f"{library.get(name)['sha256'][:16]}-{fingerprint()[:16]}.{fmt}"
        if not out.exists():
            from build123d import import_step
            from . import core
            writable(out.parent)
            core.export(import_step(str(src)), out, "stl")
        return out
    fmt = fmt or "step"
    from . import core, fastener
    params = core.coerce(name, q)
    if name == "screw" and "head" in params:
        params["head"] = fastener.HEAD_ALIASES.get(params["head"], params["head"])
    key = core.cache_key(name, params)
    out = CACHE / "parts" / key / f"{name}.{fmt}"
    if not out.exists():
        r = core.make(name, **params)
        core.write(r, writable(out.parent), stem=name)
    return out
