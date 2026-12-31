# -*- coding: utf-8 -*-
"""ai_corrector — ঐচ্ছিক AI উচ্চারণ-সংশোধন স্তর।

কোনো LLM হার্ড-ডিপেন্ডেন্সি নেই — একটি callable ইনজেক্ট করুন:
    set_llm(lambda prompt, system: "...")
না দিলে স্তরটি no-op (টেক্সট অপরিবর্তিত)। অর্থ অক্ষুণ্ণ, কেবল উচ্চারণ-বানান।
"""
from __future__ import annotations

_LLM = None

_SYSTEM = (
    "তুমি বাংলা TTS উচ্চারণ-বিশেষজ্ঞ। Microsoft Edge bn-BD ভয়েসের জন্য টেক্সট "
    "পুনর্লিখি — শুধু উচ্চারণ ঠিক করতে (যুক্তাক্ষর, অন্ত্য-অ, শ/স/ষ, সাধু→কথ্য)। "
    "অর্থ/শব্দক্রম অপরিবর্তিত রাখো। ব্যাখ্যা নয়, কেবল সংশোধিত টেক্সট দাও।"
)


def set_llm(fn) -> None:
    """fn(prompt:str, system:str)->str ইনজেক্ট করুন (যেমন Mistral/Gemini)।"""
    global _LLM
    _LLM = fn


def correct(text: str) -> str:
    if _LLM is None or not text.strip():
        return text
    try:
        out = _LLM("নিচের বাংলা টেক্সট উচ্চারণ-বান্ধব করে দাও:\n\n" + text, _SYSTEM)
        out = (out or "").strip()
        return out or text
    except Exception:
        return text
