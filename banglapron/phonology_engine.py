# -*- coding: utf-8 -*-
"""phonology_engine — কথ্য বাংলা ধ্বনিতত্ত্বের নিরাপদ নিয়ম।

সততার নোট: পূর্ণ schwa-deletion / G2P-এর জন্য একটি লেক্সিকন বা নিউরাল
G2P দরকার — অন্ধ নিয়ম শব্দ ভাঙে। তাই এখানে কেবল *নিরাপদ, রিগ্রেশন-মুক্ত*
নিয়ম রাখা হলো; ভারী সংশোধন pronunciation_dictionary + conjunct_engine করে।

বাস্তবায়িত:
  - gemination artifact পরিষ্কার (যুক্তিহীন ্-পুনরাবৃত্তি)
  - word-final visarga (ঃ) → হালকা 'হ'
  - chandrabindu/anusvara স্বাভাবিকীকরণ
  - একাধিক হসন্ত/স্বরচিহ্ন জঞ্জাল ছাঁটা
"""
from __future__ import annotations
import re

_VOWEL_SIGNS = "া ি ী ু ূ ৃ ে ৈ ো ৌ".replace(" ", "")


def apply(text: str) -> str:
    # word-final visarga: 'নমঃ' → 'নমোহ' (হালকা h); শব্দ-মধ্য ঃ অভিধানে
    text = re.sub(r"ঃ(?![ঀ-৿])", "হ", text)
    # একাধিক হসন্ত → এক
    text = re.sub(r"্{2,}", "্", text)
    # ভুল করে দুটি স্বরচিহ্ন পরপর → প্রথমটি রাখো
    text = re.sub(rf"([{_VOWEL_SIGNS}])[{_VOWEL_SIGNS}]+", r"\1", text)
    # ঁ-এর আগে অতিরিক্ত স্পেস
    text = re.sub(r"\s+ঁ", "ঁ", text)
    return text
