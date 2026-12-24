"""Mini dizi çizim motoru (dikey 1080x1920): vektör şekiller, konuşan karakterler, ışık, donmuş dünya rengi.

Her şey her karede cv2 ile çizilir (kenar yumuşatmalı), bu yüzden karakterler her ölçekte keskindir:
aynı karakter hem uzak planda hem yakın çekimde kullanılır.
"""
from __future__ import annotations

import math
from functools import lru_cache

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1080, 1920, 30
_K = 16  # cv2 alt piksel ölçeği (shift=4)


# ---------------------------------------------------------------- temel şekiller
def karis(a, b, u):
    return tuple(int(x + (y - x) * u) for x, y in zip(a, b))


def yumusak(u):
    u = min(1.0, max(0.0, u))
    return u * u * (3 - 2 * u)


def poli(c, pts, renk):
    cv2.fillPoly(c, [np.round(np.asarray(pts, np.float64) * _K).astype(np.int32).reshape(-1, 1, 2)], renk, cv2.LINE_AA, 4)


def egri(pts, n=8, kapali=True):
    """Noktalardan geçen yumuşak eğri (Catmull-Rom)."""
    p = np.asarray(pts, np.float64)
    if kapali:
        q = np.vstack([p[-1], p, p[0], p[1]])
    else:
        q = np.vstack([p[0], p, p[-1]])
    u = np.linspace(0, 1, n, endpoint=False)[:, None]
    out = [0.5 * ((2 * q[i]) + (q[i + 1] - q[i - 1]) * u + (2 * q[i - 1] - 5 * q[i] + 4 * q[i + 1] - q[i + 2]) * u ** 2
                  + (3 * q[i] - q[i - 1] - 3 * q[i + 1] + q[i + 2]) * u ** 3) for i in range(1, len(q) - 2)]
    r = np.vstack(out)
    return r if kapali else np.vstack([r, p[-1]])


def sekil(c, pts, renk, n=8):
    poli(c, egri(pts, n), renk)


def elips(c, x, y, rx, ry, renk, aci=0.0):
    t = np.linspace(0, 2 * np.pi, 40, endpoint=False)
    a = math.radians(aci)
    ex, ey = rx * np.cos(t), ry * np.sin(t)
    poli(c, np.stack([x + ex * math.cos(a) - ey * math.sin(a), y + ex * math.sin(a) + ey * math.cos(a)], 1), renk)


def kapsul(c, a, b, r1, r2, renk):
    """Uçları yuvarlak, incelen kol/bacak parçası."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = b - a
    n = np.array([-d[1], d[0]]) / (np.hypot(*d) + 1e-6)
    poli(c, [a + n * r1, b + n * r2, b - n * r2, a - n * r1], renk)
    elips(c, a[0], a[1], r1, r1, renk)
    elips(c, b[0], b[1], r2, r2, renk)


def cizgi(c, pts, kalinlik, renk, yumusat=True):
    p = egri(pts, 8, False) if yumusat and len(pts) > 2 else np.asarray(pts, float)
    cv2.polylines(c, [np.round(p * _K).astype(np.int32).reshape(-1, 1, 2)], False, renk, max(1, int(round(kalinlik))),
                  cv2.LINE_AA, 4)


def saydam(c, pts, renk, alfa):
    """Yarı saydam çokgen (gölge, cam yansıması)."""
    p = np.asarray(pts, float)
    x0, y0 = np.maximum(np.floor(p.min(0)).astype(int) - 2, 0)
    x1, y1 = min(c.shape[1], int(p[:, 0].max()) + 3), min(c.shape[0], int(p[:, 1].max()) + 3)
    if x1 <= x0 or y1 <= y0:
        return
    ust = c[y0:y1, x0:x1].copy()
    poli(ust, p - [x0, y0], renk)
    c[y0:y1, x0:x1] = cv2.addWeighted(ust, alfa, c[y0:y1, x0:x1], 1 - alfa, 0)


@lru_cache(maxsize=64)
def _hale(r):
    y, x = np.mgrid[-r:r, -r:r].astype(np.float32)
    return np.clip(1 - np.sqrt(x * x + y * y) / r, 0, 1)[..., None] ** 2


def isik(c, x, y, r, renk, guc=1.0):
    """Yumuşak ışık halesi (toplamalı)."""
    r = max(4, int(r))
    h = _hale(r)
    x, y = int(x) - r, int(y) - r
    x0, y0, x1, y1 = max(0, x), max(0, y), min(c.shape[1], x + 2 * r), min(c.shape[0], y + 2 * r)
    if x1 <= x0 or y1 <= y0:
        return
    b = c[y0:y1, x0:x1].astype(np.float32) + h[y0 - y:y1 - y, x0 - x:x1 - x] * (np.array(renk, np.float32) * guc)
    c[y0:y1, x0:x1] = np.minimum(b, 255).astype(np.uint8)


def gecis(ust, alt, h=H, w=W):
    ys = np.linspace(0, 1, h)[:, None, None]
    g = np.array(ust, np.float32) * (1 - ys) + np.array(alt, np.float32) * ys
    g = np.repeat(g, w, 1) + np.random.default_rng(1).uniform(-1.2, 1.2, (h, w, 1))  # bantlaşmayı önler
    return np.clip(g, 0, 255).astype(np.uint8)


@lru_cache(maxsize=16)
def font(boyut, ad="seguibl.ttf"):
    return ImageFont.truetype(f"C:/Windows/Fonts/{ad}", boyut)


@lru_cache(maxsize=512)
def yazi_resmi(metin, boyut, renk, kontur=0, kontur_renk=(0, 0, 0), ad="seguibl.ttf"):
    f = font(boyut, ad)
    x0, y0, x1, y1 = f.getbbox(metin, stroke_width=kontur, anchor="ls")
    im = Image.new("RGBA", (x1 - x0 + 4, y1 - y0 + 4), (*kontur_renk, 0))
    ImageDraw.Draw(im).text((2 - x0, 2 - y0), metin, font=f, fill=(*renk, 255), stroke_width=kontur,
                            stroke_fill=(*kontur_renk, 255), anchor="ls")
    return np.array(im), x0 - 2, y0 - 2


def yaz(c, metin, x, y, boyut, renk, kontur=0, alfa=1.0, hiza="orta", kontur_renk=(0, 0, 0), ad="seguibl.ttf"):
    """y: yazının taban çizgisi. Genişliği döndürür."""
    im, ox, oy = yazi_resmi(metin, boyut, renk, kontur, kontur_renk, ad)
    h, w = im.shape[:2]
    x = int(x - w / 2) if hiza == "orta" else int(x + ox)
    y = int(y + oy)
    x0, y0, x1, y1 = max(0, x), max(0, y), min(c.shape[1], x + w), min(c.shape[0], y + h)
    if x1 > x0 and y1 > y0 and alfa > 0.01:
        p = im[y0 - y:y1 - y, x0 - x:x1 - x]
        a = p[..., 3:].astype(np.float32) / 255 * alfa
        c[y0:y1, x0:x1] = (c[y0:y1, x0:x1] * (1 - a) + p[..., :3] * a).astype(np.uint8)
    return w


# ---------------------------------------------------------------- karakterler
KISILER = {
    "mert": dict(ten=(226, 172, 138), golge=(176, 118, 98), sac=(38, 28, 34), sac_isik=(74, 56, 62), goz=(92, 62, 40),
                 ust=(34, 48, 84), ust_golge=(22, 31, 58), alt=(26, 28, 40), ayakkabi=(16, 16, 22)),
    "cihan": dict(ten=(218, 160, 130), golge=(166, 106, 88), sac=(66, 62, 68), sac_isik=(116, 112, 118), goz=(62, 74, 82),
                  ust=(58, 54, 66), ust_golge=(38, 35, 45), alt=(44, 41, 52), ayakkabi=(20, 18, 20)),
    "zehra": dict(ten=(224, 172, 142), golge=(172, 118, 100), sac=(82, 58, 50), sac_isik=(132, 108, 100), goz=(82, 58, 42),
                  ust=(66, 134, 138), ust_golge=(44, 96, 102), alt=(52, 56, 70), ayakkabi=(218, 218, 222)),
}


def _yuz_hatti(kim):
    if kim == "cihan":
        return [(-96, -62), (-104, 2), (-98, 64), (-72, 116), (-28, 142), (28, 142), (72, 116), (98, 64), (104, 2), (96, -62),
                (50, -112), (-50, -112)]
    if kim == "zehra":
        return [(-88, -60), (-94, 0), (-84, 58), (-56, 104), (-18, 130), (18, 130), (56, 104), (84, 58), (94, 0), (88, -60),
                (46, -108), (-46, -108)]
    return [(-90, -60), (-95, 0), (-88, 58), (-62, 106), (-22, 136), (22, 136), (62, 106), (88, 58), (95, 0), (90, -60),
            (48, -110), (-48, -110)]


def kafa(c, kim, x, y, s=1.0, yon=0.25, agiz=0.0, kirp=0.0, bakis=(0.0, 0.0), kas=0.0, egim=0.0, gulus=0.0, donuk=False):
    """Başı çizer. (x, y) yüzün ortası; s=1 iken baş yaklaşık 250 px. yon: -1 sola, 1 sağa.
    kas: +1 öfkeli, -1 üzgün. agiz: 0-1 açıklık. donuk: buz gibi donmuş (kırpmaz, konuşmaz)."""
    k = KISILER[kim]
    a = math.radians(egim)
    ca, sa = math.cos(a) * s, math.sin(a) * s

    def T(pts):
        p = np.asarray(pts, float).reshape(-1, 2)
        return np.stack([x + p[:, 0] * ca - p[:, 1] * sa, y + p[:, 0] * sa + p[:, 1] * ca], 1)

    if donuk:
        agiz, kirp = 0.0, 0.0
    fx = yon * 24
    hat = _yuz_hatti(kim)
    hat = [(px + yon * 9 * (1 if py > 40 else 0.4), py) for px, py in hat]
    yan = 1 if yon >= 0 else -1
    # arka saç
    if kim == "mert":
        sekil(c, T([(-104, -30), (-112, -92), (-80, -148), (-20, -170), (48, -164), (98, -128), (112, -70), (104, -20)]), k["sac"])
    elif kim == "cihan":
        sekil(c, T([(-106, 0), (-110, -78), (-74, -132), (0, -150), (74, -132), (110, -78), (106, 0)]), k["sac"])
    else:
        elips(c, *T([(-yan * 78, -118)])[0], 52 * s, 48 * s, k["sac"])
        elips(c, *T([(-yan * 86, -128)])[0], 26 * s, 20 * s, k["sac_isik"], egim - 30)
        sekil(c, T([(-104, 34), (-112, -50), (-84, -126), (0, -152), (84, -126), (112, -50), (104, 34), (80, 60), (-80, 60)]), k["sac"])
    # kulaklar
    for t in (-1, 1):
        if t * yan < 0 or abs(yon) < 0.5:
            elips(c, *T([(t * 97 + yon * 4, 14)])[0], 17 * s, 27 * s, k["golge"], egim)
    # yüz + yandan gölge
    yuz = egri(hat, 8)
    poli(c, T(yuz), k["ten"])
    sag = yuz[yuz[:, 0] * -yan > 0]  # ışık baktığı yönden gelir, arkası gölgede
    ic = np.stack([sag[:, 0] * 0.60 - yan * 6, sag[:, 1] * 0.985], 1)
    sira = np.argsort(sag[:, 1])
    poli(c, T(np.vstack([sag[sira], ic[sira][::-1]])), k["golge"])
    # yanak ve göz altı
    if kim == "zehra":
        for t in (-1, 1):
            cizgi(c, T([(t * 58 + fx, 26), (t * 42 + fx, 34), (t * 26 + fx, 30)]), 3 * s, k["golge"])
        cizgi(c, T([(fx * 1.1 - 40, 52), (fx * 1.1 - 50, 74), (fx * 1.1 - 46, 92)]), 3 * s, k["golge"])
        cizgi(c, T([(fx * 1.1 + 40, 52), (fx * 1.1 + 50, 74), (fx * 1.1 + 46, 92)]), 3 * s, k["golge"])
    # burun
    poli(c, T([(fx * 1.25, 0), (fx * 1.25 + yan * 22, 44), (fx * 1.25 - yan * 9, 47)]), k["golge"])
    # gözler
    for t in (-1, 1):
        gx, gy = t * 41 + fx, 4
        gen = 28 * (0.82 if t * yan > 0 and abs(yon) > 0.4 else 1.0)
        yk = (17 if kim != "cihan" else 13) * (1 - 0.94 * kirp) + 0.8
        poli(c, T(egri([(gx - gen, gy + 2), (gx - gen * 0.4, gy - yk), (gx + gen * 0.4, gy - yk), (gx + gen, gy + 1),
                        (gx + gen * 0.4, gy + yk * 0.72), (gx - gen * 0.4, gy + yk * 0.72)], 6)), (238, 236, 232))
        if kirp < 0.7:
            ix, iy = gx + bakis[0] * 11 + yon * 5, gy + bakis[1] * 6 - 1
            r = min(12.5, yk * 0.92)
            elips(c, *T([(ix, iy)])[0], r * s, r * s, k["goz"])
            elips(c, *T([(ix, iy)])[0], r * 0.55 * s, r * 0.55 * s, (18, 14, 16))
            elips(c, *T([(ix - 4, iy - 4)])[0], 3.4 * s, 3.4 * s, (255, 255, 255))
        cizgi(c, T([(gx - gen - 2, gy + 1), (gx - gen * 0.4, gy - yk - 1), (gx + gen * 0.4, gy - yk - 1), (gx + gen + 2, gy)]),
              6 * s, (34, 24, 28))
        # kaş
        ic_y, dis_y = -34 + 13 * max(0, kas) - 13 * max(0, -kas), -36 - 6 * max(0, kas) + 9 * max(0, -kas)
        p = [(gx - t * 24, ic_y), (gx + t * 4, (ic_y + dis_y) / 2 - 7), (gx + t * 33, dis_y + 2)]
        cizgi(c, T(p), (13 if kim == "mert" else 11 if kim == "cihan" else 7) * s, k["sac"] if kim != "cihan" else (52, 48, 54))
    # ağız
    mx, my = fx * 1.05, 88
    if agiz > 0.08:
        yk = 5 + 25 * agiz
        g = 33 - 5 * agiz
        poli(c, T(egri([(mx - g, my), (mx, my - 5 - yk * 0.22), (mx + g, my), (mx, my + yk)], 8)), (74, 24, 30))
        poli(c, T([(mx - g * 0.62, my - 3), (mx + g * 0.62, my - 3), (mx + g * 0.5, my + 4 + yk * 0.1), (mx - g * 0.5, my + 4 + yk * 0.1)]),
             (236, 232, 226))
    else:
        cizgi(c, T([(mx - 30, my - 7 * gulus + 1), (mx, my + 5 * gulus), (mx + 30, my - 7 * gulus + 1)]), 6 * s, (112, 54, 54))
    if kim != "cihan":
        cizgi(c, T([(mx - 14, my + 19 + 16 * agiz), (mx + 14, my + 19 + 16 * agiz)]), 4 * s, k["golge"])
    # bıyık, sakal
    if kim == "cihan":
        poli(c, T(egri([(mx - 44, 78), (mx - 22, 62), (mx, 68), (mx + 22, 62), (mx + 44, 78), (mx + 20, 78), (mx, 80), (mx - 20, 78)], 6)), k["sac"])
    # ön saç
    if kim == "mert":
        sekil(c, T([(-104, -34), (-104, -96), (-70, -142), (0, -160), (70, -146), (106, -98), (104, -36), (90, -66), (62, -84),
                    (48, -56), (20, -86), (-4, -54), (-34, -88), (-56, -58), (-84, -76)]), k["sac"], 5)
        cizgi(c, T([(-62, -124), (-14, -140), (36, -132)]), 9 * s, k["sac_isik"])
    elif kim == "cihan":
        sekil(c, T([(-102, -30), (-104, -84), (-66, -128), (0, -142), (66, -128), (104, -84), (102, -30), (88, -72), (40, -98),
                    (-30, -102), (-88, -68)]), k["sac"], 6)
        for t in (-34, 0, 34):
            cizgi(c, T([(t - 14, -104), (t + 4, -128), (t + 28, -132)]), 5 * s, k["sac_isik"])
    else:
        sekil(c, T([(-100, 20), (-106, -58), (-70, -124), (0, -144), (70, -124), (106, -58), (100, 20), (88, -34), (54, -76),
                    (yan * 14, -96), (-54, -76), (-88, -34)]), k["sac"], 6)
        cizgi(c, T([(-60, -104), (-6, -126), (54, -108)]), 6 * s, k["sac_isik"])


def gogus(c, kim, x, y, s=1.0, nefes=0.0):
    """Yakın çekimde boyun, omuz ve göğüs. (x, y) yüzün ortası."""
    k = KISILER[kim]
    y += nefes * 5 * s

    def T(pts):
        p = np.asarray(pts, float)
        return np.stack([x + p[:, 0] * s, y + p[:, 1] * s], 1)

    w = {"mert": 225, "cihan": 250, "zehra": 200}[kim]
    poli(c, T([(-44, 70), (44, 70), (54, 215), (-54, 215)]), k["golge"])
    poli(c, T(egri([(-62, 186), (-w * 0.72, 224), (-w, 300), (-w - 34, 520), (-w - 40, 1100), (w + 40, 1100), (w + 34, 520),
                    (w, 300), (w * 0.72, 224), (62, 186), (0, 226)], 8)), k["ust"])
    poli(c, T([(-w - 38, 560), (-w + 28, 470), (-w + 60, 1100), (-w - 60, 1100)]), k["ust_golge"])
    poli(c, T([(w + 38, 560), (w - 28, 470), (w - 60, 1100), (w + 60, 1100)]), k["ust_golge"])
    if kim == "mert":
        poli(c, T([(-60, 176), (0, 236), (-34, 300), (-96, 212)]), (48, 66, 110))
        poli(c, T([(60, 176), (0, 236), (34, 300), (96, 212)]), (48, 66, 110))
        cizgi(c, T([(0, 240), (0, 1100)]), 4 * s, k["ust_golge"])
        poli(c, T([(74, 350), (176, 350), (176, 392), (74, 392)]), (196, 200, 210))
        yaz(c, "GÜVENLİK", *T([(125, 381)])[0], max(6, int(19 * s)), (24, 30, 52), ad="arialbd.ttf")
    elif kim == "cihan":
        poli(c, T([(-52, 190), (52, 190), (74, 1100), (-74, 1100)]), (226, 226, 230))
        poli(c, T([(-16, 226), (16, 226), (30, 520), (0, 560), (-30, 520)]), (188, 146, 60))
        poli(c, T([(-14, 222), (14, 222), (9, 254), (-9, 254)]), (150, 112, 44))
        poli(c, T([(-64, 184), (-34, 212), (-60, 1100), (-150, 1100), (-128, 340), (-104, 330)]), k["ust_golge"])
        poli(c, T([(64, 184), (34, 212), (60, 1100), (150, 1100), (128, 340), (104, 330)]), k["ust_golge"])
    else:
        poli(c, T([(-58, 190), (0, 262), (58, 190), (44, 176), (-44, 176)]), k["golge"])
        poli(c, T([(-70, 190), (-4, 268), (-26, 320), (-104, 220)]), (214, 226, 226))
        poli(c, T([(70, 190), (4, 268), (26, 320), (104, 220)]), (214, 226, 226))
        poli(c, T([(-128, 470), (128, 470), (150, 1100), (-150, 1100)]), (208, 214, 214))


def _uc(p, aci, boy):
    a = math.radians(aci)
    return (p[0] + math.sin(a) * boy, p[1] + math.cos(a) * boy)


def beden(c, kim, x, yer, s=1.0, yon=0.3, kol_on=(8, 12), kol_arka=(-8, -4), bacak=(0, 0, 0, 0), egik=0.0, elde=None, **yuz):
    """Tam boy karakter: ayakları (x, yer), s=1 iken boyu yaklaşık 1000 px.
    kol_*: (üst kol, alt kol) açıları; 0 = aşağı, + = baktığı yöne. bacak: (ön üst, ön alt, arka üst, arka alt)."""
    k = KISILER[kim]
    d = 1 if yon >= 0 else -1
    boy = {"mert": 1.0, "cihan": 1.0, "zehra": 0.9}[kim] * s
    zayiflik = {"mert": 1.0, "cihan": 1.18, "zehra": 0.98}[kim]
    kalca = (x, yer - 470 * boy)
    omuz = (x + d * math.sin(math.radians(egik)) * 330 * boy, yer - 795 * boy + abs(egik) * 0.6 * boy)

    def kol(acilar, on):
        yer_ = (omuz[0] + (d if on else -d) * -62 * boy * zayiflik, omuz[1] + 24 * boy)
        dirsek = _uc(yer_, d * acilar[0], 158 * boy)
        el = _uc(dirsek, d * acilar[1], 146 * boy)
        r = k["ust"] if on else k["ust_golge"]
        kapsul(c, yer_, dirsek, 37 * boy, 30 * boy, r)
        kapsul(c, dirsek, el, 30 * boy, 23 * boy, r)
        elips(c, *_uc(el, d * acilar[1], 16 * boy), 23 * boy, 27 * boy, k["ten"] if on else k["golge"], -d * acilar[1])
        return _uc(el, d * acilar[1], 18 * boy)

    def bacak_ciz(ust, alt, on):
        yer_ = (kalca[0] + (d if on else -d) * -26 * boy, kalca[1])
        diz = _uc(yer_, d * ust, 225 * boy)
        ayak = _uc(diz, d * alt, 215 * boy)
        r = k["alt"] if on else karis(k["alt"], (0, 0, 0), 0.3)
        kapsul(c, yer_, diz, 47 * boy * zayiflik, 35 * boy, r)
        kapsul(c, diz, ayak, 35 * boy, 25 * boy, r)
        sekil(c, [(ayak[0] - d * 30 * boy, ayak[1] - 12 * boy), (ayak[0] + d * 24 * boy, ayak[1] - 16 * boy),
                  (ayak[0] + d * 74 * boy, ayak[1] + 14 * boy), (ayak[0] + d * 70 * boy, ayak[1] + 30 * boy),
                  (ayak[0] - d * 32 * boy, ayak[1] + 30 * boy)], k["ayakkabi"] if on else karis(k["ayakkabi"], (0, 0, 0), 0.3), 5)

    el_arka = kol(kol_arka, False)
    if elde and elde[0] == "arka":
        elde[1](c, el_arka, boy)
    bacak_ciz(bacak[2], bacak[3], False)
    bacak_ciz(bacak[0], bacak[1], True)
    g = 104 * boy * zayiflik
    b = 74 * boy * zayiflik
    poli(c, egri([(omuz[0] - g, omuz[1] + 26 * boy), (omuz[0] - g * 0.45, omuz[1] - 14 * boy), (omuz[0] + g * 0.45, omuz[1] - 14 * boy),
                  (omuz[0] + g, omuz[1] + 26 * boy), (kalca[0] + b * 1.08, kalca[1] - 120 * boy), (kalca[0] + b * 1.12, kalca[1] + 34 * boy),
                  (kalca[0] - b * 1.12, kalca[1] + 34 * boy), (kalca[0] - b * 1.08, kalca[1] - 120 * boy)], 7), k["ust"])
    poli(c, [(omuz[0] - d * g * 0.5, omuz[1] + 10 * boy), (omuz[0] - d * g * 0.96, omuz[1] + 40 * boy),
             (kalca[0] - d * b * 1.06, kalca[1] + 28 * boy), (kalca[0] - d * b * 0.5, kalca[1] + 30 * boy)], k["ust_golge"])
    if kim == "cihan":
        poli(c, [(omuz[0] - 26 * boy, omuz[1] - 8 * boy), (omuz[0] + 30 * boy, omuz[1] - 8 * boy), (kalca[0] + d * 10 * boy, kalca[1] - 60 * boy)],
             (226, 226, 230))
        cizgi(c, [(omuz[0] + 2 * boy, omuz[1]), (kalca[0] + d * 8 * boy, kalca[1] - 110 * boy)], 15 * boy, (188, 146, 60))
    elif kim == "mert":
        poli(c, [(omuz[0] + d * 18 * boy, omuz[1] + 74 * boy), (omuz[0] + d * 76 * boy, omuz[1] + 74 * boy),
                 (omuz[0] + d * 74 * boy, omuz[1] + 98 * boy), (omuz[0] + d * 17 * boy, omuz[1] + 98 * boy)], (196, 200, 210))
        cizgi(c, [(kalca[0] - b * 1.1, kalca[1] + 8 * boy), (kalca[0] + b * 1.1, kalca[1] + 8 * boy)], 20 * boy, (14, 14, 20))
    else:
        poli(c, [(kalca[0] - b * 0.8, kalca[1] - 170 * boy), (kalca[0] + b * 0.8, kalca[1] - 170 * boy),
                 (kalca[0] + b * 1.05, kalca[1] + 90 * boy), (kalca[0] - b * 1.05, kalca[1] + 90 * boy)], (208, 214, 214))
    bas = (omuz[0] + d * 10 * boy, omuz[1] - 98 * boy)
    kapsul(c, (omuz[0], omuz[1] + 4 * boy), (bas[0], bas[1] + 40 * boy), 31 * boy, 29 * boy, k["golge"])
    kafa(c, kim, bas[0], bas[1], 0.66 * boy, yon, **yuz)
    el_on = kol(kol_on, True)
    if elde and elde[0] == "on":
        elde[1](c, el_on, boy)
    return el_on, el_arka


KIRMIZI, KIRMIZI_KOYU, KIRMIZI_ACIK = (206, 30, 38), (132, 14, 26), (238, 74, 70)


def paltolu(c, x, yer, s=1.0, adim=0.0, bas_kalk=0.0, egil=0.0):
    """Kırmızı Paltolu: yüzü kapüşonun karanlığında. adim: yürüme fazı, bas_kalk: 0-1 başını kaldırma, egil: 0-1 eğilme."""
    sal = math.sin(adim) * 26 * s
    ust = yer - (930 - 300 * egil) * s
    one = 120 * egil * s
    for t in (-1, 1):
        ay = x + t * 34 * s + t * math.sin(adim) * 46 * s
        kalk = max(0, t * math.cos(adim)) * 22 * s
        kapsul(c, (x + t * 26 * s, yer - 220 * s), (ay, yer - 26 * s - kalk), 24 * s, 19 * s, (22, 18, 26))
        elips(c, ay + 10 * s, yer - 14 * s - kalk, 36 * s, 17 * s, (14, 12, 18))
    poli(c, egri([(x + one - 62 * s, ust + 150 * s), (x + one + 62 * s, ust + 150 * s), (x + 118 * s, yer - 420 * s),
                  (x + 158 * s + sal, yer - 120 * s), (x + sal * 0.6, yer - 92 * s), (x - 158 * s + sal, yer - 120 * s),
                  (x - 118 * s, yer - 420 * s)], 8), KIRMIZI)
    poli(c, [(x + one - 60 * s, ust + 170 * s), (x + one - 14 * s, ust + 170 * s), (x - 30 * s + sal * 0.6, yer - 98 * s),
             (x - 150 * s + sal, yer - 122 * s), (x - 112 * s, yer - 420 * s)], KIRMIZI_KOYU)
    cizgi(c, [(x + one, ust + 160 * s), (x + 6 * s, yer - 420 * s), (x + sal * 0.6, yer - 100 * s)], 5 * s, KIRMIZI_KOYU)
    for t in (-1, 1):
        om = (x + one + t * 78 * s, ust + 184 * s)
        el = (om[0] + t * 34 * s - t * math.sin(adim) * 30 * s + one * 1.1, om[1] + (292 + 60 * egil) * s)
        kapsul(c, om, el, 45 * s, 35 * s, KIRMIZI_KOYU if t > 0 else (96, 10, 20))
        kapsul(c, om, el, 40 * s, 30 * s, KIRMIZI if t > 0 else KIRMIZI_KOYU)
        elips(c, el[0], el[1] + 24 * s, 19 * s, 24 * s, (150, 118, 104))
    bx, by = x + one * 1.25, ust + 74 * s
    sekil(c, [(bx - 92 * s, by + 92 * s), (bx - 96 * s, by - 20 * s), (bx - 54 * s, by - 98 * s), (bx, by - 122 * s), (bx + 54 * s, by - 98 * s),
              (bx + 96 * s, by - 20 * s), (bx + 92 * s, by + 92 * s), (bx, by + 118 * s)], KIRMIZI, 7)
    ky = by + (22 - 16 * bas_kalk) * s
    elips(c, bx, ky, 62 * s, 80 * s, (10, 8, 14))
    if bas_kalk > 0.02:  # karanlıkta sadece iki göz parlar
        for t in (-1, 1):
            r = 5.5 * s * bas_kalk
            isik(c, bx + t * 23 * s, ky - 6 * s, 26 * s, (210, 220, 255), 0.5 * bas_kalk)
            elips(c, bx + t * 23 * s, ky - 6 * s, r * 1.5, r, (236, 242, 255))
    cizgi(c, [(bx - 70 * s, by + 74 * s), (bx - 76 * s, by - 14 * s), (bx - 44 * s, by - 80 * s), (bx, by - 100 * s)], 7 * s, KIRMIZI_ACIK)


def ayakkabi(c, x, y, s=1.0, aci=0.0, ayna=False):
    """Kırmızı çocuk ayakkabısı (yandan). s=1 iken yaklaşık 500 px."""
    a, m = math.radians(aci), -1 if ayna else 1

    def T(pts):
        p = np.asarray(pts, float) * [m, 1]
        return np.stack([x + (p[:, 0] * math.cos(a) - p[:, 1] * math.sin(a)) * s, y + (p[:, 0] * math.sin(a) + p[:, 1] * math.cos(a)) * s], 1)

    poli(c, T(egri([(-232, 62), (-226, 98), (0, 104), (226, 98), (246, 62), (0, 70)], 6)), (232, 226, 214))
    poli(c, T(egri([(-228, 70), (-236, -20), (-214, -108), (-150, -120), (-70, -106), (-34, -62), (20, -46), (120, -50), (206, -18), (246, 38),
                    (240, 74), (0, 80)], 8)), KIRMIZI)
    poli(c, T(egri([(-228, 70), (-234, 20), (-120, 40), (40, 44), (170, 40), (244, 52), (240, 74), (0, 80)], 6)), KIRMIZI_KOYU)
    poli(c, T(egri([(-206, -98), (-150, -112), (-76, -100), (-90, -82), (-150, -88), (-200, -80)], 6)), (58, 12, 20))
    poli(c, T(egri([(-60, -112), (-30, -116), (6, 34), (-28, 38)], 5)), KIRMIZI_KOYU)
    elips(c, *T([(-10, 6)])[0], 17 * s, 17 * s, (226, 196, 120))
    cizgi(c, T([(96, -34), (168, -16), (212, 16)]), 10 * s, KIRMIZI_ACIK)
    cizgi(c, T([(104, 6), (132, 20), (126, 34), (160, 44)]), 5 * s, (246, 214, 204))  # çizik: iki tekte de aynı


# ---------------------------------------------------------------- film görünümü
_yy, _xx = np.mgrid[0:H, 0:W].astype(np.float32)
_VINYET = np.clip(1.10 - 0.52 * (((_xx - W / 2) / (W * 0.78)) ** 2 + ((_yy - H * 0.46) / (H * 0.66)) ** 2), 0.28, 1.0)
_VINYET3 = cv2.merge([_VINYET] * 3)
_GREN = [np.random.default_rng(i).normal(0, 5.0, (H // 2, W // 2)).astype(np.float32) for i in range(6)]


def don(c, u=1.0):
    """Donmuş dünya: her şey soğuk mavi-gri, yalnızca kırmızı renkli kalır. u: 0-1 geçiş."""
    if u <= 0:
        return c
    r, g, b = cv2.split(c)
    gri = cv2.cvtColor(c, cv2.COLOR_RGB2GRAY).astype(np.float32)
    buz = cv2.merge([gri * 0.62 + 4, gri * 0.86 + 10, gri * 1.10 + 24])
    kir = np.clip((r.astype(np.float32) - np.maximum(g, b).astype(np.float32) - 62) / 40, 0, 1)
    a = cv2.merge([(1 - kir) * u] * 3)
    return np.clip(c * (1 - a) + buz * a, 0, 255).astype(np.uint8)


def film(c, n, vinyet=1.0, gren=1.0):
    g = cv2.resize(_GREN[n % 6], (W, H), interpolation=cv2.INTER_LINEAR) * gren
    f = c.astype(np.float32) * (_VINYET3 if vinyet >= 1 else 1 - (1 - _VINYET3) * vinyet) + g[..., None]
    return np.clip(f, 0, 255).astype(np.uint8)


def kamera(c, z=1.0, dx=0.0, dy=0.0, aci=0.0):
    """Son görüntüye yakınlaşma/kayma/hafif eğme."""
    if abs(z - 1) < 1e-4 and abs(dx) + abs(dy) + abs(aci) < 1e-3:
        return c
    m = cv2.getRotationMatrix2D((W / 2, H / 2), aci, z)
    m[:, 2] += (dx, dy)
    return cv2.warpAffine(c, m, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)


def altyazi(c, kelimeler, t, y=1450, vurgu=None):
    """Kelime kelime altyazı: 2-3 kelimelik gruplar, okunan kelime vurgulu."""
    for g in kelimeler:
        if g[0][0] - 0.04 <= t < g[-1][1] + 0.12:
            boy = 74
            w = [font(boy).getlength(k[2]) for k in g]
            top = sum(w) + 20 * (len(g) - 1)
            x = W / 2 - top / 2
            giris = yumusak((t - g[0][0] + 0.04) / 0.10)
            for k, gen in zip(g, w):
                acik = k[0] - 0.03 <= t < k[1] + 0.05
                yaz(c, k[2], x, y + (1 - giris) * 14, boy, (vurgu or {}).get(k[3], (255, 214, 64)) if acik else (250, 250, 252), 9, hiza="sol", alfa=giris)
                x += gen + 20
            return


def altyazi_grupla(kelimeler, en=880):
    gruplar, g = [], []
    for k in kelimeler:
        if g and (g[-1][3] != k[3] or k[0] - g[-1][1] > 0.45 or len(g) == 3 or g[-1][2][-1] in ".!?:"
                  or sum(font(74).getlength(x[2]) + 20 for x in g + [k]) > en):
            gruplar.append(g)
            g = []
        g.append(k)
    return gruplar + [g] if g else gruplar
