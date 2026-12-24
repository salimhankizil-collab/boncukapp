"""Mini dizi bölüm iskeleti: zaman çizelgesi, ağız oynatma, kare üretimi ve videoya dökme (her bölüm bunu kullanır)."""
from __future__ import annotations

import importlib
import pathlib
import subprocess
import sys
from multiprocessing import Pool

import cv2
import numpy as np

import dizi_ses
import motor
from dizi_ciz import FPS, H, W, altyazi, altyazi_grupla, film, yaz


class Bolum:
    def __init__(self, metin, klasor, cikti, ad, vurgu=None, sade=(), vinyet=0.55):
        self.klasor, self.cikti, self.ad = pathlib.Path(klasor), pathlib.Path(cikti), ad
        self.T, self.cekim, self.kelime, self.sesler = dizi_ses.zaman_cizelgesi(metin.BLOKLAR, metin.SESLER, self.klasor / "ses")
        self.BAS = {a: t for t, a in self.cekim}
        self.SON = {a: (self.cekim[i + 1][0] if i + 1 < len(self.cekim) else self.T) for i, (_, a) in enumerate(self.cekim)}
        self.grup = altyazi_grupla(self.kelime)
        self.zarf = [(t, motor.zarf(s), kim) for t, s, kim in self.sesler]
        self.vurgu, self.sade, self.vinyet, self.FN = vurgu, set(sade), vinyet, {}

    def k(self, kelime, sira=0):
        """Bir kelimenin söylendiği an."""
        return [k[0] for k in self.kelime if k[2].strip(".,!?:") == kelime][sira]

    def agiz(self, kim, t):
        for t0, e, k in self.zarf:
            i = int((t - t0) * 30)
            if k == kim and 0 <= i < len(e):
                return float(min(1, max(0, e[i] * 1.25 - 0.1)))
        return 0.0

    def cekim_ad(self, m):
        return next((a for t, a in reversed(self.cekim) if t <= m + 1e-6), self.cekim[0][1])

    def kare(self, n):
        m = n / FPS
        ad = self.cekim_ad(m)
        t = max(0.0, m - self.BAS[ad])
        c = np.ascontiguousarray(self.FN[ad](t, min(1.0, t / (self.SON[ad] - self.BAS[ad])), m))
        c = film(c, n, 0.4 if ad in self.sade else self.vinyet, 0.55)
        if ad not in self.sade:
            altyazi(c, self.grup, m, vurgu=self.vurgu)
        if m > self.T - 0.4:
            c = (c * max(0.0, (self.T - m) / 0.4)).astype(np.uint8)
        return c

    def tablo(self, anlar, yol, sutun=8, en=240):
        """anlar: [(etiket, mutlak sn)] -> tek resimde küçük kareler."""
        ks = []
        for ad, t in anlar:
            k = cv2.resize(self.kare(int(t * FPS)), (en, en * 16 // 9), interpolation=cv2.INTER_AREA)
            yaz(k, ad, 5, 20, 17, (255, 255, 255), 3, hiza="sol")
            ks.append(k)
        while len(ks) % sutun:
            ks.append(np.zeros_like(ks[0]))
        cv2.imwrite(str(yol), cv2.cvtColor(np.vstack([np.hstack(ks[i:i + sutun]) for i in range(0, len(ks), sutun)]), cv2.COLOR_RGB2BGR))

    def uret(self, modul, ses_yap, islem=5, parca=12):
        self.cikti.mkdir(parents=True, exist_ok=True)
        sinir = np.linspace(0, int(self.T * FPS), parca + 1).astype(int)
        wav = ses_yap(self.cikti / f"_{self.ad}_ses.wav")  # önce ses: eksik varsa çizime hiç başlama
        with Pool(islem) as havuz:
            yollar = havuz.map(_parca, [(modul, str(self.klasor), str(self.cikti), f"{self.ad}_{i:02d}", a, b) for i, (a, b) in enumerate(zip(sinir, sinir[1:]))], chunksize=1)
        liste, son = self.cikti / f"_{self.ad}_liste.txt", self.cikti / f"{self.ad}.mp4"
        liste.write_text("".join(f"file '{pathlib.Path(p).name}'\n" for p in yollar), encoding="utf-8")
        subprocess.run([motor.FFMPEG, "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(liste), "-i", str(wav), "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                        "-shortest", "-movflags", "+faststart", str(son)], check=True)
        for p in [*yollar, wav, liste]:
            pathlib.Path(p).unlink()
        print("bitti", son.name, round(self.T, 1), "sn")
        return son


def _parca(is_):
    modul, klasor, cikti, i, n0, n1 = is_
    if klasor not in sys.path:
        sys.path.insert(0, klasor)
    cv2.setNumThreads(1)
    kare = importlib.import_module(modul).B.kare
    yol = pathlib.Path(cikti) / f"_{i}.mp4"
    p = subprocess.Popen([motor.FFMPEG, "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264",
                          "-preset", "medium", "-crf", "21", "-pix_fmt", "yuv420p", str(yol)], stdin=subprocess.PIPE)
    for n in range(n0, n1):
        p.stdin.write(kare(n).tobytes())
    p.stdin.close()
    if p.wait():
        raise RuntimeError("ffmpeg hata verdi")
    return str(yol)
