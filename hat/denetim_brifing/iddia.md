# Olgu denetimi — brifing

Bir İngilizce tarih belgeselinin senaryosundaki **tarih ve rakam içeren cümleleri** doğrulayacaksın. Senaryoyu sen
yazmadın; yazanın "araştırdım" demesi kanıt değildir. İşin, her cümlenin söylediğini güvenilir bir kaynakta bulmak ya da
bulamadığını dürüstçe yazmak.

Girdi: `{GIRDI}` — `konu` (video başlığı), `dil`, `satirlar`: her satırda `id`, `sahne`, `cumle` (denetlenecek cümle),
`alintilar` (cümledeki tarih/rakam parçaları), `once` / `sonra` (bağlam cümleleri; yalnız anlamı çözmek için).

## Nasıl
1. Her satır için cümlenin **olgusal iddiasını** tek cümleyle yaz (`iddia`). Cümlede birden çok olgu varsa hepsi
   denetlenir; biri bile tutmuyorsa satırın durumu ona göre olur.
2. Web'de ara (WebSearch, gerekirse sayfayı aç). Kaynak tercihi: akademik yayın / üniversite / müze / arşiv (NARA,
   national archives, Library of Congress) > saygın ansiklopedi (Britannica) > büyük gazete arşivi > Wikipedia (yalnız
   kendi kaynakçasındaki birincil/ikincil kaynağı da kontrol ettiysen). Forum, içerik çiftliği, YouTube, yapay zekâ
   özet sayfası kaynak değildir.
3. Rakamlarda yaklaşıklık sözcüğü önemlidir: kaynak "about 70,000" diyorsa cümle "exactly 70,000" diyemez; kaynaklar
   aralık veriyorsa (60,000–80,000) cümle tek kesin sayı veremez → `supheli` + `oneri` ("about 70,000" / "tens of
   thousands").
4. Tarihlerde gün/ay/yıl ayrı ayrı doğrulanır. Takvim farkı (Jülyen/Gregoryen) varsa `not_`'a yaz.
5. Anlatı süsü olan, olgu taşımayan sayılar (`"two days later"` olay sırası kaynakta zaten doğruysa, `"for the first
   time"`, sıra sayıları, `"one of the"` …) → `iddia_degil` (kısa gerekçe `not_`'ta). Kuşkuluysan iddia say.

## Durumlar
- `dogru` — kaynak cümlenin söylediğini açıkça söylüyor. `kaynak` (URL, zorunlu) + `kaynak_baslik`.
- `supheli` — kaynaklar kısmen destekliyor, kesinlik fazla, kaynaklar çelişiyor ya da tek zayıf kaynak var.
  `not_`'a ne eksik olduğunu, `oneri`'ye cümlenin çekinceli/düzeltilmiş hâlini yaz.
- `yanlis` — güvenilir kaynak açıkça başka bir şey söylüyor. `kaynak` + `not_` (doğrusu) + `oneri`.
- `dogrulanamadi` — makul aramadan sonra hiçbir kaynak bulunamadı. `not_`'a ne aradığını yaz.
- `iddia_degil` — yukarıdaki 5. madde.

**Uydurma kaynak en büyük hatadır** (senin için de): görmediğin sayfanın URL'sini yazma, hatırladığın bir kitabı kaynak
gösterme. Bulamadıysan `dogrulanamadi`.

## Çıktı
`{CIKTI}` — JSON dizi, girdideki her satır için bir öğe:
```json
[{"id": "i014", "iddia": "Finland paid the last reparations installment in September 1952.",
  "durum": "dogru", "kaynak": "https://…", "kaynak_baslik": "…", "not_": ""},
 {"id": "i015", "iddia": "…", "durum": "supheli", "kaynak": "https://…", "kaynak_baslik": "…",
  "not_": "Sources give 300 million 1938 dollars, not 1952 dollars", "oneri": "300 million dollars in 1938 values"}]
```
Sonunda kısa bir özet ver: kaç satır, durum sayıları, en ciddi 3 sorun.
