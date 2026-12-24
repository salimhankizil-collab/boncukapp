"""Mini dizi seslendirmesi: ElevenLabs'ten ses + harf zamanları alır, çekim ve kelime zaman çizelgesi çıkarır.

Ses dosyaları ve zamanlar bölüm klasöründe saklanır; metin değişmedikçe yeniden istek yapılmaz (karakter hakkı harcanmaz).
"""
from __future__ import annotations

import base64
import hashlib
import json
import os
import re
import time
import urllib.request

import numpy as np

import motor

MODEL = "eleven_v3"
SR = motor.SR


def vox_ad(metin, kim):
    return hashlib.md5(f"vox|{kim}|{metin}".encode()).hexdigest()[:14]


def _iste(metin, ses_id, klasor):
    if ses_id.startswith("vox:"):  # açık kaynak ses (VoxCPM2): dosyaları bulut görevi önceden üretir
        ad = vox_ad(metin, ses_id[4:])
        mp3, js = klasor / f"{ad}.mp3", klasor / f"{ad}.json"
        if not (mp3.exists() and js.exists()):
            if os.environ.get("SAHTE_SES"):  # sahneleri ses gelmeden denemek için: 14 harf/sn
                z = [i / 14 for i in range(len(metin) + 1)]
                return np.full(int(z[-1] * SR), 0.05, np.float32), {"characters": list(metin), "character_start_times_seconds": z[:-1], "character_end_times_seconds": z[1:]}
            raise FileNotFoundError(f"ses henüz üretilmedi: {ses_id} | {metin}")
        return motor._mp3_np(mp3), json.loads(js.read_text(encoding="utf-8"))
    ad = hashlib.md5(f"{MODEL}|{ses_id}|{metin}".encode()).hexdigest()[:14]
    mp3, js = klasor / f"{ad}.mp3", klasor / f"{ad}.json"
    if not (mp3.exists() and js.exists()):
        govde = {"text": metin, "model_id": MODEL, "voice_settings": {"stability": 0.5, "similarity_boost": 0.8}}
        for deneme in range(3):
            try:
                istek = urllib.request.Request(
                    f"https://api.elevenlabs.io/v1/text-to-speech/{ses_id}/with-timestamps?output_format=mp3_44100_128",
                    data=json.dumps(govde).encode("utf-8"),
                    headers={"xi-api-key": motor._eleven_anahtar(), "Content-Type": "application/json"})
                with urllib.request.urlopen(istek, timeout=120) as r:
                    d = json.loads(r.read())
                break
            except Exception:  # noqa: BLE001
                if deneme == 2:
                    raise
                time.sleep(4 * (deneme + 1))
        mp3.write_bytes(base64.b64decode(d["audio_base64"]))
        js.write_text(json.dumps(d["alignment"], ensure_ascii=False), encoding="utf-8")
    return motor._mp3_np(mp3), json.loads(js.read_text(encoding="utf-8"))


def zaman_cizelgesi(bloklar, sesler, klasor, bas=0.25):
    """Döndürür: toplam süre, çekimler [(t, ad)], kelimeler [(t0, t1, kelime, konuşan)], sesler [(t, örnekler, konuşan)]."""
    klasor.mkdir(parents=True, exist_ok=True)
    t, cekimler, kelimeler, parcalar = bas, [], [], []
    for kim, ham, bosluk in bloklar:
        if kim == "_":
            for ad in re.findall(r"\{(\w+)\}", ham):
                cekimler.append((t, ad))
            t += bosluk
            continue
        # işaretleri çıkar, temiz metindeki yerlerini tut
        temiz, isaret = "", []
        for parca in re.split(r"(\{\w+\})", ham):
            if parca.startswith("{"):
                isaret.append((len(temiz), parca[1:-1]))
            else:
                temiz += parca
        ses, hiza = _iste(temiz, sesler[kim], klasor)
        harf, b0, b1 = hiza["characters"], hiza["character_start_times_seconds"], hiza["character_end_times_seconds"]
        assert "".join(harf) == temiz, "ses servisi metni farklı böldü"
        dolu = np.where(np.abs(ses) > 0.012)[0]
        kes = max(0, dolu[0] - int(0.04 * SR)) / SR if len(dolu) else 0.0
        son = min(len(ses), dolu[-1] + int(0.12 * SR)) if len(dolu) else len(ses)
        ses = ses[int(kes * SR):son]
        ses = ses / (np.sqrt(np.mean(ses[np.abs(ses) > 0.02] ** 2)) + 1e-6) * 0.16  # blokların ses düzeyi eşit olsun
        parcalar.append((t, ses.astype(np.float32), kim))
        for yer, ad in isaret:
            j = yer
            while j < len(temiz) and (temiz[j] == "[" or temiz[j].isspace()):  # [whispers] gibi yönergeleri atla
                j = temiz.index("]", j) + 1 if temiz[j] == "[" else j + 1
            cekimler.append((t if yer == 0 else t + max(0.0, b0[min(j, len(b0) - 1)] - kes) - 0.06, ad))
        gizli = [False] * len(temiz)
        for m in re.finditer(r"\[[^\]]*\]", temiz):
            for j in range(*m.span()):
                gizli[j] = True
        for m in re.finditer(r"\S+", temiz):
            if not gizli[m.start()]:
                kelimeler.append((t + max(0.0, b0[m.start()] - kes), t + b1[m.end() - 1] - kes, m.group(), kim))
        t += len(ses) / SR + bosluk
    return t, cekimler, kelimeler, parcalar
