# -*- coding: utf-8 -*-
"""english_engine — এম্বেডেড ইংরেজি → বাংলা উচ্চারণ।

mode:
  'word'  — শুধু পরিচিত শব্দ-অভিধান, বাকি অপরিবর্তিত (Edge নিজে পড়বে)
  'spell' — সব ল্যাটিন টোকেন অক্ষরে অক্ষরে (এ আই)
  'smart' — অভিধান → অ্যাক্রোনিম → ছোট ক্যাপস টোকেন spell → বাকি অপরিবর্তিত
"""
from __future__ import annotations
import re
from .config_loader import load, settings

_LATIN = re.compile(r"[A-Za-z][A-Za-z0-9'&.]*")


def _spell(token: str, letters: dict) -> str:
    return " ".join(letters.get(c.lower(), c) for c in token if c.isalpha())


def convert(text: str, mode: str | None = None) -> str:
    cfg = load("english")
    letters = cfg.get("letters", {})
    words = {k.lower(): v for k, v in cfg.get("words", {}).items()}
    acron = set(a.lower() for a in cfg.get("acronyms_spell", []))
    mode = mode or settings().get("english_mode", "smart")

    def _sub(m):
        tok = m.group(0)
        low = tok.lower().strip(".'&")
        if mode == "spell":
            return _spell(tok, letters)
        if low in words:
            return words[low]
        if low in acron:
            return _spell(tok, letters)
        if mode == "smart":
            # সব-বড়হাতের ছোট টোকেন (≤4) = অ্যাক্রোনিম ধরে spell
            if tok.isupper() and 2 <= len(re.sub(r"[^A-Za-z]", "", tok)) <= 4:
                return _spell(tok, letters)
            # একক অক্ষর
            if len(low) == 1:
                return letters.get(low, tok)
            return tok          # বাকি: Edge bn-BD নিজে পড়ুক
        return tok
    return _LATIN.sub(_sub, text)
