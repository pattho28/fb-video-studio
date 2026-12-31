# -*- coding: utf-8 -*-
"""prosody_engine — ছন্দ/বিরতি/শ্বাস পরিকল্পনা।

Edge free-tts SSML break উপেক্ষা করে — তাই আমরা টেক্সটকে বাক্যাংশে ভাঙি ও
প্রতিটির পরে কত মিলিসেকেন্ড নীরবতা/শ্বাস দিতে হবে তার একটি 'plan' বানাই।
edge_engine এই plan ধরে প্রতিটি অংশ আলাদা রেন্ডার করে আসল নীরবতা জুড়ে দেয়
→ মানুষের মতো শ্বাস + আড্ডার ছন্দ।
"""
from __future__ import annotations
import re, random
from .config_loader import settings

# বাক্যাংশ-শেষ চিহ্ন → বিরতির ধরন
_BOUNDARY = re.compile(r"([।!?…\n]|,|;|:)")


def plan(text: str, emotion: str = "neutral", cfg: dict | None = None) -> list[dict]:
    p = (cfg or settings()).get("prosody", {})
    comma = p.get("comma_ms", 180); danri = p.get("danri_ms", 420)
    ques = p.get("question_ms", 450); excl = p.get("exclaim_ms", 700)
    elli = p.get("ellipsis_ms", 600); para = p.get("paragraph_ms", 900)
    breath_n = p.get("breath_every_n_sentences", 3); breath_ms = p.get("breath_ms", 280)
    jitter = p.get("adda_jitter_ms", 120)
    adda = emotion == "adda"

    segs, buf, sent_count = [], "", 0
    tokens = _BOUNDARY.split(text)
    i = 0
    while i < len(tokens):
        chunk = tokens[i]
        mark = tokens[i + 1] if i + 1 < len(tokens) else ""
        i += 2
        buf += chunk
        if not mark:
            continue
        pause = {",": comma, ";": comma + 60, ":": comma + 40, "।": danri,
                 "?": ques, "!": excl, "…": elli, "\n": para}.get(mark, danri)
        is_sentence = mark in "।!?…\n"
        # চিহ্নটি লেখায় রাখি (Edge স্বরভঙ্গির জন্য) — newline বাদে
        keep = "" if mark == "\n" else mark
        phrase = (buf + keep).strip()
        buf = ""
        if not phrase:
            continue
        breath = False
        if is_sentence:
            sent_count += 1
            if breath_n and sent_count % breath_n == 0:
                breath = True
        if adda and jitter:               # আড্ডার অসম ছন্দ
            pause += random.randint(-jitter, jitter)
            pause = max(80, pause)
        segs.append({"text": phrase, "pause_ms": int(pause), "breath": breath})
    tail = buf.strip()
    if tail:
        segs.append({"text": tail, "pause_ms": danri, "breath": False})
    return segs


def to_marked_text(segments: list[dict]) -> str:
    """ডিবাগ/প্রিভিউ: [pause] মার্কারসহ একক স্ট্রিং।"""
    out = []
    for s in segments:
        out.append(s["text"])
        if s["breath"]:
            out.append("⟨breath⟩")
        out.append(f"⟨{s['pause_ms']}ms⟩")
    return " ".join(out)
