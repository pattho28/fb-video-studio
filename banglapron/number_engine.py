# -*- coding: utf-8 -*-
"""number_engine — সংখ্যা, শতাংশ, ভগ্নাংশ, ফোন নম্বর, মুদ্রা-অঙ্ক → কথ্য বাংলা।

date_engine ও time_engine চলার পরে এটি চলে, যাতে তারিখ/সময় আগে দখল হয়।
expand_phones() গণিত-স্তরের আগে চালাতে হবে (নইলে হাইফেন বিয়োগ হয়ে যায়)।
"""
from __future__ import annotations
import re
from .bnnum import number_to_words, normalize_digits
from .config_loader import load, settings

_D = r"০-৯0-9"                       # অঙ্ক-রেঞ্জ (ব্র্যাকেট ছাড়া — nested-set এড়াতে)
_PHONE = re.compile(rf"(?<![{_D}])(\+?[{_D}]{{3,}}(?:[- ][{_D}]{{2,}})+|[{_D}]{{10,14}})(?![{_D}])")
_PERCENT = re.compile(rf"([{_D}]+(?:\.[{_D}]+)?)\s*%")
_FRACTION = re.compile(rf"(?<![{_D}])([{_D}]+)\s*/\s*([{_D}]+)(?![{_D}])")
_DECIMAL = re.compile(rf"(?<![{_D}.])(-?[{_D}]+(?:,[{_D}]{{2,3}})*(?:\.[{_D}]+)?)(?![{_D}.])")


def _is_phone(s: str) -> bool:
    return len(re.sub(r"\D", "", normalize_digits(s))) >= 10


def expand_phones(text: str) -> str:
    """ফোন/দীর্ঘ আইডি → অঙ্কে অঙ্কে (গণিত-স্তরের আগে কল করুন)।"""
    if not settings().get("phonebreak_digits", True):
        return text
    def _ph(m):
        tok = m.group(1)
        if _is_phone(tok):
            return number_to_words(re.sub(r"\D", "", normalize_digits(tok)), by_digit=True)
        return tok
    return _PHONE.sub(_ph, text)


def expand_currency(text: str) -> str:
    cur = load("symbols").get("currency", {})
    for sym, word in sorted(cur.items(), key=lambda kv: -len(kv[0])):
        text = re.sub(rf"{re.escape(sym)}\s*([{_D}][{_D},\.]*)",
                      lambda m: f"{number_to_words(m.group(1))} {word}", text)
        text = re.sub(rf"([{_D}][{_D},\.]*)\s*{re.escape(sym)}",
                      lambda m: f"{number_to_words(m.group(1))} {word}", text)
    return text


def expand(text: str) -> str:
    """শতাংশ → ভগ্নাংশ → দশমিক/পূর্ণসংখ্যা (ফোন আগে expand_phones এ হয়ে গেছে)।"""
    text = _PERCENT.sub(lambda m: f"{number_to_words(m.group(1))} শতাংশ", text)
    text = _FRACTION.sub(
        lambda m: f"{number_to_words(m.group(2))} ভাগের {number_to_words(m.group(1))}", text)
    text = _DECIMAL.sub(lambda m: number_to_words(m.group(1)), text)
    return text
