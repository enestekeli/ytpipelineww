# "Metin ver" modu — Aşama 0: hazırlık.
# Kullanıcının metni AYNEN kalır: kod yalnızca sahnelere böler (boş satır = yeni sahne ya da otomatik) ve tarih/rakam
# adaylarını çıkarır. Görsel tipi, arama sorguları, harita ayı ve iddiaların kaynakları Claude tarafından eklenir
# (CLAUDE.md → "Metin ver: hazırlık"). `devam` kelime bütünlüğünü denetler, stil denetimini yalnızca uyarı olarak
# gösterir, hazirlik_ozet.md yazar ve onay bekler. Onaydan sonra akış normaldir (senaryo = seslendirme → görsel → …).
import io, json, re, zipfile
import xml.etree.ElementTree as ET

import ayarlar as A
from proje import Proje

# ------------------------------------------------------------------ dil algılama
# Metnin dili kelime sıklığından ve dile özgü harflerden algılanır; iddia desenleri ve Whisper dili buna göre seçilir.
DIL_SOZ = {"tr": {"ve", "bir", "bu", "için", "ile", "da", "de", "değil", "olarak", "ama", "çok", "daha", "gibi", "sonra",
                  "kadar", "ise", "çünkü", "yani", "her", "en", "o", "şu"},
           "de": {"der", "die", "das", "und", "nicht", "ist", "mit", "von", "zu", "den", "ein", "eine", "im", "auf",
                  "sich", "dem", "des", "war", "wurde", "es", "als", "auch", "nach", "aber", "wie", "wir", "sie"},
           "en": {"the", "and", "of", "to", "was", "that", "it", "in", "is", "for", "with", "his", "were", "had",
                  "this", "but", "not", "they", "by", "from", "which", "be", "on", "at", "an", "would", "their"}}
DIL_HARF = {"tr": "ğışĞİŞı", "de": "ßäÄ", "en": ""}
DIL_AD = {"tr": "Türkçe", "de": "Almanca", "en": "İngilizce"}


def dil_algila(metin):
    """Dönüş: ("tr" | "de" | "en", puanlar). Belirsizse Türkçe."""
    kel = re.findall(r"\w+", metin.lower())
    puan = {d: sum(k in soz for k in kel) + 3 * sum(metin.count(h) for h in DIL_HARF[d]) for d, soz in DIL_SOZ.items()}
    en_iyi = max(puan, key=puan.get)
    ikinci = max(v for d, v in puan.items() if d != en_iyi)
    return (en_iyi if en_iyi != "tr" and puan[en_iyi] > ikinci * 1.2 else "tr"), puan


# ------------------------------------------------------------------ iddia desenleri (dile göre)
AYLAR = "Ocak|Şubat|Mart|Nisan|Mayıs|Haziran|Temmuz|Ağustos|Eylül|Ekim|Kasım|Aralık"
SAYI_SOZ = ("bir|iki|üç|dört|beş|altı|yedi|sekiz|dokuz|on|yirmi|otuz|kırk|elli|altmış|yetmiş|seksen|doksan|"
            "yüz|bin|milyon|milyar|buçuk")
YAKLASIK_TR = r"(?:(?:yaklaşık|tahminen|en\s+az|en\s+fazla|neredeyse|aşağı\s+yukarı|kabaca)\s+)?"
AYLAR_DE = "Januar|Jänner|Februar|März|April|Mai|Juni|Juli|August|September|Oktober|November|Dezember"
# “rund”, “über”, “mehr als” … yaklaşıklık ifadeleri alıntıya dahil edilir (iddianın kesinliği onlara bağlı)
YAKLASIK_DE = (r"(?:(?:rund|über|mehr\s+als|weniger\s+als|fast|knapp|etwa|ungefähr|circa|ca\.|bis\s+zu|mindestens|"
               r"höchstens|nahezu|annähernd|beinahe|gut|schätzungsweise)\s+)?")
ZAHL_DE = ("zwei|drei|vier|fünf|sechs|sieben|acht|neun|zehn|elf|zwölf|dreizehn|vierzehn|fünfzehn|sechzehn|siebzehn|"
           "achtzehn|neunzehn|zwanzig|dreißig|vierzig|fünfzig|sechzig|siebzig|achtzig|neunzig|hundert|tausend")
AYLAR_EN = "January|February|March|April|May|June|July|August|September|October|November|December"
YAKLASIK_EN = (r"(?:(?:about|around|roughly|nearly|almost|over|more\s+than|less\s+than|fewer\s+than|some|at\s+least|"
               r"at\s+most|up\s+to|approximately|close\s+to|well\s+over|just\s+under|just\s+over)\s+)?")
NUM_EN = ("two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen|fifteen|sixteen|seventeen|"
          "eighteen|nineteen|twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety|hundred|thousand|dozen")
DESENLER = {
    "en": [
        ("tarih", re.compile(rf"\b(?:{AYLAR_EN})\s+\d{{1,2}}(?:st|nd|rd|th)?(?:,?\s+\d{{3,4}})?\b")),     # August 6, 1945
        ("tarih", re.compile(rf"\b\d{{1,2}}(?:st|nd|rd|th)?\s+(?:of\s+)?(?:{AYLAR_EN})(?:,?\s+\d{{3,4}})?\b")),  # 6 August 1945
        ("tarih", re.compile(rf"\b(?:{AYLAR_EN})\s+\d{{3,4}}\b")),                                        # August 1945
        ("tarih", re.compile(r"\b\d{1,2}:\d{2}(?:\s*[ap]\.?m\.?)?\b", re.I)),                             # 8:15 a.m.
        ("tarih", re.compile(r"\b\d{1,2}(?:st|nd|rd|th)\s+century\b", re.I)),                             # 20th century
        ("tarih", re.compile(r"\b(?:1[0-9]{3}|20[0-9]{2})s?\b")),                                         # 1945, 1920s
        ("rakam", re.compile(rf"{YAKLASIK_EN}(?:\$\s?\d[\d.,]*|\b\d[\d.,]*\s?(?:%|percent\b|per\s+cent\b))", re.I)),
        ("rakam", re.compile(rf"{YAKLASIK_EN}\$?\b\d[\d.,]*\s+(?:million|billion|trillion)\b", re.I)),
        ("rakam", re.compile(rf"{YAKLASIK_EN}\b(?:a|one|half\s+a|{NUM_EN})(?:[\s-]+(?:{NUM_EN}))*\s+"
                             rf"(?:million|billion|trillion)\b", re.I)),
        ("rakam", re.compile(rf"{YAKLASIK_EN}\b\d{{1,3}}(?:,\d{{3}})+(?:\.\d+)?\b", re.I)),                # 70,000
        ("rakam", re.compile(rf"{YAKLASIK_EN}\b(?:hundreds|thousands|millions)\s+of\b", re.I)),
        # yazıyla sayılar (2026-11-17: seslendirme için yazıyla yazılan rakamlar kaçıyordu): yazıyla yıl
        # ("fourteen ninety-five", "nineteen oh-five"), bileşik sayı ("fifty-two", "a hundred and twenty"), para birimi
        ("tarih", re.compile(r"\b(?:ten|eleven|twelve|thirteen|fourteen|fifteen|sixteen|seventeen|eighteen|nineteen|twenty)"
                             r"[\s-](?:oh[\s-](?:one|two|three|four|five|six|seven|eight|nine)|ten|eleven|twelve|thirteen|"
                             r"fourteen|fifteen|sixteen|seventeen|eighteen|nineteen|(?:twenty|thirty|forty|fifty|sixty|"
                             r"seventy|eighty|ninety)(?:-(?:one|two|three|four|five|six|seven|eight|nine))?)\b", re.I)),
        ("rakam", re.compile(rf"{YAKLASIK_EN}\b(?:\d[\d.,]*|a|one|{NUM_EN})(?:[\s-]+(?:and[\s-]+)?(?:{NUM_EN}|one))*\s+"
                             r"(?:ducats|dollars|pounds|francs|marks|reichsmarks|rubles|roubles|crowns|florins|guilders|"
                             r"lire|pesos|reales|shillings|pence|yen|talers|thalers|livres|sterling)\b", re.I)),
        ("rakam", re.compile(rf"{YAKLASIK_EN}\b(?:a|one|{NUM_EN})(?:[\s-]+(?:and[\s-]+)?(?:{NUM_EN}|one))+\b", re.I)),
        ("rakam", re.compile(rf"{YAKLASIK_EN}\b(?:\d+|{NUM_EN})(?:[\s-]+(?:{NUM_EN}))*\s+(?:years?|months?|days?|weeks?|"
                             r"hours?|minutes?|miles?|kilometers?|km|tons?|soldiers|men|people|dead|troops|tanks|"
                             r"aircraft|planes|ships|divisions|inhabitants)\b", re.I)),
        ("rakam", re.compile(rf"{YAKLASIK_EN}\b\d+(?:\.\d+)?\b", re.I)),
    ],
    "tr": [
        ("tarih", re.compile(rf"\b\d{{1,2}}\s+(?:{AYLAR})(?:\s+\d{{3,4}})?(?:['’]\w+)?", re.I)),
        ("tarih", re.compile(rf"\b(?:{AYLAR})(?:['’]\w+)?\s+\d{{3,4}}\b", re.I)),
        ("tarih", re.compile(r"\b(?:1[0-9]{3}|20[0-9]{2})(?:['’]\w+)?\b")),
        ("tarih", re.compile(r"\b\d{1,2}[:.]\d{2}(?=[\s,;]|$)")),                                        # saat 08.15
        ("tarih", re.compile(r"\b\d{1,2}\.\s*(?:yüzyıl|asır)\w*", re.I)),                                  # 20. yüzyıl
        ("rakam", re.compile(rf"{YAKLASIK_TR}(?:%\s?\d[\d.,]*|\b\d[\d.,]*\s?%|\byüzde\s+\S+)", re.I)),
        ("rakam", re.compile(rf"{YAKLASIK_TR}(?:\b\d{{1,3}}(?:[.,]\d{{3}})+\b|\b\d+[.,]?\d*\s+(?:bin|milyon|milyar)\w*)", re.I)),
        ("rakam", re.compile(rf"{YAKLASIK_TR}(?:\b(?:(?:{SAYI_SOZ})\s+)*(?:{SAYI_SOZ})\s+(?:bin|milyon|milyar)\w*|"
                             rf"\b(?:(?:{SAYI_SOZ})\s+)+yüz\w*)", re.I)),
        # sayı + birim ("altı yıl", "üç gün", "40 tank"); tek başına "bir" (bir gün = deyim) ve "ayrı" gibi kelimeler hariç
        ("rakam", re.compile(rf"\b(?!bir\s)(?:(?:{SAYI_SOZ}|\d+)\s+)+(?:yıl|gün|hafta|saat|dakika|asır|yüzyıl|kilometre|"
                             rf"km|ton|asker|kişi|uçak|gemi|tank)\w*|\b(?!bir\s)(?:(?:{SAYI_SOZ}|\d+)\s+)+ay(?:lık|da|dır|ı|ın|lar\w*)?\b",
                             re.I)),
        ("rakam", re.compile(rf"{YAKLASIK_TR}\b\d+\b", re.I)),
    ],
    "de": [
        ("tarih", re.compile(r"\b\d{1,2}\.\s?\d{1,2}\.\s?\d{2,4}\b")),                                   # 6.8.1945
        ("tarih", re.compile(r"\b\d{1,2}:\d{2}(?:\s*Uhr)?\b|\b\d{1,2}\.\d{2}\s*Uhr\b")),                   # 8:15 Uhr
        ("tarih", re.compile(r"\b\d{1,2}\.\s*(?:Jahrhunderts?|Jahrtausends?)\b", re.I)),                  # 20. Jahrhundert
        ("tarih", re.compile(rf"\b\d{{1,2}}\.\s*(?:{AYLAR_DE})(?:\s+\d{{3,4}})?\b", re.I)),             # 6. August 1945
        ("tarih", re.compile(rf"\b(?:{AYLAR_DE})\s+\d{{3,4}}\b")),                                      # August 1945
        ("tarih", re.compile(r"\b(?:1[0-9]{3}|20[0-9]{2})(?:er(?:\s+Jahren?|-Jahren?)?)?\b")),           # 1945, 1940er Jahre
        ("rakam", re.compile(rf"{YAKLASIK_DE}(?:%\s?\d[\d.,]*|\b\d[\d.,]*\s?(?:%|Prozent\b))", re.I)),
        ("rakam", re.compile(rf"{YAKLASIK_DE}\b\d[\d.,]*\s+(?:Millionen|Million|Milliarden|Milliarde|Mio\.|Mrd\.)", re.I)),
        ("rakam", re.compile(rf"{YAKLASIK_DE}\b(?:ein(?:e|einhalb)?|anderthalb|{ZAHL_DE})\w*\s+"
                             rf"(?:Millionen|Million|Milliarden|Milliarde)\b", re.I)),
        ("rakam", re.compile(rf"{YAKLASIK_DE}\b\d{{1,3}}(?:\.\d{{3}})+(?:,\d+)?\b", re.I)),                # 70.000 / 1.500,5
        # siebzigtausend, hundertvierzigtausend, Hunderttausende, Tausende (Jahrhundert hariç)
        ("rakam", re.compile(rf"{YAKLASIK_DE}\b(?!\w*jahrhundert)\w*(?:hundert|tausend)\w*\b", re.I)),
        ("rakam", re.compile(rf"{YAKLASIK_DE}\b(?:\d+|{ZAHL_DE})\s+(?:Jahre|Jahren|Monate|Monaten|Tage|Tagen|Wochen|"
                             r"Stunden|Minuten|Kilometer|km|Tonnen|Soldaten|Menschen|Tote|Toten|Opfer|Panzer|Flugzeuge|"
                             r"Schiffe|Divisionen|Einwohner)\b", re.I)),
        ("rakam", re.compile(rf"{YAKLASIK_DE}\b\d+(?:,\d+)?\b(?!\.\s*(?:{AYLAR_DE}))", re.I)),
    ],
}
DURUMLAR = {"dogru": "✓ doğrulandı", "supheli": "⚠ şüpheli", "yanlis": "✗ kaynaklarla çelişiyor",
            "dogrulanamadi": "? kaynak bulunamadı", "bekliyor": "… bekliyor"}


# ------------------------------------------------------------------ metin alımı
def dosyadan_metin(ad, veri):
    """Yüklenen .txt / .docx dosyasından düz metin. Paragraflar satır, boş paragraflar boş satır olur."""
    ad = str(ad).lower()
    if ad.endswith(".docx"):
        metin = _docx_metin(veri)
    elif ad.endswith(".txt") or "." not in ad:
        for kod in ("utf-8-sig", "cp1254", "latin-1"):
            try:
                metin = veri.decode(kod); break
            except UnicodeDecodeError:
                continue
    else:
        raise SystemExit("Yalnızca .txt ve .docx dosyaları okunabilir")
    return duzle(metin)


def _docx_metin(veri):
    w = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
    try:
        kok = ET.fromstring(zipfile.ZipFile(io.BytesIO(veri)).read("word/document.xml"))
    except (zipfile.BadZipFile, KeyError) as e:
        raise SystemExit(f"Word dosyası okunamadı: {e}")
    satirlar = []
    for p in kok.iter(w + "p"):
        parca = []
        for e in p.iter():
            if e.tag == w + "t":
                parca.append(e.text or "")
            elif e.tag in (w + "tab",):
                parca.append(" ")
            elif e.tag in (w + "br", w + "cr"):
                parca.append("\n")
        satirlar.append("".join(parca))
    return "\n".join(satirlar)


def duzle(metin):
    """Yalnızca satır sonları ve satır sonu boşlukları düzenlenir; kelimelere dokunulmaz."""
    satirlar = [s.rstrip() for s in metin.replace("\r\n", "\n").replace("\r", "\n").replace(" ", " ").split("\n")]
    return re.sub(r"\n{3,}", "\n\n", "\n".join(satirlar)).strip("\n")


def bloklar(metin):
    """Boş satırla ayrılan bloklar (her blok tek satıra indirilir: yalnız boşluk değişir)."""
    return [" ".join(b.split()) for b in re.split(r"\n\s*\n", metin) if b.strip()]


KISALTMALAR = {"z.", "b.", "ca.", "d.", "h.", "u.", "a.", "dr.", "nr.", "bzw.", "vgl.", "chr.", "v.", "n.", "jh.", "jhd.",
               "st.", "prof.", "gen.", "mio.", "mrd.", "bd.", "s.", "m.ö.", "m.s.", "vb.", "vs.", "örn.", "yy.", "çev.",
               "mr.", "mrs.", "ms.", "jr.", "sr.", "lt.", "col.", "capt.", "sgt.", "gov.", "pres.", "sen.", "rep.", "e.g.",
               "i.e.", "etc.", "no.", "u.s.", "u.k.", "a.m.", "p.m.", "approx.", "dept.", "corp.", "inc.", "co."}


def cumleler(blok):
    """Cümlelere böler (metin aynen kalır). Sıra sayısı ("6. August", "2. Dünya Savaşı") ve kısaltmalardan
    ("z. B.", "ca.", "M.Ö.") sonra cümle bitmiş sayılmaz."""
    sonuc, cari = [], []
    for tok in blok.split():
        cari.append(tok)
        cip = tok.rstrip("\"”’»)'")
        if not cip.endswith((".", "!", "?", "…")):
            continue
        if cip.endswith(".") and (re.fullmatch(r"\d{1,2}\.", cip) or cip.lower() in KISALTMALAR
                                  or re.fullmatch(r"(?:\w\.)+", cip) and len(cip) <= 4):
            continue
        sonuc.append(" ".join(cari)); cari = []
    if cari:
        sonuc.append(" ".join(cari))
    return sonuc


def otomatik_bol(metin, hedef=40, alt=25, ust=60):
    """Paragraf ve cümle sınırına saygılı otomatik bölme: sahne başına ~25–60 kelime (≈ 12–30 sn anlatım).
    Cümle asla bölünmez; paragraf sonu, sahne yeterince doluysa doğal kesimdir."""
    sahneler, cari = [], []
    say = lambda: sum(len(c.split()) for c in cari)
    for paragraf in bloklar(metin):
        for c in cumleler(paragraf):
            n = len(c.split())
            if cari and say() >= alt and say() + n > ust:
                sahneler.append(" ".join(cari)); cari = []
            cari.append(c)
            if say() >= hedef:
                sahneler.append(" ".join(cari)); cari = []
        if cari and say() >= alt * 0.7:
            sahneler.append(" ".join(cari)); cari = []
    if cari:
        if sahneler and len(" ".join(cari).split()) < 12:
            sahneler[-1] += " " + " ".join(cari)
        else:
            sahneler.append(" ".join(cari))
    return sahneler


# ------------------------------------------------------------------ proje açma ve taslak
def proje_ac(baslik, metin, sinir="otomatik", slug=None):
    metin = duzle(metin)
    if len(metin.split()) < 5:
        raise SystemExit("Metin çok kısa ya da boş")
    if sinir not in ("otomatik", "kullanici"):
        raise SystemExit("Sahne sınırı 'otomatik' ya da 'kullanici' olmalı")
    p = Proje.yeni(baslik.strip(), slug, mod="metin", sahne_siniri=sinir)
    p.yol("kaynak_metin.txt").write_text(metin + "\n", "utf-8")
    taslak(p)
    p.olay(f"Metin ver: {len(metin.split())} kelime alındı ({'boş satır = yeni sahne' if sinir == 'kullanici' else 'otomatik bölme'})")
    return p


def kaynak_metin(p):
    return p.yol("kaynak_metin.txt").read_text("utf-8")


def taslak(p):
    """Sahne taslağı (tip/medya boş, Claude dolduracak) + iddia adayları."""
    metin = kaynak_metin(p)
    dil, puan = dil_algila(metin)
    p.d["dil"] = dil; p.kaydet()
    parcalar = bloklar(metin) if p.d.get("sahne_siniri") == "kullanici" else otomatik_bol(metin)
    sahneler = [dict(id=f"s{i + 1:02d}", tip="arsiv", metin=m, medya=[], taslak=True) for i, m in enumerate(parcalar)]
    s = dict(baslik=p.d["konu"], aciklama="", kaynak="metin", sahneler=sahneler)
    p.yol("senaryo.json").write_text(json.dumps(s, ensure_ascii=False, indent=1), "utf-8")
    p.yol("iddialar.json").write_text(json.dumps(dict(iddialar=aday_iddialar(sahneler, dil), oneriler=[]),
                                                 ensure_ascii=False, indent=1), "utf-8")


def aday_iddialar(sahneler, dil="tr"):
    """Tarih ve rakam içeren her cümle bir aday satır (desenler metnin diline göre). Claude iddiayı yazar,
    kaynaklandırır, eksikleri ekler."""
    satirlar = []
    for sh in sahneler:
        for c in cumleler(sh.get("metin", "")):
            bulunan, turler, kapli = [], [], []
            for tur, desen in DESENLER[dil]:
                for m in desen.finditer(c):
                    if any(a <= m.start() < b or a < m.end() <= b for a, b in kapli):
                        continue
                    kapli.append((m.start(), m.end())); bulunan.append((m.start(), m.group(0)))
                    if tur not in turler:
                        turler.append(tur)
            if bulunan:
                satirlar.append(dict(id=f"i{len(satirlar) + 1:02d}", sahne=sh["id"], cumle=c,
                                     alintilar=[x for _, x in sorted(bulunan)], tur=turler, iddia="",
                                     kaynak="", kaynak_baslik="", durum="bekliyor", not_=""))
    return satirlar


def taslak_ozeti(p):
    s = json.loads(p.yol("senaryo.json").read_text("utf-8"))
    i = json.loads(p.yol("iddialar.json").read_text("utf-8"))["iddialar"]
    return (f"{DIL_AD[p.d.get('dil', 'tr')]} · {len(s['sahneler'])} sahne ({'kullanıcı sınırları' if p.d.get('sahne_siniri') == 'kullanici' else 'otomatik bölme'}), "
            f"{len(i)} tarih/rakam içeren cümle (iddia adayı)")


# ------------------------------------------------------------------ denetimler
def butunluk(p, s):
    """Sahnelerin metni, kullanıcının metniyle kelimesi kelimesine aynı mı? Değilse SystemExit (ilk fark gösterilir).
    Kullanıcı sınırlarında (boş satır = yeni sahne) her blok tam olarak bir sahnedir."""
    asil = kaynak_metin(p).split()
    sahne = " ".join(sh.get("metin", "") for sh in s["sahneler"]).split()
    if asil != sahne:
        i = next((k for k, (a, b) in enumerate(zip(asil, sahne)) if a != b), min(len(asil), len(sahne)))
        raise SystemExit("Metin bütünlüğü bozuldu — sahnelerin metni kullanıcının metninden farklı.\n"
                         f"  kullanıcı metni, {i + 1}. kelime: …{' '.join(asil[max(0, i - 6):i + 6])}…\n"
                         f"  sahneler,        {i + 1}. kelime: …{' '.join(sahne[max(0, i - 6):i + 6])}…\n"
                         "  Metin kullanıcı onayı olmadan değiştirilemez; senaryo.json'daki metni düzeltin.")
    if p.d.get("sahne_siniri") == "kullanici":
        dolu = [" ".join(sh["metin"].split()) for sh in s["sahneler"] if sh.get("metin", "").strip()]
        if dolu != bloklar(kaynak_metin(p)):
            raise SystemExit("Sahne sınırları kullanıcının boş satırlarıyla uyuşmuyor (sınırları kullanıcı belirledi; "
                             "bölme değiştirilemez, yalnızca sessiz başlık sahnesi eklenebilir).")


def eksikler(p):
    """Claude hazırlığından eksik kalanlar (boşsa hazır)."""
    from asamalar.senaryo import dogrula
    s = json.loads(p.yol("senaryo.json").read_text("utf-8"))
    e = [f"{sh['id']}: taslak (tip/medya atanmadı)" for sh in s["sahneler"] if sh.get("taslak")]
    try:
        dogrula(s)
    except SystemExit as h:
        e += [x.strip(" -") for x in str(h).splitlines()[1:]]
    iddialar = json.loads(p.yol("iddialar.json").read_text("utf-8"))["iddialar"]
    e += [f"{x['id']}: iddia kaynaklandırılmadı" for x in iddialar if x.get("durum", "bekliyor") == "bekliyor"]
    e += [f"{x['id']}: durum '{x['durum']}' geçersiz" for x in iddialar if x.get("durum") not in DURUMLAR]
    e += [f"{x['id']}: doğrulandı ama kaynak yok" for x in iddialar if x.get("durum") == "dogru" and not x.get("kaynak")]
    metin = " ".join(sh.get("metin", "") for sh in s["sahneler"])
    e += [f"{x['id']}: alıntı metinde yok: “{a}”" for x in iddialar for a in x.get("alintilar", []) if a not in metin]
    return e


def tahmini_ogeler(s, dil="tr"):
    """Seslendirme yokken stil denetimi için tahmini zaman çizelgesi (hedef hızın ortası, heceye göre kelime zamanı)."""
    import hizalama
    from motor.zaman import planlar
    hiz = sum(A.hedef_wpm(dil)) / 2 / 60            # kelime/sn
    t, ogeler = 0.0, []
    for sh in s["sahneler"]:
        kel = [w for w in sh.get("metin", "").split()]
        if kel:
            sure = len(kel) / hiz
            hece = [hizalama._hece(w, dil) for w in kel]; top = sum(hece); acc = 0.0; kz = []
            for w, h in zip(kel, hece):
                kz.append(dict(t=sure * acc / top, w=w.strip(hizalama.NOKTALAMA))); acc += h
            o = dict(sahne=sh, bas=t, sure=sure + A.PAD_ONCE + A.PAD_SONRA, ses_bas=t, ses_sure=sure, kelimeler=kz)
        else:
            o = dict(sahne=sh, bas=t, sure=float(sh.get("sure", A.BASLIK_SURE)), ses_bas=None, ses_sure=0, kelimeler=[])
        if sh.get("tip") == "arsiv" and sh.get("medya"):
            o["planlar"] = planlar(o)
        ogeler.append(o); t += o["sure"]
    return ogeler, t + A.SON_SURE


# ------------------------------------------------------------------ aşama
def calistir(p):
    e = eksikler(p)
    if e:
        raise SystemExit(f"Hazırlık tamamlanmadı ({len(e)} eksik). Claude'a şunu yazın: “{p.slug} metnini hazırla”\n  - "
                         + "\n  - ".join(e[:25]) + ("" if len(e) <= 25 else f"\n  … ve {len(e) - 25} eksik daha"))
    from asamalar.senaryo import rehber_denetimi
    s = json.loads(p.yol("senaryo.json").read_text("utf-8"))
    butunluk(p, s)
    veri = json.loads(p.yol("iddialar.json").read_text("utf-8"))
    iddialar, oneriler = veri["iddialar"], veri.get("oneriler", [])
    ogeler, toplam = tahmini_ogeler(s, p.dil)
    kelime = len(kaynak_metin(p).split())
    denetim, uyarilar = rehber_denetimi(s, ogeler, toplam, sum(A.hedef_wpm(p.dil)) / 2, p.dil)
    denetim = [d for d in denetim if "Anlatım hızı" not in d]          # hız seslendirmeden sonra ölçülür
    uyarilar = [u for u in uyarilar if "Anlatım hızı" not in u]
    sup = [x for x in iddialar if x["durum"] in ("supheli", "yanlis", "dogrulanamadi")]

    sat = [f"# {s['baslik']} — metin hazırlığı", "",
           f"- Kaynak: kullanıcının metni (`kaynak_metin.txt`), **{kelime} kelime — kelimeler değiştirilmedi** (bütünlük denetimi ✓)",
           f"- Dil: **{DIL_AD[p.d.get('dil', 'tr')]}** (metinden algılandı)",
           f"- Sahne bölme: {'kullanıcının boş satırları' if p.d.get('sahne_siniri') == 'kullanici' else 'otomatik (paragraf/cümle sınırı)'} "
           f"· {sum(1 for x in s['sahneler'] if x.get('metin', '').strip())} anlatımlı sahne"
           f" + {sum(1 for x in s['sahneler'] if not x.get('metin', '').strip())} sessiz başlık",
           f"- Tahmini süre: **{int(toplam // 60)}:{int(toplam % 60):02d}** (hedef hız {sum(A.hedef_wpm(p.dil)) // 2} kelime/dk ile; "
           "gerçek süre ve kelime/dk seslendirmeden sonra ölçülür)",
           f"- İddia tablosu: {len(iddialar)} satır · {sum(1 for x in iddialar if x['durum'] == 'dogru')} doğrulandı · "
           f"**{len(sup)} işaretli**", "",
           "## Stil denetimi (yalnızca uyarı — metin değiştirilmez)", *[f"- {d}" for d in denetim], ""]
    if oneriler:
        sat += ["## Düzeltme önerileri (UYGULANMADI — onayınızı bekler)", ""]
        sat += [f"{k + 1}. **{o.get('sahne', '')}** — {o.get('oneri', '')}" + (f"  \n   Gerekçe: {o['neden']}" if o.get("neden") else "")
                for k, o in enumerate(oneriler)]
        sat.append("")
    sat += ["## Sahneler", "", "| Sahne | Tip | Ay | Medya (arama) | Metin |", "|---|---|---|---|---|"]
    for sh in s["sahneler"]:
        medya = "<br>".join(f"{m['tur']}: {m.get('sorgu') or m.get('kutuphane_id')}" + (f" — *{m['ipucu']}*" if m.get("ipucu") else "")
                            for m in sh.get("medya", []))
        ek = " ⚡" if sh.get("flas") else ""
        sat.append(f"| {sh['id']} | {sh['tip']}{ek} | {sh.get('ay', '')} | {medya} | "
                   f"{sh.get('metin') or '(sessiz: ' + ' / '.join(x for x in (sh.get('satir1'), sh.get('satir2')) if x) + ')'} |")
    sat += ["", "## İddia tablosu", "", "| # | Sahne | Metindeki ifade | İddia | Durum | Kaynak | Not |", "|---|---|---|---|---|---|---|"]
    for x in iddialar:
        kaynak = f"[{x.get('kaynak_baslik') or 'kaynak'}]({x['kaynak']})" if x.get("kaynak") else "—"
        sat.append(f"| {x['id']} | {x['sahne']} | {' · '.join(x.get('alintilar', []))} | {x.get('iddia', '')} | "
                   f"{DURUMLAR[x['durum']]} | {kaynak} | {x.get('not_', '')} |")
    p.yol("hazirlik_ozet.md").write_text("\n".join(sat) + "\n", "utf-8")
    return dict(dosyalar=["hazirlik_ozet.md", "senaryo.json", "iddialar.json"], toplam_sure=round(toplam, 1),
                uyarilar=[f"Stil: {u}" for u in uyarilar] + [f"İddia {x['id']} ({x['sahne']}): {DURUMLAR[x['durum']]} — "
                                                             f"{x.get('iddia') or ' · '.join(x.get('alintilar', []))}" for x in sup],
                sure_rapor=f"Tahmini süre {int(toplam // 60)}:{int(toplam % 60):02d} · {kelime} kelime · "
                           f"{len(iddialar)} iddia ({len(sup)} işaretli) · {len(oneriler)} öneri (uygulanmadı)")


def kaynak_guncelle(p, s, neden):
    """Kullanıcı panelden bir sahnenin metnini değiştirdiğinde kaynak metin de güncellenir (bütünlük için)."""
    p.yol("kaynak_metin.txt").write_text("\n\n".join(sh["metin"].strip() for sh in s["sahneler"]
                                                     if sh.get("metin", "").strip()) + "\n", "utf-8")
    p.olay(f"Metin kullanıcı tarafından değiştirildi ({neden})")
