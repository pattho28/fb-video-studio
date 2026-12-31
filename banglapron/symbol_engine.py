# -*- coding: utf-8 -*-
"""symbol_engine — গণিত, প্রতীক → কথ্য বাংলা; এবং উচ্চারণহীন জঞ্জাল ছাঁটা।

মুদ্রা number_engine.expand_currency এ হয় (অঙ্কসহ)। এখানে অবশিষ্ট প্রতীক।
"""
from __future__ import annotations
import re
from .config_loader import load

_D = r"০-৯0-9"
# নিরাপদ অপারেটর শুধু: + × ÷ = ^ (এবং spaced -)। '-' '/' '*' বাদ —
# কারণ ওগুলো তারিখ/ফোন/পথ/রেঞ্জে মিথ্যা-ম্যাচ করে (date/phone স্তর আগে চলে)।
_MATH_OP = "+×÷=^"


def expand_math(text: str) -> str:
    """৩ + ৫ = ৮ → তিন যোগ পাঁচ সমান আট (date/time/phone স্তরের পরে কল করুন)।"""
    math = load("symbols").get("math", {})
    op_class = re.escape(_MATH_OP)
    pat = rf"([{_D}]+)\s*([{op_class}])\s*([{_D}]+)"
    prev = None
    while prev != text:           # চেইন: 1+2+3
        prev = text
        text = re.sub(pat, lambda m: f"{m.group(1)} {math.get(m.group(2), m.group(2))} {m.group(3)}",
                      text, count=1)
    return text


def expand(text: str) -> str:
    sym = load("symbols")
    for s, w in sorted(sym.get("speak", {}).items(), key=lambda kv: -len(kv[0])):
        text = text.replace(s, f" {w} ")
    # অবশিষ্ট গাণিতিক চিহ্ন (অঙ্ক ছাড়া দাঁড়ানো) — % আগেই number_engine এ গেছে
    for s, w in sym.get("math", {}).items():
        if s in ("-", "/", "<", ">"):   # এগুলো বিরাম/পথ হিসেবে নিরীহ
            continue
        text = text.replace(s, f" {w} ")
    for s in sym.get("silent", []):
        text = text.replace(s, " ")
    text = re.sub(r"(?<=[ঀ-৿])-(?=[ঀ-৿])", " ", text)   # শব্দ-মাঝের হাইফেন
    text = re.sub(r"[#*_~|\\/@^°()]", " ", text)
    return re.sub(r"\s{2,}", " ", text).strip()
