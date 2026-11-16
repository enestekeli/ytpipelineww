# Stil Analizi — "Markets of the Past" tarzı tarih belgeseli

Referans: *The Real Reason Hitler Never Invaded Switzerland* (30:52, 1280x720, 25 fps, 46.320 kare).
Yöntem: tüm kareler ffmpeg ile tarandı (sahne geçişi, renk doygunluğu, ses); her plandan bir kare
ve kritik grafik anlarından kare dizileri gözle incelendi.

## Sayılar

| Ölçü | Değer |
|---|---|
| Plan (sahne) sayısı | 310 |
| Plan süresi | medyan 4,8 sn · %90'ı 11,6 sn altında · en uzun 41 sn |
| Renk | %67 tamamen siyah-beyaz, %31 hafif tonlu (sepya/krem/harita), %1 renkli |
| Ses | -17 LUFS, tek anlatıcı; müzik çok geri planda, cümle aralarında sessizlik |

## Görsel dil (5 sahne tipi)

1. **Tam ekran arşiv filmi** (~%45) — siyah-beyaz, yavaş zoom/pan (Ken Burns), kenarlarda koyu
   vinyet, film greni, kenarlarda bulanık "projektör" çerçevesi (görüntü 4:3, yanlar karanlık).
2. **Fotoğraf kartı** (~%35) — koyu gri, bulutlu dokulu zemin (bazen krem/kağıt zemin). Beyaz
   kenarlıklı, hafif eğik, gölgeli fotoğraf; kart yavaşça büyür. Altına daktilo fontuyla siyah
   etiket şeridi yazılır, harf harf belirir ("OPERATION …", ülke adları). Birden fazla kart sırayla
   "masaya atılır" (ör. ülke ülke işgal listesi).
3. **3D uydu haritası** (~%10) — Google Earth benzeri koyu mavi deniz, Alpler'e alçak açıyla uçuş.
   Sol üstte küçük kırmızı yıl + beyaz başlık; şehir etiketleri küçük siyah kutular, şehirler arası
   ince kavisli çizgiler çizilir.
4. **Veri grafiği** — koyu kahve-siyah zemin, el çizimi gibi titrek ızgara. Sol üstte küçük kırmızı
   üst başlık + beyaz kalın başlık (dar sans, ör. Barlow Condensed). Kırmızı yatay barlar büyür,
   sağda kırmızı sayı sayarak artar.
5. **Rakam/alıntı kartı** — iki fotoğraf + büyük serif rakam (ör. "24,500"), altında italik büyük
   harf açıklama, yanında küçük siyah "kaynak" kutusu.

## Tipografi ve renk

- Serif (Cormorant/Playfair benzeri): büyük rakamlar, kırmızı kutulu bölüm başlıkları.
- Daktilo (Special Elite / Courier): fotoğraf etiketleri.
- Dar sans (Barlow Condensed): grafik ve harita yazıları.
- Kişi tanıtımı: yırtık kağıt üzerine el yazısı isim + küçük unvan.
- Tarih etiketi: sol üstte küçük siyah kutu ("MARCH 1938", "LATE 1944").
- Tek vurgu rengi: **kırmızı (#c8372d civarı)**. Geri kalan her şey gri tonlarında.

## Geçişler ve efektler

- Çoğu kesme düz kesme ya da kısa çapraz geçiş.
- Önemli anlarda **kırmızı/turuncu ışık sızıntısı (light leak, film yanığı)**: 3-8 karelik kırmızı
  parlama, beyaza patlar, yeni sahne açılır. Videoda 6-7 kez, bölüm dönüşlerinde.
- Sürekli ince film greni ve toz/çizik dokusu.

## Anlatı yapısı

- Açılış kancası: "Herkes düştü, biri düşmedi — neden?" sorusu, ilk 60 sn hızlı kurgu.
- Ortada 5-6 "sebep" bölümü; her biri kırmızı başlık kartı veya kırmızı flaş ile açılıyor.
- Sayılar ve belgeler kanıt gibi sunuluyor (grafik, belge fotoğrafı, rakam kartı).
- Kapanış: soruya dönüş + "asıl sebep" vurgusu.

## Demo için üretim planı (birebir kopya değil, aynı dil)

- Özgün Türkçe senaryo + TTS anlatım (ağır, ciddi ton).
- Görseller yalnızca telifsiz kaynaklardan: Wikimedia Commons, ABD Ulusal Arşivi, Bundesarchiv (CC-BY-SA).
- Python + ffmpeg ile otomatik montaj: Ken Burns, gren, vinyet, fotoğraf kartı + daktilo etiketi,
  harita, kırmızı bar grafiği, rakam kartı, kırmızı ışık sızıntısı geçişi, yakılmış altyazı.
- Referans videonun görüntü/ses/metninden hiçbir parça demoda kullanılmaz; indirilen dosya
  yalnızca analiz için scratchpad'de durur.
