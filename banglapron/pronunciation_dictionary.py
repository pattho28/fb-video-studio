# -*- coding: utf-8 -*-
"""pronunciation_dictionary — শব্দ-স্তরের উচ্চারণ-সংশোধন (Edge যা ভুল পড়ে)।

configs/pronunciation_dict.json (ক্যাটাগরি) + configs/user_dict.json (ওভাররাইড)।
শব্দ-সীমা মিলিয়ে বদলায়; লম্বা শব্দ আগে যাতে আংশিক মিল না ভাঙে।
"""
from __future__ import annotations
import re, functools
from .config_loader import load


@functools.lru_cache(maxsize=None)
def _merged() -> tuple:
    d = {}
    pd = load("pronunciation_dict")
    for cat, entries in pd.items():
        if cat.startswith("_") or not isinstance(entries, dict):
            continue
        for k, v in entries.items():
            if not k.startswith("_"):
                d[k] = v
    d.update(load("user_dict").get("map", {}))   # ব্যবহারকারীরটা জেতে
    # লম্বা আগে
    return tuple(sorted(d.items(), key=lambda kv: -len(kv[0])))


def clear_cache():
    _merged.cache_clear()


def apply(text: str, extra: dict | None = None) -> str:
    items = _merged()
    if extra:
        merged = dict(items)
        merged.update(extra)
        items = tuple(sorted(merged.items(), key=lambda kv: -len(kv[0])))
    for w, rep in items:
        text = re.sub(r"(?<![ঀ-৿])" + re.escape(w) + r"(?![ঀ-৿])", rep, text)
    return text
