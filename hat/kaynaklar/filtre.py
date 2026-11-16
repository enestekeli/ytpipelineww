# Kaynak kuralları: hangi lisanslar kabul, hangi içerikler yasak.
import re

# Bu kelimeler başlık/açıklama/koleksiyon/yazar alanında geçerse aday elenir.
YASAK = [
    r"wochenschau", r"tonwoche", r"german newsreel", r"deutsche newsreel", r"nazi newsreel",   # Alman haber filmleri
    r"german war film", r"captured german", r"feuertaufe", r"sieg im westen", r"kriegsberichter",
    r"\b242-",                       # NARA RG 242: el konulmuş Alman filmleri (Wochenschau içerir)
    r"path[eé]\b", r"british path", r"pathe news", r"pathégazette", r"pathe gazette",           # British Pathé
    r"colori[sz]ed", r"colouri[sz]ed", r"recolou?red", r"colou?ri[sz]ation", r"renklendir",     # renklendirilmiş
    r"\bai[- ]?(enhanced|upscal|restor)", r"\bin colou?r\b.*restor",
    r"youtube",                                                                                # YouTube kopyaları
    # logo / filigran taşıyan ticari arşivler (görüntüde damga olur)
    r"criticalpast", r"critical past", r"periscope film", r"getty", r"alamy", r"shutterstock", r"pond5",
    r"storyblocks", r"framepool", r"huntley film", r"british movietone", r"ap archive", r"reuters",
    r"watermark", r"filigran", r"wasserzeichen",
    # ticari restorasyon/yayın kopyaları (kendi hakları + logo; kullanıcı kuralı 2026-10-26)
    r"criterion", r"kino lorber", r"\beureka\b", r"masters of cinema", r"flicker alley", r"\bbfi\b",
    r"arrow (films|video|academy)", r"film ?movement", r"janus films",
    # Almanya'da hâlâ korunuyor olabilen filmler (kullanıcı kararı 2026-10-26; bkz. film_katalog.py)
    r"sinfonie der gro(ss|ß)stadt", r"symphony of a (great city|metropolis)", r"menschen am sonntag",
    r"people on sunday", r"kuhle wampe",
]
_YASAK_RE = re.compile("|".join(YASAK), re.I)

# Telifsiz olduğu belgelenmiş Internet Archive koleksiyonları
IA_KM_KOLEKSIYON = {
    "prelinger": "Kamu malı (Prelinger Archives)",
    "FedFlix": "Kamu malı (ABD hükümeti eseri, NARA kayıtları – FedFlix)",
    "fedflix": "Kamu malı (ABD hükümeti eseri, NARA kayıtları – FedFlix)",
}


# Nazi sembolleri (KURAL): başlık kartı ve kapak ARKA PLAN GÖRSELİNDE gamalı haç, SS runları vb. sembol olmaz.
# Metinde (başlık kartı yazısı, kapak yazısı, sorgu) Hitler, Wehrmacht, SS gibi kelimeler serbesttir; yasak olan
# görseldeki semboldür. Filtre, aday görselin başlık/açıklamasında SEMBOLÜ tarif eden ifadeleri arar; her terim tam
# kelime olarak eşlenir (ör. "SS" → "Russland"ı, "Hakenkreuz" → başka kelimenin içini yakalamaz). Arşiv planlarında
# sembol yalnızca belgesel bağlamında, ön plana çıkarılmadan görünebilir — o seçim karelere bakılarak yapılır.
_SEMBOL_TERIM = [
    r"swastikas?", r"hakenkreuz(?:e|es|en|fahnen?|flaggen?|binden?|armbinden?)?", r"gamal[ıi]\s+ha[çc]",
    r"nazi\s+(?:flags?|banners?|emblems?|eagles?|insignias?|symbols?|standards?|armbands?)",
    r"nazi-(?:flagge|fahne|symbol|symbole|adler|emblem)\w*",
    r"ss[- ]runes?|ss[- ]runen|sig\s?runes?|sieg\s?runen|siegrunen|ss[- ](?:insignias?|abzeichen|flags?|emblems?)",
    r"reichsadler|parteiadler|hoheitszeichen", r"totenkopf(?:abzeichen|ring)?|death'?s[- ]head\s+(?:insignia|badge)",
    r"reichskriegsflaggen?|hakenkreuzfahnen?|nsdap[- ](?:flagge|fahne|emblem|abzeichen|flag|emblem)",
    r"hitler\s+youth\s+(?:flags?|banners?)|hj[- ](?:fahne|flagge)",
]
NAZI_SEMBOL = re.compile(r"(?<!\w)(?:" + "|".join(_SEMBOL_TERIM) + r")(?!\w)", re.I)


def sembol_var(*alanlar):
    """Görselin başlık/açıklaması Nazi sembolü tarif ediyor mu? Ediyorsa eşleşen ifade döner, yoksa None."""
    m = NAZI_SEMBOL.search(" ".join(str(a) for a in alanlar if a))
    return m.group(0) if m else None


kapak_uygun = sembol_var          # eski ad (geriye dönük)


def yasak_mi(*alanlar):
    metin = " ".join(str(a) for a in alanlar if a)
    m = _YASAK_RE.search(metin)
    return m.group(0) if m else None


def lisans_kabul(lisans, izin_nd=False):
    """Kamu malı, CC0, CC BY, CC BY-SA (ve NC) kabul; ND (türev yasak) varsayılan olarak ret.
    ayarlar.LISANS_KATI = False ise lisans şartı aranmaz (yasak kaynak ve logo/filigran elemesi yine geçerli)."""
    import ayarlar as A
    if not A.LISANS_KATI:
        return True
    l = (lisans or "").lower()
    if not l:
        return False
    if any(k in l for k in ("public domain", "publicdomain", "pd-", "pdm", "cc0", "kamu malı", "no restrictions",
                            "unrestricted")):
        return True
    if "creativecommons" in l or l.startswith("cc") or "cc by" in l or "cc-by" in l:
        return izin_nd or not re.search(r"\bnd\b|-nd|nd/", l)
    return False
