#!/usr/bin/env python3

import json
import re
import sys
import time
from datetime import date
from pathlib import Path
from urllib.parse import urlparse

import requests
from bs4 import BeautifulSoup

VERI_DOSYASI = Path(__file__).parent / "data" / "avokado.json"

SOK_URL = "https://www.sokmarket.com.tr/avokado-adet-p-36252"
HAPPY_URL = "https://www.happycenter.com.tr/avokado"
PEKDEMIR_URL = "https://www.pekdemir.com/avokado-adet"

BOT_ADI = "avokado-takip"
HEADERS = {
    "User-Agent": f"Mozilla/5.0 (compatible; {BOT_ADI}/0.1; kisisel-egitim-projesi)",
    "Accept-Language": "tr-TR,tr;q=0.9",
}

SAYI_DESENI = re.compile(r"\d{1,3}(?:\.\d{3})*,\d{2}")
TL_DESENI = re.compile(r"(\d{1,3}(?:\.\d{3})*,\d{2})\s*TL")


# robots

def _eslesme_uzunlugu(desen: str, yol: str) -> int:

    if not desen:
        return -1
    regex = re.escape(desen).replace(r"\*", ".*")
    if regex.endswith(r"\$"):
        regex = regex[:-2] + "$"
    return len(desen) if re.match(regex, yol) else -1


def robots_izin_var_mi(url: str) -> bool:

    p = urlparse(url)
    cevap = requests.get(
        f"{p.scheme}://{p.netloc}/robots.txt", headers=HEADERS, timeout=30
    )
    if 400 <= cevap.status_code < 500:
        return True
    cevap.raise_for_status()


    gruplar, botlar, kurallar, kural_goruldu = [], [], [], False
    for satir in cevap.text.splitlines():
        satir = satir.split("#", 1)[0].strip()
        if ":" not in satir:
            continue
        ad, deger = (x.strip() for x in satir.split(":", 1))
        ad = ad.lower()
        if ad == "user-agent":
            if kural_goruldu:
                gruplar.append((botlar, kurallar))
                botlar, kurallar, kural_goruldu = [], [], False
            botlar.append(deger.lower())
        elif ad in ("allow", "disallow"):
            kural_goruldu = True
            kurallar.append((ad, deger))
    gruplar.append((botlar, kurallar))


    secilen = [k for b, kr in gruplar if any(BOT_ADI in x for x in b) for k in kr]
    if not secilen:
        secilen = [k for b, kr in gruplar if "*" in b for k in kr]

    yol = p.path or "/"
    if p.query:
        yol += "?" + p.query

    en_uzun, izin = -1, True
    for tur, desen in secilen:
        uzunluk = _eslesme_uzunlugu(desen, yol)
        if uzunluk < 0:
            continue
        if uzunluk > en_uzun or (uzunluk == en_uzun and tur == "allow"):
            en_uzun, izin = uzunluk, (tur == "allow")
    return izin


# yardımcı

def fiyat_cevir(metin: str) -> float:
    """'1.049,90' -> 1049.9"""
    return float(metin.replace(".", "").replace(",", "."))


def sayfayi_getir(url: str) -> BeautifulSoup:
    cevap = requests.get(url, headers=HEADERS, timeout=20)
    cevap.raise_for_status()
    return BeautifulSoup(cevap.text, "html.parser")


# marketler

def sok_fiyat() -> float:
    soup = sayfayi_getir(SOK_URL)

    meta = soup.find("meta", property="product:price:amount")
    if meta and meta.get("content"):
        return float(meta["content"].replace(",", "."))

    kutu = soup.find(attrs={"data-testid": "discountedPrice"})
    if kutu is None:
        ana = soup.find(class_=re.compile(r"ProductMainInfoArea"))
        if ana is not None:
            kutu = ana.find(class_=re.compile(r"CPriceBox"))
    if kutu is None:
        raise ValueError("Fiyat kutusu bulunamadı, sayfa yapısı değişmiş olabilir")

    eslesme = SAYI_DESENI.search(kutu.get_text())
    if eslesme is None:
        raise ValueError(f"Fiyat kutusunda sayı yok: {kutu.get_text()!r}")
    return fiyat_cevir(eslesme.group(0))


def happy_fiyat() -> float:
    soup = sayfayi_getir(HAPPY_URL)

    baslik = soup.find("h1")
    if baslik is None:
        raise ValueError("Happy Center: ürün başlığı (h1) bulunamadı")

    onceki = list(baslik.find_all_previous(string=True))[:30]
    sonraki = list(baslik.find_all_next(string=True))[:30]
    for metin in onceki + sonraki:
        eslesme = TL_DESENI.search(metin)
        if eslesme:
            return fiyat_cevir(eslesme.group(1))

    raise ValueError("Happy Center: başlık çevresinde fiyat bulunamadı")


def pekdemir_fiyat() -> float:
    soup = sayfayi_getir(PEKDEMIR_URL)

    baslik = soup.find("h1")
    if baslik is None:
        raise ValueError("Pekdemir: ürün başlığı (h1) bulunamadı")

    sonraki = " ".join(list(baslik.find_all_next(string=True))[:40])
    eslesme = TL_DESENI.search(sonraki)
    if eslesme is None:
        raise ValueError("Pekdemir: başlıktan sonra fiyat bulunamadı")
    return fiyat_cevir(eslesme.group(1))


# ürün adresi fiyat fonksiyonu
MARKETLER = {
    "sok": (SOK_URL, sok_fiyat),
    "happy": (HAPPY_URL, happy_fiyat),
    "pekdemir": (PEKDEMIR_URL, pekdemir_fiyat),
}


#veri

def kayitlari_oku() -> list:
    if not VERI_DOSYASI.exists():
        return []
    metin = VERI_DOSYASI.read_text(encoding="utf-8")
    if not metin.strip():
        return []
    try:
        return json.loads(metin)
    except json.JSONDecodeError as hata:
       
        sys.exit(
            f"{VERI_DOSYASI} geçerli JSON değil ({hata}). "
            "Dosyayı kontrol et ya da yedekleyip sil."
        )


def kaydet(kayitlar: list) -> None:
    VERI_DOSYASI.parent.mkdir(parents=True, exist_ok=True)

    gecici = VERI_DOSYASI.with_suffix(".json.tmp")
    gecici.write_text(
        json.dumps(kayitlar, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    gecici.replace(VERI_DOSYASI)


def main() -> None:
    bugun = date.today().isoformat()
    sonuc = {"tarih": bugun}

    for ad, (url, fonksiyon) in MARKETLER.items():
        try:
            if not robots_izin_var_mi(url):
                sonuc[ad] = None
                print(f"[ATLA]  {ad}: robots.txt bu sayfayı yasaklıyor")
                continue
            sonuc[ad] = fonksiyon()
            print(f"[OK]    {ad}: {sonuc[ad]} TL")
        except Exception as hata:  
            sonuc[ad] = None
            print(f"[HATA]  {ad}: {hata}", file=sys.stderr)
        time.sleep(2)  


    if all(sonuc[ad] is None for ad in MARKETLER):
        print("Hiçbir marketten fiyat alınamadı.", file=sys.stderr)
        sys.exit(1)

    kayitlar = kayitlari_oku()
    mevcut = next((k for k in kayitlar if k["tarih"] == bugun), None)
    if mevcut:
        
        for ad in MARKETLER:
            if sonuc[ad] is not None:
                mevcut[ad] = sonuc[ad]
    else:
        kayitlar.append(sonuc)

    kaydet(kayitlar)
    print(f"Kaydedildi: {VERI_DOSYASI}")


if __name__ == "__main__":
    main()
