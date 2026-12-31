# -*- coding: utf-8 -*-
"""bnnum — বাংলা সংখ্যা → কথ্য শব্দ (Bangla number-to-words).

ভারতীয় গণনা-পদ্ধতি: কোটি (10^7), লক্ষ (10^5), হাজার (10^3), শ (10^2)।
পূর্ণসংখ্যা, দশমিক, ঋণাত্মক — সব সমর্থিত।
"""
from __future__ import annotations

# ০–৯৯ এর নাম (কথ্য বাংলাদেশি)
_ONES = [
    "শূন্য","এক","দুই","তিন","চার","পাঁচ","ছয়","সাত","আট","নয়",
    "দশ","এগারো","বারো","তেরো","চৌদ্দ","পনেরো","ষোলো","সতেরো","আঠারো","ঊনিশ",
    "বিশ","একুশ","বাইশ","তেইশ","চব্বিশ","পঁচিশ","ছাব্বিশ","সাতাশ","আটাশ","ঊনত্রিশ",
    "ত্রিশ","একত্রিশ","বত্রিশ","তেত্রিশ","চৌত্রিশ","পঁয়ত্রিশ","ছত্রিশ","সাঁইত্রিশ","আটত্রিশ","ঊনচল্লিশ",
    "চল্লিশ","একচল্লিশ","বিয়াল্লিশ","তেতাল্লিশ","চুয়াল্লিশ","পঁয়তাল্লিশ","ছেচল্লিশ","সাতচল্লিশ","আটচল্লিশ","ঊনপঞ্চাশ",
    "পঞ্চাশ","একান্ন","বায়ান্ন","তিপ্পান্ন","চুয়ান্ন","পঞ্চান্ন","ছাপ্পান্ন","সাতান্ন","আটান্ন","ঊনষাট",
    "ষাট","একষট্টি","বাষট্টি","তেষট্টি","চৌষট্টি","পঁয়ষট্টি","ছেষট্টি","সাতষট্টি","আটষট্টি","ঊনসত্তর",
    "সত্তর","একাত্তর","বাহাত্তর","তিয়াত্তর","চুয়াত্তর","পঁচাত্তর","ছিয়াত্তর","সাতাত্তর","আটাত্তর","ঊনআশি",
    "আশি","একাশি","বিরাশি","তিরাশি","চুরাশি","পঁচাশি","ছিয়াশি","সাতাশি","আটাশি","ঊননব্বই",
    "নব্বই","একানব্বই","বিরানব্বই","তিরানব্বই","চুরানব্বই","পঁচানব্বই","ছিয়ানব্বই","সাতানব্বই","আটানব্বই","নিরানব্বই",
]
_BN_DIGIT = {"০":0,"১":1,"২":2,"৩":3,"৪":4,"৫":5,"৬":6,"৭":7,"৮":8,"৯":9}
_DIGIT_WORD = _ONES[:10]


def _below_thousand(n: int) -> str:
    """0–999 → শব্দ।"""
    out = []
    if n >= 100:
        out.append(_ONES[n // 100] + "শ")
        n %= 100
    if n:
        out.append(_ONES[n])
    return " ".join(out)


def int_to_bn_words(n: int) -> str:
    """পূর্ণসংখ্যা → কথ্য বাংলা শব্দ। যেমন 123 → 'একশ তেইশ', 2026 → 'দুই হাজার ছাব্বিশ'।"""
    if n == 0:
        return _ONES[0]
    neg = n < 0
    n = abs(int(n))
    parts = []
    crore = n // 10**7
    n %= 10**7
    lakh = n // 10**5
    n %= 10**5
    thou = n // 1000
    n %= 1000
    if crore:
        parts.append(int_to_bn_words(crore) + " কোটি")
    if lakh:
        parts.append(_below_thousand(lakh) + " লক্ষ")
    if thou:
        parts.append(_below_thousand(thou) + " হাজার")
    if n:
        parts.append(_below_thousand(n))
    words = " ".join(parts).strip()
    return ("ঋণাত্মক " + words) if neg else words


def _digits_by_digit(s: str) -> str:
    """প্রতিটি অঙ্ক আলাদা করে পড়া (ফোন নম্বর, আইডি ইত্যাদির জন্য)। যেমন '01711' → 'শূন্য এক সাত এক এক'।"""
    out = []
    for ch in s:
        if ch.isdigit():
            out.append(_DIGIT_WORD[int(ch)])
        elif ch in _BN_DIGIT:
            out.append(_DIGIT_WORD[_BN_DIGIT[ch]])
    return " ".join(out)


def normalize_digits(s: str) -> str:
    """বাংলা অঙ্ক → ASCII অঙ্ক (অভ্যন্তরীণ হিসাবের জন্য)।"""
    return "".join(str(_BN_DIGIT[ch]) if ch in _BN_DIGIT else ch for ch in s)


def number_to_words(token: str, by_digit: bool = False) -> str:
    """স্ট্রিং টোকেন (বাংলা/ASCII অঙ্ক, দশমিকসহ) → কথ্য শব্দ।"""
    t = normalize_digits(token).replace(",", "")
    if by_digit:
        return _digits_by_digit(t)
    neg = t.startswith("-")
    t = t.lstrip("-")
    if "." in t:
        whole, frac = t.split(".", 1)
        w = int_to_bn_words(int(whole)) if whole.isdigit() and whole else _ONES[0]
        f = _digits_by_digit(frac)
        res = f"{w} দশমিক {f}"
    else:
        res = int_to_bn_words(int(t)) if t.isdigit() else token
    return ("ঋণাত্মক " + res) if neg else res
