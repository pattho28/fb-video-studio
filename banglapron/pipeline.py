# -*- coding: utf-8 -*-
"""pipeline — সব স্তর একত্রে চালায়।

স্তরের ক্রম গুরুত্বপূর্ণ:
  normalize → math → date → time → currency → numbers → abbreviations
  → symbols → english → spoken → dictionary → conjuncts → phonology
  → context → user-dict → (AI) → prosody-plan/ssml

ব্যবহার:
    from banglapron import process, process_plain
    plain = process_plain("১২৩ টাকা")             # শুধু উচ্চারণ-বান্ধব টেক্সট
    res   = process("...", emotion="adda")          # text + segments + ssml
"""
from __future__ import annotations
from dataclasses import dataclass, field

from . import (normalizer, number_engine, date_engine, time_engine,
               abbreviation_engine, symbol_engine, english_engine,
               pronunciation_dictionary, conjunct_engine, phonology_engine,
               context_engine, prosody_engine, ssml_engine, ai_corrector)
from .config_loader import settings, load


@dataclass
class Result:
    text: str                       # উচ্চারণ-বান্ধব প্লেইন টেক্সট
    segments: list = field(default_factory=list)   # প্রসোডি-প্ল্যান (edge stitching)
    ssml: str = ""                  # Azure/ভবিষ্যৎ ইঞ্জিনের জন্য


def _apply_spoken(text: str) -> str:
    spoken = load("pronunciation_dict").get("spoken", {})
    import re
    for k, v in sorted(spoken.items(), key=lambda kv: -len(kv[0])):
        if k.startswith("_"):
            continue
        text = re.sub(r"(?<![ঀ-৿])" + re.escape(k) + r"(?![ঀ-৿])", v, text)
    return text


def _apply_dialect(text: str, dialect: str) -> str:
    import re
    overrides = load("dialects").get(dialect, {})
    for k, v in sorted(overrides.items(), key=lambda kv: -len(kv[0])):
        if k.startswith("_"):
            continue
        text = re.sub(r"(?<![ঀ-৿])" + re.escape(k) + r"(?![ঀ-৿])", v, text)
    return text


def normalize_text(text: str, cfg: dict | None = None) -> str:
    """শুধু ভাষাগত স্তর (প্রসোডি ছাড়া) → উচ্চারণ-বান্ধব টেক্সট।"""
    cfg = cfg or settings()
    pl = cfg.get("pipeline", {})
    t = text or ""
    if pl.get("unicode_normalize", True):
        t = normalizer.normalize(t, remove_emoji=pl.get("remove_emoji", False))
    # তারিখ → সময় → ফোন আগে (নইলে গণিত-স্তর / আর - কে দখল করে ফেলে)
    if pl.get("expand_dates", True):
        t = date_engine.expand(t)
    if pl.get("expand_times", True):
        t = time_engine.expand(t)
    if pl.get("expand_numbers", True):
        t = number_engine.expand_phones(t)
    if pl.get("expand_math", True):
        t = symbol_engine.expand_math(t)
    if pl.get("expand_currency", True):
        t = number_engine.expand_currency(t)
    if pl.get("expand_numbers", True):
        t = number_engine.expand(t)
    if pl.get("expand_abbreviations", True):
        t = abbreviation_engine.expand(t)
    if pl.get("expand_symbols", True):
        t = symbol_engine.expand(t)
    if pl.get("handle_english", True):
        t = english_engine.convert(t, cfg.get("english_mode"))
    if pl.get("apply_spoken", True):
        t = _apply_spoken(t)
    if pl.get("apply_dictionary", True):
        t = pronunciation_dictionary.apply(t)
    if pl.get("apply_conjuncts", True):
        t = conjunct_engine.apply(t)
    if pl.get("apply_phonology", True):
        t = phonology_engine.apply(t)
    if pl.get("apply_context", True):
        t = context_engine.apply(t)
    t = _apply_dialect(t, cfg.get("dialect", "standard-bd"))
    if pl.get("ai_correct", False):
        t = ai_corrector.correct(t)
    import re
    return re.sub(r"\s{2,}", " ", t).strip()


def process_plain(text: str, cfg: dict | None = None) -> str:
    return normalize_text(text, cfg)


def process(text: str, emotion: str = "neutral", voice: str = "bn-BD-NabanitaNeural",
            cfg: dict | None = None) -> Result:
    cfg = cfg or settings()
    plain = normalize_text(text, cfg)
    segs = prosody_engine.plan(plain, emotion=emotion, cfg=cfg)
    ssml = ssml_engine.build(segs, voice=voice, emotion=emotion, cfg=cfg)
    return Result(text=plain, segments=segs, ssml=ssml)
