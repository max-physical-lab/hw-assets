"""Discover generator variants from the same data used to build them."""
from __future__ import annotations

import re

FASTENERS = ("screw", "nut", "washer", "heatset")
ELECTRONICS = ("ic", "resistor", "capacitor")
ALIASES = {
    "screw": "bolt machine screw 螺絲 螺栓 螺钉 螺丝 螺釘",
    "nut": "螺母 螺帽",
    "washer": "墊片 華司 垫片",
    "heatset": "heat-set insert threaded brass 熱熔螺母 熱熔螺帽 熱熔銅柱 热熔螺母",
    "ic": "晶片 芯片 積體電路 集成电路 MCU",
    "resistor": "電阻 电阻 貼片",
    "capacitor": "電容 电容 貼片",
}


def options(name, size=None):
    if name in FASTENERS:
        from . import fastener
        return fastener.options(name, size)
    if size is not None:
        raise ValueError("--size is for metric hardware")
    if name not in ELECTRONICS:
        raise ValueError(f"No package list for {name!r}")
    from . import electronics
    return electronics.options(name)


def matches(name, fn, query):
    terms = [name, fn.__doc__ or "", ALIASES.get(name, "")]
    if name in FASTENERS:
        from . import fastener
        # Match size and head against the same row, never a Cartesian product.
        tokens = re.sub(r"(m[0-9]+(?:[.][0-9]+)?)", r" \1 ", query.casefold()).split()
        if not tokens:
            return True
        for row in options(name)["variants"]:
            words = [name, ALIASES[name], *map(str, row.values())]
            if "head" in row:
                for label, head in fastener.HEAD_ALIASES.items():
                    if row["head"] == head:
                        words.extend([label, label + "螺絲"])
            text = " ".join(words).casefold()
            if all((token == row["size"].split("-")[0].casefold()
                    if re.fullmatch(r"m[0-9]+(?:[.][0-9]+)?", token)
                    else token in text) for token in tokens):
                return True
        return False
    if name in ELECTRONICS:
        terms.extend(options(name)["packages"])
    text = " ".join(terms).casefold()
    return all(word in text for word in query.casefold().split())
