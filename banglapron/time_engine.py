# -*- coding: utf-8 -*-
"""time_engine — সময় → কথ্য বাংলা। 10:30 AM → সকাল দশটা ত্রিশ মিনিট।"""
from __future__ import annotations
import re
from .bnnum import int_to_bn_words, normalize_digits

_D = r"০-৯0-9"
_TIME = re.compile(rf"(?<![{_D}])([{_D}]{{1,2}})\s*:\s*([{_D}]{{2}})\s*(AM|PM|am|pm|এম|পিএম|টা)?")
_OCLOCK = {1:"একটা",2:"দুইটা",3:"তিনটা",4:"চারটা",5:"পাঁচটা",6:"ছয়টা",7:"সাতটা",
           8:"আটটা",9:"নয়টা",10:"দশটা",11:"এগারোটা",12:"বারোটা"}


def _period(h24: int) -> str:
    if 4 <= h24 < 12:  return "সকাল"
    if 12 <= h24 < 16: return "দুপুর"
    if 16 <= h24 < 19: return "বিকাল"
    if 19 <= h24 < 23: return "রাত"
    return "রাত"


def expand(text: str) -> str:
    def _sub(m):
        h = int(normalize_digits(m.group(1)))
        mn = int(normalize_digits(m.group(2)))
        ap = (m.group(3) or "").upper()
        if not (0 <= h <= 23 and 0 <= mn <= 59):
            return m.group(0)
        h24 = h
        if ap in ("PM", "পিএম") and h < 12: h24 = h + 12
        if ap in ("AM",) and h == 12: h24 = 0
        h12 = h24 % 12 or 12
        period = _period(h24)
        hw = _OCLOCK[h12]
        if mn == 0:
            return f"{period} {hw}"
        return f"{period} {hw} {int_to_bn_words(mn)} মিনিট"
    return _TIME.sub(_sub, text)
