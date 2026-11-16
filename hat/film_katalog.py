# Dönem filmleri kataloğu: uzun arşiv filmlerini planlara böler, her plana kare + etiket verir. Görsel aşaması
# klip yuvalarını önce burada arar (IA'nın hazır küçük resimleri 1–2 dakikada bir olduğundan uygun an bulunamıyordu).
# Katalog: kutuphane/film_katalog/<film>.json (film başına; paralel tarama birbirini ezmesin);
# plan kareleri: kutuphane/film_katalog/<film>/<bas>.jpg
import json, re, subprocess, sys
from pathlib import Path

import numpy as np
from PIL import Image

KOK = Path(__file__).resolve().parent.parent / "kutuphane" / "film_katalog"

# Filmler: katalog_url düşük çözünürlüklü (tarama), dosya en iyi kopya (son render; yalnız kullanılan aralık iner).
# Logo / filigran / gömülü altyazı kontrolü 2026-10-26'da elle yapıldı (BerlinDieSinfonieDerGrossstadt kopyasında
# "arte" logosu var). Kurmaca filmler ve ticari restorasyon kopyaları (Criterion vb.) katalogda yer almaz (kullanıcı
# kuralı; Menschen am Sonntag ve Kuhle Wampe bu yüzden çıkarıldı). Berlin – Die Sinfonie der Großstadt (1927) de
# çıkarıldı: senarist Karl Freund ö. 1969 → Almanya'da 31.12.2039'a kadar korunuyor olabilir (kullanıcı kararı 2026-10-26).
# TELİF (zorunlu alanlar): yapimci; kisiler = [(rol, ad, ölüm yılı)] — rol: yonetmen | senarist | diyalog | besteci
# (UrhG §65(2)'nin saydığı kişiler); telif_de = tahmini Almanya koruma bitişi (en son ölen + 70, yıl sonu) ve not.
# Alanlar eksik filmin taraması başlamaz (planlara_bol). Ölüm yılları 2026-10-26'da de/en Wikipedia ve filmportal.de'den.
IA = "https://archive.org/download/"
FILMLER = {
    "hereisgermany1945": dict(kimlik="HERE_IS_GERMANY", yil=1945, lisans="Public domain (U.S. War Department)",
                              baslik="Here Is Germany (U.S. War Department, 1945)",
                              katalog_url=IA + "HERE_IS_GERMANY/HERE_IS_GERMANY_512kb.mp4",
                              dosya=IA + "HERE_IS_GERMANY/HERE_IS_GERMANY.mp4",
                              yapimci="U.S. War Department / Army Signal Corps (Frank Capra birimi)",
                              kisiler=[("yonetmen", "Frank Capra", 1991), ("yonetmen", "Gottfried Reinhardt", 1994),
                                       ("senarist", "William L. Shirer", 1993), ("senarist", "Ernst Lubitsch", 1947),
                                       ("senarist", "Anthony Veiller", 1965), ("besteci", "Dimitri Tiomkin", 1979)],
                              telif_de="ABD'de kamu malı (17 USC §105, federal eser). Almanya: belirsiz — ABD hükümeti "
                                       "eseri yurtdışında korunabilir; korunursa 31.12.2064 (Reinhardt)",
                              telif_notu="Film içindeki Alman görüntüleri (haber filmleri, propaganda) ayrıca kendi "
                                         "haklarını taşır; propaganda kaynaklı planlar dışarıda."),
    "prelude1942": dict(kimlik="wwf_prelude_to_war", yil=1942, lisans="Public domain (U.S. Army)",
                        baslik="Why We Fight: Prelude to War (Frank Capra, U.S. Army, 1942)",
                        katalog_url=IA + "wwf_prelude_to_war/prelude_to_war_512kb.mp4",
                        dosya=IA + "wwf_prelude_to_war/prelude_to_war.mp4",
                        yapimci="U.S. War Department (Frank Capra), dağıtım War Activities Committee",
                        kisiler=[("yonetmen", "Frank Capra", 1991), ("senarist", "Anthony Veiller", 1965),
                                 ("senarist", "Eric Knight", 1943), ("besteci", "Alfred Newman", 1970),
                                 ("besteci", "David Raksin", 2004), ("besteci", "Hugo Friedhofer", 1981)],
                        telif_de="ABD'de kamu malı (federal eser). Almanya: belirsiz; korunursa 31.12.2074 (Raksin)",
                        telif_notu="Almanya planlarının çoğu 1933 sonrası Nazi propaganda görüntüsü (etiketleyici "
                                   "raporu) — propaganda planları dışarıda."),
    "divide1943": dict(kimlik="wwf_divide_and_conquer", yil=1943, lisans="Public domain (U.S. Army)",
                       baslik="Why We Fight: Divide and Conquer (Frank Capra, U.S. Army, 1943)",
                       katalog_url=IA + "wwf_divide_and_conquer/divide_and_conquer_512kb.mp4",
                       dosya=IA + "wwf_divide_and_conquer/divide_and_conquer.mp4",
                       yapimci="U.S. War Department / Army Signal Corps (Frank Capra birimi)",
                       kisiler=[("yonetmen", "Frank Capra", 1991), ("yonetmen", "Anatole Litvak", 1974),
                                ("senarist", "Anthony Veiller", 1965), ("senarist", "Eric Knight", 1943),
                                ("besteci", "Dimitri Tiomkin", 1979)],
                       telif_de="ABD'de kamu malı (federal eser). Almanya: belirsiz; korunursa 31.12.2061 (Capra)",
                       telif_notu="Fransa 1940 seferi, Dunkirk, Paris; içinde el konulmuş Alman haber filmi planları var → "
                                  "etiketlemede propaganda/Alman kaynaklı planlar dışarıda (2026-10-31)."),
    "battlebritain1943": dict(kimlik="gov.archives.arc.36070", yil=1943, lisans="Public domain (U.S. Army; NARA 111-OF-4)",
                              baslik="Why We Fight: The Battle of Britain (Frank Capra, U.S. Army, 1943)",
                              katalog_url=IA + "gov.archives.arc.36070/gov.archives.arc.36070_512kb.mp4",
                              dosya=IA + "gov.archives.arc.36070/gov.archives.arc.36070.mpeg",
                              yapimci="U.S. War Department / Army Signal Corps (Frank Capra birimi)",
                              kisiler=[("yonetmen", "Frank Capra", 1991), ("yonetmen", "Anatole Litvak", 1974),
                                       ("senarist", "Anthony Veiller", 1965), ("besteci", "Dimitri Tiomkin", 1979)],
                              telif_de="ABD'de kamu malı (federal eser). Almanya: belirsiz; korunursa 31.12.2061 (Capra)",
                              telif_notu="RAF, Blitz, Londra 1940; Alman kaynaklı (Luftwaffe haber filmi) planlar etiketlemede "
                                         "dışarıda (2026-10-31)."),
    "nazisstrike1943": dict(kimlik="wwf_the_nazis_strike", yil=1943, lisans="Public domain (U.S. Army)",
                            baslik="Why We Fight: The Nazis Strike (Frank Capra, U.S. Army, 1943)",
                            katalog_url=IA + "wwf_the_nazis_strike/the_nazis_strike_512kb.mp4",
                            dosya=IA + "wwf_the_nazis_strike/the_nazis_strike.mp4",
                            yapimci="U.S. War Department / Office of War Information (Frank Capra)",
                            kisiler=[("yonetmen", "Frank Capra", 1991), ("yonetmen", "Anatole Litvak", 1974),
                                     ("senarist", "Julius J. Epstein", 2000), ("senarist", "Philip G. Epstein", 1952),
                                     ("besteci", "Dimitri Tiomkin", 1979), ("besteci", "Roy Webb", 1982)],
                            telif_de="ABD'de kamu malı (federal eser). Almanya: belirsiz; korunursa 31.12.2070 (J. Epstein)",
                            telif_notu="Propaganda kaynaklı planlar dışarıda."),
}

# Süveyş 1956 (İngilizce kanal, 2026-10-26). Universal Newsreel: Universal 1970'lerde arşivi ve haklarını ABD halkına
# bağışladı (NARA; IA'da "publicdomain"). Haber filmlerinde yönetmen/senarist künyesi yok; anlatıcı (Ed Herlihy) §65(2)
# listesinde değil. NARA CIA derlemeleri (RG 263): etiketlemede Fox Movietone News (nara644640, nara646996a/b) ve
# Fox Tönende Wochenschau (nara2049945) reelleri çıktı → ticari arşiv telifi; JSON'da tüm film haric_aralik ile kapalı
# ("film_haric"; eski aralıklar "haric_aralik_once"). Kullanıcı kararı 2026-10-26: KULLANILMAZ.
_UN = dict(yapimci="Universal-International News (Universal Newsreel)",
           kisiler=[("yonetmen", "künyede yok (haftalık haber filmi, Universal News editörleri)", None)],
           telif_de="ABD'de kamu malı (Universal bağışı, NARA; IA: publicdomain). Almanya: künyede §65(2) kişisi yok; "
                    "belirsiz, düşük risk",
           telif_notu="Haftalık haber filmi; konu dışı bölümler (spor, moda …) kullanılmaz.")
_NARA = dict(yapimci="CIA haber filmi derlemesi (NARA RG 263, National Security Council / CIA)",
             kisiler=[("yonetmen", "künyede yok (haber filmi derlemesi)", None)],
             telif_de="NARA: CC0 / kamu malı (federal kayıt). İçerdiği haber filmlerinin özgün yapımcıları belirsiz; "
                      "Almanya: belirsiz",
             telif_notu="Derleme: özgün kaynak logosu/damgası görünen plan seçilmez.")
for _ad, _kimlik, _yil, _baslik, _ek in (
        ("un560730", "1956-07-30_Suez_Canal_Seized", 1956, "Universal Newsreel: Suez Canal Seized By Egyptians (30.7.1956)", _UN),
        ("un560806", "1956-08-06_Suez_Crisis", 1956, "Universal Newsreel: Suez Crisis — British, French Rush Warships (6.8.1956)", _UN),
        ("un560809", "1956-08-09_Press_Parley", 1956, "Universal Newsreel: Press Parley — Ike Urges Caution on Suez (9.8.1956)", _UN),
        ("un561101", "1956-11-01_War_in_Egypt", 1956, "Universal Newsreel: War in Egypt (1.11.1956)", _UN),
        ("un561105", "1956-11-05_Eisenhower_Re-Elected", 1956, "Universal Newsreel: Eisenhower Re-Elected / Cease Fire (5.11.1956)", _UN),
        ("un561108", "1956-11-08_Landslide_for_Eisenhower", 1956, "Universal Newsreel: Landslide for Eisenhower / Hungary (8.11.1956)", _UN),
        ("un561112", "1956-11-12_Near_East_Crisis", 1956, "Universal Newsreel: Near East Crisis — Invasions Complete (12.11.1956)", _UN),
        ("un560412", "1956-04-12_Full_Scale_War_Looms", 1956, "Universal Newsreel: Full Scale War Looms in Middle East (12.4.1956)", _UN),
        # İspanya / 1940 videosu (2026-10-31): Universal Newsreel, kamu malı
        ("un360909", "1936-09-09_Terrified_Civilians_Flee_Air_Raid", 1936, "Universal Newsreel: Terrified Civilians Flee Air Raid, Spain (9.9.1936)", _UN),
        ("un380919", "1938-09-19_All_Nations_Shaken_By_War_Crisis", 1938, "Universal Newsreel: All Nations Shaken By War Crisis (19.9.1938)", _UN),
        ("un390904", "1939-09-04_Special_Release_Europe_At_War", 1939, "Universal Newsreel: Special Release — Europe At War! (4.9.1939)", _UN),
        ("un400610", "1940-06-10_US_To_Aid_Allies_Says_FDR", 1940, "Universal Newsreel: U.S. To Aid Allies Says FDR (10.6.1940)", _UN),
        ("un410327", "1941-03-27_Halifax_Says_Hitler_Invasion_Will_Fail", 1941, "Universal Newsreel: Halifax Says Hitler Invasion Will Fail (27.3.1941)", _UN),
        ("un410623", "1941-06-23_Nazis_War_On_Russia", 1941, "Universal Newsreel: Nazis War On Russia (23.6.1941)", _UN),
        ("un420713", "1942-07-13_Allied_Convoy_Battles_Axis", 1942, "Universal Newsreel: Allied Convoy Battles Axis (13.7.1942)", _UN),
        ("un421019", "1942-10-19_Big_Convoy_To_Russia", 1942, "Universal Newsreel: Big Convoy To Russia Beats Off Nazis (19.10.1942)", _UN),
        ("un450517", "1945-05-17_U-Boat_Menace_Ended", 1945, "Universal Newsreel: U-Boat Menace Ended (17.5.1945)", _UN),
        ("un570408", "1957-04-08_Spanish_Revolution_Anniversary", 1957, "Universal Newsreel: Spanish Revolution Anniversary (8.4.1957)", _UN),
        # Stalin–Türkiye videosu (V10, 2026-11-11): BM Güvenlik Konseyi İran görüşmesi; Bikini atom denemesi
        ("un460328", "1946-03-28_Reds_Bolt_UNO_Meeting", 1946, "Universal Newsreel: Reds Bolt UNO Meeting (28.3.1946)", _UN),
        ("un460708", "1946-07-08_First_Pictures_Atomic_Blast", 1946, "Universal Newsreel: First Pictures Atomic Blast! (8.7.1946)", _UN),
        ("nara644640", "gov.archives.arc.644640", 1956, "Egypt and Gamal Abdel Nasser (NARA, CIA newsreel compilation)", _NARA),
        ("nara646996a", "gov.archives.arc.646996.r1", 1957, "Egypt-Israel Disturbances, Reel 1 (NARA, CIA compilation)", _NARA),
        ("nara646996b", "gov.archives.arc.646996.r2", 1957, "Egypt-Israel Disturbances, Reel 2 (NARA, CIA compilation)", _NARA),
        ("nara2049945", "gov.archives.arc.2049945", 1956, "Hungarian Revolution (NARA, CIA newsreel)", _NARA)):
    _dosya = f"{_kimlik}.mpeg" if _ad in ("un561108", "un410623", "un460328") else f"{_kimlik}.mp4"   # h.264 kopyası olmayanlar
    FILMLER[_ad] = dict(kimlik=_kimlik, yil=_yil, baslik=_baslik,
                        lisans="Public domain (Universal Newsreel, NARA)" if _ek is _UN else "Public domain / CC0 (NARA)",
                        katalog_url=IA + f"{_kimlik}/{_kimlik}" + ("_512kb.mp4" if _ek is _UN else ".mp4"),
                        dosya=IA + f"{_kimlik}/{_dosya}", **_ek)
# I. Dünya Savaşı / V9 Almanya 1918 (2026-11-11): NARA RG 111 (ABD Ordusu Signal Corps) ve CPI filmleri, IA FedFlix
# aynası. Katalog düşük çözünürlüklü kopyadan, dosya en iyi kopyadan. İngiliz resmî filmleri (Battle of the Somme /
# Arras / Ancre: McDowell ö. 1957 → Almanya'da 31.12.2027'ye kadar korunabilir) ve CBS stok haber filmi kesitleri
# (ticari haber filmlerinden) bilerek eklenmedi.
_SC = dict(yapimci="U.S. Army Signal Corps (NARA RG 111)",
           kisiler=[("yonetmen", "künyede yok (Signal Corps kameramanları, resmî kayıt)", None)],
           telif_de="ABD'de kamu malı (17 USC §105, federal eser; NARA). Almanya: §65(2) kişisi künyede yok; düşük risk",
           telif_notu="Resmî ordu çekimi; ara yazı kartları ve başka kaynaklı (Alman) planlar kullanılmaz.")
for _ad, _kimlik, _yil, _baslik, _dosya, _katalog, _ek in (
        ("ago1918r5", "111-m-600e-r5", 1918, "America Goes Over, Reel 5 (U.S. Army Signal Corps; Meuse-Argonne, Armistice)",
         "111-m-600e-r5.mp4", "111-m-600e-r5.ia.mp4", {}),
        ("convoy1918", "111-m-606-r2", 1918, "Convoy in World War I (U.S. Army Signal Corps, 1918)",
         "111-m-606-r2.mp4", None, {}),
        ("armistice1918", "111-m-61-r1", 1918, "Armistice Day in Paris, 1918 (U.S. Army Signal Corps)",
         "111-m-61-r1.mp4", None, {}),
        ("warreview1918", "111-m-454-r2", 1918, "American War Review, Reel 2 (U.S. Army Signal Corps, 1918)",
         "111-m-454-r2.mp4", None, {}),
        ("artillery1918", "111-m-128-r2", 1918, "Artillery Demonstrations in France, 1918 (U.S. Army Signal Corps)",
         "111-m-128-r2.mp4", None, {}),
        ("answer1918", "111-m-316-r7", 1918, "America's Answer, Reel 7 (Committee on Public Information / Signal Corps, 1918)",
         "111-m-316-r7.mp4", None, dict(yapimci="Committee on Public Information, Division of Films (ABD hükümeti) / Signal Corps")),
        ("training1918", "111-m-515-r3", 1918, "Troop Training and Inspection in France, 1918 (U.S. Army Signal Corps)",
         "111-m-515-r3.mp4", None, {}),
        ("pershing1917", "111-h-1320a", 1917, "General Pershing and Party Go to France, June 1917 (U.S. Army Signal Corps)",
         "111-h-1320a.mp4", None, {}),
        ("u35film1917", "fc-fc-4219", 1917, "[Captured German Submarine Film] U-35, 1917 (Ford Motor Company Collection, NARA)",
         "fc-fc-4219.mp4", None,
         dict(yapimci="Kaiserliche Marine / Bild- und Filmamt (BUFA) çekimi ('Der magische Gürtel', 1917); Ford Motor Co. "
                      "1919'da yeniden kurguladı, haklar 1962'de ABD hükümetine devredildi (NARA FC)",
              kisiler=[("yonetmen", "Hans Brennert", 1942)],
              telif_de="Almanya: 31.12.2012'de bitti (Brennert ö. 1942). ABD: Ford hakları devretti; NARA 'olası kısıtlama' "
                       "notu: Ford'un başka kaynaktan aldığı görüntüde özgün hak olabilir",
              telif_notu="ŞÜPHELİ — I. Dünya Savaşı Alman donanması propaganda filmi (Nazi dönemi değil). Kullanıcı onayı "
                         "verildi (2026-11-11). Ford ara yazı kartları kullanılmaz."))):
    FILMLER[_ad] = dict(kimlik=_kimlik, yil=_yil, baslik=_baslik, lisans="Public domain (U.S. Government; NARA)",
                        katalog_url=IA + f"{_kimlik}/{_katalog or _dosya}", dosya=IA + f"{_kimlik}/{_dosya}",
                        **{**_SC, **_ek})
# Stalin–Türkiye videosu (V10, 2026-11-11): ABD Ordusu Signal Corps ham çekimleri (NARA RG 111-ADC), Savunma Bakanlığı
# bilgilendirme filmi ve bir Universal Newsreel (NARA'nın yeni taraması). Aralıklar araştırma ajanınca kare kare
# doğrulandı (scratchpad film/sheet_*.jpg). Bulunamayanlar: Missouri İstanbul'da (yalnız Periscope kopyası: yasak),
# Truman'ın 12 Mart 1947 konuşması, Churchill Fulton. ŞÜPHELİ olup eklenmeyen: "Leading From Strength" (1962, Jüpiter;
# açılışta özel dernek "Defense Orientation Conference Association" → kullanılmadı).
for _ad, _kimlik, _yil, _baslik, _dosya, _katalog, _ek in (
        ("yalta1945", "111-adc-9701", 1945, "The Yalta Conference, February 1945 (U.S. Army Signal Corps)", "111-adc-9701.mp4", None, {}),
        ("potsdam1945", "111-adc-9854", 1945, "Potsdam Conference, 22–24 July 1945 (U.S. Army Signal Corps)", "111-adc-9854.mp4", None, {}),
        ("surrender1945", "111-adc-9888", 1945, "Japanese Surrender on Board USS Missouri, 2 Sept 1945 (U.S. Army Signal Corps)",
         "111-adc-9888.mp4", None, {}),
        ("elbe1945", "111-adc-4056", 1945, "American and Russians Meet at Torgau, April 1945 (U.S. Army Signal Corps)",
         "111-adc-4056.mp4", None, dict(telif_notu="Yalnız 8–98 sn (Torgau); sonrası başka konu (V-1 fabrikası).")),
        ("korea1950tr", "111-adc-8582", 1950, "MacArthur at Yongpo; Turkish Troops and Refugees at Pyongyang, Dec 1950 (U.S. Army Signal Corps)",
         "111-adc-8582.mp4", None, {}),
        ("afif31", "gov.archives.arc.654133", 1952, "Turkey: The Land of \"In-Between\" (Armed Forces Information Film No. 31, 1952)",
         "gov.archives.arc.654133.mp4", None,
         dict(yapimci="U.S. Department of Defense, Office of Armed Forces Information & Education (NARA LI 263.2457)",
              telif_notu="Federal yapım (CC0, NARA). Açılış kartları 8–30 sn ve harita 100–112 sn kullanılmaz.")),
        ("un621022", "un-un-v35-r86", 1962, "Universal Newsreel Vol. 35 Rel. 86: The Red Threat — President Orders Cuban Blockade (22.10.1962)",
         "un-un-v35-r86.mp4", None, _UN),
        ("tr1949", "111-of-49-r1-2", 1949, "Turkey (Army Orientation Film No. 49, 1948/49; U.S. Army Signal Corps)",
         "111-of-49-r1-2.mp4", "111-of-49-r1-2.ia.mp4",
         dict(telif_de="ABD: ordu yapımı (açılış/kapanış kartı 'O.F. 49'), 17 USC §105; ama NARA seri kaydı (111-OF, naId 36066) "
                       "'Restricted – Possibly, Copyright', öğe kaydı 'Undetermined'. Almanya: §65(2) kişisi künyede yok",
              telif_notu="ŞÜPHELİ — NARA seri notu. Kullanıcı onayı verildi (2026-11-11): yalnız ordunun kendi çekimleri. Stok görüntü olabilecek "
                         "245–300 ve 312–354 sn (eski savaş gemileri, Sovyet limanı) KULLANILMAZ; haritalar ve başlık kartları da."))):
    FILMLER[_ad] = dict(kimlik=_kimlik, yil=_yil, baslik=_baslik, lisans="Public domain (U.S. Government; NARA)",
                        katalog_url=IA + f"{_kimlik}/{_katalog or _dosya}", dosya=IA + f"{_kimlik}/{_dosya}",
                        **{**_SC, **_ek})
TELIF_ALANLARI = ("yapimci", "kisiler", "telif_de")


def yukle():
    return {f.stem: json.loads(f.read_text("utf-8")) for f in sorted(KOK.glob("*.json"))} if KOK.exists() else {}


def kaydet(film, veri):
    KOK.mkdir(parents=True, exist_ok=True)
    tmp = KOK / f"{film}.json.tmp"
    tmp.write_text(json.dumps(veri, ensure_ascii=False, indent=1), "utf-8"); tmp.replace(KOK / f"{film}.json")


def planlara_bol(film, fps=2.0, gen=256):
    """Filmi akış olarak okur (diske indirmeden), kare farkıyla kesmeleri bulur; her plan için orta kareyi saklar."""
    f = FILMLER[film]
    eksik = [a for a in TELIF_ALANLARI if not f.get(a)]
    if eksik:                                   # KURAL: telif bilgisi yazılmadan film kataloğa girmez
        raise SystemExit(f"{film}: telif alanları eksik ({', '.join(eksik)}) — FILMLER kaydına yaz (bkz. CLAUDE.md)")
    url = f.get("katalog_url", f["dosya"])
    klasor = KOK / film; klasor.mkdir(parents=True, exist_ok=True)
    yuk = gen * 3 // 4
    p = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-i", url, "-vf", f"fps={fps},scale={gen}:{yuk}", "-f", "rawvideo",
                          "-pix_fmt", "gray", "-"], stdout=subprocess.PIPE)
    boy = gen * yuk
    kareler, farklar, onceki = [], [], None
    while True:
        b = p.stdout.read(boy)
        if len(b) < boy:
            break
        g = np.frombuffer(b, np.uint8).reshape(yuk, gen)
        kareler.append(g)
        farklar.append(0.0 if onceki is None else float(np.mean(np.abs(g.astype(np.int16) - onceki))))
        onceki = g.astype(np.int16)
    p.wait()
    d = np.array(farklar)
    taban = np.array([np.median(d[max(0, i - 6):i + 6]) for i in range(len(d))])
    kesme = [0] + [i for i in range(1, len(d)) if d[i] > max(14, 3.5 * taban[i] + 5)] + [len(d)]
    planlar = []
    for a, b in zip(kesme, kesme[1:]):
        if b - a < 2:                                  # <1 sn: geçiş/flaş
            continue
        orta = kareler[(a + b) // 2]
        bas, son = a / fps + 0.5, b / fps - 0.5        # kesme tespiti ±0,5 sn: iki uçtan pay
        Image.fromarray(orta).save(klasor / f"{bas:07.1f}.jpg", quality=80)
        planlar.append(dict(bas=round(bas, 1), son=round(son, 1), kare=f"{film}/{bas:07.1f}.jpg",
                            parlaklik=round(float(orta.mean()), 1), hareket=round(float(np.mean(d[a + 1:b])) if b - a > 1 else 0, 1)))
    kaydet(film, dict(f, sure=round(len(kareler) / fps, 1), planlar=planlar))
    return planlar


def haric_mi(f, bas, son):
    """Film düzeyinde dışarıda bırakılan aralıklarla (başlık kartı, propaganda, yabancı görüntü…) çakışıyor mu?"""
    return any(bas < b and son > a for a, b in f.get("haric_aralik", []))


def ara(sorgu, adet=6, en_kisa=2.0):
    """Etiket/açıklama eşleşmesiyle plan adayları (aday sözlüğü: klip_url/klip_indir ile uyumlu).
    `film:<film>@<bas>` o planı, `film:<film>@<bas>-<son>` filmin tam o aralığını (montaj dahil) aday yapar."""
    k = yukle()
    m = re.match(r"film:(\w+)@([\d.]+)(?:-([\d.]+))?", sorgu or "")
    if m and m.group(3):
        film, bas, son = m.group(1), float(m.group(2)), float(m.group(3))
        if film not in k or haric_mi(k[film], bas, son):
            return []
        return [aday(film, dict(bas=bas, son=son, aciklama=f"{film} {bas:.1f}–{son:.1f} sn"))]
    hedef = {w for w in re.findall(r"[a-zäöüß0-9]{3,}", (sorgu or "").lower())}
    puanli = []
    for film, f in k.items():
        for pl in f.get("planlar", []):
            if pl.get("haric") or pl["son"] - pl["bas"] < en_kisa or haric_mi(f, pl["bas"], pl["son"]):
                continue
            if m:
                if film == m.group(1) and abs(pl["bas"] - float(m.group(2))) < 0.6:
                    puanli.append((99, film, pl))
                continue
            metin = " ".join(pl.get("etiketler", [])) + " " + pl.get("aciklama", "")
            puan = len(hedef & set(re.findall(r"[a-zäöüß0-9]{3,}", metin.lower())))
            if puan:
                puanli.append((puan + min(2, (pl["son"] - pl["bas"]) / 8), film, pl))
    puanli.sort(key=lambda x: -x[0])
    return [aday(film, pl) for _, film, pl in puanli[:adet]]


def _kare(film, f, t):
    """Filmin t anından küçük kare (katalog kopyasından; bir kez çekilir)."""
    hedef = KOK / film / f"an_{t:07.1f}.jpg"
    if not hedef.exists():
        hedef.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-ss", f"{t:.2f}", "-i", f.get("katalog_url", f["dosya"]),
                        "-frames:v", "1", "-vf", "scale=320:-2", str(hedef)], timeout=180)
    return hedef


def aday(film, pl):
    f = yukle()[film]
    kare = KOK / pl["kare"] if pl.get("kare") else _kare(film, f, pl["bas"] + 0.3)
    return dict(kaynak="internet_archive", kimlik=f"{f['kimlik']}@{pl['bas']:.1f}", baslik=f["baslik"],
                sayfa=f"https://archive.org/details/{f['kimlik']}", lisans=f.get("lisans", "Lisans belirtilmemiş (Internet Archive)"),
                yazar=f.get("yapimci", ""), aciklama=pl.get("aciklama", ""), yil=f.get("yil"), tur="klip", dosya=f["dosya"],
                sure=f["sure"], katalog=dict(film=film, bas=pl["bas"], son=pl["son"]),
                kareler=[(pl["bas"], str(kare))])


if __name__ == "__main__":                       # python hat/film_katalog.py berlin1927 sonntag1930 …
    for film in sys.argv[1:] or list(FILMLER):
        print(film, len(planlara_bol(film)), "plan", flush=True)
