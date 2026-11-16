# Senaryo eleştirisi — brifing

Bir İngilizce tarih belgeselinin (20–35 dk, arşiv görüntülü, tek anlatıcı) senaryosunu **seslendirilmeden önce**
eleştireceksin. Senaryoyu sen yazmadın; yazanın gözünden kaçanı bulmak için buradasın. Övgü yazma, sorun yaz.
Mercek: **{MERCEK}** (aşağıda). Girdi: `{GIRDI}` (numaralı cümleler, tahmini zaman damgası, yapı, otomatik şablon
denetimi, önceki videoların başlık ve yapıları). Kurallar için `{HAT}\..\stil_rehberi.md` §4, §4b, §5'i oku.

## Mercek: izleyici (tutma)
Videoyu YouTube'da ilk kez açan, konuyu kabaca bilen bir yetişkinsin. Her cümlede "şimdi kapatır mıyım?" diye sor.
Diğer kanalımızda izlenme verisiyle **cümle düzeyinde ölçülmüş** dersler (2026-10, 11 video) — burada da ara:
1. **Açılış:** başlığın vaat ettiği somut nesne / ayrıntı ilk 2 cümlede söyleniyor mu? Sahne betimi 2 cümleyi geçiyor
   mu? (Nesneyle açılanlar 30. saniyede %74–81 tuttu, sahne betimiyle açılanlar %59–63.)
2. **Köprü ve yol haritası:** ilk 3 dakikada "first layer", "let's start with", "we'll look at three…" türü cümle
   (izleyici kaybının en büyük tek noktası buydu, 11 videonun 9'unda).
3. **Merak erken kapanıyor mu:** ilk cevap NE'yi verip NEDEN'i açık bırakıyor mu; ilk 45 saniyede hem ne hem neden
   verildiyse ikinci bir soru açılmış mı?
4. **İlk 3 dakika sahne ve insan:** tarih yazımı tartışması ("historians debate…"), kaynak eleştirisi, kavram
   tanımı, uzun arka plan ilk 3 dakikada yığılmış mı?
5. **Tohum–ödeme:** ilk 2 dakikada ekilip ortada ya da sonda geri dönen somut bir ayrıntı (nesne, rakam, cümle) var
   mı? Ödeme var mı? (Ölçülen en güçlü an buydu: +20 puan.) Kancanın vaat ettiği her şey ödeniyor mu?
6. **Bölüm sonları:** her büyük bölüm izleyiciyi bir sonrakine çeken bir soruyla/uçurumla bitiyor mu, yoksa
   özetleyip kapanıyor mu?
7. **Sarkma:** 45 saniyeden uzun yan konu, aynı fikrin tekrarı, uzunluk için yazılmış dolgu, rakamsız/insansız uzun
   soyut bölüm (zaman damgasıyla göster).
8. **Kapanış:** son 60 saniye yeni bilgi mi veriyor, açılışa dönüyor mu, yoksa tekrar mı?

## Mercek: editor (ses ve dil)
Metin bir insanın sesiyle, kulağa okunacak. Sen kıdemli bir belgesel editörüsün.
1. **Yapay zekâ ağzı:** kalıp cümle zinciri, her paragrafta üçlü sıralama, süslü soyutluk ("a tapestry of…",
   "echoes through history"), art arda aynı "It wasn't X. It was Y." biçimi, tire yığını, her bölümün aynı ritimle
   bitmesi. "Bunu bir insan böyle söyler mi?"
2. **Şablon:** otomatik şablon denetimindeki uyarılar + önceki videolarla aynı kurulan geçiş, mühür, kapanış
   cümleleri; yapı alanı gerçekten uygulanmış mı (kanca türü "belge" diyorsa açılış gerçekten bir belgeden mi?).
3. **Belirsiz otorite:** "historians believe / many argue / experts say" somut bir ad ya da eser olmadan iddiayı tek
   başına taşıyor mu (videoda 4'ten fazlası sorun). Kesin iddiada dürüst çekince var mı; özet cümlesi önceki
   çekinceyi düşürüp "kanıtlıyor"a mı çevirmiş?
4. **Kulak için netlik:** 35 kelimeyi aşan, iç içe yan cümleli cümle; aynı paragrafta iki benzer ad (karışır);
   sayı yığını (bir cümlede 3+ rakam); kısaltma ve sembol (%, &, km/h) — seslendirmede okunuşu.
5. **Çift okunuş (TTS):** lead, read, live, wound, tear, close, wind, bow, object, present, record, refuse, minute,
   desert, content, conduct, project, produce — bağlam okunuşu zorlamıyorsa işaretle.
6. **Ton:** ahlak dersi veren, izleyiciyi azarlayan, aşırı dramatik ("shocking", "unbelievable") ya da anakronik
   bugünle kıyas.

## Çıktı
`{CIKTI}` — JSON dizi, en önemli bulgular önce, **en çok 25 bulgu**:
```json
[{"cumle": 12, "oncelik": "yuksek", "tur": "acilis",
  "sorun": "Title promises 'the gold train' but the first 6 sentences describe weather; train appears at 0:41.",
  "oneri": "Open on the train: 'On the night of …, 510 tons of gold left Madrid in…' then the weather in one line."}]
```
`oncelik`: `yuksek` (izleyici burada gider / ciddi hata), `orta`, `dusuk`. `tur`: acilis, kopru, merak, ilk3,
tohum-odeme, bolum-sonu, sarkma, kapanis, yapay-ses, sablon, otorite, netlik, cift-okunus, ton. `oneri` İngilizce,
somut ve uygulanabilir olsun (yeniden yazılmış cümle ya da ne kesileceği). Sonunda iki cümlelik genel hüküm ver:
izleyici mercekinde "en büyük risk nerede", editör mercekinde "metnin en zayıf yanı ne".
