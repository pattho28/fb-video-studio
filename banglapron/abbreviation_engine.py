# -*- coding: utf-8 -*-
"""abbreviation_engine — সংক্ষেপ → পূর্ণ কথ্য রূপ (ড. → ডক্টর)।"""
from __future__ import annotations
import re
from .config_loader import load


def expand(text: str) -> str:
    amap = load("abbreviations").get("map", {})
    # লম্বাটা আগে (মি.লি. যেন মি. এর আগে ধরা পড়ে)
    for ab, full in sorted(amap.items(), key=lambda kv: -len(kv[0])):
        pat = re.escape(ab)
        if ab.endswith("."):
            # ডট-সহ সংক্ষেপ: পরে অক্ষর/স্পেস
            text = re.sub(pat + r"(?=\s|$|[ঀ-৿])", full + " ", text)
        else:
            text = re.sub(r"(?<![ঀ-৿])" + pat + r"(?![ঀ-৿])", full, text)
    return re.sub(r"\s{2,}", " ", text)
