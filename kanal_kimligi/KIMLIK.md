# Kanal kimliği

Kanalın sabit kararları tek yerde. Senaryo, kapak ve şablon denetimi bu dosyaya bakar. Rakip kanalların imzaları ve
boşta kalan alan: `referans_notlari/kanal_analizi_2026-11-17/IMZALAR.md`.

## Görünüm — karar verildi (2026-11-16/17)

**Kimlik C: Lora · petrol mavisi · fildişi atlas · gümüş ton · arduvaz zemin.** Tema kartı: `tema_C.jpg`
(üretimi: `tema_karti.py <fotoğraf> kanal_kimligi/tema_C.jpg`). Kodda: `hat/ayarlar.py → KIMLIKLER["C"]`,
`ayarlar_kullanici.json → KIMLIK`.

| Öğe | Değer |
|---|---|
| Anlatı yazısı | Lora (değişken, 400 / 700) + Lora Italic — OFL |
| Etiket yazısı | Barlow Condensed SemiBold (grafik, harita) |
| Vurgu | #206872 · koyu zeminde #47A5B2 · açık kâğıtta #11393E · vurgu üstü yazı #F0ECE2 |
| Zemin | koyu arduvaz ~#2E3136 · krem kâğıt ~#D9D9D0 · grafik zemini ~#181F28 |
| Harita (parşömen) | kara #E4DECC · kabartma #9E9886 · deniz kıyı #9CB2BA · deniz açık #6A8696 · kıyı çizgisi #3A3E42 · bölge #3C828C · rota #18404A |
| Fotoğraf tonu | nötr gümüş: gölge #0E0F11 → ışık #ECECE8, gama 1,0; renkli görsel dengesi (0,95, 0,97, 1,0) |
| Neden | nişin dördü kırmızı/bordo + sıcak sepya; C soğuk palet akışta ayrı okunur, belge/arşiv duygusu verir |
| Koyu zemin (2026-11-17) | gri gürültü yerine: videoda harita varsa en son haritanın altlığı, bulanık, petrol iki tonlu (#081A1A–#243E42) ve kenarları kararmış; harita yoksa petrol radyal geçiş (#163A40 → #061013). Kimlik varsayılanı `varsayilan_zemin="harita"`: zemini yazılmamış kart, tez, bölüm, belge, çizelge ve kapanış sahnelerine uygulanır. Önce/sonra: `zemin_once_sonra.jpg` |
| Açılış dosya etiketi (atlas 06) | zemin D (soluk harita) ya da B (fildişi kâğıt); hücre yazısı **Lora Bold** (kullanıcı seçimi 2026-11-17; `splitflap_yazi.jpg`). Henüz sahne tipi olarak kodlanmadı |

## İmza — karar bekliyor

| Bileşen | Karar |
|---|---|
| Kanal adı | **War Footing** (2026-11-18). Handle hedefi `@WarFooting`; yedekler `@WarFootingHistory`, `@TheWarFooting` (üçü de 18 Kasım'da boştu). Kanal açılırken hemen alınacak. Araştırma: `KANAL_ADI.md` |
| Kanal vaadi (tek cümle) | **"Every war is paid for. We open the books."** (2026-11-18). Banner sloganı ve açıklamanın ilk cümlesi. Açıklamanın ikinci cümlesi: "The money, fuel, food and factories that decided the war, read from the original documents." Videolarda aynen tekrar edilmez (şablon denetimi); fikir her videoda yeni cümleyle kurulur. Elenen seçenekler: "Before the first shot, someone did the maths…", "Armies run on paper. We read it." |
| Seri / dosya biçimi | **Defter + kayıt** (2026-11-18). Vaatteki "we open the books" fikrinin görüntüsü. Her savaş bir **defter**, her video o defterde bir **kayıt**.<br>• **Açılış etiketi:** `ENTRY 017 · DATE · PLACE`; altında italik defter satırı, ör. "Book II · The Second World War".<br>• **Kayıt numarası** kanal genelinde sıralıdır (yayınlanan video sayısı + 1), deftere göre sıfırlanmaz.<br>• **Numaralı defterler:** Book I · The First World War, Book II · The Second World War, Book III · The Cold War. Öteki savaşlar numarasız: "Book · The Napoleonic Wars".<br>• **Oynatma listesi:** her defter bir liste.<br>• **Açıklama:** ilk satır "Entry 017 · Book II".<br>• **Başlıkta** seri adı yok.<br>• Önizleme: `seri_secenekleri.jpg` (B) |
| Açılış ritüeli | **dosya etiketi** (2026-11-17): her videonun ilk sahnesi `dosya` — kayıt no + tarih + yer + defter satırı, split-flap, Lora Bold; zemin soluk harita / fildişi kâğıt |
| Bölüm kartı ve bölüm adı biçimi | **İsviçre ızgarası** (2026-11-17): numara bloğu + sola yaslı başlık (yazıldığı gibi) + italik alt satır; bölüm adı biçimi **hesap kalemi** (2026-11-18). Kodda `bolum_adi="kalem"`.<br>• **Kart:** `satir1` = kalem etiketi, tek ya da iki kelime, büyük harf: FUEL, GRAIN, RAIL, GOLD, OIL, LABOUR, DEBT, STEEL, FOOD, SHIPS, CREDIT, RUBBER, COAL… Kalem sözlüğü kanal boyunca tekrar eder; ritüel budur. `satir2` = somut başlık: nesne, mümkünse rakam ya da tarih; ≤ 40 karakter. `alt` = tarih · yer.<br>• **YouTube bölüm listesi:** ilk satır `00:00 Entry 017`, her bölüm `mm:ss Fuel — Forty days of diesel`, son satır mühürle aynı fikir: `mm:ss Paid by the farmers of Ukraine`.<br>• **Yasak:** "PART ONE" etiketi; "Introduction" / "Conclusion"; boş adlar ("The rise of", "The fall of", "The problem", "The beginning", "The end").<br>• **Denetim:** rehber denetimi uyarır; liste `bolumler.txt` olarak üretilir.<br>• Önizleme: `bolum_secenekleri.jpg` (A) |
| Mühür / kapanış ritüeli | **PAID mührü + sonraki kayıt** (2026-11-18). Kodda sahne tipi `muhur`.<br>• **Sıra:** son hikâye cümlesi → `muhur` → CTA → bitiş kartı.<br>• **Mühür:** açılıştaki kayıt kartı geri gelir, üstüne "PAID · ENTRY 017 · CLOSED" mührü iner. Altına italik "Paid by: …" satırı gelir; bu satır her videoda yeni yazılır ve anlatımın son cümlesi aynı fikri söyler.<br>• **Sonraki kayıt:** bir sonraki video belliyse harfler dönerek onun kaydına çevrilir ("Next entry · Book II"); belli değilse bu adım atlanır.<br>• **Neden:** vaadi ("Every war is paid for") her videoda kapatır, sonraki videoya köprü kurar. Rakiplerin emoji / "made it this far" kapanışının yerine geçer.<br>• Önizleme: `muhur_secenekleri.jpg` (C) |
| CTA (sabit ritüel; cümle her videoda yeni) | **"Sonraki kaydı sen seç"** (2026-11-18). Mühürden hemen sonra, bitiş kartından önce. Kodda sahne tipi `secim`: iki aday kartı, numaraları split-flap hücrede döner, "write 1 or 2" söylenince çerçeveleri vurgulanır.<br>• **Ritüel:** iki aday dosya söylenir; izleyici yorumda **1** ya da **2** yazar; çok oy alan sıradaki açılır; tek cümle abone çağrısı ("…so you're there when it opens").<br>• **Numara verilmez:** adaylara kayıt numarası verilmez, çünkü kayıt no yayın sırasıdır. Kazanan yayınlandığında numarasını alır.<br>• **Söz:** kazanan en geç iki video sonra yayınlanır. Kaybeden aday konu listesinde kalır, istenirse sonraki oylamaya tekrar girer.<br>• **Mühürle ilişki:** sonraki video oylamayla belirlendiği için mührün `sonraki` adımı yalnız sıradaki video önceden belliyse kullanılır (iki parçalı konu, seri devamı).<br>• **Yasak:** "smash that like", "made it this far", emoji çağrısı, "I read every comment", "genuinely helps". İki aday ve abone cümlesi her videoda yeniden yazılır (şablon / YPP tekrar riski).<br>• **Örnek (yalnız biçim için, aynen kullanılmaz):** "Two files are on the desk: the fuel that ran out at Normandy, or the bread ration of Leningrad. Write 1 or 2 below; the one with more votes opens next. Subscribe so you're there when it does."<br>• **Yayın sonrası:** 24–48 saatte oyları say, kazananı konu listesine işaretle |
| Anlatıcı sesi (we / I) | **"We" + araştırmacı duruşu** (2026-11-18). Kodda kimlik C'de `anlatici="we"`.<br>• **"We":** belgeyi izleyiciyle birlikte okur. Örnek: "Look at line four of the order."<br>• **Bilinmeyen açıkça söylenir.** Örnek: "The record stops here. We don't know who signed it."<br>• **Görüş ayrılığı:** iki taraf adıyla verilir. Örnek: "Adam Tooze puts the shortfall at… other estimates go lower."<br>• **"I" hiç yok.** Uydurma kişisel deneyim yasak ("I went to the archive", "I found"): yapay ses yaşanmamış bir şey anlatmaz.<br>• **"You"** dakikada en fazla bir kez, yalnız belgeyi ya da ekranı işaret ederken ("you can see the stamp").<br>• **Tırnak içi** alıntılar (mektup, emir) sayılmaz.<br>• **Denetim:** rehber denetimi "I"yı ve "you" sınırını uyarır |
| Başlık grameri | dört aile dönüşümlü: nesne / sayı / kişi / sonuç önce; ≤60 karakter; seri ön eki başlıkta yok |

**Kurallar:** imza ritüeldir, cümle değildir — ritüelin her videoda yeniden yazılan bir cümlesi olur (şablon denetimi
aynı cümleyi yakalar). Niş klişeleri (IMZALAR.md §2) kullanılmaz. Karar verilince bu tabloya tarihle yazılır ve
`hat/sablon.py → baslik_denetimi` için seri adı `senaryo.json → "seri"` alanına girer.
