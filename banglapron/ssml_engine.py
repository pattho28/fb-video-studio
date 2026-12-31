# -*- coding: utf-8 -*-
"""ssml_engine — প্রসোডি-প্ল্যান → SSML।

সততার নোট: মাইক্রোসফটের **ফ্রি edge-tts** কাস্টম SSML (break/emphasis/
amazon:breath) উপেক্ষা করে — সেখানে edge_engine অডিও-স্টিচিং পথ নেয়।
এই SSML **Azure Speech SDK (পেইড)** ও ভবিষ্যতের ইঞ্জিনে কাজ করে, এবং
ডিবাগ/ইন্টারঅপের জন্য উপযোগী।
"""
from __future__ import annotations
from xml.sax.saxutils import escape
from .config_loader import settings


def build(segments: list[dict], voice: str = "bn-BD-NabanitaNeural",
          emotion: str = "neutral", cfg: dict | None = None) -> str:
    cfg = cfg or settings()
    emo = cfg.get("emotions", {}).get(emotion, {"rate": "+0%", "pitch": "+0Hz"})
    parts = [
        '<speak version="1.0" xmlns="http://www.w3.org/2001/10/synthesis" '
        'xmlns:mstts="https://www.w3.org/2001/mstts" xml:lang="bn-BD">',
        f'<voice name="{voice}">',
        f'<prosody rate="{emo["rate"]}" pitch="{emo["pitch"]}">',
    ]
    for s in segments:
        if s.get("breath"):
            parts.append('<mstts:express-as style="default"><break time="120ms"/></mstts:express-as>')
        parts.append(escape(s["text"]))
        parts.append(f'<break time="{s["pause_ms"]}ms"/>')
    parts += ["</prosody>", "</voice>", "</speak>"]
    return "".join(parts)
