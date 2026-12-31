# -*- coding: utf-8 -*-
"""context_engine — প্রসঙ্গ-নির্ভর উচ্চারণ (নিয়ম configs/context.json থেকে)।

একই বানান প্রসঙ্গভেদে ভিন্ন উচ্চারণ — regex দিয়ে আগে/পরে দেখে সিদ্ধান্ত।
"""
from __future__ import annotations
import re
from .config_loader import load


def apply(text: str) -> str:
    for pat, rep in load("context").get("rules", []):
        text = re.sub(pat, rep, text)
    return text
