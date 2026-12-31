#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ফেসবুক ভিডিও স্টুডিও — পাঠ্য'র বারান্দা
টপিক → AI স্ক্রিপ্ট → কপিরাইট-ফ্রি ছবি (বা আপলোড মার্জ) → নেটিভ বাংলা ভয়েস
(banglapron) → সিংক-ক্যাপশনসহ ফেসবুক রিলস/স্কয়ার ভিডিও। ইউনিক, কপিরাইট-মুক্ত।"""
import os, io, re, json, asyncio, subprocess, tempfile, time
from pathlib import Path
import requests
import streamlit as st
from PIL import Image, ImageDraw, ImageFilter, ImageFont

import banglapron as _BP
import surgen

TMP = Path(tempfile.gettempdir()) / "fbvid"; TMP.mkdir(exist_ok=True)
FONTS = Path(__file__).parent / "fonts"
F_REG = str(FONTS / "NotoSansBengali-Regular.ttf")
F_BOLD = str(FONTS / "NotoSansBengali-Bold.ttf")
DATA_REPO = os.environ.get("PROJECT_DATA_REPO", "Nazmulmondoldu/kobita-projects")
LOGO = "পাঠ্য'র বারান্দা"

# ════════════ LLM — মাল্টি-ইঞ্জিন (ছোট, fb-content-studio থেকে) ════════════
def _oai(base, key, model, system, prompt, temp, mt):
    r = requests.post(base + "/chat/completions",
        headers={"Authorization": "Bearer " + key, "Content-Type": "application/json"},
        json={"model": model, "messages": ([{"role": "system", "content": system}] if system else [])
              + [{"role": "user", "content": prompt}], "temperature": temp, "max_tokens": mt},
        timeout=180)
    if r.status_code == 200:
        return r.json()["choices"][0]["message"]["content"]
    raise RuntimeError(f"{r.status_code} {r.text[:80]}")

OR_MODELS = ["openai/gpt-oss-120b:free", "openai/gpt-oss-20b:free",
             "qwen/qwen3-next-80b-a3b-instruct:free", "meta-llama/llama-3.3-70b-instruct:free"]

def _eng_mistral(sys, p, t, mt):
    k = os.environ.get("MISTRAL_API_KEY", "").strip()
    if not k: raise RuntimeError("no mistral")
    return _oai("https://api.mistral.ai/v1", k, os.environ.get("MISTRAL_MODEL", "mistral-large-latest"), sys, p, t, mt), "Mistral"
def _eng_openrouter(sys, p, t, mt):
    keys = [os.environ.get(k, "").strip() for k in ("OPENROUTER_API_KEY", "OPENROUTER_API_KEY1", "OPENROUTER_API_KEY2")]
    keys = [k for k in keys if k]
    if not keys: raise RuntimeError("no openrouter")
    want = os.environ.get("OPENROUTER_MODEL", "").strip() or OR_MODELS[0]
    models = [want] + [m for m in OR_MODELS if m != want]
    last = "or fail"
    for m in models:
        for key in keys:
            try:
                return _oai("https://openrouter.ai/api/v1", key, m, sys, p, t, mt), "OpenRouter·" + m.split("/")[-1]
            except Exception as e:
                last = str(e)[:80]
    raise RuntimeError(last)
def _eng_gemini(sys, p, t, mt):
    for k in ["GEMINI_API_KEY", "GEMINI_API_KEY_1", "GEMINI_API_KEY_2", "GEMINI_API_KEY_3", "GEMINI_API_KEY_4", "GEMINI_API_KEY_5"]:
        key = os.environ.get(k, "").strip()
        if not key: continue
        try:
            import google.genai as genai
            cl = genai.Client(api_key=key)
            cfg = {"temperature": t, "max_output_tokens": mt + 3000}  # thinking-হেডরুম (খালি উত্তর বাগ ফিক্স)
            if sys: cfg["system_instruction"] = sys
            r = cl.models.generate_content(model=os.environ.get("GEMINI_MODEL", "gemini-2.5-flash"),
                contents=p, config=genai.types.GenerateContentConfig(**cfg))
            if r.text: return r.text, "Gemini"
        except Exception as e:
            if any(x in str(e) for x in ["429", "quota", "RESOURCE", "INVALID", "SUSPEND", "PERMISSION"]): continue
            break
    raise RuntimeError("gemini fail")
def _eng_groq(sys, p, t, mt):
    k = os.environ.get("GROQ_API_KEY", "").strip()
    if not k: raise RuntimeError("no groq")
    return _oai("https://api.groq.com/openai/v1", k, os.environ.get("GROQ_MODEL", "llama-3.3-70b-versatile"), sys, p, t, min(mt, 7000)), "Groq"

ENGINE_FN = {"⭐ Mistral": _eng_mistral, "🌐 OpenRouter": _eng_openrouter,
             "✨ Gemini": _eng_gemini, "⚡ Groq": _eng_groq}
ENGINES = list(ENGINE_FN.keys()) + ["🔄 অটো"]
_AUTO = [_eng_mistral, _eng_openrouter, _eng_gemini, _eng_groq]

def llm(prompt, system=None, temp=0.9, engine="⭐ Mistral", mt=1500):
    order = [ENGINE_FN[engine]] + [f for f in _AUTO if f is not ENGINE_FN.get(engine)] if engine in ENGINE_FN else _AUTO
    for fn in order:
        try:
            txt, name = fn(system, prompt, temp, mt)
            if txt and txt.strip(): return txt.strip(), name
        except Exception: continue
    return "", "—"

SCRIPT_SYS = """তুমি বাংলা ভাইরাল ফেসবুক ভিডিওর মাস্টার স্ক্রিপ্ট-লেখক। ন্যারেশন এমন হবে যেন একজন মানুষ গল্প বলছে।
নিয়ম: ১) প্রথম বাক্যেই স্ক্রল থামানো হুক (চমকপ্রদ তথ্য/দৃশ্য/প্রশ্ন)। ২) ছোট ছোট বাক্য, একটার পর একটা টেনে নিয়ে যাবে।
৩) ভিউ ধরে রাখার রিদম — মাঝে মাঝে কৌতূহল জাগাও ("কিন্তু এরপরেই...")। ৪) শেষে ভাবানো প্রশ্ন + "কমেন্টে জানাও"।
কঠোর নিষেধ: বুলেট, **বোল্ড**, শিরোনাম, "চলুন/আজ জানব", ইমোজি। শুধু প্রবাহমান কথ্য বাংলা ন্যারেশন।"""

def write_script(topic, words_n, engine, dialect="standard-bd"):
    reg = DIALECT_PROMPT.get(dialect, "")
    p = (f"টপিক: {topic}\nএই টপিকে {words_n} শব্দের ফেসবুক ভিডিও ন্যারেশন লেখো — "
         f"প্রথম বাক্যে হুক, গল্পের মতো প্রবাহ, ভিউ-রিটেনশন, শেষে প্রশ্ন। শুধু ন্যারেশন টেক্সট।"
         + (f"\n★ আঞ্চলিক: {reg}" if reg else ""))
    sysm = SCRIPT_SYS + (" " + reg if reg else "")
    txt, name = llm(p, sysm, 0.92, engine, mt=max(700, int(words_n * 4) + 300))
    txt = re.sub(r'\*\*([^*]+)\*\*', r'\1', txt)
    txt = re.sub(r'^\s*[-•*#]\s*', '', txt, flags=re.M)
    return txt.strip(), name

def cf_transcribe(audio_bytes):
    import base64
    tok = os.environ.get("CF_API_TOKEN", "").strip(); acc = os.environ.get("CF_ACCOUNT_ID", "").strip()
    if not (tok and acc): return ""
    try:
        r = requests.post(f"https://api.cloudflare.com/client/v4/accounts/{acc}/ai/run/@cf/openai/whisper-large-v3-turbo",
            headers={"Authorization": "Bearer " + tok, "Content-Type": "application/json"},
            json={"audio": base64.b64encode(audio_bytes).decode()}, timeout=150)
        if r.status_code == 200: return r.json().get("result", {}).get("text", "")
    except Exception: pass
    return ""
def to_bangla(text, engine="🔄 অটো"):
    if not (text or "").strip(): return ""
    r, _ = llm("নিচের অটো-ট্রান্সক্রিপ্ট ভুল লিপি/বানানে থাকতে পারে। অর্থ ঠিক রেখে পরিষ্কার শুদ্ধ বাংলায় লেখো (শুধু লেখাটি):\n\n" + text[:4500],
               None, 0.3, engine, 1500)
    return (r or text).strip()

def img_keywords(topic, engine):
    r, _ = llm(f"টপিক: {topic}\nকপিরাইট-ফ্রি স্টক ফটো খোঁজার জন্য ৪টি ইংরেজি কীওয়ার্ড-ফ্রেজ দাও "
               f"(কমা দিয়ে, শুধু ইংরেজি, ২-৩ শব্দ করে)।", temp=0.7, engine=engine, mt=120)
    ks = [re.sub(r'[^a-zA-Z ]', '', x).strip() for x in (r or "").replace("\n", ",").split(",")]
    ks = [k for k in ks if k]
    return ks[:4] or ["cinematic background", "nature mood", "abstract concept", "dramatic sky"]

# ── AI ছবি (Pollinations FLUX — ফ্রি, key নেই; কন্টেন্ট-অনুযায়ী রিল-ব্যাকগ্রাউন্ড) ──
AI_BG_STYLES = {
    "🤖 AI সিনেম্যাটিক": "cinematic photography, dramatic lighting, highly detailed, atmospheric",
    "🤖 AI কার্টুন": "cartoon illustration, vibrant, clean lines, digital art",
    "🤖 AI ওয়াটারকালার": "soft watercolor painting, artistic, gentle tones",
    "🤖 AI রেট্রো/নস্টালজিক": "vintage retro illustration, nostalgic 1990s, warm faded tones, grain",
}
def ai_img_prompt(topic, engine):
    r, _ = llm(f"Bengali topic: {topic}\nWrite ONE vivid English image prompt — a single concrete visual scene (~18 words) matching this for a vertical video background. Only the prompt.",
               temp=0.7, engine=engine, mt=80)
    p = re.sub(r'[\"“”\n]', ' ', (r or topic)); return re.sub(r'\s+', ' ', p).strip()[:280] or topic
def gen_ai_image(eng_prompt, suffix, w, h, seed=None):
    import urllib.parse, random
    full = (eng_prompt + ", " + suffix).strip(", ")
    sd = seed if seed is not None else random.randint(1, 999999)
    url = ("https://image.pollinations.ai/prompt/" + urllib.parse.quote(full)
           + f"?width={w}&height={h}&nologo=true&model=flux&seed={sd}")
    try:
        r = requests.get(url, timeout=120)
        if r.status_code == 200:
            return Image.open(io.BytesIO(r.content)).convert("RGB")
    except Exception: pass
    return None

# ════════════ banglapron clean + session pron override ════════════
def _apply_session_pron(text):
    for w, rep in sorted((st.session_state.get("pron_map") or {}).items(), key=lambda kv: -len(kv[0])):
        text = re.sub(r'(?<![ঀ-৿])' + re.escape(w) + r'(?![ঀ-৿])', rep, text)
    return text

def tts_clean(text, dialect="standard-bd"):
    try:
        cfg = dict(_BP.settings()); cfg["dialect"] = dialect
        t = re.sub(r'\n+', '। ', (text or "").replace("\r", ""))
        t = _BP.process_plain(t, cfg)
        t = _apply_session_pron(t)
        return re.sub(r'\s{2,}', ' ', re.sub(r'।\s*।', '।', t)).strip()
    except Exception:
        return _apply_session_pron(text or "")

def say_word(word, persona, dialect="standard-bd"):
    v, r, p = persona; o = TMP / "wordtest.mp3"
    return o.read_bytes() if edge_say(tts_clean(word, dialect), v, r, p, o) else None

# ════════════ Edge ভয়েস ════════════
# ১০ ভয়েস persona (৪টি Edge বাংলা কণ্ঠ × rate/pitch ভিন্নতা)
PERSONAS = {
    "🧔 রাহুল — গভীর পুরুষ": ("bn-BD-PradeepNeural", -6, -8),
    "⚡ আরিফ — তরুণ চটপটে": ("bn-BD-PradeepNeural", 14, 7),
    "👴 দাদু — বয়স্ক ধীর": ("bn-BD-PradeepNeural", -16, -14),
    "📻 কবির — সংবাদ পাঠক": ("bn-BD-PradeepNeural", 3, -2),
    "🇮🇳 অর্ণব — ভারতীয় পুরুষ": ("bn-IN-BashkarNeural", 0, 0),
    "👩 মীরা — প্রাণবন্ত নারী": ("bn-BD-NabanitaNeural", 8, 12),
    "🌸 নদী — কোমল নারী": ("bn-BD-NabanitaNeural", -6, 3),
    "👧 পরী — ছোট্ট কণ্ঠ": ("bn-BD-NabanitaNeural", 10, 32),
    "📰 তিশা — সংবাদ পাঠিকা": ("bn-BD-NabanitaNeural", 4, 2),
    "🇮🇳 রিয়া — ভারতীয় নারী": ("bn-IN-TanishaaNeural", 2, 4),
}
EMO = {"📖 গল্প": (0, 0), "🔥 অনুপ্রেরণা": (4, 4), "😲 চমক": (3, 6),
       "🕊️ শান্ত": (-8, -4), "🎬 ডকুমেন্টারি": (-2, -2), "💬 আড্ডা": (6, 5)}
DIALECT_PROMPT = {
    "standard-bd": "",
    "dhaka": "পুরো লেখাটা ঢাকাইয়া কুট্টি মুখের ভাষায় লেখো (কর্‌তাছি, খাইতাছি, হ, মিয়া)।",
    "sylhet": "পুরো লেখাটা সিলেটি আঞ্চলিক মুখের ভাষায় লেখো (কিতা, বালা আছি নি, অখন, বাত)।",
    "chittagong": "পুরো লেখাটা চাটগাঁইয়া মুখের ভাষায় লেখো (কিল্লাই, অঁই, গরির, নঅ)।",
    "rangpur": "পুরো লেখাটা রংপুরি/উত্তরবঙ্গের মুখের ভাষায় লেখো (বাহে, কাই, হামার, করবার নাগছে)।",
    "rajshahi": "পুরো লেখাটা রাজশাহী আঞ্চলিক টানে লেখো (করিচ্চি)।",
    "noakhali": "পুরো লেখাটা নোয়াখালী আঞ্চলিক মুখের ভাষায় লেখো (কিল্লাই, হেতে, গরি, বাত)।",
}

def edge_say(text, voice, rate, pitch, out):
    import edge_tts
    async def _g():
        c = edge_tts.Communicate(text, voice, rate=f"{rate:+d}%", pitch=f"{pitch:+d}Hz")
        b = b""
        async for ch in c.stream():
            if ch["type"] == "audio": b += ch["data"]
        return b
    loop = asyncio.new_event_loop()
    try: data = loop.run_until_complete(_g())
    finally: loop.close()
    if not data: return False
    out.write_bytes(data); return out.stat().st_size > 400

# ✨ Gemini TTS — ৪টি কি রোটেট করে চালায় (একটা শেষ হলে পরেরটা)
GEMINI_TTS_MODEL = os.environ.get("GEMINI_TTS_MODEL", "gemini-2.5-flash-preview-tts")
GEMINI_TTS_VOICES = {
    "✨ Gemini — Charon (গম্ভীর পুরুষ)": "Charon",
    "✨ Gemini — Puck (প্রাণবন্ত পুরুষ)": "Puck",
    "✨ Gemini — Kore (স্পষ্ট নারী)": "Kore",
    "✨ Gemini — Aoede (কোমল নারী)": "Aoede",
    "✨ Gemini — Leda (তরুণ নারী)": "Leda",
}
def _pcm_to_wav(pcm, rate=24000):
    import wave
    b = io.BytesIO()
    with wave.open(b, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(rate); w.writeframes(pcm)
    return b.getvalue()
def gemini_say(text, gvoice, out, style="স্বাভাবিক উষ্ণ কণ্ঠে, গল্প বলার ভঙ্গিতে"):
    if not (text or "").strip(): return False
    keys = [os.environ.get(k, "").strip() for k in
            ["GEMINI_API_KEY", "GEMINI_API_KEY_1", "GEMINI_API_KEY_2", "GEMINI_API_KEY_3", "GEMINI_API_KEY_4", "GEMINI_API_KEY_5"]]
    keys = [k for k in keys if k]
    for key in keys:
        try:
            import google.genai as genai
            cl = genai.Client(api_key=key)
            cfg = genai.types.GenerateContentConfig(
                temperature=0.6, response_modalities=["AUDIO"],
                speech_config=genai.types.SpeechConfig(
                    voice_config=genai.types.VoiceConfig(
                        prebuilt_voice_config=genai.types.PrebuiltVoiceConfig(voice_name=gvoice))))
            r = cl.models.generate_content(
                model=GEMINI_TTS_MODEL,
                contents=f"{style}, নিচের বাংলা লেখাটি পড়ো:\n{text}", config=cfg)
            part = r.candidates[0].content.parts[0]
            data = part.inline_data.data; mime = (part.inline_data.mime_type or "")
            rate = 24000
            for seg in mime.split(";"):
                if "rate=" in seg:
                    try: rate = int(seg.split("=")[1])
                    except Exception: pass
            wav = data if "wav" in mime.lower() else _pcm_to_wav(data, rate)
            wv = TMP / "gtts.wav"; wv.write_bytes(wav)
            subprocess.run(["ffmpeg", "-y", "-i", str(wv), "-c:a", "libmp3lame", "-q:a", "4", str(out)], capture_output=True)
            if out.exists() and out.stat().st_size > 500: return True
        except Exception as e:
            if any(x in str(e) for x in ["429", "quota", "RESOURCE", "exhausted", "INVALID", "PERMISSION", "SUSPEND"]):
                continue
            continue
    return False

# 🎤 একাধিক অডিও আপলোড → ক্রমানুসারে জোড়া (অটো-সিংক: একটানা একটা ভয়েস-ট্র্যাক)
def merge_audios(byte_list, gap=0.3):
    byte_list = [b for b in (byte_list or []) if b]
    if not byte_list: return None
    if len(byte_list) == 1: return byte_list[0]
    parts = []
    for i, b in enumerate(byte_list):
        ip = TMP / f"vmrg_in{i}"; ip.write_bytes(b)
        op = TMP / f"vmrg{i}.mp3"
        subprocess.run(["ffmpeg", "-y", "-i", str(ip), "-ar", "44100", "-ac", "2",
                        "-c:a", "libmp3lame", "-q:a", "4", str(op)], capture_output=True)
        if op.exists() and op.stat().st_size > 300:
            parts.append(op)
            if i < len(byte_list) - 1 and gap > 0:
                sp = TMP / f"vmrgsil{i}.mp3"; mksil(sp, gap); parts.append(sp)
    if not parts: return None
    lst = TMP / "vmrg_list.txt"; lst.write_text("".join(f"file '{p}'\n" for p in parts), encoding="utf-8")
    out = TMP / "vmrg_out.mp3"
    subprocess.run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(lst),
                    "-c:a", "libmp3lame", "-q:a", "4", str(out)], capture_output=True)
    return out.read_bytes() if (out.exists() and out.stat().st_size > 300) else None

def adur(p):
    try:
        r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                            "-of", "default=noprint_wrappers=1:nokey=1", str(p)], capture_output=True, text=True)
        return float(r.stdout.strip())
    except Exception: return 0.0

def mksil(p, sec):
    subprocess.run(["ffmpeg", "-y", "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo",
                    "-t", f"{sec:.2f}", "-q:a", "9", str(p)], capture_output=True)

# ════════════ ছবি ════════════
def _dl(url):
    try:
        r = requests.get(url, timeout=20)
        if r.status_code == 200:
            return Image.open(io.BytesIO(r.content)).convert("RGB")
    except Exception: pass
    return None

def fetch_images(keyword, n=4, vertical=True):
    pex = os.environ.get("PEXELS_API_KEY", "").strip()
    pix = os.environ.get("PIXABAY_API_KEY", "").strip()
    uns = os.environ.get("UNSPLASH_ACCESS_KEY", "").strip()
    ori = "portrait" if vertical else "landscape"
    out = []
    if pex:
        try:
            r = requests.get(f"https://api.pexels.com/v1/search?query={keyword}&per_page={n}&orientation={ori}",
                             headers={"Authorization": pex}, timeout=20)
            for p in r.json().get("photos", []):
                im = _dl(p["src"]["large"]);  out.append(im) if im else None
            if out: return out[:n]
        except Exception: pass
    if pix:
        try:
            r = requests.get(f"https://pixabay.com/api/?key={pix}&q={keyword.replace(' ', '+')}&image_type=photo&per_page={max(3, n)}", timeout=20)
            for h in r.json().get("hits", [])[:n]:
                im = _dl(h.get("largeImageURL") or h.get("webformatURL")); out.append(im) if im else None
            if out: return out[:n]
        except Exception: pass
    if uns:
        try:
            r = requests.get(f"https://api.unsplash.com/search/photos?query={keyword}&per_page={n}&orientation={ori}",
                             headers={"Authorization": f"Client-ID {uns}"}, timeout=20)
            for p in r.json().get("results", []):
                im = _dl(p["urls"]["regular"]); out.append(im) if im else None
        except Exception: pass
    return out[:n]

# ════════════ ফ্রেম রেন্ডার ════════════
def _fnt(path, sz):
    try: return ImageFont.truetype(path, sz)
    except Exception: return ImageFont.load_default()

def _fit_cover(img, W, H):
    iw, ih = img.size; s = max(W / iw, H / ih)
    img = img.resize((int(iw * s) + 1, int(ih * s) + 1))
    iw, ih = img.size
    return img.crop(((iw - W) // 2, (ih - H) // 2, (iw - W) // 2 + W, (ih - H) // 2 + H))

def _wrap(draw, text, font, maxw):
    words = text.split(); lines = []; cur = ""
    for w in words:
        t = (cur + " " + w).strip()
        if draw.textlength(t, font=font) <= maxw or not cur: cur = t
        else: lines.append(cur); cur = w
    if cur: lines.append(cur)
    return lines

_LOGO_PATH = Path(__file__).parent / "logo.png"
_LOGO_IMG = None
def _logo_pill(canvas, W, H):
    """উপরের-ডানে ছবি-লোগো; ছবি না থাকলে টেক্সট-পিল fallback।"""
    global _LOGO_IMG
    if _LOGO_IMG is None and _LOGO_PATH.exists():
        try: _LOGO_IMG = Image.open(_LOGO_PATH).convert("RGBA")
        except Exception: _LOGO_IMG = False
    if _LOGO_IMG:
        lw = int(W * 0.20); lh = int(lw * _LOGO_IMG.height / _LOGO_IMG.width)
        logo = _LOGO_IMG.resize((lw, lh), Image.LANCZOS)
        canvas.alpha_composite(logo, (W - lw - int(W * 0.03), int(H * 0.02)))
        return
    d = ImageDraw.Draw(canvas, "RGBA")
    f = _fnt(F_BOLD, max(24, W // 38))
    tw = d.textlength(LOGO, font=f); pad = W // 60
    x2, y1 = W - int(W * 0.03), int(H * 0.025)
    x1 = x2 - int(tw) - 2 * pad; y2 = y1 + f.size + int(pad * 1.3)
    d.rounded_rectangle([x1, y1, x2, y2], radius=(y2 - y1) // 2, fill=(13, 17, 23, 200), outline=(88, 166, 255, 230), width=2)
    d.text((x1 + pad, y1 + pad * 0.55), LOGO, font=f, fill=(230, 240, 255, 255))

def render_frame(bg, caption, size, big_title=None, sub=None, hi=-1):
    W, H = size
    if bg is not None:
        canvas = _fit_cover(bg, W, H).convert("RGBA")
        ov = Image.new("RGBA", (W, H), (8, 10, 18, 150)); canvas.alpha_composite(ov)
    else:
        canvas = Image.new("RGBA", (W, H), (10, 14, 24, 255))
    d = ImageDraw.Draw(canvas, "RGBA")
    m = int(W * 0.07)
    if big_title:  # হুক/আউটরো কার্ড — কেন্দ্রে বড় লেখা
        f = _fnt(F_BOLD, max(46, W // 13))
        lines = _wrap(d, big_title, f, W - 2 * m)
        lh = int(f.size * 1.3); ty = H // 2 - len(lines) * lh // 2
        for ln in lines:
            tw = d.textlength(ln, font=f)
            d.text(((W - tw) // 2 + 2, ty + 2), ln, font=f, fill=(0, 0, 0, 180))
            d.text(((W - tw) // 2, ty), ln, font=f, fill=(255, 255, 255, 255)); ty += lh
        if sub:
            sf = _fnt(F_REG, max(28, W // 26))
            for ln in _wrap(d, sub, sf, W - 2 * m):
                tw = d.textlength(ln, font=sf)
                d.text(((W - tw) // 2, ty + 10), ln, font=sf, fill=(120, 200, 255, 255)); ty += int(sf.size * 1.3)
    elif caption:  # ন্যারেশন ক্যাপশন — শব্দ-সচেতন (কারাওকে: সক্রিয় শব্দ হলুদ)
        f = _fnt(F_BOLD, max(34, W // 20)); sp = f.getlength(" ")
        words = caption.split(); maxw = W - 2 * m
        rows = [[]]; rw = 0
        for wi, wd in enumerate(words):
            wl = f.getlength(wd)
            if rw + wl > maxw and rows[-1]: rows.append([]); rw = 0
            rows[-1].append((wi, wd)); rw += wl + sp
        lh = int(f.size * 1.32); block = len(rows) * lh
        by2 = int(H * 0.93); by1 = by2 - block - int(H * 0.02)
        d.rectangle([0, by1 - int(lh * 0.4), W, by2 + int(lh * 0.2)], fill=(8, 10, 18, 160))
        ty = by1
        for row in rows:
            rww = sum(f.getlength(w) for _, w in row) + sp * (len(row) - 1)
            x = (W - rww) // 2
            for wi, wd in row:
                col = (255, 232, 90, 255) if wi == hi else (236, 239, 245, 255)
                d.text((x + 2, ty + 2), wd, font=f, fill=(0, 0, 0, 200))
                d.text((x, ty), wd, font=f, fill=col)
                x += f.getlength(wd) + sp
            ty += lh
    _logo_pill(canvas, W, H)
    return canvas.convert("RGB")

def pad_sil(seg, gap):
    d = adur(seg); out = seg.with_name(seg.stem + "_p.mp3")
    subprocess.run(["ffmpeg", "-y", "-i", str(seg), "-af", f"apad=pad_dur={gap}",
                    "-t", f"{d + gap:.3f}", "-c:a", "libmp3lame", "-q:a", "4", str(out)], capture_output=True)
    return out if out.exists() and out.stat().st_size > 400 else seg

def _clip_from_frame(frame, dur, size, idx, motion=0):
    """জীবন্ত মোশন — ক্লিপভেদে জুম-ইন/প্যান-ডান/বাম/আপ।"""
    W, H = size; fps = 24
    p = TMP / f"f{idx}.png"; frame.save(p); clip = TMP / f"c{idx}.mp4"
    if clip.exists(): clip.unlink()
    df = max(4, int(dur * fps)); base = "scale=trunc(iw/2)*2:trunc(ih/2)*2,"
    zc = "x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'"
    if motion < 0:        # স্থির (কারাওকে শব্দ-ক্লিপ)
        vf = f"scale={W}:{H},setsar=1,format=yuv420p"
        subprocess.run(["ffmpeg", "-y", "-framerate", str(fps), "-loop", "1", "-i", str(p), "-t", f"{dur:.3f}",
                        "-vf", vf, "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", "-r", str(fps), str(clip)],
                       capture_output=True)
        return clip if clip.exists() and clip.stat().st_size > 600 else None
    if motion % 4 == 0:   zp = f"zoompan=z='min(zoom+0.0007,1.12)':{zc}"
    elif motion % 4 == 1: zp = f"zoompan=z=1.10:x='(iw-iw/zoom)*on/{df}':y='ih/2-(ih/zoom/2)'"
    elif motion % 4 == 2: zp = f"zoompan=z=1.10:x='(iw-iw/zoom)*(1-on/{df})':y='ih/2-(ih/zoom/2)'"
    else:                 zp = f"zoompan=z=1.10:x='iw/2-(iw/zoom/2)':y='(ih-ih/zoom)*(1-on/{df})'"
    vf = f"{base}{zp}:d={df}:s={W}x{H}:fps={fps},format=yuv420p"
    subprocess.run(["ffmpeg", "-y", "-framerate", str(fps), "-loop", "1", "-i", str(p), "-t", f"{dur:.3f}",
                    "-vf", vf, "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", "-r", str(fps), str(clip)],
                   capture_output=True)
    return clip if clip.exists() and clip.stat().st_size > 800 else None

def split_sentences(text):
    parts = re.split(r'(?<=[।!?\n])\s*', text)
    return [s.strip() for s in parts if s.strip() and re.search(r'[ঀ-৿]', s)]

def _build_with_voiceover(sents, images, size, music_bytes, voiceover, karaoke, progress):
    """নিজের আপলোড-করা ভয়েস-ওভারের উপর ছবি+ক্যাপশন+মোশন বসিয়ে রিল।"""
    vin = TMP / "vo_in"; vin.write_bytes(voiceover)
    vo = TMP / "vo.mp3"
    subprocess.run(["ffmpeg", "-y", "-i", str(vin), "-ar", "44100", "-ac", "2", str(vo)], capture_output=True)
    total = adur(vo)
    if total < 1: return None, "ভয়েস-ওভার পড়া গেল না (mp3/wav দাও)"
    lens = [max(1, len(s)) for s in sents]; tot = sum(lens); clips = []
    for i, s in enumerate(sents):
        if progress: progress(0.1 + 0.7 * i / len(sents), f"ফ্রেম {i+1}/{len(sents)}")
        sdur = max(0.8, total * lens[i] / tot)
        bg = images[i % len(images)] if images else None
        dw = s.split()
        if karaoke and 2 <= len(dw) <= 16 and sdur / len(dw) >= 0.2:
            wl = [max(1, len(w)) for w in dw]; wt = sum(wl)
            for wi in range(len(dw)):
                fr = render_frame(bg, s, size, hi=wi)
                cc = _clip_from_frame(fr, max(0.18, sdur * wl[wi] / wt), size, f"v{i}w{wi}", motion=-1)
                if cc: clips.append(cc)
        else:
            fr = render_frame(bg, s, size)
            cc = _clip_from_frame(fr, sdur, size, f"v{i}", motion=i + 1)
            if cc: clips.append(cc)
    if not clips: return None, "ফ্রেম হয়নি"
    if progress: progress(0.85, "ভিডিও জোড়া হচ্ছে...")
    lst = TMP / "vlist.txt"; lst.write_text("".join(f"file '{c}'\n" for c in clips), encoding="utf-8")
    silent = TMP / "silent.mp4"
    if silent.exists(): silent.unlink()
    subprocess.run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(silent)], capture_output=True)
    if not silent.exists():
        subprocess.run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(lst),
                        "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", str(silent)], capture_output=True)
    final = TMP / "final.mp4"
    if final.exists(): final.unlink()
    if music_bytes:
        mp = TMP / "music_in"; mp.write_bytes(music_bytes)
        subprocess.run(["ffmpeg", "-y", "-i", str(silent), "-i", str(vo), "-stream_loop", "-1", "-i", str(mp),
                        "-filter_complex", "[2:a]volume=0.15[m];[1:a]volume=1.0[v];[v][m]amix=inputs=2:duration=first:normalize=0,loudnorm=I=-16:TP=-1.5[a]",
                        "-map", "0:v", "-map", "[a]", "-shortest", "-c:v", "copy", "-c:a", "aac", str(final)], capture_output=True)
    else:
        subprocess.run(["ffmpeg", "-y", "-i", str(silent), "-i", str(vo), "-map", "0:v", "-map", "1:a",
                        "-shortest", "-c:v", "copy", "-c:a", "aac", str(final)], capture_output=True)
    if final.exists() and final.stat().st_size > 2000:
        if progress: progress(1.0, "শেষ!")
        return final.read_bytes(), f"{len(sents)} বাক্য · {adur(final):.0f} সে · 🎤 নিজের ভয়েস"
    return None, "ভিডিও হয়নি"

def build_video(script, images, persona, emo, size, music_bytes, topic, add_hook=True, add_outro=True,
                dialect="standard-bd", karaoke=False, voiceover=None, gemini_voice=None, progress=None):
    sents = split_sentences(script)
    if not sents: return None, "স্ক্রিপ্টে বাক্য নেই"
    if voiceover:   # 🎤 নিজের ভয়েস-ওভার থাকলে Edge/Gemini বাদ
        return _build_with_voiceover(sents, images, size, music_bytes, voiceover, karaoke, progress)
    voice, br, bp = persona; er, ep = EMO[emo]
    rate, pitch = br + er, bp + ep
    def _synth(text, outp):   # ভয়েস ইঞ্জিন রাউটার: Gemini অথবা Edge
        t = tts_clean(text, dialect)
        if gemini_voice: return gemini_say(t, gemini_voice, outp)
        return edge_say(t, voice, rate, pitch, outp)
    clips, segs = [], []
    clips, segs = [], []
    if add_hook:
        hf = render_frame(images[0] if images else None, "", size, big_title=sents[0][:70])
        c = _clip_from_frame(hf, 2.4, size, "hook", motion=0)
        if c: clips.append(c); segs.append(("sil", 2.4))
    for i, s in enumerate(sents):
        if progress: progress(0.1 + 0.7 * i / len(sents), f"ভয়েস+ফ্রেম {i+1}/{len(sents)}")
        raw = TMP / f"a{i}_raw.mp3"
        if not _synth(s, raw): continue
        seg = pad_sil(raw, 0.5 if (i + 1) % 3 == 0 else 0.3)   # শ্বাস-বিরতি
        dur = max(1.2, adur(seg))
        bg = images[i % len(images)] if images else None
        dw = s.split()
        # 🌟 কারাওকে: যে শব্দ বলছে সেটা জ্বলবে — শব্দ-প্রতি ক্লিপ (অডিও পুরো বাক্যে একবার)
        if karaoke and 2 <= len(dw) <= 16 and dur / len(dw) >= 0.2:
            lens = [max(1, len(w)) for w in dw]; tot = sum(lens); made = 0
            for wi in range(len(dw)):
                wdur = max(0.18, dur * lens[wi] / tot)
                fr = render_frame(bg, s, size, hi=wi)
                cc = _clip_from_frame(fr, wdur, size, f"{i}w{wi}", motion=-1)
                if cc: clips.append(cc); made += 1
            if made:
                segs.append((str(seg), dur)); continue
        fr = render_frame(bg, s, size)
        c = _clip_from_frame(fr, dur, size, i, motion=i + 1)
        if c: clips.append(c); segs.append((str(seg), dur))
    if add_outro:
        of = render_frame(images[-1] if images else None, "", size,
                          big_title="ভালো লাগলে শেয়ার করুন", sub="👍 লাইক · 💬 কমেন্ট · ↗️ শেয়ার · 🔔 ফলো")
        oseg = TMP / "aout.mp3"
        if _synth("ভিডিওটি ভালো লাগলে লাইক, শেয়ার আর ফলো করতে ভুলবেন না।", oseg):
            od = max(2.5, adur(oseg)); c = _clip_from_frame(of, od, size, "out", motion=2)
            if c: clips.append(c); segs.append((str(oseg), od))
    if not clips: return None, "ফ্রেম তৈরি হয়নি"
    if progress: progress(0.85, "ভিডিও জোড়া হচ্ছে...")
    # ভিডিও কনক্যাট
    lst = TMP / "vlist.txt"
    lst.write_text("".join(f"file '{c}'\n" for c in clips), encoding="utf-8")
    silent = TMP / "silent.mp4"
    if silent.exists(): silent.unlink()
    subprocess.run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(silent)], capture_output=True)
    if not silent.exists():
        subprocess.run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(lst),
                        "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", str(silent)], capture_output=True)
    # অডিও জোড়া (নীরব হুকের জন্য silence)
    aparts = []
    for kind, dur in segs:
        if kind == "sil":
            sp = TMP / f"sil{len(aparts)}.mp3"; mksil(sp, dur); aparts.append(sp)
        else:
            aparts.append(Path(kind))
    alist = TMP / "alist.txt"
    alist.write_text("".join(f"file '{a}'\n" for a in aparts), encoding="utf-8")
    voicetrack = TMP / "voice.mp3"
    subprocess.run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(alist),
                    "-c:a", "libmp3lame", "-q:a", "4", str(voicetrack)], capture_output=True)
    final = TMP / "final.mp4"
    if final.exists(): final.unlink()
    if music_bytes:
        mp = TMP / "music_in"; mp.write_bytes(music_bytes)
        subprocess.run(["ffmpeg", "-y", "-i", str(silent), "-i", str(voicetrack), "-stream_loop", "-1", "-i", str(mp),
                        "-filter_complex", "[2:a]volume=0.18[m];[1:a]volume=1.0[v];[v][m]amix=inputs=2:duration=first:normalize=0,loudnorm=I=-16:TP=-1.5[a]",
                        "-map", "0:v", "-map", "[a]", "-shortest", "-c:v", "copy", "-c:a", "aac", str(final)], capture_output=True)
    else:
        subprocess.run(["ffmpeg", "-y", "-i", str(silent), "-i", str(voicetrack), "-map", "0:v", "-map", "1:a",
                        "-af", "loudnorm=I=-16:TP=-1.5", "-shortest", "-c:v", "copy", "-c:a", "aac", str(final)], capture_output=True)
    if final.exists() and final.stat().st_size > 2000:
        if progress: progress(1.0, "শেষ!")
        return final.read_bytes(), f"{len(sents)} বাক্য · {adur(final):.0f} সে"
    return None, "ভিডিও হয়নি"

# ════════════ ডেটাসেট পার্সিস্টেন্স (pron + প্রজেক্ট) ════════════
def _hf():
    from huggingface_hub import HfApi
    return HfApi(token=os.environ.get("HF_TOKEN"))

VID_DIR = "videos/fbvideo"   # ডেটাসেটে ভিডিও জমা (☁️ স্থায়ী)
def save_video_cloud(video_bytes, topic):
    nm = f"{VID_DIR}/{time.strftime('%Y%m%d_%H%M%S')}_{re.sub(r'[^A-Za-z0-9ঀ-৿]','',topic)[:18] or 'video'}.mp4"
    try:
        _hf().upload_file(path_or_fileobj=video_bytes, path_in_repo=nm, repo_id=DATA_REPO, repo_type="dataset")
        return nm
    except Exception: return None
def list_saved_videos():
    try:
        return sorted([f for f in _hf().list_repo_files(DATA_REPO, repo_type="dataset")
                       if f.startswith(VID_DIR + "/") and f.endswith(".mp4")], reverse=True)
    except Exception: return []
def load_saved_video(path):
    try:
        from huggingface_hub import hf_hub_download
        return Path(hf_hub_download(DATA_REPO, path, repo_type="dataset", token=os.environ.get("HF_TOKEN"))).read_bytes()
    except Exception: return None

def _ds_load(path, default):
    try:
        from huggingface_hub import hf_hub_download
        p = hf_hub_download(DATA_REPO, path, repo_type="dataset", token=os.environ.get("HF_TOKEN"))
        return json.loads(Path(p).read_text(encoding="utf-8"))
    except Exception:
        return default

def _ds_save(path, data):
    try:
        b = json.dumps(data, ensure_ascii=False, indent=2).encode("utf-8")
        _hf().upload_file(path_or_fileobj=b, path_in_repo=path, repo_id=DATA_REPO, repo_type="dataset")
        return True
    except Exception:
        return False

PRON_PATH = "fbvideo_pron.json"
PROJ_PATH = "fbvideo_projects.json"

# ════════════ UI ════════════
st.set_page_config(page_title="ফেসবুক ভিডিও স্টুডিও", page_icon="🎬", layout="wide")
st.markdown("""<style>.stApp{background:#0d1117;color:#e6edf3}h1,h2,h3{color:#58a6ff}
.stButton>button{background:#21262d;border:1px solid #30363d;color:#e6edf3;border-radius:8px;font-weight:600}
.stButton>button:hover{border-color:#58a6ff}</style>""", unsafe_allow_html=True)
st.title("🎬 ফেসবুক ভিডিও স্টুডিও")
st.caption("টপিক → AI স্ক্রিপ্ট → কপিরাইট-ফ্রি ছবি (বা তোমার ছবি) → নেটিভ বাংলা ভয়েস → সিংক-ক্যাপশনসহ রিলস/স্কয়ার ভিডিও")
st.markdown("🔗 **অন্য স্টুডিও:** [📝 কন্টেন্ট](https://nazmulmondol45-fb-content-studio.hf.space) · [🎬 রিল](https://nazmulmondol45-fb-video-studio.hf.space) · [🎙️ আড্ডা](https://nazmulmondol28-adda-studio.hf.space) · [🎨 কোট](https://nazmulmondoldu-quote-studio.hf.space) · [📖 কবিতা](https://nazmulmondoldu-kobita-studio.hf.space) · [🎵 সুর](https://nazmulmondoldu-sur-studio.hf.space)")

if "pron_map" not in st.session_state:
    st.session_state["pron_map"] = _ds_load(PRON_PATH, {}).get("map", {})
for k, v in {"script": "", "imgs": [], "video": None, "eng": ""}.items():
    st.session_state.setdefault(k, v)

topic = st.text_area("✍️ টপিক / আইডিয়া", height=80,
                     placeholder="যেমন: স্টাক্সনেট — ৫১২ কিলোবাইটের কোড যেভাবে ইরানের পারমাণবিক কেন্দ্র ধ্বংস করেছিল")
with st.expander("🎙️ অডিও থেকে স্ক্রিপ্ট (Cloudflare Whisper — অডিও আপলোড → বাংলা স্ক্রিপ্ট)", expanded=False):
    st.caption("পডকাস্ট/বক্তৃতা/ভয়েস-নোট আপলোড → অটো ট্রান্সক্রিপ্ট → শুদ্ধ বাংলা স্ক্রিপ্ট (নিচে বসবে, এডিট করে ভিডিও বানাও)।")
    _ia = st.file_uploader("🔊 অডিও (mp3/wav/m4a)", type=["mp3", "wav", "m4a", "ogg"], key="ingest_au")
    if st.button("📝 অডিও → বাংলা স্ক্রিপ্ট"):
        if not _ia: st.warning("অডিও দাও")
        elif not os.environ.get("CF_API_TOKEN"): st.error("Cloudflare secret নেই")
        else:
            with st.spinner("🎙️ ট্রান্সক্রাইব (Cloudflare)..."): _tx = cf_transcribe(_ia.read())
            if _tx:
                with st.spinner("✍️ শুদ্ধ বাংলায়..."): st.session_state.script = to_bangla(_tx)
                st.success("✅ স্ক্রিপ্ট তৈরি — নিচে বসেছে; এডিট করে ভিডিও বানাও"); st.rerun()
            else: st.error("ট্রান্সক্রাইব হয়নি (অডিও স্পষ্ট/ছোট রাখো)")
c1, c2, c3, c4 = st.columns(4)
engine = c1.selectbox("🧠 ইঞ্জিন", ENGINES)
words_n = c2.select_slider("📏 শব্দ (দৈর্ঘ্য)", [80, 120, 180, 250, 350, 500, 700, 1000], value=180)
preset = c3.selectbox("🎙️ কণ্ঠ (persona)", list(PERSONAS.keys()))
emo = c4.selectbox("🎭 মুড", list(EMO.keys()))
voice_engine = st.selectbox("🗣️ ভয়েস ইঞ্জিন",
    ["🎙️ Edge (উপরের persona/মুড কণ্ঠ)"] + list(GEMINI_TTS_VOICES.keys()),
    help="Edge = উপরের persona ও মুড অনুযায়ী কণ্ঠ। ✨ Gemini = AI কণ্ঠ (তোমার ৪টি Gemini API কি রোটেট করে চলবে — একটা কোটা শেষ হলে পরেরটা)। বাংলা উচ্চারণ Gemini-তে মাঝে মাঝে দুর্বল হতে পারে, তবে pron-engine অনেকটা সামলায়। 🎤 ভয়েস-ওভার আপলোড দিলে দুটোই বাদ, ঐ কণ্ঠেই হবে।")
gemini_voice = GEMINI_TTS_VOICES.get(voice_engine)
c5, c6, c7, c8 = st.columns(4)
DIALECTS = {"🇧🇩 প্রমিত": "standard-bd", "🏙️ ঢাকাইয়া": "dhaka", "⛰️ সিলেটি": "sylhet",
            "🌊 চাটগাঁইয়া": "chittagong", "🌾 রংপুরি": "rangpur", "🏞️ রাজশাহী": "rajshahi", "🛶 নোয়াখালী": "noakhali"}
dialect_label = c5.selectbox("🗣️ আঞ্চলিক ভাষা", list(DIALECTS.keys()))
PLATFORMS = {"📘 ফেসবুক রিলস (৯:১৬)": (1080, 1920), "📘 ফেসবুক ফিড (১:১)": (1080, 1080),
             "📘 ফেসবুক/ইউটিউব (১৬:৯)": (1920, 1080), "▶️ ইউটিউব শর্টস": (1080, 1920),
             "📸 ইনস্টাগ্রাম (৪:৫)": (1080, 1350), "🎵 টিকটক": (1080, 1920)}
plat = c6.selectbox("📱 প্ল্যাটফর্ম", list(PLATFORMS.keys()))
SIZE = PLATFORMS[plat]
n_img = c7.slider("🖼️ অটো-ছবি সংখ্যা", 0, 6, 4)
add_outro = c8.toggle("📣 আউটরো", True)
_dia = DIALECTS[dialect_label]
img_src = st.selectbox("🖼️ ব্যাকগ্রাউন্ড ছবির উৎস",
    ["📷 স্টক ছবি (কপিরাইট-ফ্রি, AI নয়)"] + list(AI_BG_STYLES.keys()),
    help="🤖 AI = কন্টেন্ট-অনুযায়ী বানানো রিল-ব্যাকগ্রাউন্ড (FLUX, ফ্রি)। স্টকের চেয়ে বেশি প্রাসঙ্গিক, তবে FB 'AI Info' ট্যাগ দিতে পারে।")

cmx1, cmx2 = st.columns(2)
auto_music = cmx1.toggle("🎵 অটো সুর (টপিক-মুড ব্যাকগ্রাউন্ড মিউজিক)", True)
karaoke = cmx2.toggle("🌟 কারাওকে ক্যাপশন (যে শব্দ বলছে সেটা জ্বলবে)", True)
ups = st.file_uploader("📥 তোমার ছবি (ঐচ্ছিক — অটো-ছবির সাথে মার্জ হবে)", type=["jpg", "jpeg", "png"], accept_multiple_files=True)
music = st.file_uploader("🎵 নিজের মিউজিক (ঐচ্ছিক — দিলে অটো সুর বাদ)", type=["mp3", "m4a", "wav"])
voiceover = st.file_uploader("🎤 নিজের ভয়েস-ওভার আপলোড (ঐচ্ছিক — Google AI Studio/রেকর্ড; একাধিক দিলে ক্রমানুসারে অটো-সিংক হয়ে একটানা বসবে; দিলে Edge/Gemini বাদ)", type=["mp3", "wav", "m4a"], accept_multiple_files=True)
_EMO_MOOD = {"📖 গল্প": "calm", "🔥 অনুপ্রেরণা": "epic", "😲 চমক": "mystery",
             "🕊️ শান্ত": "calm", "🎬 ডকুমেন্টারি": "epic", "💬 আড্ডা": "folk"}

cc1, cc2 = st.columns(2)
if cc1.button("📝 ১. স্ক্রিপ্ট লেখাও", use_container_width=True):
    if not topic.strip(): st.warning("টপিক দাও")
    else:
        with st.spinner("✍️ স্ক্রিপ্ট লিখছি..."):
            sc, name = write_script(topic.strip(), words_n, engine, _dia)
            st.session_state.script = sc; st.session_state.eng = name
if st.session_state.script:
    st.session_state.script = st.text_area("📝 স্ক্রিপ্ট (এডিট করতে পারো)", st.session_state.script, height=180)
    st.caption(f"✍️ {st.session_state.eng}")
    if st.button("🎧 ভয়েস প্রিভিউ (ভিডিওর আগে শুনে নাও)", use_container_width=True):
        with st.spinner("🎙️ নমুনা..."):
            _ss = split_sentences(st.session_state.script)[:3]
            v, r, p = PERSONAS[preset]; er, ep = EMO[emo]; _pp = []
            for j, s in enumerate(_ss):
                rr = TMP / f"pv{j}.mp3"
                ok = gemini_say(tts_clean(s, _dia), gemini_voice, rr) if gemini_voice else edge_say(tts_clean(s, _dia), v, r + er, p + ep, rr)
                if ok: _pp.append(pad_sil(rr, 0.3))
            if _pp:
                al = TMP / "pv.txt"; al.write_text("".join(f"file '{x}'\n" for x in _pp), encoding="utf-8")
                po = TMP / "pv.mp3"; subprocess.run(["ffmpeg","-y","-f","concat","-safe","0","-i",str(al),"-c:a","libmp3lame","-q:a","4",str(po)],capture_output=True)
                st.audio(po.read_bytes(), format="audio/mp3")

if cc2.button("🎬 ২. ভিডিও বানাও", type="primary", use_container_width=True):
    sc = (st.session_state.script or "").strip()
    if not sc: st.warning("আগে স্ক্রিপ্ট লেখাও")
    else:
        imgs = []
        if n_img > 0 and img_src in AI_BG_STYLES:
            with st.spinner(f"🤖 AI দিয়ে কন্টেন্ট-অনুযায়ী ব্যাকগ্রাউন্ড বানাচ্ছি ({img_src})..."):
                ep = ai_img_prompt(topic.strip() or sc[:80], engine); suf = AI_BG_STYLES[img_src]
                W0, H0 = SIZE
                for j in range(n_img):
                    im = gen_ai_image(ep, suf, min(W0,1024), min(H0,1024), seed=700+j*9)
                    if im: imgs.append(im)
        elif n_img > 0:
            with st.spinner("🖼️ কপিরাইট-ফ্রি ছবি আনছি..."):
                kws = img_keywords(topic.strip() or sc[:60], engine)
                for kw in kws:
                    if len(imgs) >= n_img: break
                    imgs += fetch_images(kw, max(1, n_img - len(imgs)), vertical=(SIZE[1] > SIZE[0]))
        for f in (ups or []):
            try: imgs.append(Image.open(f).convert("RGB"))
            except Exception: pass
        if not imgs: st.info("ছবি পাইনি — সাদামাটা ব্যাকগ্রাউন্ডে হবে")
        mus_bytes = music.read() if music else None
        if mus_bytes is None and auto_music:
            with st.spinner("🎵 টপিক-মুড অনুযায়ী সুর বানাচ্ছি (সুর-ইঞ্জিন)..."):
                try: mus_bytes = surgen.generate(_EMO_MOOD.get(emo, "calm"), seconds=45, seed=abs(hash(topic)) % 9000)
                except Exception: mus_bytes = None
        pbar = st.progress(0.0, "শুরু...")
        def _pg(v, m): pbar.progress(min(1.0, v), m)
        with st.spinner("🎬 ভিডিও বানাচ্ছি..."):
            vid, info = build_video(sc, imgs, PERSONAS[preset], emo, SIZE,
                                    mus_bytes, topic.strip(),
                                    add_outro=add_outro, dialect=_dia, karaoke=karaoke,
                                    voiceover=merge_audios([f.read() for f in voiceover]) if voiceover else None,
                                    gemini_voice=gemini_voice, progress=_pg)
        if vid:
            st.session_state.video = vid; st.success(f"✅ {info}")
        else:
            st.error(f"ব্যর্থ: {info}")

if st.session_state.video:
    _vc = st.columns([1, 1.1, 1])
    with _vc[1]:
        st.video(st.session_state.video)
        st.download_button("⬇️ ভিডিও ডাউনলোড", st.session_state.video, file_name="fb_video.mp4", mime="video/mp4", use_container_width=True)
        if st.button("💾 ☁️ ক্লাউডে সেভ করো (যাতে হারিয়ে না যায়)", use_container_width=True):
            with st.spinner("☁️ সেভ হচ্ছে..."):
                nm = save_video_cloud(st.session_state.video, (topic or "video").strip())
            st.success("✅ ☁️ সেভ হলো — নিচের '📂 সেভড ভিডিও'-তে পাবে" if nm else "সেভ হয়নি (HF_TOKEN?)")

with st.expander("📂 আমার সেভড ভিডিও (☁️ স্থায়ী — পরে নামাও)"):
    st.caption("ভিডিও Space-এর temp-এ হারিয়ে যায়; ☁️ সেভ করলে ডেটাসেটে স্থায়ী থাকে। গুরুত্বপূর্ণটা লোকালেও নামিয়ে রেখো।")
    if st.button("🔄 তালিকা রিফ্রেশ", key="vrf"):
        st.session_state["saved_vids"] = list_saved_videos()
    sv = st.session_state.get("saved_vids")
    if sv is None: sv = list_saved_videos(); st.session_state["saved_vids"] = sv
    if not sv: st.info("এখনো কোনো ভিডিও ☁️ সেভ করোনি।")
    else:
        pick = st.selectbox("📹 সেভড ভিডিও বাছো", sv)
        if st.button("⬇️ এই ভিডিও আনো", use_container_width=True):
            with st.spinner("☁️ থেকে আনছি..."):
                vb = load_saved_video(pick)
            if vb:
                st.video(vb)
                st.download_button("⬇️ ডাউনলোড", vb, file_name=pick.split("/")[-1], mime="video/mp4", use_container_width=True)
            else: st.error("আনতে পারিনি")

# ── 🗣️ উচ্চারণ-সংশোধন (টপিক-প্রতি, ☁️ স্থায়ী) ──
with st.expander(f"🗣️ উচ্চারণ-সংশোধন ({len(st.session_state.get('pron_map') or {})}টি নিজের · banglapron বিল্ট-ইন ছাড়াও)"):
    st.caption("Edge যে শব্দ ভুল পড়ে → `ভুল=শুদ্ধ` (প্রতি লাইনে)। যেমন দাশ=দাশ্ · বিজ্ঞান=বিগ্‌গ্যান। ☁️ সেভ হলে সব ভিডিওতে চালু।")
    _hc1, _hc2 = st.columns([3, 1])
    _tw = _hc1.text_input("🔊 শব্দ/বানান শুনে দেখো", placeholder="দাশ্‌শ", key="hearw")
    if _hc2.button("🔊 শুনি", use_container_width=True):
        if _tw.strip():
            _wb = say_word(_tw.strip(), PERSONAS[preset], _dia)
            if _wb: st.audio(_wb, format="audio/mp3")
            else: st.error("শোনানো গেল না")
    cur = st.session_state.get("pron_map") or {}
    txt = st.text_area("ভুল=শুদ্ধ", "\n".join(f"{k}={v}" for k, v in cur.items()), height=130)
    if st.button("💾 সেভ (☁️ স্থায়ী)", use_container_width=True):
        nm = {}
        for ln in txt.splitlines():
            if "=" in ln:
                k, v = ln.split("=", 1)
                if k.strip() and v.strip(): nm[k.strip()] = v.strip()
        st.session_state["pron_map"] = nm
        ok = _ds_save(PRON_PATH, {"map": nm})
        st.success(f"✅ {len(nm)}টি সেভ {'(☁️)' if ok else '(সেশন — HF_TOKEN নেই?)'} ও সক্রিয়")

# ── 💾 প্রজেক্ট মেমরি ──
with st.expander("💾 প্রজেক্ট সেভ/লোড (টপিক + স্ক্রিপ্ট)"):
    projs = _ds_load(PROJ_PATH, {"items": []}).get("items", [])
    pc1, pc2 = st.columns(2)
    nm = pc1.text_input("প্রজেক্ট নাম", value=(topic[:30] if topic else ""))
    if pc1.button("💾 সেভ", use_container_width=True):
        projs.append({"name": nm or f"proj{len(projs)+1}", "topic": topic, "script": st.session_state.script, "t": time.strftime("%Y-%m-%d %H:%M")})
        st.success("✅ সেভ" if _ds_save(PROJ_PATH, {"items": projs}) else "সেভ হয়নি (HF_TOKEN?)")
    if projs:
        pick = pc2.selectbox("📂 লোড", ["—"] + [f"{p['name']} ({p.get('t','')})" for p in projs])
        if pc2.button("📂 লোড করো", use_container_width=True) and pick != "—":
            p = projs[[f"{x['name']} ({x.get('t','')})" for x in projs].index(pick)]
            st.session_state.script = p.get("script", ""); st.rerun()
