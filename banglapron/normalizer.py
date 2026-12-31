# -*- coding: utf-8 -*-
"""normalizer — ইউনিকোড নরমালাইজেশন + টেক্সট ক্লিনিং (পাইপলাইনের ১ম স্তর)।

- NFC normalization
- লুকানো/zero-width অক্ষর অপসারণ
- স্মার্ট-কোট, ড্যাশ, ellipsis নরমালাইজ
- (ঐচ্ছিক) ইমোজি অপসারণ
"""
from __future__ import annotations
import re, unicodedata

_ZERO_WIDTH = dict.fromkeys(map(ord, "​‌‍‎‏﻿­⁠"), None)
# ZWNJ (‌) আমরা ইচ্ছাকৃতভাবে রাখি — উচ্চারণ-ভাঙায় দরকার (গ্‌গ্য)
del _ZERO_WIDTH[0x200c]

_SMART_QUOTES = {"“":'"', "”":'"', "‘":"'", "’":"'", "´":"'", "`":"'"}
_DASHES = {"—":", ", "–":", ", "―":", ", "৷":"। "}
_EMOJI = re.compile(
    "[" "\U0001F300-\U0001FAFF" "\U00002600-\U000027BF" "\U0001F000-\U0001F0FF"
    "\U00002190-\U000021FF" "\U00002B00-\U00002BFF" "\U0000FE00-\U0000FE0F" "]+",
    flags=re.UNICODE,
)


def normalize(text: str, remove_emoji: bool = False) -> str:
    if not text:
        return ""
    text = unicodedata.normalize("NFC", text)
    text = text.translate(_ZERO_WIDTH)
    for a, b in _SMART_QUOTES.items():
        text = text.replace(a, b)
    for a, b in _DASHES.items():
        text = text.replace(a, b)
    text = re.sub(r"\.{3,}", "…", text)          # ... → …
    text = re.sub(r"।{2,}", "।", text)
    if remove_emoji:
        text = _EMOJI.sub(" ", text)
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\s*\n\s*\n\s*", "\n\n", text)  # প্যারা-ব্রেক রক্ষা
    return text.strip()
