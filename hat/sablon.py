# Şablon içerik koruması (2026-11-17).
#
# Neden: kullanıcının diğer kanalı YouTube İş Ortağı Programı'ndan "tekrar eden / şablon içerik" (templated storylines)
# gerekçesiyle reddedildi. Ders: her videoda aynı kanca, aynı iskelet, aynı geçiş ve kapanış cümleleri kanalı şablon gibi
# gösteriyor. Bu modül senaryoyu seslendirmeden ÖNCE dört açıdan denetler:
#   1. Yasak kalıplar     — kurucu kanalın imza formülleri, yapay zekâ ağzı, ilk 3 dakikada yol haritası/köprü cümlesi.
#                           Bulunursa senaryo aşaması DURUR.
#   2. Sınırlı kalıplar   — kendisi kötü olmayan ama sık kullanılınca kalıplaşan biçimler (videoda en çok N kez).
#   3. Benzerlik          — senaryonun önceki senaryolarla ortak 6'lı kelime dizileri ve ≥8 kelimelik ortak parçalar.
#   4. Yapı çeşidi        — senaryo.json → "yapi": {"kanca", "iskelet", "kapanis"}; aynı kanca art arda, aynı üçlü son
#                           4 videoda tekrar etmez. Başlık kalıbı da son videolarla karşılaştırılır.
# Kullanım: python hat/vid.py sablon <slug>   (senaryo aşaması da kendiliğinden çalıştırır → senaryo_ozet.md)
import json, re
from pathlib import Path

# ------------------------------------------------------------------ yapı çeşitleri (stil_rehberi.md §4b)
YAPI = {
    "kanca": {
        "kesin-sahne": "tam tarih + yer + rakam ile açılan sahne, ardından kırılma",
        "mit-masal": "herkesin bildiği mitin masal gibi anlatımı, sonra çatlak",
        "uc-nesne": "gerçek neden adı verilmeden üç somut nesneyle ima edilir",
        "canlandirma": "izleyiciyi o anın içine koyan kısa canlandırma (\"Imagine you are…\")",
        "sonuctan-geri": "sonuçla / en çarpıcı anla açılır, sonra geriye sarılır",
        "belge": "bir belge, mektup, kayıt ya da rakam tablosundan okunan tek satırla açılır",
        "soru-paradoks": "rakamlarla kurulmuş tek bir paradoks sorusu",
    },
    "iskelet": {
        "katmanli": "yaygın açıklama → 3–5 katman → en derin katman sonda",
        "kronolojik-gerilim": "tek olay / kısa dönem, zaman sırasıyla gerilim; katmanlar kronolojinin içinde açılır",
        "mit-once": "mit en güçlü hâliyle uzun anlatılır, karşı tez geç bölümde (%65–80) çürütür",
        "karakter": "bir ya da iki insanın kararları üzerinden; olay onların gözünden",
        "iki-kefe": "iki tarafın / kazanan–kaybedenin dönüşümlü anlatımı, kendi tarafının bedeli dahil",
        "dosya": "soruşturma dosyası gibi: kanıt kanıt ilerler, her bölüm bir delil",
    },
    "kapanis": {
        "kisa-muhur": "12–26 sn: başlığın mühür okunuşu, açılış imgesine bağlı beğeni, sonraki video ipliği",
        "uzun-karar-sorusu": "~35 sn: izleyiciye karar sorusu, yorum çağrısı, abone, sonraki video köprüsü",
        "cember-ders": "açılış imgesine dönüş + bugünkü paralel, ardından kısa CTA",
        "acik-soru": "çözülmemiş bir soruyla biter; yorumlara o soru sorulur",
    },
}

# ------------------------------------------------------------------ yasak kalıplar (senaryo aşamasını durdurur)
# (desen, açıklama, kapsam) — kapsam: "metin" tüm anlatım, "ilk3" ilk ~3 dakika (ILK3_KELIME), "baslik" video başlığı
ILK3_KELIME = 540
YASAK = [
    # kurucu kanalın imzası (CLAUDE.md → Görünüm kimliği: kopyalanmaz)
    (r"\bthat(?:'s| is) the real reason\b", "kurucu kanalın mühür cümlesi", "metin"),
    (r"\bwhat historians get wrong\b", "kurucu kanalın seri formülü", "metin"),
    (r"^the real reason\b", "kurucu kanalın başlık formülü (\"The Real Reason …\")", "baslik"),
    (r"\bit wasn'?t\b.*$", "kurucu kanalın alt başlık formülü (\"— It Wasn't …\")", "baslik"),
    (r"^the true origin\b|\bwhat historians get wrong\b", "kurucu kanalın başlık formülü", "baslik"),
    # yapay zekâ ağzı / YouTube klişesi
    (r"\blet'?s dive in\b|\blet us dive in\b|\bdive (?:deep )?into\b", "yapay zekâ ağzı (\"dive in\")", "metin"),
    (r"\bbuckle up\b", "klişe (\"buckle up\")", "metin"),
    (r"\blittle did (?:they|he|she|anyone) know\b", "klişe (\"little did they know\")", "metin"),
    (r"\bthe rest is history\b", "klişe (\"the rest is history\")", "metin"),
    (r"\bin this video\b|\btoday we(?:'ll| will| are going to)\b|\bin today'?s video\b", "\"in this video\" sunuculuğu", "metin"),
    (r"\bstay tuned\b|\bsmash (?:that|the) like\b|\bwithout further ado\b", "YouTube klişesi", "metin"),
    (r"\btapestry\b|\bdelve\b|\ba testament to\b|\bit'?s (?:important|worth) (?:to note|noting)\b",
     "yapay zekâ ağzı (tapestry / delve / testament / worth noting)", "metin"),
    # ilk 3 dakika: yol haritası ve köprü cümlesi yok (diğer kanalın tutma dersi, 2026-10-14)
    (r"\bthat is the first layer\b|\bthat'?s the first layer\b|\blet(?:'s| us) start (?:with|by)\b",
     "ilk 3 dakikada köprü cümlesi", "ilk3"),
    (r"\bwe(?:'ll| will) (?:look at|explore|cover|examine) (?:three|four|five|\d)\b|\bin (?:three|four|five) (?:parts|chapters|layers)\b",
     "ilk 3 dakikada yol haritası", "ilk3"),
]

# ------------------------------------------------------------------ sınırlı kalıplar (uyarı)
SINIRLI = [
    (r"\b(?:it|this|that|he|she|they) (?:wasn'?t|was not|weren'?t|were not)\b[^.!?]{0,90}\.\s+(?:it|this|that|he|she|they) (?:was|were)\b",
     "\"It wasn't X. It was Y.\" biçimi (öteki düzeltme biçimleriyle karıştır)", 8),
    (r"\b(?:to|in order to) understand (?:why|how|what|this|that|\w+),? (?:we|you) (?:first )?(?:need|have|must) to\b",
     "\"To understand X, we first need to…\" köprüsü", 1),
    (r"\b(?:only|just) (?:half|part) of the story\b|\bnot wrong,? (?:just|but) incomplete\b", "\"yanlış değil, eksik\" pivotu", 1),
    (r"\bdarkest (?:turn|chapter|twist)\b|\bwhere (?:it|the story|things) gets? (?:darker|stranger|interesting)\b",
     "\"darkest turn / where it gets darker\" geçişi", 1),
    (r"\band (?:this|that) is where\b", "\"And this is where…\" geçişi", 2),
    (r"\bbut (?:even )?(?:this|that) (?:alone )?(?:was not|wasn'?t) enough\b", "\"But even this wasn't enough\" uçurumu", 2),
    (r"\bnext time (?:someone|anyone) tells you\b", "\"next time someone tells you\" kapanışı", 1),
    (r"\bhere(?:'s| is) the (?:thing|catch|twist)\b", "\"here's the thing\" geçişi", 1),
    # diğer kanalın kalite listesi madde 10 (referans medyanı 3): somut ad/eser olmadan otorite
    (r"\b(?:historians|scholars|experts|many|some|most people|critics) (?:have )?(?:believe|say|argue|think|agree|claim|"
     r"suggest|believed|said|argued|thought|agreed|claimed|suggested)\b", "belirsiz otorite (\"historians believe\")", 4),
]

# ------------------------------------------------------------------ benzerlik eşikleri
# Kalibrasyon (2026-11-17, referans_metinler/ 12 transkript birbirine karşı): kalıplaşmış iki gerçek kanalda bile
# (Markets of the Past, Okeanos History) videolar arası ortak 6'lı dizi oranı %0,29–0,57. Asıl sinyal oran değil, tekrar
# eden cümleler: "and that is the real reason", "that story is on your screen right now, I'll see you there",
# "if you made it this far", "we have to go back to" — kanal_kaliplari bunları neredeyse gürültüsüz yakaladı.
SINGIL = 6                 # ortak dizi uzunluğu (kelime)
BENZER_UYARI = 0.008       # referans kanalların en kalıplısının (%0,57) üstü
BENZER_YUKSEK = 0.015
ORTAK_PARCA = 8            # bu uzunlukta ve üstündeki ortak parçalar tek tek listelenir
EN_AZ_KELIME = 400         # bundan kısa senaryolar (deneme projeleri) karşılaştırmaya girmez
SON_N = 20                 # benzerlikte bakılan önceki senaryo sayısı
YAPI_PENCERE = 4           # aynı (kanca, iskelet, kapanış) üçlüsü bu kadar videoda tekrar etmez


def _kelimeler(metin):
    metin = metin.lower().replace("’", "'")
    return re.findall(r"[a-zà-ÿ0-9äöüßçğışş']+", metin)


def _singiller(k, n=SINGIL):
    return {tuple(k[i:i + n]) for i in range(len(k) - n + 1)}


def anlatim(s):
    return " ".join((sh.get("metin") or "").strip() for sh in s.get("sahneler", []))


def onceki_senaryolar(projeler_dizini, haric=None):
    """Önceki projelerin senaryoları, eskiden yeniye: [(slug, olusturma, senaryo)]. Kısa (deneme) senaryolar atlanır."""
    sonuc = []
    for d in Path(projeler_dizini).glob("*"):
        if d.name == haric or not (d / "senaryo.json").exists() or not (d / "proje.json").exists():
            continue
        try:
            s = json.loads((d / "senaryo.json").read_text("utf-8"))
            pj = json.loads((d / "proje.json").read_text("utf-8"))
        except Exception:
            continue
        if pj.get("deneme") or len(anlatim(s).split()) < EN_AZ_KELIME:
            continue
        sonuc.append((d.name, pj.get("olusturma", ""), s))
    return sorted(sonuc, key=lambda x: x[1])


def yasak_bul(s):
    """[(açıklama, alıntı)] — yasak kalıplar."""
    metin = anlatim(s)
    ilk3 = " ".join(metin.split()[:ILK3_KELIME])
    baslik = (s.get("baslik") or "").strip()
    bulgular = []
    for desen, ad, kapsam in YASAK:
        hedef = {"metin": metin, "ilk3": ilk3, "baslik": baslik}[kapsam]
        for m in re.finditer(desen, hedef, re.I | re.M):
            bulgular.append((ad, _alinti(hedef, m)))
    return bulgular


def sinirli_bul(s):
    """[(açıklama, sayı, sınır, ilk alıntı)] — sınırı aşan kalıplar."""
    metin = anlatim(s)
    sonuc = []
    for desen, ad, sinir in SINIRLI:
        es = list(re.finditer(desen, metin, re.I))
        if len(es) > sinir:
            sonuc.append((ad, len(es), sinir, _alinti(metin, es[0])))
    return sonuc


def _alinti(metin, m, pay=40):
    a, b = max(0, m.start() - pay), min(len(metin), m.end() + pay)
    return ("…" if a else "") + metin[a:b].replace("\n", " ").strip() + ("…" if b < len(metin) else "")


def benzerlik(s, onceki):
    """Her önceki senaryo için (slug, oran, [ortak parçalar]) — orana göre azalan."""
    k = _kelimeler(anlatim(s))
    A = _singiller(k)
    if not A:
        return []
    sonuc = []
    for slug, _, s2 in onceki[-SON_N:]:
        k2 = _kelimeler(anlatim(s2))
        ortak = A & _singiller(k2)
        if not ortak:
            continue
        sonuc.append((slug, len(ortak) / len(A), _ortak_parcalar(k, ortak)))
    return sorted(sonuc, key=lambda x: -x[1])


def _ortak_parcalar(k, ortak, en_az=ORTAK_PARCA):
    """Ortak 6'lı dizileri ardışık parçalara birleştirir; en_az kelime ve üstünü döndürür."""
    parcalar, i, n = [], 0, len(k)
    while i <= n - SINGIL:
        if tuple(k[i:i + SINGIL]) in ortak:
            j = i
            while j + 1 <= n - SINGIL and tuple(k[j + 1:j + 1 + SINGIL]) in ortak:
                j += 1
            uzunluk = j - i + SINGIL
            if uzunluk >= en_az:
                parcalar.append(" ".join(k[i:i + uzunluk]))
            i = j + 1
        else:
            i += 1
    return parcalar


def kanal_kaliplari(s, onceki, en_az_video=2):
    """Bu senaryoda olup önceki en az `en_az_video` senaryoda da geçen 6'lı diziler → tekrar eden kanal kalıbı.
    Ardışık diziler tek parçaya birleştirilir (okunur cümle)."""
    k = _kelimeler(anlatim(s))
    A = _singiller(k)
    say = {}
    for _, _, s2 in onceki[-SON_N:]:
        for g in A & _singiller(_kelimeler(anlatim(s2))):
            say[g] = say.get(g, 0) + 1
    return _ortak_parcalar(k, {g for g, c in say.items() if c >= en_az_video}, en_az=SINGIL)


def yapi_denetimi(s, onceki):
    """(hatalar, uyarılar) — yapi alanı ve rotasyon."""
    hatalar, uyarilar = [], []
    y = s.get("yapi")
    if not isinstance(y, dict):
        return ["senaryo.json → \"yapi\": {\"kanca\", \"iskelet\", \"kapanis\"} yok (stil_rehberi.md §4b)"], []
    for alan, secenek in YAPI.items():
        if y.get(alan) not in secenek:
            hatalar.append(f"yapi.{alan} = {y.get(alan)!r}; geçerli: {', '.join(secenek)}")
    if hatalar:
        return hatalar, []
    gecmis = [x[2].get("yapi") for x in onceki if isinstance(x[2].get("yapi"), dict)]
    if gecmis and gecmis[-1].get("kanca") == y["kanca"]:
        uyarilar.append(f"Kanca türü bir önceki videoyla aynı ({y['kanca']}); art arda aynı kanca kullanma")
    uclu = (y["kanca"], y["iskelet"], y["kapanis"])
    son = gecmis[-YAPI_PENCERE:]
    if any((g.get("kanca"), g.get("iskelet"), g.get("kapanis")) == uclu for g in son):
        uyarilar.append(f"Aynı yapı üçlüsü ({' / '.join(uclu)}) son {YAPI_PENCERE} videoda kullanılmış")
    for alan in YAPI:
        n = sum(g.get(alan) == y[alan] for g in son)
        if len(son) >= 3 and n >= 3:
            uyarilar.append(f"{alan} = {y[alan]} son {len(son)} videonun {n}'ünde var; başka bir tür seç")
    return [], uyarilar


def baslik_denetimi(s, onceki, pencere=5):
    """Başlığın ilk üç kelimesi son videolardan birinde de varsa uyarı (seri adı / bilinçli kalıp hariç)."""
    b = _kelimeler(s.get("baslik") or "")[:3]
    if len(b) < 3:
        return []
    seri = [w.lower() for w in (s.get("seri") or "").split()]
    if seri and b[:len(seri)] == seri[:3]:
        return []
    ayni = [slug for slug, _, s2 in onceki[-pencere:] if _kelimeler(s2.get("baslik") or "")[:3] == b]
    return [f"Başlık \"{' '.join(b)} …\" ile başlıyor; son {pencere} videodan {', '.join(ayni)} de öyle"] if ayni else []


def denetle(s, projeler_dizini, slug=None):
    """Dönüş: dict(hatalar=[...], uyarilar=[...], satirlar=[...]) — satırlar senaryo_ozet.md'ye yazılır."""
    onceki = onceki_senaryolar(projeler_dizini, haric=slug)
    hatalar, uyarilar, satirlar = [], [], []
    for ad, al in yasak_bul(s):
        hatalar.append(f"Yasak kalıp — {ad}: “{al}”")
    yh, yu = yapi_denetimi(s, onceki)
    hatalar += yh; uyarilar += yu
    for ad, n, sinir, al in sinirli_bul(s):
        uyarilar.append(f"Sınırlı kalıp {n} kez (en çok {sinir}) — {ad}: “{al}”")
    uyarilar += baslik_denetimi(s, onceki)
    for slug2, oran, parcalar in benzerlik(s, onceki):
        if oran >= BENZER_UYARI or parcalar:
            seviye = "YÜKSEK" if oran >= BENZER_YUKSEK else "uyarı"
            uyarilar.append(f"Benzerlik {seviye}: {slug2} ile 6'lı dizilerin %{oran * 100:.2f}'i ortak"
                            + (f"; ≥{ORTAK_PARCA} kelimelik ortak parça: " + " | ".join(f"“{x}”" for x in parcalar[:5])
                               if parcalar else ""))
    kk = kanal_kaliplari(s, onceki)
    if kk:
        uyarilar.append(f"Kanal kalıbı ({len(kk)}; önceki 2+ senaryoda da geçiyor, yeniden kur): "
                        + " | ".join(f"“{x}”" for x in kk[:10]))
    satirlar.append(f"Karşılaştırılan önceki senaryo: {min(len(onceki), SON_N)}"
                    + (f"  ·  yapı: {s['yapi'].get('kanca')} / {s['yapi'].get('iskelet')} / {s['yapi'].get('kapanis')}"
                       if isinstance(s.get("yapi"), dict) else ""))
    satirlar += [f"⛔ {h}" for h in hatalar] + [f"⚠ {u}" for u in uyarilar]
    if not hatalar and not uyarilar:
        satirlar.append("✓ Yasak kalıp yok, sınırlı kalıplar sınırda, önceki senaryolarla belirgin ortak parça yok")
    return dict(hatalar=hatalar, uyarilar=uyarilar, satirlar=satirlar)
