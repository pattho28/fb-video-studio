# -*- coding: utf-8 -*-
"""date_engine — তারিখ → কথ্য বাংলা। ১৫/০৮/২০২৫ → পনেরো আগস্ট দুই হাজার পঁচিশ।"""
from __future__ import annotations
import re
from .bnnum import int_to_bn_words, normalize_digits

_MONTHS = ["", "জানুয়ারি", "ফেব্রুয়ারি", "মার্চ", "এপ্রিল", "মে", "জুন",
           "জুলাই", "আগস্ট", "সেপ্টেম্বর", "অক্টোবর", "নভেম্বর", "ডিসেম্বর"]

_D = r"০-৯0-9"
# dd/mm/yyyy বা dd-mm-yyyy বা dd.mm.yyyy
_DMY = re.compile(rf"(?<![{_D}])([{_D}]{{1,2}})[/\-.]([{_D}]{{1,2}})[/\-.]([{_D}]{{2,4}})(?![{_D}])")


def _day_word(d: int) -> str:
    return int_to_bn_words(d)


def expand(text: str) -> str:
    def _sub(m):
        d, mo, y = (int(normalize_digits(x)) for x in m.groups())
        if not (1 <= d <= 31 and 1 <= mo <= 12):
            return m.group(0)
        if y < 100:
            y += 2000
        return f"{_day_word(d)} {_MONTHS[mo]} {int_to_bn_words(y)}"
    return _DMY.sub(_sub, text)
