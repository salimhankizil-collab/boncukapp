"""Mini dizi karakterleri (2. nesil): konturlu çizgi film tarzı, parametreyle tanımlanan kişiler.

Bir kişi = yüz ölçüleri + saç/bıyık/aksesuar + kıyafet. Aynı çizim hem uzak planda hem yakın çekimde kullanılır.
"""
from __future__ import annotations

import math

import cv2
import numpy as np

from dizi_ciz import _K, cizgi, egri, elips, isik, karis, poli, sekil, yaz

KON = (34, 24, 38)  # kontur rengi


def kp(c, pts, renk, k=6.0, kon=KON):
    """Konturlu çokgen."""
    poli(c, pts, renk)
    if k >= 0.6:
        cv2.polylines(c, [np.round(np.asarray(pts, np.float64) * _K).astype(np.int32).reshape(-1, 1, 2)], True, kon,
                      max(1, int(round(k))), cv2.LINE_AA, 4)


def ke(c, x, y, rx, ry, renk, k=6.0, aci=0.0, kon=KON):
    t = np.linspace(0, 2 * np.pi, 40, endpoint=False)
    a = math.radians(aci)
    ex, ey = rx * np.cos(t), ry * np.sin(t)
    kp(c, np.stack([x + ex * math.cos(a) - ey * math.sin(a), y + ex * math.sin(a) + ey * math.cos(a)], 1), renk, k, kon)


KISILER = {
    "toprak": dict(ten=(238, 186, 148), golge=(206, 142, 112), sac=(58, 38, 36), sac2=(98, 66, 56), goz=(96, 62, 36), w=92, cene=60, alt=132,
                   sacT="dagin", kapak=0.30, kasK=13, ust=(232, 116, 46), ust2=(190, 82, 30), alt_=(66, 92, 140), ayak=(240, 240, 244), kiyafet="kapson"),
    "hayri": dict(ten=(240, 178, 146), golge=(208, 132, 108), sac=(86, 74, 70), sac2=(130, 116, 110), goz=(60, 50, 44), w=112, cene=94, alt=126,
                  sacT="kel", biyik="pala", kasK=16, ust=(246, 244, 238), ust2=(208, 206, 206), alt_=(122, 146, 190), ayak=(150, 96, 60), kiyafet="atlet",
                  kol="ciplak", en=1.28, gobek=62, burun=1.5, boy=0.94),
    "cabbar": dict(ten=(222, 162, 124), golge=(184, 120, 92), sac=(34, 28, 32), sac2=(64, 54, 58), goz=(50, 36, 30), w=106, cene=100, alt=140,
                   sacT="asker", sakal=True, tekkas=True, kasK=18, yara=True, ust=(52, 52, 62), ust2=(34, 34, 42), alt_=(44, 50, 74), ayak=(28, 26, 30),
                   kiyafet="yelek", kol="ciplak", en=1.42, kolK=1.42, burun=1.25, boy=1.12, basK=0.92),
    "doktor": dict(ten=(240, 198, 170), golge=(206, 156, 132), sac=(196, 198, 208), sac2=(236, 238, 244), goz=(78, 112, 150), w=88, cene=62, alt=138,
                   sacT="geri", gozluk=True, kasK=10, ust=(30, 32, 48), ust2=(18, 20, 32), alt_=(24, 26, 40), ayak=(14, 14, 18), kiyafet="smokin", papyon=(18, 18, 26)),
    "sef": dict(ten=(244, 206, 176), golge=(212, 162, 136), sac=(24, 20, 26), sac2=(74, 66, 84), goz=(54, 78, 60), w=80, cene=48, alt=146,
                sacT="geri", biyik="ince", kasK=7, kapak=0.34, ust=(134, 28, 48), ust2=(94, 16, 34), alt_=(28, 26, 36), ayak=(14, 14, 18), kiyafet="smokin",
                papyon=(20, 18, 24), en=0.88, boy=1.06, burun=1.3),
    "fiko": dict(ten=(232, 176, 134), golge=(196, 134, 100), sac=(46, 30, 26), sac2=(92, 62, 48), goz=(70, 48, 30), w=84, cene=52, alt=126,
                 sacT="kivircik", kulak=1.5, dis=True, gozB=1.22, kasK=9, ust=(244, 244, 246), ust2=(206, 208, 218), alt_=(30, 30, 40), ayak=(20, 20, 26),
                 kiyafet="garson", papyon=(206, 40, 52), en=0.82, boy=0.90),
    "kadin": dict(ten=(246, 208, 184), golge=(216, 164, 144), sac=(148, 72, 40), sac2=(198, 112, 64), goz=(52, 110, 92), w=84, cene=46, alt=126,
                  sacT="uzun", kirpik=True, dudak=(206, 54, 72), kasK=6, gozB=1.1, ust=(28, 118, 104), ust2=(16, 84, 76), alt_=(28, 118, 104), ayak=(30, 30, 40),
                  kiyafet="elbise", kol="ciplak", en=0.84, kolK=0.74, boy=0.95, burun=0.7),
    "koca": dict(ten=(238, 190, 162), golge=(204, 146, 122), sac=(112, 104, 106), sac2=(156, 148, 150), goz=(70, 60, 56), w=100, cene=80, alt=130,
                 sacT="geri", biyik="firca", kasK=11, ust=(92, 100, 124), ust2=(66, 72, 94), alt_=(70, 76, 98), ayak=(20, 18, 22), kiyafet="smokin",
                 papyon=(150, 40, 50), en=1.12, gobek=26),
    "firinci": dict(ten=(242, 192, 158), golge=(212, 148, 120), sac=(120, 76, 44), sac2=(168, 114, 70), goz=(66, 50, 40), w=104, cene=86, alt=126,
                    sacT="asci", biyik="firca", kasK=12, ust=(250, 248, 242), ust2=(214, 212, 212), alt_=(90, 96, 116), ayak=(60, 44, 40), kiyafet="onluk", en=1.18, gobek=44),
    "taksici": dict(ten=(224, 168, 130), golge=(188, 126, 98), sac=(40, 34, 36), sac2=(76, 66, 68), goz=(60, 46, 36), w=94, cene=72, alt=134,
                    sacT="kasket", biyik="firca", kasK=12, ust=(96, 142, 160), ust2=(68, 108, 126), alt_=(70, 64, 62), ayak=(40, 32, 30), kiyafet="gomlek", en=1.05),
    "halk1": dict(ten=(250, 214, 188), golge=(222, 168, 146), sac=(232, 190, 96), sac2=(252, 224, 150), goz=(70, 110, 160), w=86, cene=50, alt=124, sacT="uzun", kirpik=True,
                  dudak=(214, 80, 110), kasK=6, ust=(170, 96, 180), ust2=(126, 66, 140), alt_=(170, 96, 180), ayak=(60, 30, 60), kiyafet="elbise", kol="ciplak", en=0.88, kolK=0.78, boy=0.93, burun=0.7),
    "halk2": dict(ten=(178, 122, 92), golge=(142, 92, 70), sac=(26, 22, 26), sac2=(66, 54, 58), goz=(50, 34, 28), w=92, cene=68, alt=132, sacT="asker", kasK=11,
                  ust=(86, 170, 120), ust2=(56, 130, 88), alt_=(70, 74, 92), ayak=(236, 236, 240), kiyafet="gomlek", en=1.0, burun=1.15),
    "halk3": dict(ten=(240, 194, 168), golge=(206, 150, 130), sac=(216, 214, 212), sac2=(246, 246, 246), goz=(80, 90, 100), w=96, cene=74, alt=130, sacT="kel", biyik="firca", kasK=12, gozluk=True,
                  ust=(150, 112, 84), ust2=(114, 82, 60), alt_=(84, 78, 80), ayak=(60, 44, 36), kiyafet="gomlek", en=1.1, gobek=20, boy=0.92, burun=1.2),
    "avci": dict(ten=(240, 206, 188), golge=(196, 152, 144), sac=(22, 20, 30), sac2=(66, 62, 92), goz=(96, 170, 190), w=82, cene=44, alt=130,
                 sacT="toplu", kirpik=True, vizor=True, dudak=(150, 60, 78), kasK=6, ust=(28, 28, 40), ust2=(16, 16, 26), alt_=(22, 22, 32), ayak=(14, 14, 20),
                 kiyafet="palto", en=0.92, burun=0.7),
}


def kafa(c, kim, x, y, s=1.0, yon=0.25, agiz=0.0, kirp=0.0, bakis=(0.0, 0.0), kas=0.0, egim=0.0, gulus=0.0, saskin=0.0, kapali=False, vizor_yazi=None):
    """(x, y) yüzün ortası; s=1 iken baş ~270 px. kas: +1 öfkeli, -1 üzgün. saskin: gözler büyür. kapali: baygın."""
    k = KISILER[kim]
    a = math.radians(egim)
    ca, sa = math.cos(a) * s, math.sin(a) * s
    n = 6.5 * s

    def T(pts):
        p = np.asarray(pts, float).reshape(-1, 2)
        return np.stack([x + p[:, 0] * ca - p[:, 1] * sa, y + p[:, 0] * sa + p[:, 1] * ca], 1)

    def N(px, py):
        return T([(px, py)])[0]

    w, j, al = k["w"], k["cene"], k["alt"] + 12 * agiz
    fx, yan = yon * 26, (1 if yon >= 0 else -1)
    sT, sac, sac2 = k["sacT"], k["sac"], k["sac2"]
    # --- arkada kalan saç
    if sT == "uzun":
        kp(c, T(egri([(-w - 22, -40), (-w - 6, -120), (0, -164), (w + 6, -120), (w + 22, -40), (w + 34, 120), (w + 10, 210), (-w - 10, 210), (-w - 34, 120)], 8)), sac, n)
    elif sT == "toplu":
        kp(c, T(egri([(-yan * 60, -120), (-yan * 150, -130), (-yan * 190, -30), (-yan * 176, 120), (-yan * 140, 60), (-yan * 120, -40)], 8)), sac, n)
        kp(c, T(egri([(-w - 10, 10), (-w - 14, -80), (-60, -146), (0, -156), (60, -146), (w + 14, -80), (w + 10, 10)], 8)), sac, n)
    elif sT == "kahkul":
        kp(c, T(egri([(-w - 16, -40), (-w - 2, -122), (0, -160), (w + 2, -122), (w + 16, -40), (w + 30, 70), (w + 14, 122), (-w - 14, 122), (-w - 30, 70)], 8)), sac, n)
    elif sT == "topuz":
        ke(c, *N(yon * -20, -178), 62 * s, 54 * s, sac, n, egim)
        kp(c, T(egri([(-w - 12, 4), (-w - 14, -80), (-60, -146), (0, -156), (60, -146), (w + 14, -80), (w + 12, 4)], 8)), sac, n)
    elif sT == "esarp":
        kp(c, T(egri([(-w - 24, -30), (-w - 10, -116), (0, -164), (w + 10, -116), (w + 24, -30), (w + 22, 80), (w - 6, 150), (50, 196), (-50, 196), (-w + 6, 150), (-w - 22, 80)], 8)), k["ortu"], n)
    elif sT == "kivircik":
        for i in range(11):
            q = math.pi * (1.06 - 1.12 * i / 10)
            ke(c, *N(math.cos(q) * (w + 6), -46 - math.sin(q) * 96), 40 * s, 40 * s, sac, n)
    # --- kulaklar
    ku = k.get("kulak", 1.0)
    for t in (-1, 1):
        if sT in ("uzun", "esarp", "kahkul"):
            break
        ke(c, *N(t * (w + 6 * ku) - yon * 6, 12), 20 * ku * s, 29 * ku * s, k["ten"], n, egim)
        cizgi(c, T([(t * (w + 8 * ku) - yon * 6, 0), (t * (w + 12 * ku) - yon * 6, 14), (t * (w + 6 * ku) - yon * 6, 26)]), 4 * s, k["golge"])
    # --- yüz
    hat = [(-w, -56), (-w - 3, 4), (-w * 0.95, 58), (-j, 104), (-j * 0.38, al), (j * 0.38, al), (j, 104), (w * 0.95, 58), (w + 3, 4), (w, -56), (w * 0.52, -116), (-w * 0.52, -116)]
    hat = [(px + yon * 10 * (1 if py > 40 else 0.3), py) for px, py in hat]
    yuz = egri(hat, 8)
    kp(c, T(yuz), k["ten"], n)
    sag = yuz[yuz[:, 0] * -yan > 0]
    sira = np.argsort(sag[:, 1])
    ic = np.stack([sag[:, 0] * 0.74 - yan * 4, sag[:, 1] * 0.985], 1)
    poli(c, T(np.vstack([sag[sira] * [0.975, 0.985], ic[sira][::-1]])), k["golge"])
    if k.get("sakal"):
        poli(c, T(egri([(-w * 0.93, 30), (-w * 0.6, 58), (fx - 40, 62), (fx, 56), (fx + 40, 62), (w * 0.6, 58), (w * 0.93, 30), (w * 0.9, 66), (j * 0.94, 104), (j * 0.36, al - 5),
                        (-j * 0.36, al - 5), (-j * 0.94, 104), (-w * 0.9, 66)], 6)), karis(k["ten"], sac, 0.36))
    if k.get("tamsakal"):  # kısa kesilmiş dolgun sakal
        kp(c, T(egri([(-w - 1, -4), (-w * 0.80, 44), (fx - 46, 58), (fx, 54), (fx + 46, 58), (w * 0.80, 44), (w + 1, -4), (w * 0.99, 62), (j * 1.02, 110), (j * 0.40, al + 12), (-j * 0.40, al + 12), (-j * 1.02, 110), (-w * 0.99, 62)], 6)), sac, n * 0.8)
        poli(c, T(egri([(fx - 34, 72), (fx, 68), (fx + 34, 72), (fx + 26, 98 + 34 * agiz), (fx - 26, 98 + 34 * agiz)], 6)), karis(k["ten"], sac, 0.30))
    for t in (-1, 1):  # yanaklar
        elips(c, *N(t * 56 + fx, 52), 20 * s, 12 * s, karis(k["ten"], (236, 96, 90), 0.26 if not k.get("sakal") else 0.10))
    # --- gözler
    gB = k.get("gozB", 1.0) * (1 + 0.28 * saskin)
    kap = 1.0 if kapali else min(1.0, max(k.get("kapak", 0.10) * (1 - saskin), kirp))
    for t in (-1, 1):
        gx, gy = t * 40 + fx, -4
        rx, ry = 29 * gB * (0.86 if t * yan > 0 else 1.0), 32 * gB
        if kap > 0.93:
            cizgi(c, T([(gx - rx, gy + 6), (gx, gy + 15), (gx + rx, gy + 6)]), 7 * s, KON)
        else:
            ke(c, *N(gx, gy), rx * s, ry * s, (252, 252, 252), 5.5 * s, egim)
            ix, iy = gx + bakis[0] * 11 + yon * 5, gy + bakis[1] * 11 + 2
            r = 15 * k.get("gozB", 1.0) * (1 - 0.32 * saskin)
            elips(c, *N(ix, iy), r * s, r * 1.08 * s, k["goz"])
            elips(c, *N(ix, iy), r * 0.58 * s, r * 0.62 * s, (16, 12, 16))
            elips(c, *N(ix - 5, iy - 6), 4.6 * s, 4.6 * s, (255, 255, 255))
            q = np.linspace(0, 2 * np.pi, 36, endpoint=False)  # göz kapağı: üstten iner, öfkede içe eğilir
            ex, ey = gx + rx * 1.04 * np.cos(q), gy + ry * 1.04 * np.sin(q)
            esik = gy - ry + 2 * ry * kap + 13 * kas * (-t) * (ex - gx) / rx + 7 * max(0, kas)
            if kap > 0.02 or abs(kas) > 0.3:
                poli(c, T(np.stack([ex, np.minimum(ey, np.maximum(esik, gy - ry * 1.04))], 1)), k["golge"])
            u = np.linspace(-1, 1, 9)
            yy = np.maximum(gy - ry + 2 * ry * kap + 13 * kas * (-t) * u + 7 * max(0, kas), gy - ry * np.sqrt(np.maximum(0, 1 - u * u)))
            cizgi(c, T(np.stack([gx + rx * u, yy], 1)), 7.5 * s, KON, False)
            if k.get("kirpik"):
                cizgi(c, T([(gx + t * rx * 0.9, gy - 12), (gx + t * (rx + 14), gy - 26)]), 6 * s, KON, False)
        # kaş
        kal = k.get("kasK", 11)
        ust = -52 - 16 * saskin - 6 * (gB - 1) * 30
        ic_y, dis_y = ust + 17 * max(0, kas) - 13 * max(0, -kas), ust - 3 - 7 * max(0, kas) + 11 * max(0, -kas)
        cizgi(c, T([(gx - t * (30 if not k.get("tekkas") else 42), ic_y), (gx + t * 2, (ic_y + dis_y) / 2 - 7), (gx + t * 34, dis_y + 4)]), kal * s,
              k.get("kasR") or (sac if sT != "geri" or kim == "sef" else (150, 150, 162)))
    if k.get("yara"):
        cizgi(c, T([(fx + 60, -78), (fx + 72, -34)]), 6 * s, (240, 196, 176), False)
    # --- ağız
    mx, my = fx * 1.05, 84
    if agiz > 0.08:
        yk, g = 8 + 40 * agiz, 34 + 5 * gulus - 4 * agiz
        ag = egri([(mx - g, my - 6 * gulus), (mx, my - 4), (mx + g, my - 6 * gulus), (mx + g * 0.62, my + yk * 0.72), (mx, my + yk), (mx - g * 0.62, my + yk * 0.72)], 7)
        kp(c, T(ag), (92, 22, 34), 5.5 * s)
        poli(c, T(egri([(mx - g * 0.45, my + yk * 0.86), (mx, my + yk * 0.5), (mx + g * 0.45, my + yk * 0.86), (mx, my + yk * 0.93)], 5)), (222, 92, 96))
        poli(c, T([(mx - g * 0.74, my - 2 - 3 * gulus), (mx + g * 0.74, my - 2 - 3 * gulus), (mx + g * 0.6, my + 6 + yk * 0.10), (mx - g * 0.6, my + 6 + yk * 0.10)]), (250, 250, 246))
    else:
        cizgi(c, T([(mx - 28, my - 8 * gulus + 2), (mx, my + 6 * gulus), (mx + 28, my - 8 * gulus + 2)]), 6.5 * s, k.get("dudak", KON))
        if k.get("dis"):
            kp(c, T([(mx - 11, my + 2), (mx + 11, my + 2), (mx + 10, my + 17), (mx - 10, my + 17)]), (252, 252, 250), 3 * s)
    # --- burun
    b = k.get("burun", 1.0)
    if b > 1.4:
        ke(c, *N(fx * 1.35, 38), 25 * s, 21 * s, karis(k["ten"], (226, 84, 76), 0.34), 5 * s)
    else:
        cizgi(c, T([(fx * 1.3 - yan * 3, 12), (fx * 1.3 + yan * 17 * b, 42), (fx * 1.3 - yan * 7, 47)]), 5.5 * s, karis(k["golge"], KON, 0.45))
    # --- bıyık
    by = k.get("biyik")
    if by == "pala":
        kp(c, T(egri([(mx, 60), (mx + 34, 58), (mx + 66, 78), (mx + 92, 62), (mx + 80, 98), (mx + 36, 92), (mx, 80), (mx - 36, 92), (mx - 80, 98), (mx - 92, 62), (mx - 66, 78), (mx - 34, 58)], 6)), sac, 5 * s)
    elif by == "firca":
        kp(c, T(egri([(mx - 42, 76), (mx - 26, 58), (mx, 62), (mx + 26, 58), (mx + 42, 76), (mx, 78)], 6)), sac, 5 * s)
    elif by == "ince":
        for t in (-1, 1):
            cizgi(c, T([(mx + t * 5, 66), (mx + t * 26, 68), (mx + t * 44, 56)]), 6 * s, sac)
    # --- ön saç
    if sT == "dagin":
        kp(c, T(egri([(-w - 8, -24), (-w - 16, -84), (-w - 34, -122), (-62, -140), (-66, -178), (-14, -164), (24, -192), (46, -160), (98, -160), (94, -122), (w + 22, -76), (w + 6, -26),
                      (w - 14, -62), (52, -92), (34, -58), (8, -96), (-20, -62), (-44, -98), (-w + 14, -60)], 5)), sac, n)
        cizgi(c, T([(-58, -128), (-10, -144), (44, -138)]), 9 * s, sac2)
        cizgi(c, T([(-w - 4, -78), (-w + 8, -106)]), 7 * s, sac2)
    elif sT == "kel":
        for t in (-1, 1):
            kp(c, T(egri([(t * (w + 4), 22), (t * (w + 20), -20), (t * (w + 8), -66), (t * (w - 12), -60), (t * (w - 6), -10)], 6)), sac, 5 * s)
        elips(c, *N(-yan * 26, -92), 26 * s, 11 * s, (255, 226, 206), egim - 14)
        cizgi(c, T([(-10, -114), (4, -140), (24, -132)]), 5 * s, sac)
        cizgi(c, T([(2, -114), (18, -134), (40, -122)]), 5 * s, sac)
    elif sT == "asker":
        kp(c, T(egri([(-w - 3, -24), (-w - 4, -86), (-w * 0.72, -128), (0, -138), (w * 0.72, -128), (w + 4, -86), (w + 3, -24), (w - 12, -70), (w * 0.5, -88), (-w * 0.5, -88), (-w + 12, -70)], 6)), sac, n)
        cizgi(c, T([(-50, -114), (0, -122), (50, -114)]), 8 * s, sac2)
    elif sT == "geri":
        kp(c, T(egri([(-w - 3, -10), (-w - 9, -80), (-w * 0.66, -138), (0, -158), (w * 0.72, -140), (w + 9, -80), (w + 3, -10), (w - 11, -58), (w * 0.62, -96), (0, -108), (-w * 0.62, -92), (-w + 11, -56)], 6)), sac, n)
        for t in (-44, -10, 26):
            cizgi(c, T([(t, -112), (t + 14, -134), (t + 36, -142)]), 5 * s, sac2)
    elif sT == "kivircik":
        for i in range(6):
            ke(c, *N(-70 + i * 28, -104 - 14 * math.sin(i * 1.9)), 27 * s, 25 * s, sac, 5 * s)
        for i in range(5):
            cizgi(c, T([(-66 + i * 30, -116), (-56 + i * 30, -124), (-48 + i * 30, -114)]), 5 * s, sac2)
    elif sT == "uzun":
        kp(c, T(egri([(-w - 12, 40), (-w - 18, -60), (-58, -140), (8, -156), (68, -138), (w + 18, -60), (w + 12, 40), (w - 6, -20), (66, -78), (yan * 24, -104), (-40, -76), (-w + 6, -20)], 7)), sac, n)
        cizgi(c, T([(-56, -112), (0, -134), (54, -118)]), 8 * s, sac2)
    elif sT == "toplu":
        kp(c, T(egri([(-w - 6, 6), (-w - 10, -74), (-56, -138), (0, -150), (56, -138), (w + 10, -74), (w + 6, 6), (w - 12, -58), (30, -92), (-yan * 40, -70), (-w + 10, -50)], 7)), sac, n)
        cizgi(c, T([(-54, -112), (0, -130), (52, -114)]), 7 * s, sac2)
    elif sT == "yandan":  # yana taranmış genç saçı (bakış yönüne göre aynalanır)
        A = lambda P: T(np.asarray(P, float) * [yan, 1])  # noqa: E731
        kp(c, A(egri([(-w - 6, -14), (-w - 14, -78), (-w + 4, -132), (-30, -170), (40, -176), (w + 4, -138), (w + 14, -78), (w + 5, -14), (w - 10, -60), (62, -84), (8, -112), (-46, -70), (-w + 10, -52)], 6)), sac, n)
        cizgi(c, A([(-58, -112), (-10, -142), (46, -138)]), 9 * s, sac2)
        cizgi(c, A([(20, -122), (60, -118)]), 6 * s, sac2)
    elif sT == "kahkul":
        kp(c, T(egri([(-w - 12, 70), (-w - 18, -50), (-58, -138), (8, -154), (68, -136), (w + 18, -50), (w + 12, 70), (w - 8, -34), (54, -44), (14, -52), (-26, -46), (-60, -38), (-w + 8, -30)], 6)), sac, n)
        cizgi(c, T([(-60, -108), (0, -128), (58, -110)]), 9 * s, sac2)
    elif sT == "topuz":
        kp(c, T(egri([(-w - 6, 2), (-w - 11, -74), (-56, -138), (0, -150), (56, -138), (w + 11, -74), (w + 6, 2), (w - 12, -58), (46, -96), (0, -106), (-46, -96), (-w + 12, -58)], 7)), sac, n)
        cizgi(c, T([(-54, -116), (0, -132), (52, -116)]), 7 * s, sac2)
        for t in (-1, 1):
            ke(c, *N(t * (w + 8) - yon * 6, 54), 9 * s, 13 * s, (240, 206, 110), 4 * s)
    elif sT == "dalgali":  # kırlaşmış dalgalı saç
        kp(c, T(egri([(-w - 4, 0), (-w - 16, -60), (-w - 6, -122), (-50, -164), (10, -158), (62, -170), (w + 8, -120), (w + 15, -56), (w + 4, 0), (w - 10, -52), (58, -92), (20, -84), (-22, -104), (-60, -78), (-w + 10, -48)], 7)), sac, n)
        for t in (-52, -4, 44):
            cizgi(c, T([(t - 18, -118), (t, -136), (t + 22, -130)]), 7 * s, sac2)
    elif sT == "esarp":
        kp(c, T(egri([(-w - 8, 96), (-w - 16, -50), (-60, -140), (0, -156), (60, -140), (w + 16, -50), (w + 8, 96), (w - 8, 10), (56, -74), (0, -94), (-56, -74), (-w + 8, 10)], 7)), k["ortu"], n)
        cizgi(c, T([(-58, -106), (0, -126), (56, -108)]), 8 * s, k["ortu2"])
        for i in range(7):
            q = math.pi * (0.92 - 0.84 * i / 6)
            elips(c, *N(math.cos(q) * (w + 2), -22 - math.sin(q) * 102), 6 * s, 6 * s, k["ortu2"])
    elif sT == "kaptan":
        for t in (-1, 1):
            kp(c, T(egri([(t * (w + 4), 20), (t * (w + 12), -40), (t * (w - 4), -84), (t * (w - 14), -40)], 6)), sac, 5 * s)
        kp(c, T(egri([(-w - 6, -92), (-w - 34, -150), (-60, -196), (60, -196), (w + 34, -150), (w + 6, -92)], 7)), (246, 246, 244), n)
        kp(c, T([(-w - 6, -74), (w + 6, -74), (w + 2, -112), (-w - 2, -112)]), (30, 36, 62), n)
        kp(c, T(egri([(fx - 78, -74), (fx, -86), (fx + 78, -74), (fx + 86, -50), (fx, -62), (fx - 86, -50)], 6)), (22, 24, 40), n)
        ke(c, *N(fx, -118), 20 * s, 20 * s, (240, 200, 90), 5 * s)
    elif sT in ("asci", "kasket"):
        for t in (-1, 1):
            kp(c, T(egri([(t * (w + 4), 14), (t * (w + 10), -40), (t * (w - 4), -84), (t * (w - 14), -40)], 6)), sac, 5 * s)
        if sT == "asci":
            kp(c, T(egri([(-w + 6, -140), (-w - 34, -190), (-w + 6, -250), (-20, -256), (34, -268), (w - 6, -240), (w + 32, -190), (w - 8, -140)], 8)), (252, 252, 250), n)
            for t in (-40, 0, 40):
                cizgi(c, T([(t, -150), (t * 1.2, -206)]), 5 * s, (206, 208, 216))
            kp(c, T([(-w - 2, -78), (w + 2, -78), (w - 2, -146), (-w + 2, -146)]), (244, 244, 244), n)
        else:
            kp(c, T(egri([(-w - 10, -78), (-w - 18, -128), (-50, -166), (30, -170), (w + 14, -130), (w + 10, -78), (0, -88)], 7)), k.get("sapka", (92, 80, 70)), n)
            kp(c, T(egri([(fx - 74, -84), (fx, -98), (fx + 78, -84), (fx + 92, -60), (fx, -72), (fx - 88, -60)], 6)), karis(k.get("sapka", (92, 80, 70)), (10, 8, 16), .35), n)
    # --- gözlük, vizör
    if k.get("gozluk"):
        for t in (-1, 1):
            gx = t * 42 + fx
            q = np.linspace(0, 2 * np.pi, 30)
            cizgi(c, T(np.stack([gx + 38 * np.cos(q), -2 + 36 * np.sin(q)], 1)), 6 * s, (196, 158, 74), False)
            cizgi(c, T([(gx - 18, -18), (gx - 4, -26)]), 5 * s, (255, 255, 255), False)
        cizgi(c, T([(fx - 6, -6), (fx + 6, -6)]), 6 * s, (196, 158, 74), False)
    if k.get("gunes"):  # güneş gözlüğü
        for t in (-1, 1):
            kp(c, T(egri([(fx + t * 8, -30), (fx + t * 46, -36), (fx + t * 86, -28), (fx + t * 80, 22), (fx + t * 44, 36), (fx + t * 14, 18)], 6)), (22, 22, 32), n)
            cizgi(c, T([(fx + t * 40 - 16, -16), (fx + t * 40 + 2, -24)]), 7 * s, (120, 130, 160), False)
        cizgi(c, T([(fx - 12, -20), (fx + 12, -20)]), 9 * s, (22, 22, 32), False)
    if k.get("vizor"):
        kp(c, T(egri([(fx - 92, -34), (fx, -44), (fx + 92, -34), (fx + 90, 18), (fx + 20, 28), (fx, 16), (fx - 20, 28), (fx - 90, 18)], 6)), (24, 40, 58), n)
        cizgi(c, T([(fx - 74, -20), (fx, -28), (fx + 74, -20)]), 6 * s, (80, 230, 255))
        elips(c, *N(fx + 34, 0), 12 * s, 12 * s, (255, 64, 72))
        isik(c, *N(fx + 34, 0), 70 * s, (255, 40, 60), 0.8)


def _uc(p, aci, boy):
    a = math.radians(aci)
    return (p[0] + math.sin(a) * boy, p[1] + math.cos(a) * boy)


def _uzuv(c, noktalar, yaricap, renkler, k):
    """Konturlu iki parçalı kol/bacak: önce koyu kalın, sonra renkli."""
    def kap(a, b, r1, r2, renk):
        a, b = np.asarray(a, float), np.asarray(b, float)
        d = b - a
        n = np.array([-d[1], d[0]]) / (np.hypot(*d) + 1e-6)
        poli(c, [a + n * r1, b + n * r2, b - n * r2, a - n * r1], renk)
        elips(c, *a, r1, r1, renk)
        elips(c, *b, r2, r2, renk)
    a, b, d = noktalar
    r0, r1, r2 = yaricap
    h = k / 2
    kap(a, b, r0 + h, r1 + h, KON)
    kap(b, d, r1 + h, r2 + h, KON)
    kap(a, b, r0 - h, r1 - h, renkler[0])
    kap(b, d, r1 - h, r2 - h, renkler[1])


def beden(c, kim, x, yer, s=1.0, yon=0.3, kol_on=(-13, 6), kol_arka=(16, 8), bacak=(3, 0, -3, 0), egik=0.0, elde=None, sis_el=0.0, bas_ek=(0, 0),
          onluk=False, kafasiz=False, yumruk=False, **yuz):
    """Tam boy karakter; ayakları (x, yer), s=1 iken ~900 px. Kol açıları: 0 aşağı, + baktığı yöne, 180 yukarı.
    sis_el: ön eli şişirir (0-1). onluk: üstüne bulaşıkçı önlüğü."""
    k = KISILER[kim]
    d = 1 if yon >= 0 else -1
    b = s * k.get("boy", 1.0)
    en, n = k.get("en", 1.0), 6.5 * s
    kalca = (x, yer - 372 * b)
    omuz = (x + d * math.sin(math.radians(egik)) * 300 * b, yer - 672 * b + abs(egik) * 0.8 * b)
    golge = lambda r: karis(r, (20, 10, 30), 0.26)  # noqa: E731
    kK = k.get("kolK", 1.0)

    def kol(ac, on):
        yer_ = (omuz[0] + (d if on else -d) * -70 * b * en, omuz[1] + 42 * b)
        dirsek = _uc(yer_, d * ac[0], 138 * b)
        el = _uc(dirsek, d * ac[1], 126 * b)
        ten, ust = (k["ten"], k["ust"]) if on else (k["golge"], k["ust2"])
        renk = (ten, ten) if k.get("kol") == "ciplak" else (ust, ust)
        rr = (34 * b * kK, 28 * b * kK, 23 * b * kK)
        _uzuv(c, (yer_, dirsek, el), rr, renk, n)
        if k["kiyafet"] in ("smokin", "gomlek", "onluk", "garson"):
            m = _uc(el, d * ac[1], -10 * b)
            _uzuv(c, (m, el, el), (25 * b, 25 * b, 25 * b), ((246, 246, 248),) * 2, n * 0.8)
        ten = k.get("eldiven", ten)
        e = _uc(el, d * ac[1], 22 * b)
        r = 29 * b * (0.85 + 0.15 * kK)
        if on and sis_el > 0:
            r *= 1 + 0.9 * sis_el
            ke(c, *e, r * 1.1, r, karis(ten, (240, 70, 60), 0.75 * sis_el), n)
            for i in range(4):
                q = math.radians(d * ac[1]) + (i - 1.5) * 0.5
                ke(c, e[0] + math.sin(q) * r * 1.1, e[1] + math.cos(q) * r * 1.1, r * 0.36, r * 0.36, karis(ten, (240, 70, 60), 0.75 * sis_el), n * 0.8)
        else:
            ke(c, *e, r, r * 1.06, ten, n)
            if yumruk and on:
                for i in range(3):
                    q = math.radians(d * ac[1]) + (i - 1) * 0.55
                    cizgi(c, [(e[0] + math.sin(q) * r * 0.45, e[1] + math.cos(q) * r * 0.45), (e[0] + math.sin(q) * r * 0.95, e[1] + math.cos(q) * r * 0.95)], n * 0.7, KON, False)
            else:
                tt = _uc(e, d * (ac[1] + 62), 25 * b)
                ke(c, *tt, 11 * b, 14 * b, ten, n * 0.8, -d * ac[1])
        return e

    def bacak_ciz(u, al, on):
        yer_ = (kalca[0] + (d if on else -d) * -32 * b * en, kalca[1])
        diz = _uc(yer_, d * u, 172 * b)
        ayak = _uc(diz, d * al, 160 * b)
        r = k["alt_"] if on else golge(k["alt_"])
        kE = 1 + (en - 1) * 0.6
        _uzuv(c, (yer_, diz, ayak), (46 * b * kE, 37 * b * kE, 31 * b), (r, r), n)
        kp(c, egri([(ayak[0] - d * 34 * b, ayak[1] - 6 * b), (ayak[0] + d * 20 * b, ayak[1] - 14 * b), (ayak[0] + d * 74 * b, ayak[1] + 12 * b), (ayak[0] + d * 74 * b, ayak[1] + 38 * b),
                    (ayak[0] - d * 36 * b, ayak[1] + 38 * b)], 5), k["ayak"] if on else golge(k["ayak"]), n)

    kt = k["kiyafet"]
    if kt == "palto":  # arkada savrulan etek
        kp(c, egri([(omuz[0] - 80 * b, omuz[1] + 60 * b), (omuz[0] + 80 * b, omuz[1] + 60 * b), (x + 130 * b, yer - 60 * b), (x, yer - 90 * b), (x - d * 190 * b, yer - 50 * b)], 7), k["ust2"], n)
    ea = kol(kol_arka, False)
    if elde and elde[0] in ("arka", "iki"):
        elde[1](c, ea, b)
    if kt != "elbise":
        bacak_ciz(bacak[2], bacak[3], False)
        bacak_ciz(bacak[0], bacak[1], True)
    g, bb, gob = 106 * b * en, 78 * b * en, k.get("gobek", 0) * b
    ox, oy, kx, ky = *omuz, *kalca
    if kt == "elbise":
        kp(c, egri([(ox - g * 0.78, oy + 34 * b), (ox - g * 0.4, oy + 6 * b), (ox + g * 0.4, oy + 6 * b), (ox + g * 0.78, oy + 34 * b), (kx + bb * 0.72, ky - 120 * b), (kx + bb * 1.2, ky + 20 * b),
                    (kx + bb * 2.0, yer - 16 * b), (kx - bb * 2.0, yer - 16 * b), (kx - bb * 1.2, ky + 20 * b), (kx - bb * 0.72, ky - 120 * b)], 7), k["ust"], n)
        kp(c, egri([(ox - g * 0.5, oy - 6 * b), (ox + g * 0.5, oy - 6 * b), (ox, oy + 74 * b)], 6), k["ten"], n * 0.7)
        for i in range(7):
            q = (i - 3) / 3
            elips(c, ox + q * 44 * b, oy + (30 - 22 * q * q) * b, 7 * b, 7 * b, (250, 236, 190))
    else:
        hat = egri([(ox - g, oy + 36 * b), (ox - g * 0.5, oy - 6 * b), (ox + g * 0.5, oy - 6 * b), (ox + g, oy + 36 * b), (kx + bb * 1.1 + gob * (1 if d > 0 else 0.5), ky - 90 * b),
                    (kx + bb * 1.12 + gob * 0.5, ky + 30 * b), (kx - bb * 1.12 - gob * 0.5, ky + 30 * b), (kx - bb * 1.1 - gob * (1 if d < 0 else 0.5), ky - 90 * b)], 7)
        kp(c, hat, k["ust"], n)
        poli(c, [(ox - d * g * 0.52, oy + 14 * b), (ox - d * g * 0.93, oy + 44 * b), (kx - d * (bb * 1.05 + gob * 0.4), ky - 70 * b), (kx - d * bb * 1.02, ky + 26 * b), (kx - d * bb * 0.55, ky + 28 * b)], k["ust2"])
    if kt == "kapson":
        kp(c, egri([(ox - 74 * b, oy + 8 * b), (ox - 40 * b, oy - 34 * b), (ox + 40 * b, oy - 34 * b), (ox + 74 * b, oy + 8 * b), (ox, oy + 58 * b)], 6), k["ust2"], n)
        for t in (-1, 1):
            cizgi(c, [(ox + t * 22 * b, oy + 42 * b), (ox + t * 25 * b, oy + 112 * b)], 7 * b, (250, 240, 226), False)
        kp(c, [(kx - 56 * b, ky - 96 * b), (kx + 56 * b, ky - 96 * b), (kx + 74 * b, ky - 14 * b), (kx - 74 * b, ky - 14 * b)], k["ust2"], n * 0.8)
        cizgi(c, [(kx - bb * 1.05, ky + 14 * b), (kx + bb * 1.05, ky + 14 * b)], 7 * b, k["ust2"], False)
    elif kt == "atlet":
        kp(c, egri([(ox - 46 * b, oy - 8 * b), (ox + 46 * b, oy - 8 * b), (ox + 30 * b, oy + 62 * b), (ox - 30 * b, oy + 62 * b)], 6), k["ten"], n * 0.7)
        for t in (-1, 1):
            poli(c, egri([(ox + t * g * 0.97, oy + 34 * b), (ox + t * g * 0.62, oy + 2 * b), (ox + t * g * 0.66, oy + 74 * b), (ox + t * g * 0.92, oy + 100 * b)], 6), k["ten"])
        for i in range(3):
            cizgi(c, [(ox - 14 * b + i * 14 * b, oy + 30 * b), (ox - 10 * b + i * 14 * b, oy + 42 * b)], 4 * b, k["sac"], False)
        elips(c, kx + d * 34 * b, ky - 96 * b, 17 * b, 12 * b, (226, 168, 90))  # yemek lekesi
    elif kt == "yelek":
        kp(c, [(ox - 44 * b, oy - 6 * b), (ox + 44 * b, oy - 6 * b), (kx + 34 * b, ky + 26 * b), (kx - 34 * b, ky + 26 * b)], (236, 236, 238), n * 0.7)
        q = np.linspace(0.12, math.pi - 0.12, 14)
        for a in q:
            elips(c, ox + math.cos(a) * 50 * b, oy + 4 * b + math.sin(a) * 58 * b, 9 * b, 8 * b, (238, 190, 70))
        cizgi(c, [(kx - bb, ky + 16 * b), (kx + bb, ky + 16 * b)], 22 * b, (24, 20, 24), False)
        kp(c, [(kx - 22 * b, ky + 2 * b), (kx + 22 * b, ky + 2 * b), (kx + 22 * b, ky + 32 * b), (kx - 22 * b, ky + 32 * b)], (238, 190, 70), n * 0.7)
    elif kt == "smokin":
        kp(c, [(ox - 46 * b, oy - 6 * b), (ox + 46 * b, oy - 6 * b), (kx + 8 * b, ky - 40 * b), (kx - 8 * b, ky - 40 * b)], (250, 250, 252), n * 0.7)
        for t in (-1, 1):
            kp(c, [(ox + t * 40 * b, oy - 10 * b), (ox + t * 82 * b, oy + 34 * b), (ox + t * 56 * b, oy + 62 * b), (kx + t * 6 * b, ky - 40 * b)], k["ust2"], n * 0.7)
        elips(c, kx, ky - 10 * b, 6 * b, 6 * b, (220, 200, 150))
        if k.get("kravat"):
            kp(c, [(ox - 15 * b, oy + 2 * b), (ox + 15 * b, oy + 2 * b), (ox + 9 * b, oy + 34 * b), (ox + 22 * b, oy + 190 * b), (ox, oy + 220 * b), (ox - 22 * b, oy + 190 * b), (ox - 9 * b, oy + 34 * b)], k["kravat"], n * 0.6)
    elif kt == "garson":
        for t in (-1, 1):
            kp(c, [(ox + t * 34 * b, oy + 2 * b), (ox + t * g * 0.86, oy + 40 * b), (kx + t * bb * 1.08, ky + 26 * b), (kx + t * 4 * b, ky + 26 * b), (kx + t * 4 * b, ky - 90 * b)], (34, 34, 46), n * 0.7)
    elif kt == "gomlek":
        for t in (-1, 1):
            kp(c, [(ox + t * 8 * b, oy - 2 * b), (ox + t * 54 * b, oy - 14 * b), (ox + t * 50 * b, oy + 40 * b)], (226, 238, 242), n * 0.7)
        cizgi(c, [(ox, oy + 14 * b), (kx, ky + 26 * b)], 5 * b, k["ust2"], False)
    elif kt == "palto":
        for t in (-1, 1):
            kp(c, [(ox + t * 12 * b, oy + 10 * b), (ox + t * 40 * b, oy - 44 * b), (ox + t * 74 * b, oy + 4 * b), (ox + t * 40 * b, oy + 90 * b)], k["ust2"], n * 0.8)
        cizgi(c, [(ox, oy + 60 * b), (kx, ky + 26 * b)], k.get("fermuarK", 6) * b, k.get("fermuar", (80, 230, 255)), False)
        cizgi(c, [(kx - bb * 1.05, ky - 40 * b), (kx + bb * 1.05, ky - 40 * b)], 18 * b, (12, 12, 18), False)
    elif kt == "tisort":  # baskılı tişört
        kp(c, egri([(ox - 46 * b, oy - 8 * b), (ox + 46 * b, oy - 8 * b), (ox + 26 * b, oy + 30 * b), (ox - 26 * b, oy + 30 * b)], 6), k["ten"], n * 0.7)
        ke(c, (ox + kx) / 2, oy + 128 * b, 62 * b, 68 * b, (250, 250, 252), 0)
        yaz(c, k.get("baski", "0"), (ox + kx) / 2, oy + 170 * b, max(8, int(114 * b)), (226, 50, 60), ad="arialbd.ttf")
    if kt == "onluk" or onluk:
        kp(c, [(ox - 46 * b * en, oy + 56 * b), (ox + 46 * b * en, oy + 56 * b), (kx + bb * 0.95, ky - 70 * b), (kx + bb * 1.0, ky + 110 * b), (kx - bb * 1.0, ky + 110 * b), (kx - bb * 0.95, ky - 70 * b)],
           (250, 250, 250) if onluk else (226, 196, 150), n * 0.8)
        for t in (-1, 1):
            cizgi(c, [(ox + t * 42 * b * en, oy + 58 * b), (ox + t * 34 * b, oy - 8 * b)], 8 * b, (226, 226, 230) if onluk else (190, 150, 104), False)
    if not kafasiz:
        bK = 0.82 * b * k.get("basK", 1.0)
        bas = (ox + d * 8 * b + bas_ek[0] * b, oy - 118 * b + bas_ek[1] * b)
        kp(c, [(ox - 34 * b, oy + 14 * b), (ox + 34 * b, oy + 14 * b), (bas[0] + 30 * b, bas[1] + 60 * b), (bas[0] - 30 * b, bas[1] + 60 * b)], k["golge"], n * 0.8)
        kafa(c, kim, bas[0], bas[1], bK, yon, **yuz)
        if k.get("papyon"):
            for t in (-1, 1):
                kp(c, [(ox, oy + 10 * b), (ox + t * 40 * b, oy - 10 * b), (ox + t * 40 * b, oy + 34 * b)], k["papyon"], n * 0.7)
            ke(c, ox, oy + 11 * b, 10 * b, 11 * b, k["papyon"], n * 0.6)
    eo = kol(kol_on, True) if kol_on else ea  # None: ön kolu bölüm kendisi çizer
    if elde and elde[0] in ("on", "iki"):
        elde[1](c, eo, b)
    return eo, ea


def bas_yeri(kim, x, yer, s, yon=0.3):
    """Başın ortası ve ölçeği (gösterge ve kamera için)."""
    k = KISILER[kim]
    b = s * k.get("boy", 1.0)
    return x + (8 if yon >= 0 else -8) * b, yer - 790 * b, 0.82 * b * k.get("basK", 1.0)


def yakin(c, kim, x=540, y=840, s=2.0, **ek):
    """Yakın çekim: başın ortası (x, y), baş ölçeği s olacak şekilde aynı bedeni çizer."""
    k = KISILER[kim]
    b = s / (0.82 * k.get("basK", 1.0))
    return beden(c, kim, x - (8 if ek.get("yon", 0.3) >= 0 else -8) * b, y + 790 * b, b / k.get("boy", 1.0), **ek)


def alfa_ciz(c, ciz, aci=0.0, merkez=(540, 960), kay=(0, 0), olcek=1.0, alfa=1.0):
    """ciz(tuval) ile çizileni döndürüp/kaydırıp görüntüye bindirir."""
    h, w = c.shape[:2]
    si, be = np.zeros_like(c), np.full_like(c, 255)
    ciz(si)
    ciz(be)
    a = 255 - cv2.absdiff(be, si).max(2)
    m = cv2.getRotationMatrix2D(merkez, aci, olcek)
    m[:, 2] += kay
    si, a = cv2.warpAffine(si, m, (w, h)), cv2.warpAffine(a, m, (w, h)).astype(np.float32)[..., None] / 255
    c[:] = np.clip(c * (1 - a * alfa) + si.astype(np.float32) * alfa, 0, 255).astype(np.uint8)


def seviye_rengi(v):
    return (255, 86, 86) if v == 0 else (150, 220, 150) if v < 20 else (110, 190, 255) if v < 50 else (206, 140, 255) if v < 80 else (255, 206, 84)


def seviye(c, x, y, v, s=1.0, u=1.0, metin=None, renk=None):
    """Baş üstündeki üç haneli gösterge. (x, y): alt ucu. u: 0-1 belirme."""
    if u <= 0.02:
        return
    z = s * (u * (1 + 0.35 * math.sin(min(1, u) * math.pi)))
    r = renk or seviye_rengi(v or 0)
    w, h = 118 * z, 56 * z
    cy = y - 78 * z
    isik(c, x, cy, 230 * z, karis((0, 0, 0), r, 0.8), 0.45)
    ko = 20 * z
    kp(c, [(x - 16 * z, cy + h - 3), (x + 16 * z, cy + h - 3), (x, cy + h + 20 * z)], r, 0)
    p = [(x - w + ko, cy - h), (x + w - ko, cy - h), (x + w, cy - h + ko), (x + w, cy + h - ko), (x + w - ko, cy + h), (x - w + ko, cy + h), (x - w, cy + h - ko), (x - w, cy - h + ko)]
    kp(c, p, (20, 20, 36), 8 * z, r)
    if 15 * z >= 7:
        yaz(c, "SEVİYE", x, cy - 26 * z, max(6, int(21 * z)), karis(r, (255, 255, 255), 0.45), ad="arialbd.ttf")
    yaz(c, metin or f"{v:03d}", x, cy + 44 * z, max(8, int(88 * z)), r, ad="bahnschrift.ttf")
