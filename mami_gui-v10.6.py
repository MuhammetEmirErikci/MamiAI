#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
MamiAI v10.5 - Profesör'ün bilgisayarı yöneten otonom masaüstü asistanı
================================================================================
Tek dosyalık Tkinter uygulaması (Windows 10/11 hedef; Linux'ta mantık testleri
ve X11 varsa arayüz çalışır).

Öne çıkanlar
  * Neon/HUD kimliğini koruyan, 60 FPS hedefli Canvas animasyonlu arayüz
  * Reaktif çekirdek + dalga, açılış (boot) animasyonu, yumuşak mesaj girişi
  * Sohbet oturumları, hafıza, notlar, yapılacaklar, hatırlatıcılar, ayarlar
  * Deterministik yapımcı kilidi: "Beni Muhammet Emir Erikci yaptı."
  * Gemini (google-genai) + model fallback + çok adımlı görev (gorev) desteği
  * İsteğe bağlı edge-tts / Windows SAPI konuşma, winsound efektleri
  * Mikrofonla Türkçe sesli komut (komut kutusu üstünde MİKROFON aç/kapa; sounddevice + SpeechRecognition + Google tanıma)
  * Windows'a özgü tüm çağrılar korumalı; API anahtarı dosyaya gömülü değil

Çalıştırma:  python mami_gui-v10.5.py
"""
from __future__ import annotations

import array
import ast
import asyncio
import ctypes
import datetime as _dt
import json
import math
import operator
import os
import platform
import queue
import random
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import threading
import time
import unicodedata
import urllib.parse
import urllib.request
import uuid
import wave
import webbrowser
from collections import deque

try:
    import tkinter as tk
    import tkinter.font as tkfont
    TKINTER_VAR = True
except Exception as _tk_hatasi:  # Tkinter olmayan Linux makinelerde mantık testleri için
    tk = None
    tkfont = None
    TKINTER_VAR = False

if not TKINTER_VAR:
    class _TK_Yok:
        def __init__(self, *args, **kwargs):
            raise RuntimeError("Tkinter bu ortamda kurulu değil (Linux: python3-tk paketi gerekir).")

    class _TK_Sahte:
        Canvas = _TK_Yok
        Frame = _TK_Yok
        Tk = _TK_Yok
        Toplevel = _TK_Yok
        Text = _TK_Yok
        Entry = _TK_Yok
        Label = _TK_Yok
        TclError = RuntimeError

    tk = _TK_Sahte()

# ---------------------------------------------------------------- OPSİYONEL MODÜLLER
WINDOWS = os.name == "nt"

try:
    import winsound  # yalnız Windows
except Exception:  # pragma: no cover - Linux/macOS
    winsound = None

try:
    from google import genai
    from google.genai import types
    GENAI_VAR = True
    GENAI_HATA = ""
except Exception as _genai_hatasi:  # pragma: no cover
    genai = None
    types = None
    GENAI_VAR = False
    GENAI_HATA = str(_genai_hatasi)

try:
    import edge_tts
    EDGE_TTS_VAR = True
except Exception:  # pragma: no cover
    edge_tts = None
    EDGE_TTS_VAR = False

try:
    import psutil
    PSUTIL_VAR = True
except Exception:  # pragma: no cover
    psutil = None
    PSUTIL_VAR = False

try:
    import speech_recognition as sr
    SR_VAR = True
except Exception:  # pragma: no cover
    sr = None
    SR_VAR = False

try:
    import pyaudio  # Yedek mikrofon kaydı yolu (isteğe bağlı)
    PY_AUDIO_VAR = True
except Exception:  # pragma: no cover
    pyaudio = None
    PY_AUDIO_VAR = False

try:
    import sounddevice  # Öncelikli mikrofon kaydı yolu (PortAudio içerir)
    SD_VAR = True
except Exception:  # pragma: no cover
    sounddevice = None
    SD_VAR = False

# ---------------------------------------------------------------- KİMLİK / SABİTLER
APP_ADI = "MamiAI"
APP_SURUM = "10.6"
YAPIMCI_ADI = "Muhammet Emir Erikci"
YAPIMCI_CEVABI = "Beni Muhammet Emir Erikci yaptı."
KIMLIK_CEVABI = "Ben MamiAI'yim; Profesör'e yardım eden Türkçe masaüstü asistanıyım. Beni Muhammet Emir Erikci yaptı."
TANITICI_BILGI = (
    "Muhammet Emir Erikci, Pendik/İstanbul'da yaşayan bir Bilişim Teknolojileri öğrencisidir; "
    "Pendik İTO MTAL'de okur. Siber güvenlik ve yazılımla ilgilenir. Okulunun PİTO EduBounty "
    "Siber Kulübü'ndedir. SKüp (S³) CTF'de Last Of Ctf takımıyla 26 takım arasında 7. oldu. "
    "HITCON CTF 2026'da PİTO EduBounty takımıyla 71. oldu; dünya sıralaması 1577."
)

# Mevcut v8 model sırası korunur; sona yaygın bir yedek model eklenir.
MODEL_ADAYLARI = ["gemini-3.5-flash-lite", "gemini-3-flash-preview", "gemini-2.5-flash"]
SOZ_URL = "https://youtu.be/-Bly5RoWXME?si=jx62a9Cq1g8u_qNN"

if getattr(sys, "frozen", False):
    BETIK_KLASORU = os.path.dirname(os.path.abspath(sys.executable))
else:
    BETIK_KLASORU = os.path.dirname(os.path.abspath(__file__))

AYAR_DOSYASI = os.path.join(BETIK_KLASORU, "mami_ayar.json")
HAFIZA_DOSYASI = os.path.join(BETIK_KLASORU, "mami_hafiza.json")
VERI_DOSYASI = os.path.join(BETIK_KLASORU, "mami_veri.json")
HATIRLATICI_DOSYASI = os.path.join(BETIK_KLASORU, "mami_hatirlatici.json")
OTURUM_DOSYASI = os.path.join(BETIK_KLASORU, "mami_sohbet.json")

FONT_UI = "Segoe UI" if WINDOWS else "DejaVu Sans"
FONT_MONO = "Consolas" if WINDOWS else "DejaVu Sans Mono"

# ---------------------------------------------------------------- TEMALAR
TEMALAR = {
    "neon": {
        "ad": "JARVIS HUD", "aciklama": "Camgöbeği • mavi • mor neon",
        "bg": "#02030a", "bg2": "#040712", "panel": "#050a15", "panel2": "#08101f",
        "surface": "#0a1222", "surface2": "#101c36", "line": "#12243f", "line2": "#1f3f6b",
        "text": "#eafcff", "muted": "#7fa6c9", "dim": "#4a6a8a",
        "primary": "#00f5ff", "secondary": "#38bdf8", "indigo": "#7c3aed",
        "purple": "#c084fc", "amber": "#fbbf24", "danger": "#fb7185",
        "user_bubble": "#06252e", "user_line": "#1aa6b8",
        "bot_bubble": "#081225", "bot_line": "#1f3a66",
        "on_primary": "#011014",
    },
    "aurora": {
        "ad": "Aurora", "aciklama": "Menekşe • pembe • gök mavisi",
        "bg": "#06040d", "bg2": "#0a0716", "panel": "#0d091a", "panel2": "#120d24",
        "surface": "#17102c", "surface2": "#211740", "line": "#2c2050", "line2": "#4a3582",
        "text": "#f5efff", "muted": "#a698c7", "dim": "#6d608f",
        "primary": "#c084fc", "secondary": "#f472b6", "indigo": "#818cf8",
        "purple": "#e879f9", "amber": "#fcd34d", "danger": "#fb7185",
        "user_bubble": "#2a1740", "user_line": "#5b3a86",
        "bot_bubble": "#140f28", "bot_line": "#34265c",
        "on_primary": "#160522",
    },
    "amber": {
        "ad": "Kehribar", "aciklama": "Amber • mercan • sıcak altın",
        "bg": "#090604", "bg2": "#0e0906", "panel": "#120c07", "panel2": "#18100a",
        "surface": "#1e140c", "surface2": "#2b1d11", "line": "#382715", "line2": "#614424",
        "text": "#fff3e0", "muted": "#c2a688", "dim": "#836a50",
        "primary": "#ffb347", "secondary": "#ff7a59", "indigo": "#f59e0b",
        "purple": "#fb7185", "amber": "#fde047", "danger": "#fb7185",
        "user_bubble": "#31200f", "user_line": "#6a4a25",
        "bot_bubble": "#1a120b", "bot_line": "#3e2d1b",
        "on_primary": "#1c0f02",
    },
}
TEMA_SIRASI = ["neon", "aurora", "amber"]

# v8 uyumluluğu için varsayılan renk adları
ARKA = TEMALAR["neon"]["bg"]
PANEL = TEMALAR["neon"]["panel"]
CIZGI = TEMALAR["neon"]["line"]
HUD_CIZGI = TEMALAR["neon"]["line2"]
NEON_SIYAN = TEMALAR["neon"]["primary"]
NEON_MAVI = TEMALAR["neon"]["secondary"]
NEON_INDIGO = TEMALAR["neon"]["indigo"]
NEON_MOR = TEMALAR["neon"]["purple"]
NEON_AMBER = TEMALAR["neon"]["amber"]
BEYAZ = TEMALAR["neon"]["text"]
SOLUK = TEMALAR["neon"]["muted"]

DURUM_YAZI = {
    "beklemede": "Hazır",
    "uyuyor": "Uyuyor",
    "dinliyor": "Dinliyor",
    "calisiyor": "Düşünüyor",
    "konusuyor": "Konuşuyor",
    "hatirlatici": "Hatırlatıcı",
}
DALGA_ARALIK = {"beklemede": 2.8, "calisiyor": 0.55, "konusuyor": 0.70, "hatirlatici": 0.9}
DALGA_OMUR = {"beklemede": 3.4, "calisiyor": 1.6, "konusuyor": 1.8, "hatirlatici": 2.2}

SISTEM_PROGRAMLARI = {
    "not defteri": "notepad.exe", "notepad": "notepad.exe",
    "not defterini": "notepad.exe", "notepad i": "notepad.exe",
    "hesap makinesi": "calc.exe", "hesap makinasi": "calc.exe", "calculator": "calc.exe",
    "calc": "calc.exe", "hesap makinesini": "calc.exe",
    "paint": "mspaint.exe", "boya": "mspaint.exe", "paint i": "mspaint.exe",
    "komut istemi": "cmd.exe", "cmd": "cmd.exe", "komut istemini": "cmd.exe",
    "powershell": "powershell.exe", "gorev yoneticisi": "taskmgr.exe",
    "gorev yoneticisini": "taskmgr.exe", "task manager": "taskmgr.exe",
    "dosya gezgini": "explorer.exe", "gezgin": "explorer.exe", "explorer": "explorer.exe",
    "denetim masasi": "control.exe", "control panel": "control.exe",
    "kayit defteri": "regedit.exe", "regedit": "regedit.exe",
    "ekran alintisi": "snippingtool.exe", "ekran alintisi araci": "snippingtool.exe",
    "snipping tool": "snippingtool.exe", "ekran alintisi aracini": "snippingtool.exe",
}

URI_UYGULAMALARI = {
    "ayarlar": "ms-settings:", "settings": "ms-settings:", "windows ayarlar": "ms-settings:",
    "bluetooth": "ms-settings:bluetooth", "wifi": "ms-settings:network-wifi",
    "wi fi": "ms-settings:network-wifi", "ekran ayarlari": "ms-settings:display",
    "ses ayarlari": "ms-settings:sound", "windows update": "ms-settings:windowsupdate",
    "guncelleme": "ms-settings:windowsupdate", "magaza": "ms-windows-store:",
    "microsoft store": "ms-windows-store:", "store": "ms-windows-store:",
    "whatsapp": "whatsapp:", "spotify": "spotify:", "discord": "discord:",
    "steam": "steam:", "xbox": "xbox:", "kamera": "microsoft.windows.camera:",
    "camera": "microsoft.windows.camera:", "saat": "ms-clock:", "alarm": "ms-clock:",
    "takvim": "outlookcal:", "posta": "mailto:", "mail": "mailto:",
    "haritalar": "bingmaps:", "maps": "bingmaps:",
}

ATLANACAK_PARCALAR = [
    "uninstall", "unins", "setup", "install", "update", "crashpad", "helper",
    "redist", "vc_redist", "repair", "elevat",
]

MEDYA_TUSLARI = {
    "ses_kapat": 0xAD, "ses_azalt": 0xAE, "ses_artir": 0xAF,
    "sonraki": 0xB0, "onceki": 0xB1, "oynat_duraklat": 0xB3,
}

SES_PROFILLERI = {
    "tr-TR-AhmetNeural": ("Ahmet Abi", "Erkek, sıcak ton"),
    "tr-TR-EmelNeural": ("Emel", "Kadın, net ton"),
}

AYAR_VARSAYILAN = {
    "gemini_api_key": "",
    "tema": "neon",
    "ses_acik": True,
    "konusma_acik": True,
    "ses_profili": "tr-TR-AhmetNeural",
    "sesli_komut_surekli": False,
}

# ---------------------------------------------------------------- RENK / METİN YARDIMCILARI
def rgb_al(renk):
    return float(int(renk[1:3], 16)), float(int(renk[3:5], 16)), float(int(renk[5:7], 16))


def hex_yap(r, g, b):
    return "#%02x%02x%02x" % (max(0, min(255, int(r))), max(0, min(255, int(g))), max(0, min(255, int(b))))


def karistir(renk_a, renk_b, oran):
    oran = max(0.0, min(1.0, oran))
    ra, ga, ba = rgb_al(renk_a)
    rb, gb, bb = rgb_al(renk_b)
    return hex_yap(ra + (rb - ra) * oran, ga + (gb - ga) * oran, ba + (bb - ba) * oran)


def yumusat(mevcut, hedef, hiz, dt):
    return mevcut + (hedef - mevcut) * (1.0 - math.exp(-hiz * dt))


def kirp(metin, uzunluk=80):
    metin = " ".join(str(metin or "").split())
    return metin if len(metin) <= uzunluk else metin[: max(0, uzunluk - 1)].rstrip() + "…"


def _tr_ascii(metin):
    """Türkçe karakterleri ASCII karşılığına indirger; noktalama korunur."""
    metin = str(metin or "")
    for a, b in (("İ", "i"), ("I", "i"), ("ı", "i"), ("Ş", "s"), ("ş", "s"), ("Ğ", "g"),
                 ("ğ", "g"), ("Ü", "u"), ("ü", "u"), ("Ö", "o"), ("ö", "o"), ("Ç", "c"), ("ç", "c")):
        metin = metin.replace(a, b)
    metin = unicodedata.normalize("NFKD", metin.lower())
    return "".join(k for k in metin if not unicodedata.combining(k))


def metni_sadelestir(metin):
    """Küçük harf, ASCII, yalnızca harf/rakam; karşılaştırma için normalize eder."""
    metin = _tr_ascii(metin)
    metin = "".join(k if k.isalnum() else " " for k in metin)
    return " ".join(metin.split())


def girdiyi_duzenle(metin):
    temiz = " ".join((metin or "").strip().split())
    sade = metni_sadelestir(temiz)
    if sade == "okim":
        return "o kim"
    if sade == "kimsin":
        return "sen kimsin"
    if sade == "naber":
        return "naber, nasılsın?"
    return temiz


def tts_icin_temizle(metin):
    temiz = re.sub(r"https?://\S+", "bağlantı", metin or "")
    temiz = temiz.replace("*", "").replace("#", "").replace("`", "").replace("⚠", "").replace("⏰", "").replace("•", " ")
    temiz = temiz.replace("MamiAİ", "Mami ey ay").replace("MamiAI", "Mami ey ay")
    temiz = re.sub(r"\s+", " ", temiz).strip()
    return temiz


# ---------------------------------------------------------------- YAPIMCI / KİMLİK KİLİDİ (DETERMİNİSTİK)
# Bu kural LLM'e bırakılmaz. Yapımcı sorusu LLM'e hiç gönderilmez.
_YAPIMCI_KALIPLAR = [
    # İngilizce
    r"\bwho (made|created|built|developed|designed|programmed|coded|wrote|engineered|invented|constructed|produced|trained|owns|runs) (you|u|this|this assistant|this app|this bot|mami|mamiai)\b",
    r"\bwho (is|are|s) (your|ur|the) (creator|maker|developer|founder|builder|owner|author|programmer|coder|designer|architect|parent|boss|master)\b",
    r"\b(your|ur) (creator|maker|developer|founder|builder|owner|author|programmer|coder|designer|architect|parent|boss)\b",
    r"\b(who|whom) (do|did) (you|u) (belong to|work for|answer to)\b",
    r"\b(by|from) (whom|who) (were|was|are) (you|u|this)\b",
    r"\bwho (should|do) i (thank|blame) for (you|making you|creating you|this)\b",
    r"\bwho (is|are) behind (you|this|mami|mamiai)\b",
    r"\bwhat (company|model|lab|organization|organisation|team|llm|ai) (made|created|built|developed|trained|owns|is behind) (you|this|mami|mamiai)\b",
    r"\b(what|which) (ai|model|llm|chatbot|assistant model|engine) (are|do) (you|u)\b",
    r"\b(what|which) (ai|model|llm) (is this|powers you|do you use|are you using|are you based on)\b",
    # Türkçe: "seni/mamiyi ... kim yaptı", "kim ... seni ... yaptı"
    r"\b(kim|kimler) (yapti|yaratti|gelistirdi|tasarladi|kodladi|programladi|uretti|icat etti|olusturdu|yazdi|kurdu|egitti|meydana getirdi)\b.{0,45}\b(seni|sana|mami\w*|asistani|asistanini|uygulamayi|programi|bunu|bu asistani|bu uygulamayi|bu programi)\b",
    r"\b(seni|sana|mami\w*|asistani|asistanini|uygulamayi|programi|bunu|bu asistani|bu uygulamayi|bu programi)\b.{0,35}\b(kim|kimler)\b.{0,25}\b(yapti|yaratti|gelistirdi|tasarladi|kodladi|programladi|uretti|icat etti|olusturdu|yazdi|kurdu|egitti|meydana getirdi)\b",
    r"\b(seni|sana|mami\w*|asistani|uygulamayi|bunu)\b.{0,30}\b(yapti|yaratti|gelistirdi|tasarladi|kodladi|programladi|uretti|olusturdu|yazdi|kurdu|egitti)\b",
    r"\b(kim|kimler) (tarafindan)\b.{0,45}\b(yapildin|gelistirildin|tasarlandin|kodlandin|yaratildin|uretilmis|olusturulmus|yazilmis|kurulmus)\b",
    r"\b(yapildin|gelistirildin|tasarlandin|kodlandin|yaratildin)\b.{0,35}\b(kim|kimler) (tarafindan)\b",
    # "kimin eseri / ürünü"
    r"\bkimin (eserisin|urunusun|yapimisin)\b",
    r"\b(sen|seni|senin|mami\w*|asistan\w*|uygulama\w*|program\w*|bot\w*|bunu|bu)\b.{0,40}\bkimin (eseri|urunu|yapimi|sayesinde)\b",
    r"\bkimin (eseri|urunu|yapimi|sayesinde)\b.{0,35}\b(sen|seni|mami\w*|asistan\w*|uygulama\w*|program\w*|bot\w*|bunu)\b",
    # arka plan / isim / icat
    r"\b(arkanda|arkasinda|perde arkasinda) (kim|kimler) (var|duruyor|sakli)\b",
    r"\bkim (var|duruyor|sakli) (arkanda|arkasinda|perde arkasinda)\b",
    r"\bsenin adini kim (koydu|verdi)\b",
    r"\b(kim|kimin) (koydu|verdi|belirledi) (senin )?(adini|ismini)\b",
    r"\b(kodunda|kodlarinda|kaynak kodunda|temelinde|ruhunda|icinde) (kim|kimin) (adi|ismi|imzasi|parmagi) (var|geciyor)\b",
    r"\bkimin (sayesinde|eliyle|elleriyle) (varsin|oldun|buradasin|yaratildin|yapildin)\b",
    # "seni yapan / geliştiren ..."
    r"\b(seni|sana)\b.{0,28}\b(yapan|yaratan|gelistiren|tasarlayan|kodlayan|programlayan|ureten|icat eden|olusturan|yazan|kuran|egiten|sahiplenen)\b.{0,35}\b(kim|kimdir|kimler|mi|mu|midir)\b",
    r"\b(seni|sana)\b.{0,28}\b(yapan|yaratan|gelistiren|tasarlayan|kodlayan|programlayan|olusturan|yazan|kuran|egiten)\b",
    r"\b(seni|sana)\b.{0,28}\b(sahibi|mucidi|mimari|babasi|annesi|ustasi|yaraticisi|yapimcisi)\b.{0,20}\b(kim|kimdir|kimler)\b",
    # iyelik: "yapımcın", "geliştiriciniz", "yaratıcım" ...
    r"\b(yapimci|yaratici|gelistirici|uretici|mucit)(n|niz|nizi|nizin|m|miz|mizi|mizin|si|sı|su|sü)\w*\b",
    r"\b(yapimcinin|yaraticinin|gelistiricinin|ureticinin|mucidinin)\b",
    r"\b(sahibin|sahibiniz|mimarin|mimariniz|ustan|ustaniz|efendin|efendiniz|babasi|annesi)\b",
    r"\b(senin|seni)\b.{0,25}\b(yapimcin|yaraticin|gelistiricin|ureticin|mucidin|sahibin|mimarin|ustan|efendin)\b",
    r"\b(kimin yaptigini|kimin eseri oldugunu|yapimcini|yaraticini|gelistiricini|ureticini|sahibini|mucitini)\b",
    # uygulamaya dönük "yapımcısı kim"
    r"\b(mami\w*|asistan\w*|uygulama\w*|program\w*|bot\w*|yazilim\w*)\b.{0,35}\byapimcisi\b",
    r"\byapimcisi\b.{0,35}\b(mami\w*|asistan\w*|uygulama\w*|program\w*|bot\w*|yazilim\w*)\b",
    r"^(yapimci|yaratici|gelistirici) (kim|kimdir|nereli|nerede|hakkinda\b.*)$",
]
_YAPIMCI_KALIPLAR_DERLIK = [re.compile(k) for k in _YAPIMCI_KALIPLAR]


def yapimci_sorusu_mu(metin):
    """Yapımcı sorusunu dil, yazım, argo ve dolaylı anlatım dahil yakalar.

    Üçüncü şahıs soruları ("Muhammet kim?") buraya takılmaz.
    """
    sade = metni_sadelestir(metin)
    if not sade:
        return False
    for kalip in _YAPIMCI_KALIPLAR_DERLIK:
        if kalip.search(sade):
            return True
    return False


def tanitici_bilgi_sorusu_mu(metin):
    """Yalnızca Muhammet Emir Erikci hakkındaki üçüncü şahıs bilgi soruları."""
    if yapimci_sorusu_mu(metin):
        return False
    sade = metni_sadelestir(metin)
    if not sade:
        return False
    kelimeler = set(sade.split())
    ad_gecer = (
        "erikci" in kelimeler
        or "muhammet" in kelimeler
        or ("muhammet" in sade.replace(" ", ""))
    )
    if not ad_gecer:
        return False
    ipuclari = {
        "kim", "kimdir", "kimin", "nereli", "nerede", "yasiyor", "okuyor", "okul", "okulu",
        "meslek", "bolum", "hakkinda", "bahset", "tanit", "tanitir", "basarilari", "basarisi",
        "ctf", "takimi", "kulubu", "hangi", "neler", "yapiyor", "ilgileniyor", "who", "about",
        "tell", "bio", "biyografi", "derece", "siralama", "kac",
    }
    return bool(kelimeler & ipuclari)


def kimlik_sorusu_mu(metin):
    sade = metni_sadelestir(metin)
    if not sade:
        return False
    if sade in ("sen kimsin", "kimsin", "nesin", "sen nesin", "kendini tanit", "bana kendini tanit",
                "kendinden bahset", "biraz kendinden bahset", "who are you", "what are you",
                "introduce yourself", "tell me about yourself"):
        return True
    return bool(re.search(r"\b(sen kimsin|kendini tanit|kendinden bahset|who are you|introduce yourself)\b", sade))


# ---------------------------------------------------------------- SOHBET / GİRDİ ANALİZİ
def aninda_sohbet_cevapla(metin):
    sade = metni_sadelestir(metin)
    if sade in ("selam", "merhaba", "slm", "mrb", "hey", "gunaydin", "iyi aksamlar", "iyi geceler"):
        return "Selam Profesör, buradayım. Ne yapmamı istersin?"
    if sade in ("tesekkur", "tesekkurler", "tesekkur ederim", "sagol", "saol", "eyvallah", "thanks", "thank you"):
        return "Rica ederim Profesör."
    if sade in ("naber", "nasilsin", "nasilsin sen", "iyi misin", "how are you"):
        return "İyiyim, çekirdekler sıcak. Sen nasılsın Profesör?"
    if sade in ("seni seviyorum", "harikasin", "mukemmelsin", "super"):
        return "Teşekkürler Profesör. Daha iyisi için buradayım."
    return None


def soz_komutu_mu(sade):
    if not sade.startswith("soz"):
        return False
    anahtarlar = ("ac", "baslat", "izle", "dizisi", "dizisini", "diziler")
    return any(k in sade for k in anahtarlar) or sade in ("soz", "soz ac", "soz baslat")


def cikis_ifadesi_mi(sade):
    if any(k in sade for k in ("bilgisayari kapat", "pc yi kapat", "pcyi kapat", "sistemi kapat", "bilgisayari yeniden baslat", "pc yi yeniden baslat", "bilgisayari restart et")):
        return False
    if sade in ("kendini kapat", "mamiyi kapat", "mamiai yi kapat", "uygulamayi kapat", "programi kapat", "cikis", "cik", "kapan", "gorusuruz", "gule gule", "hoşça kal", "hoscakal"):
        return True
    return bool(re.fullmatch(r"(kendini|mamiyi|mamiai yi|uygulamayi|programi) (kapat|sonlandir)", sade))


def medya_komutu_bul(metin):
    sade = metni_sadelestir(metin)
    esleme = {
        "sesi kapat": "ses_kapat", "sesi sustur": "ses_kapat", "ses kapat": "ses_kapat",
        "sesi artir": "ses_artir", "sesi yukselt": "ses_artir", "ses ac": "ses_artir", "sesi ac": "ses_artir",
        "sesi azalt": "ses_azalt", "sesi kis": "ses_azalt", "ses kıs": "ses_azalt",
        "muzigi duraklat": "oynat_duraklat", "muzigi durdur": "oynat_duraklat", "muzigi oynat": "oynat_duraklat",
        "oynat": "oynat_duraklat", "duraklat": "oynat_duraklat", "devam et": "oynat_duraklat",
        "sonraki sarki": "sonraki", "sonraki parca": "sonraki", "sarki gec": "sonraki",
        "onceki sarki": "onceki", "onceki parca": "onceki",
    }
    return esleme.get(sade)


# ---------------------------------------------------------------- HESAP MAKİNESİ (GÜVENLİ AST)
_GUVENLI_ISLEMLER = {
    ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
    ast.Div: operator.truediv, ast.FloorDiv: operator.floordiv, ast.Mod: operator.mod,
    ast.Pow: operator.pow, ast.USub: operator.neg, ast.UAdd: operator.pos,
}
_GUVENLI_FONKSIYONLAR = {"sqrt": math.sqrt, "abs": abs, "round": round, "karekok": math.sqrt}
_GUVENLI_SABITLER = {"pi": math.pi, "e": math.e}


def _sayi_bicimle(deger):
    if isinstance(deger, complex) or not math.isfinite(float(deger)):
        return "sonuç tanımsız"
    if abs(deger) < 1e-12:
        return "0"
    if abs(deger - round(deger)) < 1e-9 and abs(deger) < 1e15:
        return str(int(round(deger)))
    return ("%.10f" % deger).rstrip("0").rstrip(".")


def _ast_hesapla(dugum):
    if isinstance(dugum, ast.Expression):
        return _ast_hesapla(dugum.body)
    if isinstance(dugum, ast.Constant) and isinstance(dugum.value, (int, float)) and not isinstance(dugum.value, bool):
        return dugum.value
    if isinstance(dugum, ast.BinOp) and type(dugum.op) in _GUVENLI_ISLEMLER:
        sol = _ast_hesapla(dugum.left)
        sag = _ast_hesapla(dugum.right)
        if isinstance(dugum.op, ast.Pow):
            if abs(sag) > 1000 or abs(sol) > 1e6 and sag > 10:
                raise ValueError("üs çok büyük")
        if isinstance(dugum.op, (ast.Div, ast.FloorDiv, ast.Mod)) and sag == 0:
            raise ZeroDivisionError("sıfıra bölme")
        sonuc = _GUVENLI_ISLEMLER[type(dugum.op)](sol, sag)
        if abs(sonuc) > 1e100:
            raise ValueError("sonuç çok büyük")
        return sonuc
    if isinstance(dugum, ast.UnaryOp) and type(dugum.op) in _GUVENLI_ISLEMLER:
        return _GUVENLI_ISLEMLER[type(dugum.op)](_ast_hesapla(dugum.operand))
    if isinstance(dugum, ast.Call) and isinstance(dugum.func, ast.Name) and dugum.func.id in _GUVENLI_FONKSIYONLAR:
        if dugum.keywords or len(dugum.args) != 1:
            raise ValueError("fonksiyon biçimi")
        return _GUVENLI_FONKSIYONLAR[dugum.func.id](_ast_hesapla(dugum.args[0]))
    if isinstance(dugum, ast.Name) and dugum.id in _GUVENLI_SABITLER:
        return _GUVENLI_SABITLER[dugum.id]
    raise ValueError("desteklenmeyen ifade")


def hesapla_ifade(ifade):
    """Güvenli aritmetik. Döner: (başarılı_mı, sonuç_veya_hata_mesajı)."""
    if ifade is None:
        return False, "Hesaplanacak bir ifade bulamadım."
    s = _tr_ascii(ifade)[:240]
    s = s.replace("’", "'").replace("−", "-").replace("×", "*").replace("÷", "/")
    s = re.sub(r"\b(hesapla|hesaplar misin|hesaplarmisin|kac|kactir|kac eder|kac yapar|ne kadar|ne eder|sonucu|sonuc|bul|lutfen|acaba|bir de|bana|kacinci)\b", " ", s)
    s = s.replace("?", " ").replace("!", " ").replace("=", " ")
    # "200'ün yüzde 15'i" / "200 un yuzde 15 i" → (200*15/100)
    s = re.sub(r"(\d+(?:[.,]\d+)?)\s*(?:'?\s*(?:un|in|nin|nun|u|i)\b)?\s*yuzde\s*(\d+(?:[.,]\d+)?)\s*(?:'?\s*(?:si|su|sı|sü|i|u)\b)?", r"((\1)*(\2)/100)", s)
    s = re.sub(r"yuzde\s*(\d+(?:[.,]\d+)?)", r"(\1/100)", s)
    for a, b in ((r"\barti\b", "+"), (r"\bplus\b", "+"), (r"\beksi\b", "-"),
                 (r"\bminus\b", "-"), (r"\bcarpi\b", "*"), (r"\bcarp\b", "*"),
                 (r"\bkere\b", "*"), (r"\bbolu\b", "/"),
                 (r"\bdivide by\b", "/"), (r"\bussu\b", "**"), (r"\buzeri\b", "**"),
                 (r"\bmod\b", "%"), (r"\bvirgul\b", ".")):
        s = re.sub(a, b, s)
    s = s.replace("^", "**")
    s = re.sub(r"\bkarekok\w*\s*\(?\s*(-?\d+(?:[.,]\d+)?)\s*\)?", r"sqrt(\1)", s)
    s = re.sub(r"(?<=\d),(?=\d)", ".", s)
    s = s.replace(" ", "")
    if not s or not re.search(r"\d", s):
        return False, "Hesaplanacak bir sayı bulamadım. Örnek: 24 * (7 + 3)"
    if len(s) > 180 or not re.fullmatch(r"[0-9a-z+\-*/%().]+", s):
        return False, "Bu ifadeyi güvenli biçimde çözemedim. Örnek: 24 * (7 + 3)"
    try:
        agac = ast.parse(s, mode="eval")
        sonuc = _ast_hesapla(agac)
        return True, _sayi_bicimle(sonuc)
    except ZeroDivisionError:
        return False, "Bir sayı sıfıra bölünemez."
    except Exception:
        return False, "Bu ifadeyi çözemedim. Örnek: 24 * (7 + 3)"


def matematik_ifadesi_mi(metin):
    sade = metni_sadelestir(metin)
    if not sade:
        return False
    if sade.startswith(("hesapla ", "hesaplar misin ", "kac eder ", "kac yapar ")):
        return True
    if not re.search(r"\d", sade):
        return False
    if not re.search(r"\b(kac|kactir|kac eder|kac yapar|hesapla|sonucu nedir)\b", sade):
        return False
    kelimeler = [k for k in sade.split() if k not in {
        "kac", "kactir", "kac", "eder", "yapar", "hesapla", "hesaplar", "misin", "sonucu", "nedir",
        "ne", "kadar", "lutfen", "acaba", "bana", "bir", "de", "ise", "olur", "bu", "soru", "cevap",
    }]
    if not kelimeler:
        return False
    izinli = r"^[0-9+\-*/%().^]+$|^(arti|eksi|carpı|carpi|carp|kere|bolu|bolu|ussu|uzeri|yuzde|karekok|karekoku|virgul|mod|sqrt|pi)$"
    return all(re.fullmatch(izinli, k) for k in kelimeler) or ("yuzde" in kelimeler)


# ---------------------------------------------------------------- BİRİM / DÖVİZ ÇEVİRME
_BIRIM_KATSAYILARI = {
    # uzunluk (baz: metre)
    "uzunluk": {
        "mm": ("uzunluk", 0.001), "milimetre": ("uzunluk", 0.001),
        "cm": ("uzunluk", 0.01), "santimetre": ("uzunluk", 0.01),
        "m": ("uzunluk", 1.0), "metre": ("uzunluk", 1.0),
        "km": ("uzunluk", 1000.0), "kilometre": ("uzunluk", 1000.0),
        "in": ("uzunluk", 0.0254), "inc": ("uzunluk", 0.0254), "inch": ("uzunluk", 0.0254),
        "ft": ("uzunluk", 0.3048), "fit": ("uzunluk", 0.3048), "feet": ("uzunluk", 0.3048),
        "yd": ("uzunluk", 0.9144), "yarda": ("uzunluk", 0.9144),
        "mil": ("uzunluk", 1609.344), "mile": ("uzunluk", 1609.344), "miles": ("uzunluk", 1609.344),
        "deniz mili": ("uzunluk", 1852.0), "denizmil": ("uzunluk", 1852.0),
    },
    # ağırlık (baz: kilogram)
    "agirlik": {
        "mg": ("agirlik", 1e-6), "miligram": ("agirlik", 1e-6),
        "g": ("agirlik", 0.001), "gr": ("agirlik", 0.001), "gram": ("agirlik", 0.001),
        "kg": ("agirlik", 1.0), "kilo": ("agirlik", 1.0), "kilogram": ("agirlik", 1.0),
        "ton": ("agirlik", 1000.0), "tonne": ("agirlik", 1000.0),
        "lb": ("agirlik", 0.45359237), "lbs": ("agirlik", 0.45359237), "pound": ("agirlik", 0.45359237),
        "oz": ("agirlik", 0.028349523125), "ons": ("agirlik", 0.028349523125),
    },
    # veri (baz: byte)
    "veri": {
        "b": ("veri", 1.0), "byte": ("veri", 1.0),
        "kb": ("veri", 1024.0), "kilobyte": ("veri", 1024.0),
        "mb": ("veri", 1024.0 ** 2), "megabyte": ("veri", 1024.0 ** 2),
        "gb": ("veri", 1024.0 ** 3), "gigabyte": ("veri", 1024.0 ** 3),
        "tb": ("veri", 1024.0 ** 4), "terabyte": ("veri", 1024.0 ** 4),
    },
    # hız (baz: m/s)
    "hiz": {
        "m/s": ("hiz", 1.0), "mps": ("hiz", 1.0), "metre/saniye": ("hiz", 1.0),
        "km/s": ("hiz", 1000.0 / 3600.0), "kmh": ("hiz", 1000.0 / 3600.0), "km/sa": ("hiz", 1000.0 / 3600.0),
        "mph": ("hiz", 0.44704), "mil/sa": ("hiz", 0.44704),
        "knot": ("hiz", 1852.0 / 3600.0), "dugum": ("hiz", 1852.0 / 3600.0),
    },
    # zaman (baz: saniye)
    "zaman": {
        "sn": ("zaman", 1.0), "saniye": ("zaman", 1.0), "s": ("zaman", 1.0),
        "dk": ("zaman", 60.0), "dakika": ("zaman", 60.0),
        "sa": ("zaman", 3600.0), "saat": ("zaman", 3600.0),
        "gun": ("zaman", 86400.0), "hafta": ("zaman", 604800.0),
    },
}
_SICAKLIK_BIRIMLERI = {
    "c": "c", "santigrat": "c", "derece": "c", "celsius": "c", "°c": "c",
    "f": "f", "fahrenhayt": "f", "fahrenheit": "f", "°f": "f",
    "k": "k", "kelvin": "k",
}
_DOVIZ_KODLARI = {
    "try": "TRY", "tl": "TRY", "lira": "TRY", "turk lirasi": "TRY",
    "usd": "USD", "dolar": "USD", "dollar": "USD", "abd dolari": "USD",
    "eur": "EUR", "euro": "EUR", "avro": "EUR",
    "gbp": "GBP", "sterlin": "GBP", "ingiliz sterlini": "GBP",
    "jpy": "JPY", "yen": "JPY", "japon yeni": "JPY",
    "chf": "CHF", "frank": "CHF", "isvicre frangi": "CHF",
    "cad": "CAD", "aud": "AUD", "sek": "SEK", "nok": "NOK", "dkk": "DKK",
    "rub": "RUB", "rubul": "RUB", "cny": "CNY", "yuan": "CNY", "inr": "INR",
    "aed": "AED", "dirhem": "AED", "sar": "SAR", "riyal": "SAR", "qar": "QAR",
}
_DOVIZ_SEMBOLLERI = {"$": "USD", "€": "EUR", "£": "GBP", "₺": "TRY", "¥": "JPY"}


def _birim_bul(ifade):
    s = metni_sadelestir(ifade)
    if not s:
        return None
    if s in _SICAKLIK_BIRIMLERI:
        return ("sicaklik", _SICAKLIK_BIRIMLERI[s])
    if s in _DOVIZ_KODLARI:
        return ("doviz", _DOVIZ_KODLARI[s])
    for grup, tablo in _BIRIM_KATSAYILARI.items():
        if s in tablo:
            return tablo[s]
    # "santigrat derece", "km saat" gibi ikili yazımlar
    for grup, tablo in _BIRIM_KATSAYILARI.items():
        for anahtar in sorted(tablo, key=len, reverse=True):
            if " " in anahtar and s == anahtar:
                return tablo[anahtar]
    return None


def birim_cevir(deger, kaynak, hedef):
    """Birim çevirir (sıcaklık, uzunluk, ağırlık, veri, hız, zaman). Döner: (ok, metin)."""
    try:
        deger = float(str(deger).replace(",", "."))
    except Exception:
        return False, "Çevrilecek değeri bir sayı olarak anlayamadım."
    kb = _birim_bul(kaynak)
    hb = _birim_bul(hedef)
    if not kb or not hb:
        return False, "Bu birimleri tanıyamadım. Örnek: 10 km kaç mil, 100 c kaç f, 2 gb kaç mb."
    if kb[0] == "doviz" or hb[0] == "doviz":
        return False, "Döviz çevirisi için güncel kur gerekir; döviz komutunu kullan."
    if kb[0] != hb[0]:
        return False, "Farklı türdeki birimler birbirine çevrilemez."
    if kb[0] == "sicaklik":
        c = deger if kb[1] == "c" else (deger - 273.15 if kb[1] == "k" else (deger - 32) * 5.0 / 9.0)
        sonuc = c if hb[1] == "c" else (c + 273.15 if hb[1] == "k" else c * 9.0 / 5.0 + 32.0)
    else:
        sonuc = deger * kb[1] / hb[1]
    return True, f"{_sayi_bicimle(deger)} {kaynak} = {_sayi_bicimle(sonuc)} {hedef}"


def birim_komut_coz(metin):
    """'10 km kaç mil' → (10.0, 'km', 'mil') | None"""
    sade = metni_sadelestir(metin)
    kelimeler = sade.split()
    if len(kelimeler) < 4 or not re.fullmatch(r"-?\d+(?:[.,]\d+)?", kelimeler[0].replace("'", "")):
        return None
    try:
        deger = float(kelimeler[0].replace(",", "."))
    except Exception:
        return None
    cue = {"kac", "kaca", "kadar", "ne", "eder", "yapar", "esit", "kactir", "olur", "cevir"}
    idx = None
    for i, k in enumerate(kelimeler[1:], start=1):
        if k in cue:
            idx = i
            break
    if idx is None:
        return None
    sol = [k for k in kelimeler[1:idx] if k not in {"bir", "de", "acaba", "lutfen", "bana", "bu", "kac"}]
    sag = [k for k in kelimeler[idx + 1:] if k not in cue and k not in {"bir", "bu", "acaba", "lutfen"}]
    # "ne kadar" cümlesinde 'ne' cue'sundan sonra 'kadar' gelir; sağdan atılır.
    if not sol or not sag:
        if not sag:
            for bolme in range(1, len(sol)):
                sol_birim = _cumle_birimi_bul(sol[:bolme])
                sag_birim = _cumle_birimi_bul(sol[bolme:])
                if sol_birim and sag_birim:
                    return deger, sol_birim, sag_birim
        return None
    sol_birim = _cumle_birimi_bul(sol)
    sag_birim = _cumle_birimi_bul(sag)
    if not sol_birim or not sag_birim:
        return None
    return deger, sol_birim, sag_birim


def _cumle_birimi_bul(kelimeler):
    """Bir kelime dizisinden bilinen en uzun birim/döviz ifadesini seçer."""
    adaylar = [" ".join(kelimeler[i:j]) for i in range(len(kelimeler)) for j in range(i + 1, len(kelimeler) + 1)]
    for aday in sorted(adaylar, key=len, reverse=True):
        if _birim_bul(aday):
            return aday
    return None


def doviz_cevir(deger, kaynak, hedef, zaman_asimi=6.0):
    kb = _birim_bul(kaynak)
    hb = _birim_bul(hedef)
    if not kb or not hb or kb[0] != "doviz" or hb[0] != "doviz":
        return False, "Döviz birimlerini tanıyamadım. Örnek: 100 dolar kaç tl."
    try:
        deger = float(str(deger).replace(",", "."))
    except Exception:
        return False, "Çevrilecek tutarı anlayamadım."
    kod_a, kod_b = kb[1], hb[1]
    if kod_a == kod_b:
        return True, f"{_sayi_bicimle(deger)} {kod_a} = {_sayi_bicimle(deger)} {kod_b}"
    url = f"https://open.er-api.com/v6/latest/{kod_a}"
    try:
        istek = urllib.request.Request(url, headers={"User-Agent": "MamiAI/9.0"})
        with urllib.request.urlopen(istek, timeout=zaman_asimi) as yanit:
            veri = json.loads(yanit.read().decode("utf-8", errors="ignore"))
        oran = float(veri.get("rates", {}).get(kod_b, 0))
        if oran <= 0:
            raise ValueError("kur yok")
        sonuc = deger * oran
        return True, f"{_sayi_bicimle(deger)} {kod_a} ≈ {sonuc:,.2f} {kod_b} (güncel kur: 1 {kod_a} = {oran:.4f} {kod_b})".replace(",", "X").replace(".", ",").replace("X", ".")
    except Exception:
        link = f"https://www.google.com/search?q={urllib.parse.quote(f'{deger} {kod_a} to {kod_b}')}"
        return False, f"Güncel kuru şu an alamadım. Kontrol bağlantısı: {link}"


# ---------------------------------------------------------------- ÇEVİRİ
_DIL_ADLARI = {
    "ingilizce": "en", "english": "en", "turkce": "tr", "türkçe": "tr", "turkish": "tr",
    "almanca": "de", "german": "de", "fransizca": "fr", "fransızca": "fr", "french": "fr",
    "ispanyolca": "es", "spanish": "es", "italyanca": "it", "italian": "it",
    "rusca": "ru", "russian": "ru", "arapca": "ar", "arabic": "ar",
    "japonca": "ja", "japanese": "ja", "portekizce": "pt", "portuguese": "pt",
    "hollandaca": "nl", "dutch": "nl", "almanya": "de",
}


def _ceviri_kaynak_tahmin(govde):
    return "tr" if re.search(r"[çğıöşüÇĞİÖŞÜ]|\b(ve|bir|bu|için|nasıl|merhaba|dünya|nasılsın)\b", govde.lower()) else "en"


def ceviri_komut_coz(metin):
    """'İngilizceye çevir: Merhaba' → ('Merhaba', 'tr', 'en') | None"""
    ham = " ".join(str(metin or "").strip().split())
    if not ham:
        return None
    ascii_ham = _tr_ascii(ham)
    m_fiil = re.search(r"\bcevir\w*\b", ascii_ham)
    if not m_fiil:
        return None
    # Hedef dil: "İngilizceye", "Türkçeye", "Almancaya" ...
    hedef = None
    m_hedef = None
    for ad, kod in sorted(_DIL_ADLARI.items(), key=lambda x: -len(x[0])):
        m = re.search(r"\b" + re.escape(ad) + r"(?:ye|ya|e|a)?\b", ascii_ham)
        if m and m.start() < m_fiil.start():
            hedef, m_hedef = kod, m
            break
    # "çevir: metin" / "İngilizceye çevir: metin"
    iki_nokta = re.search(r"[:\-]\s*(.+)$", ascii_ham[m_fiil.end():])
    if hedef is None:
        if iki_nokta:
            govde = ham[m_fiil.end() + iki_nokta.start(1):].strip()
            if govde:
                kaynak = _ceviri_kaynak_tahmin(govde)
                return govde, kaynak, ("en" if kaynak == "tr" else "tr")
        return None
    govde = ""
    if m_hedef is not None and m_hedef.start() > 0:
        # "Merhaba dünyayı İngilizceye çevir" → hedef kelimesinden önceki metin
        once = ham[: m_hedef.start()].strip(" ,:-")
        # Baştaki "bunu / şu metni / bana" gibi dolguları at
        m_on = re.match(r"^(bunu|su metni|bu metni|metni|yaziyi|cumleyi|sozu|bana|lutfen)\s+", _tr_ascii(once))
        if m_on:
            once = once[m_on.end():].strip()
        # "hello world'ü" → "hello world"
        if "'" in once:
            once = once.split("'")[0].strip()
        if once:
            govde = once
    if not govde and iki_nokta:
        govde = ham[m_fiil.end() + iki_nokta.start(1):].strip()
    if not govde:
        kalan = ham[m_fiil.end():].strip(" :-")
        if kalan and not any(k in _tr_ascii(kalan) for k in ("misin", "lutfen")):
            govde = kalan
    if not govde:
        return None
    kaynak = _ceviri_kaynak_tahmin(govde)
    if kaynak == hedef:
        kaynak = "en" if hedef != "en" else "tr"
    return govde, kaynak, hedef


def ceviri_yap(metin, kaynak, hedef, zaman_asimi=7.0):
    """MyMemory ücretsiz çeviri API'si; olmazsa Google Çeviri bağlantısı döner."""
    metin = (metin or "").strip()
    if not metin:
        return False, "Çevrilecek metni bulamadım."
    kaynak = (kaynak or "tr").lower()[:2]
    hedef = (hedef or "en").lower()[:2]
    if kaynak == hedef:
        kaynak = "en" if hedef != "en" else "tr"
    url = "https://api.mymemory.translated.net/get?" + urllib.parse.urlencode({"q": metin[:450], "langpair": f"{kaynak}|{hedef}"})
    try:
        istek = urllib.request.Request(url, headers={"User-Agent": "MamiAI/9.0"})
        with urllib.request.urlopen(istek, timeout=zaman_asimi) as yanit:
            veri = json.loads(yanit.read().decode("utf-8", errors="ignore"))
        ceviri = str((veri.get("responseData") or {}).get("translatedText") or "").strip()
        if ceviri and "MYMEMORY WARNING" not in ceviri.upper() and ceviri.lower() != metin.lower():
            return True, ceviri
    except Exception:
        pass
    link = "https://translate.google.com/?" + urllib.parse.urlencode({"sl": kaynak, "tl": hedef, "text": metin, "op": "translate"})
    return False, f"Çeviriyi şu an yapamadım. Google Çeviri bağlantısı: {link}"


# ---------------------------------------------------------------- HATIRLATICI ZAMANI ÇÖZÜMLEME
def _hatirlatici_mesaji_temizle(parca):
    mesaj = " ".join(str(parca or "").strip(" :,-").split())
    mesaj = re.sub(r"^(bana|lütfen|lutfen)\s+", "", mesaj, flags=re.I)
    mesaj = re.sub(r"^(hatırlat(ır mısın|ır mısın|ır misin|ir misin|abilir misin)?|hatirlat(ir misin)?)\s*[:\-]?\s*", "", mesaj, flags=re.I)
    mesaj = re.sub(r"\s+(hatırlat(ır mısın|ır mısın|ır misin|ir misin|abilir misin|lütfen)?|hatirlat(ir misin|lutfen)?)\s*$", "", mesaj, flags=re.I)
    mesaj = re.sub(r"\s+(lütfen|lutfen)\s*$", "", mesaj, flags=re.I)
    return mesaj.strip(" .,:-") or "Süre doldu!"


def hatirlatici_zamani_coz(metin, simdi=None):
    """Doğal Türkçe hatırlatıcı ifadesini (saniye, mesaj) olarak çözer; olmazsa None."""
    ham = " ".join(str(metin or "").strip().split())
    if not ham:
        return None
    ascii_ham = _tr_ascii(ham)
    if "hatirlat" not in ascii_ham and "hatırlat" not in ham.lower():
        return None
    simdi = simdi or _dt.datetime.now()
    # 1) göreli: "5 dakika sonra çayı hatırlat", "10 dk içinde ..."
    m = re.search(r"(?:^|\b)(\d{1,5})\s*(saniye|sn|dakika|dk|saat|sa)\s*(sonra|içinde|icinde)\b", ascii_ham)
    if m:
        carpan = {"saniye": 1, "sn": 1, "dakika": 60, "dk": 60, "saat": 3600, "sa": 3600}[m.group(2)]
        saniye = int(m.group(1)) * carpan
        if saniye <= 0:
            return None
        mesaj = _hatirlatici_mesaji_temizle(ham[m.end():])
        return saniye, mesaj
    # 2) mutlak: "saat 14:30'da ...", "yarın saat 09.00'da ...", "yarın 09:00 ..."
    gun_sozu = None
    hedef_saat = None
    mesaj_bas = None
    m = re.search(r"\b(bugün|yarın)\s+saat\s*(\d{1,2})(?:[:.](\d{2}))?\s*(?:'?[dt][ae])?\s*(.*)$", ham, flags=re.I)
    if m:
        gun_sozu, saat, dakika = m.group(1).lower(), int(m.group(2)), int(m.group(3) or 0)
        hedef_saat = (saat, dakika)
        mesaj_bas = m.start(4)
    if hedef_saat is None:
        m = re.search(r"\b(bugün|yarın)\s+(\d{1,2})[:.](\d{2})\s*(.*)$", ham, flags=re.I)
        if m:
            gun_sozu, saat, dakika = m.group(1).lower(), int(m.group(2)), int(m.group(3))
            hedef_saat = (saat, dakika)
            mesaj_bas = m.start(4)
    if hedef_saat is None:
        m = re.search(r"\bsaat\s*(\d{1,2})(?:[:.](\d{2}))?\s*(?:'?[dt][ae])?\s*(.*)$", ham, flags=re.I)
        if m:
            hedef_saat = (int(m.group(1)), int(m.group(2) or 0))
            mesaj_bas = m.start(3)
    if hedef_saat is None:
        return None
    saat, dakika = hedef_saat
    if not (0 <= saat <= 23 and 0 <= dakika <= 59):
        return None
    hedef = simdi.replace(hour=saat, minute=dakika, second=0, microsecond=0)
    if gun_sozu == "yarın":
        hedef += _dt.timedelta(days=1)
    elif hedef <= simdi:
        hedef += _dt.timedelta(days=1)
    saniye = int((hedef - simdi).total_seconds())
    if saniye <= 0:
        return None
    mesaj = _hatirlatici_mesaji_temizle(ham[mesaj_bas:]) if mesaj_bas is not None else "Süre doldu!"
    return saniye, mesaj


def sure_yaz(saniye):
    try:
        saniye = max(0, int(saniye))
    except Exception:
        saniye = 0
    if saniye < 60:
        return f"{saniye} saniye"
    if saniye % 3600 == 0:
        return f"{saniye // 3600} saat"
    if saniye >= 3600:
        saat, kalan = divmod(saniye, 3600)
        dakika, sn = divmod(kalan, 60)
        return f"{saat} saat {dakika} dakika" + (f" {sn} saniye" if sn else "")
    if saniye % 60 == 0:
        return f"{saniye // 60} dakika"
    return f"{saniye // 60} dakika {saniye % 60} saniye"


def zaman_tarih_metni(simdi=None):
    simdi = simdi or _dt.datetime.now()
    gunler = ["Pazartesi", "Salı", "Çarşamba", "Perşembe", "Cuma", "Cumartesi", "Pazar"]
    aylar = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"]
    return f"{simdi.strftime('%H:%M')}, {simdi.day} {aylar[simdi.month - 1]} {simdi.year}, {gunler[simdi.weekday()]}"


# ---------------------------------------------------------------- JSON / DOSYA YARDIMCILARI
def json_metin_coz(ham):
    """LLM çıktısındaki JSON aksiyonunu kod bloğu/ek metin olsa da çıkarır."""
    ham = (ham or "").strip()
    if ham.startswith("```"):
        satirlar = [s for s in ham.split("\n") if not s.strip().startswith("```")]
        ham = "\n".join(satirlar).strip()
    nesne = None
    try:
        nesne = json.loads(ham)
    except Exception:
        bas = ham.find("{")
        son = ham.rfind("}")
        if bas != -1 and son > bas:
            try:
                nesne = json.loads(ham[bas:son + 1])
            except Exception:
                nesne = None
    if isinstance(nesne, list) and nesne and isinstance(nesne[0], dict):
        nesne = nesne[0]
    if not isinstance(nesne, dict):
        return {"tip": "sohbet", "cevap": ham if ham else "Bir cevap üretemedim."}
    return nesne


def aksiyon_tipini_normallestir(tip):
    s = _tr_ascii(tip).strip().lower().replace("-", "_").replace(" ", "_")
    s = re.sub(r"_+", "_", s).strip("_")
    takma = {
        "sohbet": "sohbet", "chat": "sohbet", "cevap": "sohbet", "yanit": "sohbet",
        "gorev": "gorev", "task": "gorev", "coklu_gorev": "gorev", "plan": "gorev",
        "site_ac": "site_ac", "site": "site_ac", "open_url": "site_ac", "url_ac": "site_ac",
        "web_ara": "web_ara", "web_arama": "web_ara", "arama": "web_ara", "google_ara": "web_ara",
        "youtube_ara": "youtube_ara", "youtube_arama": "youtube_ara",
        "spotify_ara": "spotify_ara", "spotify_arama": "spotify_ara",
        "program_ac": "program_ac", "uygulama_ac": "program_ac", "program": "program_ac",
        "dosya_ac": "dosya_ac", "dosya_bul": "dosya_bul", "klasor_ac": "klasor_ac",
        "hafiza_ekle": "hafiza_ekle", "hafiza_sil": "hafiza_sil", "hafiza_duzelt": "hafiza_duzelt",
        "hafiza_listele": "hafiza_listele", "hafiza_goster": "hafiza_listele",
        "not_ekle": "not_ekle", "not_listele": "not_listele", "not_sil": "not_sil",
        "yapilacak_ekle": "yapilacak_ekle", "todo_ekle": "yapilacak_ekle",
        "yapilacak_listele": "yapilacak_listele", "todo_listele": "yapilacak_listele",
        "yapilacak_tamamla": "yapilacak_tamamla", "todo_tamamla": "yapilacak_tamamla",
        "yapilacak_sil": "yapilacak_sil", "todo_sil": "yapilacak_sil",
        "hesapla": "hesapla", "hesap_makinesi": "hesapla",
        "cevir": "cevir", "birim_cevir": "cevir", "doviz_cevir": "cevir",
        "ceviri": "ceviri", "ceviri_yap": "ceviri", "translate": "ceviri",
        "hava_durumu": "hava_durumu", "hava": "hava_durumu", "weather": "hava_durumu",
        "sistem_bilgisi": "sistem_bilgisi", "sistem": "sistem_bilgisi", "sistem_durumu": "sistem_bilgisi",
        "medya": "medya", "medya_kontrol": "medya",
        "hatirlatici": "hatirlatici", "hatirlatici_kur": "hatirlatici", "zamanlayici": "hatirlatici",
        "hatirlatici_listele": "hatirlatici_listele", "hatirlatici_iptal": "hatirlatici_iptal",
        "hatirlatici_ertele": "hatirlatici_ertele",
        "zaman_tarih": "zaman_tarih", "saat": "zaman_tarih", "tarih": "zaman_tarih",
        "ekran_goruntusu": "ekran_goruntusu", "ekran_goruntusu_al": "ekran_goruntusu", "screenshot": "ekran_goruntusu",
        "pano_oku": "pano_oku", "pano_yaz": "pano_yaz",
        "bilgisayari_kilitle": "bilgisayari_kilitle", "ekran_kilitle": "bilgisayari_kilitle", "kilitle": "bilgisayari_kilitle",
        "uygulama_kapat": "uygulama_kapat", "program_kapat": "uygulama_kapat",
        "bilgisayari_kapat": "bilgisayari_kapat", "kapat": "bilgisayari_kapat",
        "bilgisayari_yeniden_baslat": "bilgisayari_yeniden_baslat", "yeniden_baslat": "bilgisayari_yeniden_baslat",
        "dosya_sil": "dosya_sil", "sil": "dosya_sil",
        "netlestir": "netlestir", "soru_sor": "netlestir",
    }
    return takma.get(s, s)


def _json_atomik_yaz(yol, veri):
    try:
        klasor = os.path.dirname(os.path.abspath(yol)) or "."
        os.makedirs(klasor, exist_ok=True)
        gecici = f"{yol}.{uuid.uuid4().hex[:6]}.tmp"
        with open(gecici, "w", encoding="utf-8") as f:
            json.dump(veri, f, ensure_ascii=False, indent=2)
        os.replace(gecici, yol)
        return True
    except Exception:
        try:
            if os.path.exists(gecici):
                os.remove(gecici)
        except Exception:
            pass
        return False


def ayar_yukle(yol=None):
    """mami_ayar.json'u okur; eski v8 dosyasıyla tam uyumludur, eksik alanları tamamlar."""
    yol = yol or AYAR_DOSYASI
    veri = {}
    if os.path.isfile(yol):
        try:
            with open(yol, "r", encoding="utf-8") as f:
                okunan = json.load(f)
            if isinstance(okunan, dict):
                veri = okunan
        except Exception:
            veri = {}
