# -*- coding: utf-8 -*-
"""banglapron — প্রোডাকশন-গ্রেড বাংলা উচ্চারণ-ইঞ্জিন (Edge TTS প্রিপ্রসেসর)।

দ্রুত শুরু:
    from banglapron import process_plain, process
    text = process_plain("ড. জীবনানন্দ ১৫/০৮/২০২৫ এ ৳৫০০ দিলেন।")
    res  = process("আজ অনেক মজা হলো!", emotion="adda")
    print(res.text); print(res.segments)
"""
from .pipeline import process, process_plain, normalize_text, Result
from .config_loader import load, reload, save, settings
from . import ai_corrector

__all__ = ["process", "process_plain", "normalize_text", "Result",
           "load", "reload", "save", "settings", "ai_corrector"]
__version__ = "1.0.0"
