# Vuruş haritası şeması (senaryo matematiği için)

Her video için bir dosya: `vurus/<id>.json`. Tüm zamanlar **saniye** (transkriptteki [dk:sn] damgalarından; paragraf içi
anı kelime konumundan kabaca tahmin et, ±10 sn yeterli). Emin olmadığın alanı `null` bırak; uydurma. Metin alanları
Türkçe ve kısa (en çok 12 kelime), alıntı değil işlev.

```json
{
  "id": "36J1tL9ulGA",
  "sure_sn": 1853,
  "kanca": {
    "bitis_sn": 95,
    "tur": "paradoks-once | mit-once | sahne-once | kiyas-vinyet | belge | canlandirma | sonuctan-geri | tez-once | soru-zinciri",
    "adimlar": [{"sn": 0, "islev": "kesin sahne: tarih+yer+rakam"}, {"sn": 14, "islev": "paradoks"}]
  },
  "vaat": {
    "ilk_ima_sn": 20,          "_": "başlığın sorusu/vaadi ilk kez sezdirildiği an",
    "acik_soru_sn": 60,        "_2": "sorunun açıkça sorulduğu an (yoksa null)",
    "ilk_cevap_sn": 400,       "_3": "ilk kısmi cevap (NE)",
    "tam_cevap_sn": 1500,      "_4": "asıl/en derin cevabın verildiği an (NEDEN)",
    "baslik_okunus_sn": [88]
  },
  "bolumler": [
    {"bas_sn": 95, "tur": "kopru | arka-plan | katman | vaka | anlati | karsi-tez | hukum | bedel | akibet | bugun | ders | kapanis | cta | katalog-maddesi",
     "ozet": "İsviçre'nin askerî caydırıcılığı", "bitis": "ucurum | soru | ozet | duz | pivot"}
  ],
  "tez_tekrarlari_sn": [70, 640, 1210, 1680],
  "tohum_odeme": [{"tohum_sn": 12, "odeme_sn": 1790, "ne": "haritadaki delik"}],
  "doruk_sn": 980,             "_5": "en büyük ifşa / en rahatsız edici kanıt",
  "karsi_tez_sn": [1320],
  "ahlaki_cekince_sn": [],
  "bugune_bag_sn": [1700],
  "rakam_merdivenleri": [{"sn": 30, "basamak": 3}],
  "kisi_tanitimlari": [{"sn": 140, "kisi": "Henri Guisan"}],
  "canlandirma_sn": [0],       "_6": "'imagine / picture this' ya da izleyiciyi sahneye koyan an",
  "dogrudan_hitap_yogun_sn": [], "_7": "'you' ile izleyiciye uzun hitap blokları",
  "cta": {"bas_sn": 1835, "sure_sn": 18, "tur": "kisa-muhur | uzun | emoji-yorum | soru-yorum | sadece-abone"},
  "ortada_cta_sn": [],
  "notlar": "en çok 2 cümle"
}
```

Bölüm sınırı: konu/zaman/mekân/argüman değiştiği yer (kanalın kendi chapters'ı varsa info.json'da, onları referans al ama
işlevine göre `tur` ver). Bir videoda tipik 8–16 bölüm.
