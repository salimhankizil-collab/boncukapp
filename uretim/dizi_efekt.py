"""Mini dizi ses efektleri ve müzik parçaları: hepsi numpy ile üretilir (telif derdi yok)."""
from __future__ import annotations

import wave

import numpy as np

import motor

SR = motor.SR
rng = np.random.default_rng(21)


def tt(d):
    return np.arange(int(d * SR)) / SR


def gurultu(d):
    return rng.standard_normal(int(d * SR))


def nota(n):
    return 440 * 2 ** ((n - 69) / 12)


def bant(x, alt, ust):
    f = np.fft.rfft(x)
    fr = np.fft.rfftfreq(len(x), 1 / SR)
    return np.fft.irfft(f / (1 + (fr / ust) ** 6) * (1 - 1 / (1 + (fr / max(alt, 1)) ** 4)), len(x))


def koy(hedef, t, w, g=1.0):
    i = int(t * SR)
    if i < 0:
        w, i = w[-i:], 0
    w = w[: max(0, len(hedef) - i)]
    hedef[i:i + len(w)] += w * g


def yanki(w, sure=1.2, oran=0.3):
    t = tt(sure)
    ir = np.random.default_rng(3).standard_normal(len(t)) * np.exp(-t * 5 / sure)
    n = len(w) + len(ir)
    y = np.fft.irfft(np.fft.rfft(w, n) * np.fft.rfft(ir / np.sqrt(np.sum(ir ** 2)), n), n) * oran
    y[: len(w)] += w
    return y


def supur(f0, f1, d, us=1.0):
    """Frekansı kayan sinüs."""
    t = tt(d)
    return np.sin(2 * np.pi * np.cumsum(f0 + (f1 - f0) * (t / d) ** us) / SR)


def bum(d=2.0, f0=80, f1=34):
    t = tt(d)
    f = f1 + (f0 - f1) * np.exp(-t * 7)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 2.6) + 0.16 * bant(gurultu(d), 40, 420) * np.exp(-t * 11)


def yukselis(d=1.0):
    t = tt(d)
    return (0.5 * bant(gurultu(d), 500, 5200) + 0.13 * supur(180, 1080, d, 2)) * (t / d) ** 3


def vin(d=0.35, alt=400, ust=3000):
    """Vınlama: hızlı hareket."""
    t = tt(d)
    return bant(gurultu(d), alt, ust) * np.sin(np.pi * t / d) ** 2


def pat(d=0.35):
    """Yere düşme."""
    t = tt(d)
    return np.sin(2 * np.pi * (96 - 90 * t) * t) * np.exp(-t * 15) + 0.5 * bant(gurultu(d), 200, 1800) * np.exp(-t * 34)


def krak():
    """Kemik/dal kırılması: ardışık keskin çıtırtılar."""
    w = np.zeros(int(0.5 * SR))
    for t0, g in ((0, 1), (0.018, 0.7), (0.045, 0.9), (0.075, 0.5), (0.13, 0.35), (0.17, 0.25)):
        t = tt(0.05)
        koy(w, t0, bant(gurultu(0.05), 900, 7000) * np.exp(-t * 130) + 0.4 * np.sin(2 * np.pi * 700 * t) * np.exp(-t * 160), g)
    return w


def plop(f=520):
    t = tt(0.12)
    return np.sin(2 * np.pi * np.cumsum(f * (1 + 1.1 * t / 0.12)) / SR) * np.exp(-t * 26) * np.minimum(1, t * 400)


def din(f=1320, d=0.9):
    t = tt(d)
    return (np.sin(2 * np.pi * f * t) + 0.4 * np.sin(2 * np.pi * f * 2.76 * t) * np.exp(-t * 9)) * np.exp(-t * 5.5)


def bip(f=1000, d=0.09):
    t = tt(d)
    return np.sin(2 * np.pi * f * t) * np.minimum(1, np.minimum(t, d - t) * 300)


def cam(d=0.9):
    """Tabak kırılması."""
    w = np.zeros(int((d + 0.3) * SR))
    for _ in range(38):
        t0, f = rng.exponential(0.13), rng.uniform(1800, 6400)
        t = tt(0.22)
        koy(w, t0, np.sin(2 * np.pi * f * t) * np.exp(-t * rng.uniform(20, 60)), rng.uniform(0.1, 0.45) * np.exp(-t0 * 2.5))
    koy(w, 0, bant(gurultu(0.12), 1500, 9000) * np.exp(-tt(0.12) * 40), 0.8)
    return w


def kalp():
    t = tt(0.55)
    u = (t - 0.21).clip(0)
    return np.sin(2 * np.pi * 50 * t) * np.exp(-t * 17) + 0.75 * np.sin(2 * np.pi * 43 * u) * np.exp(-u * 17) * (t > 0.21)


def pizz(n, d=0.42):
    """Parmakla çekilen tel (Karplus-Strong)."""
    m = max(2, int(SR / nota(n)))
    b = np.random.default_rng(n).uniform(-1, 1, m)
    out = np.empty(int(d * SR))
    for i in range(0, len(out), m):
        k = min(m, len(out) - i)
        out[i:i + k] = b[:k]
        b = 0.5 * (b + np.roll(b, 1)) * 0.985
    return out * np.exp(-tt(d)[: len(out)] * 5)


def bas_(n, d=0.4):
    t = tt(d)
    f = nota(n)
    return np.tanh(1.8 * (np.sin(2 * np.pi * f * t) + 0.3 * np.sin(4 * np.pi * f * t))) * np.exp(-t * 4) * np.minimum(1, t * 200) * np.minimum(1, (d - t) * 60)


def kick():
    t = tt(0.32)
    return np.sin(2 * np.pi * np.cumsum(46 + 120 * np.exp(-t * 34)) / SR) * np.exp(-t * 10)


def trampet():
    t = tt(0.22)
    return bant(gurultu(0.22), 900, 7000) * np.exp(-t * 22) + 0.4 * np.sin(2 * np.pi * 190 * t) * np.exp(-t * 26)


def zil(d=0.05):
    t = tt(d)
    return bant(gurultu(d), 6000, 14000) * np.exp(-t * 90)


def piyano(n, d=1.2):
    t = tt(d)
    f = nota(n)
    return sum(np.sin(2 * np.pi * f * h * t * (1 + 0.0003 * h * h)) * a * np.exp(-t * (2.2 + h)) for h, a in ((1, 1), (2, .5), (3, .28), (4, .16), (5, .08))) * np.minimum(1, t * 300)


def uflemeli(n, d=0.5, kay=0.0, titre=0.0):
    """Trombon/korno; kay: sona doğru yarım ton cinsinden kayma."""
    t = tt(d)
    f = nota(n) * 2 ** ((kay * (t / d) ** 2 + titre * np.sin(2 * np.pi * 6 * t) * (t / d)) / 12)
    p = 2 * np.pi * np.cumsum(f) / SR
    w = sum(np.sin(h * p) / h ** 1.25 for h in range(1, 9))
    return w * np.minimum(1, t * 30) * np.minimum(1, (d - t) * 18)


def ped(notalar, d, parlak=0.3):
    """Yumuşak, uzun akor."""
    t = tt(d)
    w = sum(np.sin(2 * np.pi * nota(n) * k * t + i) + parlak * np.sin(2 * np.pi * nota(n) * 2 * k * t) for i, n in enumerate(notalar) for k in (0.997, 1.003))
    return w * np.minimum(1, t / (d * 0.25)) * np.minimum(1, (d - t) / (d * 0.35)) / len(notalar)


def miyav():
    t = tt(0.55)
    u = t / 0.55
    f = 520 + 420 * np.sin(np.pi * u ** 0.8) - 90 * u
    p = 2 * np.pi * np.cumsum(f) / SR
    return (np.sin(p) + 0.6 * np.sin(2 * p) * u + 0.35 * np.sin(3 * p) * (1 - u) + 0.15 * np.sin(5 * p)) * np.sin(np.pi * u) ** 0.7


def robot(w):
    """Sistemin sesi: hafif çiftlenmiş, dijital ve yankılı."""
    t = np.arange(len(w)) / SR
    g = np.zeros(len(w))
    for ms, a in ((11, 0.45), (19, -0.32), (27, 0.26)):
        k = int(ms * SR / 1000)
        g[k:] += w[:-k] * a
    x = w * 0.75 + g + 0.16 * w * np.sin(2 * np.pi * 70 * t)
    return yanki(x, 1.3, 0.24)


def zarf_araligi(n, a, c, u0=0.2, u1=0.2):
    t = np.arange(n) / SR
    return np.clip((t - a) / max(u0, 1e-3), 0, 1) * np.clip((c - t) / max(u1, 1e-3), 0, 1)


def karistir(yol, T, konusma, fx, ortam, muzik, kis_oran=0.5):
    """Konuşurken müzik ve ortam kısılır; sonuç wav olarak yazılır."""
    z = np.sqrt(np.maximum(0, np.convolve(konusma ** 2, np.ones(6615) / 6615, "same")))
    kis = 1 - kis_oran * np.clip(z / 0.05, 0, 1)
    x = konusma + fx * (0.75 + 0.25 * kis) + (ortam + muzik) * kis
    x = np.tanh(x * 1.5) / np.tanh(1.5)
    n = int(T * SR)
    x = x[:n] * np.clip((T - np.arange(n) / SR) / 0.5, 0, 1)
    x = x / np.abs(x).max() * 0.94
    with wave.open(str(yol), "wb") as w:
        w.setnchannels(1), w.setsampwidth(2), w.setframerate(SR)
        w.writeframes((x * 32767).astype(np.int16).tobytes())
    e = lambda y: 20 * np.log10(np.sqrt(np.mean(y ** 2)) + 1e-9)  # noqa: E731
    print(f"ses dB: konusma {e(konusma):.0f} | efekt {e(fx):.0f} | ortam {e(ortam):.0f} | muzik {e(muzik):.0f} | toplam {e(x):.0f}")
    return yol
