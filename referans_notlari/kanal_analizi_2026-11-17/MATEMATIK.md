# Senaryo matematiği — 5 kanal, 36 video (2026-11-17)

**Ne ölçüldü:** Markets of the Past (8), Market Fault Lines (5), Uncover History (7), Secret State Files (9), After the
Crown (7) — her kanalın en çok izlenen videoları (+ ek örnekler).
- **Nicel (kod, `hat/matematik.py`):** kelime zamanlı transkriptten hız, cümle uzunluğu, rakam/yıl/yeni ad yoğunluğu,
  soru, "you", dönüş; videonun 20 eşit dilimi için eğriler. Ham veri `matematik_olcum.json`.
- **Vuruş haritaları (ajanlar, şema `vurus/SEMA.md`):** kanca, vaat, ilk/asıl cevap, doruk, bölümler ve bitiş türleri,
  tez tekrarları, tohum–ödeme, kişi tanıtımları, CTA — 36 video, `vurus/<id>.json`, ±10 sn.
- **YouTube "en çok tekrar izlenen" eğrisi (heatmap):** 22 videoda var. Dikkat: bu **izleyici tutma eğrisi değildir**;
  izleyicinin geri sarıp tekrar izlediği / atlayıp geldiği yerleri gösterir.

Yüzdeler video süresinin yüzdesidir; köşeli parantez çeyrekler arası aralıktır (videoların ortadaki yarısı).

---

## 1. Zaman çizelgesi formülü (niş medyanı)

28 dakikalık (≈5.100 kelime, 182 kelime/dk) bir video için saniyeye çevrilmiş hâli:

| Vuruş | % süre | 28 dk'da | Not |
|---|---|---|---|
| Vaadin ilk iması | **%1,2** [0,6–2,4] | ~0:20 | başlığın sorusu ilk 20 sn'de sezdirilir |
| Kanca biter | **%5,5** [4,2–6,2] | ~1:35 (68–113 sn) | 5 kanalın hepsinde aynı bant |
| Soru açıkça sorulur | %4 [2,7–43] | 1:10 | iki ayrı model: kancada (SSF, MFL, ATC) ya da ortada (MotP %41) |
| Arka plan bölümü başlar | %7,7 | 2:10 | "anlamak için önce…" köprüsüyle (niş geneli kalıp) |
| **İlk kısmi cevap (NE)** | **%18** [10–32] | ~5:00 | SSF %10, MotP %15, ATC/UH %32–41 |
| **Doruk (en büyük ifşa)** | **%57** [43–68] | ~16:00 | videonun ortası ile üçte ikisi arası |
| Karşı tez | iki model | – | ya kancada "yaygın cevap" (MotP/MFL/SSF %3–24) ya da sonda dürüst çekince (ATC/UH %88) |
| **Asıl cevap (NEDEN)** | **%79** [68–90] | ~22:00 | dorukla asıl cevap arasında 5–10 dk |
| Hüküm | %85 | 23:50 | |
| Bugüne bağ | %86 | 24:00 | MFL ve SSF'de kancada da var |
| Ders | %89 | 25:00 | |
| Kapanış (çember) | %95 | 26:35 | açılış imgesi **her videoda** geri döner |
| CTA | **%98,8** | son ~22 sn [15–29] | ortada CTA: 36 videonun hiçbirinde yok |

**Yapı sabitleri:**

| Ölçü | Niş medyanı | Aralık (kanallar) |
|---|---|---|
| Bölüm sayısı | **18–19** | SSF 16 … MFL 23 |
| Bölüm uzunluğu | **~87 sn** (dakikada 0,63 bölüm) | MFL 65 sn … SSF 108 sn |
| Tez tekrarı | **5** (ilki kancada, sonuncusu son %5'te) | ATC 3 … UH/MotP/MFL 5 |
| Tez tekrar aralığı | **~5,5 dk** (328 sn) | |
| Tohum–ödeme çifti | **5** | SSF 4 … UH/MFL 6 |
| Tohum → ödeme mesafesi | **sürenin %62'si** | ekilen ayrıntı çoğu zaman videonun öbür ucunda ödenir |
| Tanıtılan kişi | **10** | yalnız %30'u ilk çeyrekte; kişiler videoya yayılır |
| Rakam merdiveni | **4** | ATC 2 … UH/MFL 5 |

**Bölüm sonları (36 video, 680 bölüm sonu):** düz geçiş %59 · yön değiştiren pivot %16 · özet %10 · uçurum %9 ·
soru %6. Yani **uçurum + soru yalnız %15**, video başına ~3. Rehberimizdeki "her bölüm uçurumla biter (~6+/video)"
kuralı veriyle uyuşmuyor; bu kanallar ilerlemeyi uçurumla değil, sürekli yeni bilgiyle sağlıyor (aşağıda §3).

**Bölüm türlerinin yeri (başlangıç, % süre):** arka plan 8 → anlatı 36 → katman 37 → vaka 43 → katalog maddesi 47 →
akıbet 65 → karşı tez 66 → bedel 79 → hüküm 85 → bugün 86 → ders 89 → kapanış 95 → CTA 99.

**Kanca türleri (36 video):** canlandırma 12 · sahne-önce 5 · mit-önce 5 · belge 4 · tez-önce 4 · kıyas-vinyet 3 ·
paradoks-önce 2 · sonuçtan-geri 1. Canlandırma ("Imagine / Picture this") en yaygın; aynı zamanda niş geneli kalıp.

---

## 2. Dil matematiği

| Ölçü | Niş | Kanca (ilk 90 sn) | Gövde | Kapanış/CTA |
|---|---|---|---|---|
| Hız (kelime/dk) | **182** | 190 | ~178 | 195 |
| Ortalama cümle (kelime) | **16,4** (std 9,6) | 16,7 | 16,3 | 17,4 |
| Kısa cümle (≤6) / uzun cümle (≥25) | **%15 / %18** | | | |
| Kısa cümle zinciri (≥2 art arda) | **0,26/dk** (~7 video başına) | | | |
| Rakam / dk | **4,7** | 5,3 | 4,8 | 2,2 |
| Yıl / dk | **1,6** | | tepe %10–15 (arka plan) ve %80–85 (akıbet/bugün) | |
| Yeni özel ad / dk | **6,1** | **10,3** | 6,3 → sona doğru 1–3 | 0,7 |
| "You" hitabı / dk | **0,58** | **2,4** | 0,3 | **4,5** |
| Cümle başı "But/Yet/However" / dk | **0,39** | | sabit | |
| Olumsuzlama (düzeltme) / dk | **0,94** | | | |
| Duygu sözcüğü / dk | 0,29 | | | |
| Kaynak atfı ("wrote / according to") / dk | 0,2 | | | |

Okuma: **hız ve cümle uzunluğu baştan sona neredeyse sabit** (ritim cümle uzunluğundaki çeşitlilikten geliyor, std ~9,6
kelime). Değişen şey **bilgi yoğunluğu**: kancada dakikada 10 yeni ad, gövdenin ilk yarısında 6–8, sona doğru 1–3. "You"
hitabı yalnız iki uçta: kancada izleyiciyi içeri alıyor, CTA'da çağırıyor; gövdede neredeyse yok (SSF hariç: 1,35/dk).

**20 dilimlik eğri** (yoğun ölçüler medyan, seyrek olanlar ortalama):

| % | hız | cümle | kısa | rakam/dk | yıl/dk | yeni ad/dk | soru/dk | you/dk | heatmap |
|---|---|---|---|---|---|---|---|---|---|
| 0–5 | 192 | 16.6 | 0.14 | 4.5 | 1.1 | 10.1 | 0.46 | 2.39 | 0.12 |
| 5–10 | 180 | 16.4 | 0.13 | 4.1 | 1.4 | 8.2 | 0.32 | 0.98 | 0.14 |
| 10–15 | 182 | 16.3 | 0.14 | 4.8 | 2.0 | 8.7 | 0.05 | 0.59 | 0.15 |
| 15–20 | 179 | 15.6 | 0.16 | 5.0 | 1.8 | 7.6 | 0.02 | 1.03 | 0.14 |
| 20–25 | 178 | 15.5 | 0.18 | 5.1 | 1.5 | 6.4 | 0.10 | 0.67 | **0.24** |
| 25–30 | 179 | 15.9 | 0.14 | 4.9 | 1.4 | 6.8 | 0.05 | 0.69 | 0.17 |
| 30–35 | 179 | 16.4 | 0.13 | 3.8 | 1.4 | 5.6 | 0.11 | 0.48 | 0.18 |
| 35–40 | 176 | 16.8 | 0.10 | 4.7 | 1.5 | 5.8 | 0.07 | 0.48 | 0.16 |
| 40–45 | 179 | 16.6 | 0.12 | 4.3 | 1.7 | 5.6 | 0.06 | 0.34 | 0.19 |
| 45–50 | 181 | 16.6 | 0.15 | 4.1 | 1.6 | 6.3 | 0.19 | 0.50 | **0.23** |
| 50–55 | 177 | 17.0 | 0.14 | 5.2 | 1.8 | 5.8 | 0.15 | 0.38 | 0.15 |
| 55–60 | 182 | 16.6 | 0.11 | 4.2 | 1.4 | 4.1 | 0.10 | 0.28 | 0.17 |
| 60–65 | 177 | 16.4 | 0.12 | 4.3 | 1.4 | 5.9 | 0.06 | 0.22 | 0.14 |
| 65–70 | 176 | 17.3 | 0.17 | 4.4 | 1.4 | 5.6 | 0.14 | 0.24 | 0.20 |
| 70–75 | 174 | 16.5 | 0.13 | 3.8 | 1.4 | 4.3 | 0.17 | 0.34 | 0.17 |
| 75–80 | 176 | 16.6 | 0.14 | 4.4 | 1.4 | 3.3 | 0.29 | 0.20 | 0.18 |
| 80–85 | 174 | 17.8 | 0.10 | 4.4 | 2.1 | 4.4 | 0.15 | 0.21 | 0.13 |
| 85–90 | 180 | 16.2 | 0.11 | 3.5 | 1.4 | 2.6 | 0.20 | 0.43 | 0.16 |
| 90–95 | 182 | 17.1 | 0.12 | 2.4 | 1.1 | 1.4 | 0.13 | 1.10 | 0.06 |
| 95–100 | 195 | 17.4 | 0.10 | 2.2 | 0.6 | 0.7 | 0.22 | 4.48 | 0.03 |

Soru sayıları alt sınırdır: otomatik altyazı soru işaretlerinin çoğunu yazmıyor. Soru konumunu vuruş haritaları daha
güvenilir verir (açık soru ya kancada ya %40–60'ta; soru yoğunluğu son çeyrekte, hüküm bölümünde artıyor).

---

## 3. İzleyici nerede yoğunlaşıyor? (heatmap)

**Dilim düzeyinde (güçlü sinyal):** her videoda dilimler kendi içinde karşılaştırıldı (z-puanı), 22 video × 18 dilim:

| Dilim özelliği | Tekrar izlenmeyle ilişki (Spearman ρ) |
|---|---|
| **Yeni özel ad yoğunluğu** | **+0,36** |
| **Rakam yoğunluğu** | **+0,23** |
| **Yıl yoğunluğu** | **+0,21** |
| Ortalama cümle uzunluğu | +0,09 (zayıf) |
| Hız | −0,12 (hızlı bölümler biraz daha az) |
| Soru, "you", kısa cümle, dönüş sözcüğü | ±0,07 (ilişki yok) |

**Somut bilgi yoğun bölümler** (yeni insan, yer, rakam, tarih) daha çok tekrar izleniyor. Retorik araçlar (soru, hitap,
kısa yumruk cümle, "but") tek başına bir etki göstermiyor.

**Vuruş düzeyinde (zayıf sinyal):** vuruş anındaki değer kendi çevresiyle (±%10) karşılaştırıldı. Etkiler küçük
(ortalama ±0,2; medyanlar ~0). En yüksek olanlar rakam merdiveni, bugüne bağ, ödeme anı ve doruk. En düşük olanlar
tez tekrarı (medyan −0,19), asıl cevap (−0,20) ve uçurumla biten bölümden sonraki başlangıç (−0,26). Okuma: izleyici
**bilgiyi** tekrar izliyor, **yeniden söyleneni** (tez tekrarı, cevabın özeti) izlemiyor. Bu bölüm tek başına kural
koymaya yetmez; yön gösterir.

Dilim eğrisinde iki tepe var: **%20–25** (ilk kısmi cevabın ve ilk büyük rakam merdiveninin bölgesi) ve **%45–50**
(doruğun hemen öncesi).

---

## 4. Kanalların farkı (aynı iskelet, farklı ayar)

| | MotP | MFL | UH | SSF | ATC |
|---|---|---|---|---|---|
| Medyan izlenme (tüm videolar) | **47,5 B** | 10 B | 20 B | 17,4 B | 34 B |
| İlk kısmi cevap | %15 | %16 | %41 | **%10** | %32 |
| Asıl cevap | %84 | %75 | %78 | %69 | **%96** |
| Doruk | %53 | %60 | %56 | %68 | %44 |
| Bölüm uzunluğu | 87 sn | **65 sn** | 85 sn | 108 sn | 90 sn |
| Uçurum/soru/pivotla biten bölüm | %32 | **%17** | %41 | %46 | %29 |
| Tez tekrarı | 5 | 5 | 5 | 4 | 3 |
| "You" / dk | 0,65 | 0,44 | 0,42 | **1,35** | 0,54 |
| Ortalama cümle | 16,1 | **18,3** | 16,0 | 16,6 | 15,6 |

Dikkat çeken tek uç: **MFL, aynı yapıyı en kısa bölümlerle, en uzun cümlelerle ve en az bölüm sonu gerilimiyle
uyguluyor; medyanı en düşük kanal.** (n=5, kanıt değil, işaret.)

---

## 5. Bizim rehberle karşılaştırma → önerilen hedefler (henüz uygulanmadı)

| Konu | stil_rehberi.md şu an | Veri | Öneri |
|---|---|---|---|
| Kanca | 55–165 sn, %0–6 (en fazla 12) | %5,5 [4–6], 68–113 sn | **60–120 sn, %4–7** |
| Bölüm sonu | her bölüm uçurumla (~6+) | uçurum + soru %15 (~3/video), pivot %16 | **3–5 uçurum/soru + 3–5 pivot**; gerisi yeni bilgiyle akar |
| En derin katman | ~%50 | doruk %57 [43–68], asıl cevap %79 [68–90] | doruk ile asıl cevabı ayır: **doruk %45–68, asıl cevap %70–90** |
| İlk cevap | (tanımsız) | ilk kısmi cevap %18 [10–32] | **NE %10–30 arasında, NEDEN %70–90'da** |
| Bölüm uzunluğu | (tanımsız) | ~87 sn, 18–19 bölüm | **60–120 sn**, 28 dk'da 16–22 bölüm |
| Tez | 3–4 kez "aynı kalıpla" | 5 kez, ~5,5 dk arayla, iki uca çakılı | **4–6 kez, farklı kelimeyle**; ilki kancada, sonuncusu son %5'te |
| Tohum–ödeme | (yok; diğer kanalda "her videoda bir") | 5 çift, mesafe %62; açılış imgesi her videoda kapanışta | **en az 4 çift; açılış imgesi kapanışta zorunlu** |
| Kişi | ilk anılan kişide `kisi` | 10 kişi, %30'u ilk çeyrekte | kişileri yay; her çeyrekte yeni insan |
| Bilgi yoğunluğu | ~5 sayı/dk | rakam 4,7/dk; yeni ad 6/dk; yoğunluk tekrar izlemeyle ilişkili | **gövdede yeni ad ≥5/dk, rakam ≥4/dk**; tez tekrarı ve özet bölümleri kısa |
| "You" hitabı | 0,4–0,8/dk | 0,58; kancada 2,4, gövdede 0,3, CTA'da 4,5 | dağılımı koru: hitap kancada ve sonda |
| Hız | 165–185 | 182 (kanca 190) | aynı; Chatterbox ölçüsü 158 (deneme), hedefin altında, ilk gerçek videoda ölç |
| Ders/bugün | %88–97 | bugün %86, ders %89; MotP'nin en zayıf dakikaları | **en çok %8**, somut olguyla |

**Sonraki adım (önerilen):** bu hedefleri kontrol edilebilir yapmak:
1. `rehber_denetimi`'ne dil matematiği eşikleri: yeni ad/dk, kısa cümle zinciri, "you" dağılımı.
2. Eleştirmen girdisine bizim senaryonun vuruş haritasını da çıkarttırmak ve bu tabloyla karşılaştırmak: kanca bitişi,
   ilk/asıl cevap yeri, bölüm uzunlukları, tez tekrarları, tohum–ödeme.
3. `stil_rehberi.md` §4/§5'i yukarıdaki tabloya göre düzeltmek.
