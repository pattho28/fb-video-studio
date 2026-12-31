# -*- coding: utf-8 -*-
"""surgen — কম্প্যাক্ট সুর-ইঞ্জিন (সুর-স্টুডিওর numpy পদ্ধতিতে)।

টপিক-মুড → রাগ/স্কেল → প্যাড + আর্পেজিও + ড্রোন + নরম বিট → mp3 ব্যাকগ্রাউন্ড।
cross-app কল নয় — adda নিজেই অটো মিউজিক বানায় ("সব অটো")।
"""
from __future__ import annotations
import os, subprocess, tempfile, wave, struct
from pathlib import Path
import numpy as np

SR = 22050
TMP = Path(tempfile.gettempdir()) / "adda"; TMP.mkdir(exist_ok=True)

# মুড → (সেমিটোন স্কেল, টনিক Hz, bpm)
MOODS = {
    "calm":     ([0, 2, 4, 7, 9], 220.0, 64),       # ভূপালী-ধাঁচ শান্ত
    "sad":      ([0, 1, 3, 5, 7, 8, 10], 196.0, 60), # ভৈরবী করুণ
    "happy":    ([0, 2, 4, 5, 7, 9, 11], 246.94, 88),# মেজর প্রাণবন্ত
    "epic":     ([0, 2, 3, 5, 7, 8, 11], 174.61, 80),# মাইনর গম্ভীর
    "mystery":  ([0, 3, 5, 8, 10], 207.65, 70),      # মালকোষ রহস্য
    "folk":     ([0, 2, 3, 5, 7, 9, 10], 220.0, 92), # কাফি লোকজ
}

def _t(d): return np.arange(int(SR * d)) / SR

def _pad(freq, dur, vel=0.5):
    t = _t(dur); x = np.zeros_like(t)
    for k, a in [(1, 1), (2, .5), (3, .25), (5, .12)]:
        x += a * np.sin(2 * np.pi * freq * k * t)
    env = (1 - np.exp(-t * 6)) * np.exp(-t * 0.6)
    return vel * x * env * 0.25

def _pluck(freq, dur, vel=0.6):
    n = int(SR * dur); p = max(2, int(SR / freq))
    buf = np.random.RandomState(int(freq) % 9999).uniform(-1, 1, p); out = np.zeros(n)
    for i in range(n):
        out[i] = buf[i % p]; buf[i % p] = 0.5 * (buf[i % p] + buf[(i + 1) % p]) * 0.995
    return vel * out * np.exp(-_t(dur) * 2.0)

def _drone(freq, dur, vel=0.3):
    t = _t(dur)
    x = np.sin(2 * np.pi * freq * t) + 0.4 * np.sin(2 * np.pi * freq * 1.5 * t)
    return vel * x * 0.18

def _soft_kick(dur, vel=0.5):
    t = _t(dur); f = 110 * np.exp(-t * 18)
    return vel * np.sin(2 * np.pi * f * t) * np.exp(-t * 8) * 0.5

def generate(mood="calm", seconds=30, seed=7):
    rng = np.random.RandomState(seed)
    scale, tonic, bpm = MOODS.get(mood, MOODS["calm"])
    beat = 60.0 / bpm
    total = int(SR * seconds)
    out = np.zeros(total + 4 * SR)

    def add(s, seg):  # নিরাপদ যোগ (বাফার-সীমা ছাড়ালে কেটে নেয়)
        e = min(len(out), s + len(seg))
        if e > s: out[s:e] += seg[:e - s]

    def freq(deg, octave=0):
        semi = scale[deg % len(scale)] + 12 * (octave + deg // len(scale))
        return tonic * (2 ** (semi / 12.0))

    # ড্রোন (পুরো জুড়ে)
    add(0, _drone(tonic, seconds + 0.5))
    # প্যাড কর্ড — প্রতি ৪ বিটে
    pos = 0.0; chord_degs = [0, 2, 4]
    while pos < seconds:
        root = rng.randint(0, len(scale))
        for d in chord_degs:
            add(int(pos * SR), _pad(freq(root + d, 0), beat * 4, 0.5))
        pos += beat * 4
    # আর্পেজিও মেলোডি
    pos = 0.0
    while pos < seconds:
        deg = rng.choice(len(scale)); oc = rng.choice([1, 1, 2])
        add(int(pos * SR), _pluck(freq(deg, oc), beat * rng.choice([1, 1, 2]) * 0.95, 0.5))
        pos += beat
    # নরম বিট (happy/folk/epic এ)
    if mood in ("happy", "folk", "epic"):
        pos = 0.0
        while pos < seconds:
            add(int(pos * SR), _soft_kick(beat * 0.5, 0.4))
            pos += beat
    out = out[:total]
    # নরমালাইজ + হালকা স্যাচুরেশন + ফেড
    mx = np.max(np.abs(out)) or 1.0
    out = np.tanh(out / mx * 1.2) * 0.85
    fade = int(SR * 1.5)
    out[:fade] *= np.linspace(0, 1, fade)
    out[-fade:] *= np.linspace(1, 0, fade)
    return _to_mp3(out, seed)

def _to_mp3(sig, seed):
    wav = TMP / f"mus{seed}.wav"; mp3 = TMP / f"mus{seed}.mp3"
    data = (np.clip(sig, -1, 1) * 32767).astype("<i2")
    with wave.open(str(wav), "w") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes(data.tobytes())
    subprocess.run(["ffmpeg", "-y", "-i", str(wav), "-af", "loudnorm=I=-18:TP=-2",
                    "-c:a", "libmp3lame", "-q:a", "5", str(mp3)], capture_output=True)
    try:
        b = mp3.read_bytes(); wav.unlink(); return b
    except Exception:
        return None

# আবেগ/টপিক → মুড
EMO_TO_MOOD = {"📖 গল্প": "calm", "🔥 অনুপ্রেরণা": "epic", "😲 চমক": "mystery",
               "🕊️ শান্ত": "calm", "🎬 ডকুমেন্টারি": "epic", "💬 আড্ডা": "folk"}

def mood_for(emotion, mode_hint="calm"):
    return EMO_TO_MOOD.get(emotion, mode_hint)
