"""Sıradaki bölümleri üretir.

Kullanım:
    python uret.py              -> sıradaki 1 bölümü üretir
    python uret.py --adet 7     -> bir haftalık (7) bölüm üretir
    python uret.py --tur golge  -> türü elle seç (toplar / kule / golge / hikaye)
    python uret.py --yeniden 6-10 -> yüklenmemiş bölümleri aynı içerikle yeniden üret
"""
import argparse
import json
import pathlib

import numpy as np

import hikaye
import motor
from hayvanlar import HAYVANLAR
from hikayeler import HIKAYELER

KOK = pathlib.Path(__file__).parent
DURUM = KOK / "durum.json"
CIKTI = KOK.parent / "videolar"
SIRA = ["toplar", "golge", "kule"]  # 1-10. bölümlerin sırası (değiştirme: eski bölümler yeniden üretilebilsin)
YENI_SIRA_BASI = 13  # 11-12 bulutta eski sırayla üretildi (gölge, kule)
YENI_SIRA = ["hikaye", "toplar", "hikaye", "golge", "hikaye", "kule"]  # 13-47. bölümler
# 48. bölümden itibaren: en az izlenen "kule" kalktı, en çok izlenen "golge" iki katına çıktı
KULESIZ_SIRA_BASI = 48
KULESIZ_SIRA = ["golge", "hikaye", "golge", "hikaye", "toplar", "hikaye"]
TURLER = ["toplar", "golge", "kule", "hikaye"]
BOLUMLER = KOK.parent / "veri" / "bolumler.json"


def bolumler_oku():
    try:
        return json.loads(BOLUMLER.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return {}


def kalan_hikayeler():
    """Henüz hiçbir bölümde kullanılmamış hikâyeler."""
    kullanilan = {b.get("hikaye") for b in bolumler_oku().values()}
    return [h for h in HIKAYELER if h["kod"] not in kullanilan]


def tur_bul(no):
    kayit = bolumler_oku().get(str(no))
    if kayit:  # daha önce üretilmiş bölümün türü değişmez
        return kayit["tur"]
    if no < YENI_SIRA_BASI:
        return SIRA[(no - 1) % len(SIRA)]
    if no < KULESIZ_SIRA_BASI:
        return YENI_SIRA[(no - YENI_SIRA_BASI) % len(YENI_SIRA)]
    tur = KULESIZ_SIRA[(no - KULESIZ_SIRA_BASI) % len(KULESIZ_SIRA)]
    if tur == "hikaye" and not kalan_hikayeler():
        return "golge"  # hikâyeler bitti: aynısını tekrar yayınlama (hikayeler.py'ye yenileri eklenince döner)
    return tur


def hikaye_bul(no):
    """Bu bölümün hikâyesi: üretilmişse kendi hikâyesi, değilse sıradaki kullanılmamış hikâye (tekrar yok)."""
    kod = bolumler_oku().get(str(no), {}).get("hikaye")
    if kod:
        return next(h for h in HIKAYELER if h["kod"] == kod)
    return kalan_hikayeler()[0]


def sahne_kur(no, tur, rng, ses, durum):
    if tur == "toplar":
        return motor.Toplar(rng, ses)
    if tur == "kule":
        return motor.Kule(rng, ses)
    if tur == "hikaye":
        return hikaye.Hikaye(rng, ses, hikaye_bul(no))
    return motor.Golge(rng, ses, hayvan_sec(rng, durum))

# Açıklamanın sonuna hashtag olarak eklenir (Shorts yüklemede ayrı etiket alanı yok).
# Toplam 15'i geçmesin: YouTube çok fazla etiketi spam sayar.
ETIKETLER_ORTAK = ["çocukvideoları", "okulöncesi", "eğiticivideo", "çocuklariçiningilizce", "bebekvideoları",
                   "BoncukÇocukTV", "shorts"]


def durum_oku():
    if DURUM.exists():
        return json.loads(DURUM.read_text(encoding="utf-8"))
    return {"bolum": 0, "kullanilan_hayvanlar": []}


def hayvan_sec(rng, durum):
    kalan = [h for h in HAYVANLAR if h["kod"] not in durum["kullanilan_hayvanlar"]]
    if len(kalan) < 3:
        durum["kullanilan_hayvanlar"] = []
        kalan = list(HAYVANLAR)
    secilen = [kalan[i] for i in rng.choice(len(kalan), 3, replace=False)]
    durum["kullanilan_hayvanlar"] += [h["kod"] for h in secilen]
    return secilen


RENK_BILGI = {"red": ("Kırmızı", "🔴"), "orange": ("Turuncu", "🟠"), "yellow": ("Sarı", "🟡"), "green": ("Yeşil", "🟢"),
              "blue": ("Mavi", "🔵"), "purple": ("Mor", "🟣"), "pink": ("Pembe", "🩷")}


def soru_eki(ad):
    """Fil -> mi, Zürafa -> mı, Koyun -> mu, Gergedan -> mı, Ördek -> mi, Kaplumbağa -> mı, Sürü -> mü"""
    son = next((c for c in reversed(motor.tr_kucuk(ad)) if c in "aıoueiöüâîû"), "i")
    return {"a": "mı", "ı": "mı", "â": "mı", "o": "mu", "u": "mu", "û": "mu", "ö": "mü", "ü": "mü"}.get(son, "mi")


def baslik_yap(no, tur, renkler=(), hayvanlar=(), hikaye_kod=None):
    """Her bölüme kendi içeriğinden, daha önce hiç kullanılmamış bir başlık (YouTube tekrarlayan başlıkları öne çıkarmıyor)."""
    kullanilan = {b["baslik"] for k, b in bolumler_oku().items() if k != str(no)}
    rng = np.random.default_rng(7000 + no)
    if tur == "hikaye":
        h = next(x for x in HIKAYELER if x["kod"] == hikaye_kod)
        ders = motor.tr_buyuk(h["ders"][0]) + h["ders"][1:]
        adaylar = [f"{h['baslik']} {h['emoji']} {ders} | Boncuk, Pamuk ve Minik #shorts"]
    elif tur == "golge":
        ad = {h["kod"]: h["ad"] for h in HAYVANLAR}
        disarida = [h["ad"] for h in HAYVANLAR if h["kod"] not in hayvanlar]
        adaylar = []
        for i in rng.permutation(len(disarida)):  # bir doğru hayvan + bir şaşırtmaca: cevap başlıkta belli olmaz
            x, a = disarida[int(i)], ad[hayvanlar[int(rng.integers(len(hayvanlar)))]]
            ilk, iki = (a, x) if rng.random() < 0.5 else (x, a)
            soru = f"{ilk} {soru_eki(ilk)}, {iki} {soru_eki(iki)}?"
            adaylar.append([f"{soru} 🤔 Bu Kimin Gölgesi? 🔦 #shorts",
                            f"Bu Kimin Gölgesi? 🔦 {soru} #shorts",
                            f"{soru} 🔦 Gölgeden Bil Bakalım! #shorts"][int(rng.integers(3))])
    else:
        ilk3 = [RENK_BILGI[r] for r in renkler[:3]]
        adlar, simge = ", ".join(r[0] for r in ilk3), "".join(r[1] for r in ilk3)
        if tur == "kule":
            adaylar = [f"{adlar}! {simge} Kule Yıkılacak mı? | Boncuk #shorts"]
        else:
            adaylar = [f"{adlar}! {simge} Hangi Top Hangi Bardağa? #shorts",
                       f"{adlar}! {simge} Topları Bardağına Koy #shorts",
                       f"{simge} {adlar}: Renkleri Boncuk'la Öğren #shorts"]
            adaylar = [adaylar[int(i)] for i in rng.permutation(3)]
    for b in adaylar:
        if b not in kullanilan and len(b) <= 100:
            return b
    return f"{adaylar[0].replace(' #shorts', '')} ({no}) #shorts"[:100]


def basliklari_yenile(nolar):
    """Henüz yüklenmemiş bölümlerin başlığını yeni kurala göre değiştirir (video ve açıklama aynı kalır)."""
    for no in nolar:
        hepsi = bolumler_oku()
        b = hepsi[str(no)]
        b["baslik"] = baslik_yap(no, b["tur"], b["renkler"], b["hayvanlar"], b.get("hikaye"))
        BOLUMLER.write_text(json.dumps(hepsi, ensure_ascii=False, indent=1), encoding="utf-8")
        print(no, b["baslik"])


def bilgi_yaz(klasor, tur, no, sahne):
    if tur == "toplar":
        renkler = [f"{o['ad']} ({o['ing']})" for o in sahne.toplar]
        baslik = baslik_yap(no, tur, renkler=[RENK_ANAHTAR[o["ad"]] for o in sahne.toplar])
        aciklama = ("Boncuk ile renkli topları aynı renkteki bardaklara koyuyoruz! Hem Türkçe hem İngilizce renkleri öğreniyoruz.\n\n"
                    "Bu bölümdeki renkler: " + ", ".join(renkler))
        etiket = ["renkleriöğreniyorum", "renkler", "learncolors", "colorsforkids"]
    elif tur == "kule":
        renkler = [f"{b['ad']} ({b['ing']})" for b in sahne.bloklar]
        baslik = baslik_yap(no, tur, renkler=[RENK_ANAHTAR[b["ad"]] for b in sahne.bloklar])
        aciklama = ("Boncuk ile renkli bloklardan kocaman bir kule yapıyoruz. Ama eyvah! Hem Türkçe hem İngilizce renkleri öğreniyoruz.\n\n"
                    "Bu bölümdeki renkler: " + ", ".join(renkler))
        etiket = ["renkleriöğreniyorum", "renklikule", "learncolors", "blocksforkids"]
    elif tur == "hikaye":
        h = sahne.senaryo
        tr, en = h["kelime"]
        baslik = baslik_yap(no, tur, hikaye_kod=h["kod"])
        aciklama = (f"Boncuk, kedi Pamuk ve bebek Minik ile yeni bir hikâye! {h['ozet']}. "
                    f"Bu bölümde {h['ders']} öğreniyoruz.\n\n"
                    f"Bu bölümdeki hikâye: {h['baslik']} – kelime: {tr} ({en})")
        etiket = ["boncukvearkadaşları", "çocukhikayeleri", "kediyavrusu", "değerlereğitimi", "kidsstories"]
    else:
        adlar = [f"{h['ad']} ({h['ing']})" for h in sahne.hayvanlar]
        baslik = baslik_yap(no, tur, hayvanlar=[h["kod"] for h in sahne.hayvanlar])
        aciklama = ("Gölgeye bak, 3-2-1 say ve hangi hayvan olduğunu tahmin et! Her hayvanın İngilizcesini ve ilginç bir bilgisini öğreniyoruz.\n\n"
                    "Bu bölümdeki hayvanlar (cevaplar!): " + ", ".join(adlar))
        etiket = ["bukimingölgesi", "hayvanlarıöğreniyorum", "hayvanlar", "guesstheanimal", "tahminoyunu"]
    aciklama += ("\n\nBoncuk her gün yeni bir eğitici oyunla burada! 🌱"
                 "\n🎮 Bu videonun oyunu ve diğer oyunlar (reklamsız, ücretsiz): salimhankizil-collab.github.io/boncukapp\n\n"
                 + " ".join("#" + e for e in etiket + ETIKETLER_ORTAK))
    metin = (f"BÖLÜM {no}\n\nBAŞLIK (kopyala):\n{baslik}\n\n"
             f"AÇIKLAMA (kopyala, etiketler sonunda hashtag olarak var):\n{aciklama}\n\n"
             "YÜKLERKEN UNUTMA:\n"
             "- Kitle: 'Evet, çocuklara özel' seç (yasal zorunluluk).\n"
             "- 'Değiştirilmiş veya yapay içerik' sorusu: Hayır (animasyon, gerçekçi değil).\n")
    (klasor / "yukleme_bilgisi.txt").write_text(metin, encoding="utf-8")
    meta_kaydet(no, tur, sahne, baslik, aciklama)


RENK_ANAHTAR = {"Kırmızı": "red", "Turuncu": "orange", "Sarı": "yellow", "Yeşil": "green", "Mavi": "blue", "Mor": "purple", "Pembe": "pink"}


def meta_kaydet(no, tur, sahne, baslik, aciklama):
    """Bölümün içeriğini (renkler/hayvanlar, başlık, açıklama) veri/bolumler.json'a yazar: web sitesi oyunları ve
    kanal videolarını bölümlerle eşleştirmek için kullanılır."""
    BOLUMLER.parent.mkdir(exist_ok=True)
    try:
        hepsi = json.loads(BOLUMLER.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        hepsi = {}
    eski = hepsi.get(str(no), {})
    if tur == "toplar":
        renkler, hayvanlar = [RENK_ANAHTAR[o["ad"]] for o in sahne.toplar], []
    elif tur == "kule":
        renkler, hayvanlar = [RENK_ANAHTAR[b["ad"]] for b in sahne.bloklar], []
    elif tur == "hikaye":
        renkler, hayvanlar = [], []
    else:
        renkler, hayvanlar = [], [h["kod"] for h in sahne.hayvanlar]
    hepsi[str(no)] = {
        "tur": tur, "baslik": baslik, "aciklama": aciklama,
        "imza": next((s for s in aciklama.splitlines() if s.startswith("Bu bölümdeki")), ""),
        "renkler": renkler, "hayvanlar": hayvanlar, "release": eski.get("release"),
    }
    if tur == "hikaye":  # sitedeki kelime oyunu bu bölümün eşyasıyla açılır
        h = sahne.senaryo
        hepsi[str(no)]["hikaye"] = h["kod"]
        hepsi[str(no)]["esya"] = (h.get("nesne") or {}).get("emoji", "")
    BOLUMLER.write_text(json.dumps(dict(sorted(hepsi.items(), key=lambda kv: int(kv[0]))), ensure_ascii=False, indent=1), encoding="utf-8")


def bolum_uret(tur=None, onizleme=False):
    durum = durum_oku()
    no = durum["bolum"] + 1
    tur = tur or tur_bul(no)
    rng = np.random.default_rng(1000 + no)
    ses = motor.Ses()
    sahne = sahne_kur(no, tur, rng, ses, durum)
    klasor = CIKTI / f"Bolum_{no:03d}_{tur}"
    klasor.mkdir(parents=True, exist_ok=True)
    print(f"Bölüm {no} ({tur}) üretiliyor, süre {sahne.T:.1f} sn ...")
    motor.video_yap(sahne, ses, 1000 + no, klasor / f"Bolum_{no:03d}.mp4", onizleme)
    bilgi_yaz(klasor, tur, no, sahne)
    if not onizleme:
        durum["bolum"] = no
        DURUM.write_text(json.dumps(durum, ensure_ascii=False, indent=1), encoding="utf-8")
    print("Hazır:", klasor)
    return klasor


def bilgileri_yenile():
    """Videoları yeniden üretmeden, mevcut bölümlerin yukleme_bilgisi.txt dosyalarını baştan yazar."""
    son = durum_oku()["bolum"]
    durum = {"bolum": 0, "kullanilan_hayvanlar": []}
    for no in range(1, son + 1):
        tur = tur_bul(no)
        rng = np.random.default_rng(1000 + no)
        ses = motor.Ses()
        sahne = sahne_kur(no, tur, rng, ses, durum)
        klasor = CIKTI / f"Bolum_{no:03d}_{tur}"
        klasor.mkdir(parents=True, exist_ok=True)
        bilgi_yaz(klasor, tur, no, sahne)
        print("yenilendi:", klasor.name)


def yeniden_uret(bas, son):
    """Daha önce üretilmiş bölümleri (ör. motor güncellenince, henüz yüklenmemiş olanları) aynı içerikle yeniden üretir.
    Hayvan seçimi sırası bozulmasın diye 1. bölümden itibaren sahneler sırayla kurulur, sadece [bas, son] videoya dökülür."""
    durum = {"bolum": 0, "kullanilan_hayvanlar": []}
    for no in range(1, son + 1):
        tur = tur_bul(no)
        rng = np.random.default_rng(1000 + no)
        ses = motor.Ses()
        sahne = sahne_kur(no, tur, rng, ses, durum)
        if no < bas:
            continue
        klasor = CIKTI / f"Bolum_{no:03d}_{tur}"
        klasor.mkdir(parents=True, exist_ok=True)
        print(f"Bölüm {no} ({tur}) yeniden üretiliyor, süre {sahne.T:.1f} sn ...", flush=True)
        motor.video_yap(sahne, ses, 1000 + no, klasor / f"Bolum_{no:03d}.mp4")
        bilgi_yaz(klasor, tur, no, sahne)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--adet", type=int, default=1)
    ap.add_argument("--tur", choices=TURLER)
    ap.add_argument("--onizleme", action="store_true", help="yarım çözünürlük, sayaç ilerlemez")
    ap.add_argument("--bilgi-yenile", action="store_true", help="sadece yukleme_bilgisi.txt dosyalarını yeniden yaz")
    ap.add_argument("--yeniden", metavar="BAS-SON", help="bu aralıktaki bölümleri yeniden üret, ör. 6-10")
    a = ap.parse_args()
    if a.yeniden:
        bas, son = (int(x) for x in a.yeniden.split("-"))
        yeniden_uret(bas, son)
        raise SystemExit
    if a.bilgi_yenile:
        bilgileri_yenile()
        raise SystemExit
    for _ in range(a.adet):
        bolum_uret(a.tur, a.onizleme)
