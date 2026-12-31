# -*- coding: utf-8 -*-
"""config_loader — configs/ থেকে JSON নিয়ম লোড + ক্যাশ + রিলোড।

সব নিয়ম JSON-এ; Python কোড না বদলে নিয়ম এডিট করা যায় (এক্সটেনসিবিলিটি)।
"""
from __future__ import annotations
import json, os, functools

CONFIG_DIR = os.path.join(os.path.dirname(__file__), "configs")


def _path(name: str) -> str:
    return os.path.join(CONFIG_DIR, name if name.endswith(".json") else name + ".json")


@functools.lru_cache(maxsize=None)
def load(name: str) -> dict:
    """configs/<name>.json লোড (ক্যাশড)। অনুপস্থিত হলে {} ফেরায়।"""
    p = _path(name)
    if not os.path.exists(p):
        return {}
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def reload(name: str | None = None) -> None:
    """ক্যাশ পরিষ্কার (UI থেকে নিয়ম এডিটের পর কল করুন)।"""
    load.cache_clear()


def save(name: str, data: dict) -> None:
    """নিয়ম-ফাইল আপডেট করে ক্যাশ রিফ্রেশ (যেমন user_dict)।"""
    with open(_path(name), "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    reload()


def settings() -> dict:
    return load("settings")
