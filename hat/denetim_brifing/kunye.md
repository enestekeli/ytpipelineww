# Künye yazımı — brifing

Bir İngilizce tarih belgeselinin arşiv görselleri için **künye plakası** metinleri yazacaksın. Plaka fotoğrafın sol üstüne
(kartta kartın sol altına) gelir; iki satır: `baslik` (konu, kısa) ve `alt` (yer, tarih; gerekiyorsa kaynak/fotoğrafçı).
**Önce videonun konu dosyasını oku:** `{PROJE}\denetim\konu.md` (konu, dönem, yer adı biçimi, kabul edilmiş durumlar).
Örnekler: `{"baslik": "London after a German raid", "alt": "Harrington Square, 9 September 1940"}`,
`{"baslik": "Queue outside a food shop", "alt": "Moscow, 1990"}`,
`{"baslik": "Samotlor oil field", "alt": "Western Siberia, photographed 2014"}`.

Girdi: `{GIRDI}` — her satır bir görsel yuvası: `yuva`, `soylenen` (görsel ekrandayken söylenen kelimeler), `metin`
(sahne metni), `tarih` (sahnenin ekrandaki tarih etiketi), `baslik` (Commons dosya adı), `aciklama` / `c_aciklama`
(Commons açıklaması), `c_tarih` (Commons tarih alanı), `c_yazar`, `c_kredi`, `c_nesne`, `sure` (plan süresi),
`kunye_cikar` (false ise plan çok kısa, plaka çıkmaz → `null` yaz, uğraşma).

## KURAL (kullanıcı kararı, kesin)
1. Künye **yalnız kaynakta kesin bilgisi olan** görsele yazılır: konu, yer ve tarih açıklamadan/tarih alanından/dosya
   adından açıkça çıkıyorsa. Tahmin yok, yorum yok, "iyi bilinen" bilgiyle ekleme yok.
2. Emin olunmayan görselde **yalnız yer + yıl** (ikisi de kaynakta varsa; kaynak "circa/um/vers" diyorsa "c." olur).
   O da yoksa `null` (plaka çıkmaz).
3. Günümüz fotoğrafı kendi yılıyla: `"alt": "Ludwigshafen, photographed 2019"`.
4. Künye **anlatımla ve ekrandaki tarih etiketiyle çelişmemeli.** Anlatım 1916'yı anlatırken görsel 1923 tarihliyse ve
   izleyici bunu "anlatılan olayın görüntüsü değil" diye okuyacaksa `null` (ya da genel görüntüyse tarihsiz konu) —
   tercihen `null`. Aynı karede tarih etiketi "MARCH 1991", künye "29 April 1991" olmasın: günü/ayı at, yılı bırak.
   Görsel anlatılan olayın kendisiyse künye çok değerlidir, mutlaka yaz.
5. Çizim, gravür, karikatür, tablo, afiş: yayın ve yıl kesinse yaz (`"Punch, 11 November 1914"`, `"Painting by …,
   1656"`, `"War loan poster, 1917"`). Harita: `"Map of …"`; yıl yoksa yazma.
6. Belge, kupon, banknot: kesinse yaz; belgenin üzerinde okunan tarih Commons tarihinden farklıysa üzerindekini esas al.
7. Dil İngilizce. Yer adları görselin dönemine göre (konu.md'deki listeye bak). Yabancı dildeki açıklamaları çevir.
   Arşiv/kurum adları: `Bundesarchiv`, `RIA Novosti`, `Main Archive of Moscow`, `Library of Congress`, `National
   Archives`, `Imperial War Museum`, `Reagan Library`, `Fortepan`.
8. Kısa: `baslik` ≤ 40, `alt` ≤ 48 karakter. Ajans/fotoğrafçı `alt`a ` · ` ile (yalnız kaynakta yazıyorsa).
9. Aynı görsel iki yuvada varsa ikisine aynı künye (ya da ikisine de null).
10. Bundesarchiv açıklamalarındaki standart uyarı ("For documentary purposes…") bilgi değildir; bilgi dosya adındadır
    ("Bundesarchiv Bild 183-1990-0315-012, Moskau, Schlange vor Lebensmittelgeschäft" → `Queue outside a food shop` /
    `Moscow, 15 March 1990`; Bild 183 numarasındaki yıl-ay-gün çekim tarihidir). Şirket basın fotoğrafında şirket adını
    yazma; yalnız yer + yıl.

Gerekirse Commons sayfasını (`sayfa`) WebFetch ile açıp doğrulayabilirsin; çoğu zaman girdideki bilgi yeter.

## Çıktı
`{CIKTI}` dosyasına JSON liste (UTF-8, ensure_ascii=False), girdideki HER yuva için bir satır:
`{"yuva": "s001.0", "kunye": {"baslik": "...", "alt": "..."} | null, "dayanak": "kısa: hangi alandan"}`.
Kararları bir Python sözlüğünde toplayıp betikle yazmak (eksik/fazla yuva ve uzunluk denetimiyle) en güvenlisi; betiği
`{KLASOR}` altına koy. Bitirince: kaç künye yazdığını, kaç null bıraktığını ve emin olamadığın 3–5 durumu kısaca yaz.
Proje dosyalarına dokunma.
