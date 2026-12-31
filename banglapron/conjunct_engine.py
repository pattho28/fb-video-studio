# -*- coding: utf-8 -*-
"""conjunct_engine — যুক্তাক্ষর-স্তরের সংশোধন (শব্দ-অভিধানে ধরা না পড়লে)।

অভিধান (pronunciation_dictionary) চলার পরে এটি চলে — অবশিষ্ট যুক্তরূপ
(যেমন 'জ্ঞানের', 'বিজ্ঞানীরা') যুক্তাক্ষর-পর্যায়ে ঠিক করে।
ক্রম: লম্বা যুক্তাক্ষর আগে।
"""
from __future__ import annotations
from .config_loader import load


def apply(text: str) -> str:
    rules = load("conjuncts").get("rules", [])
    for cj, rep in rules:        # JSON-এ ইতিমধ্যে লম্বা→ছোট ক্রমে সাজানো
        text = text.replace(cj, rep)
    return text
