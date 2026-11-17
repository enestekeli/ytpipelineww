# Kanal adı araştırması (2026-11-17)

Bu belge ad araştırmasının sonucunu toplar. Seçilen ad `KIMLIK.md → İmza` tablosuna yazılacak.

Wordmark denemeleri: `ad_adaylari.jpg`. Üretmek için: `.venv/Scripts/python.exe kanal_kimligi/ad_adaylari.py`.

## Ölçütler

1. **Kimliğe bağ.** Ad dosya / belge / kanıt ritüelini (split-flap dosya etiketi), petrol mavisini ve arşiv duygusunu çağırmalı.
2. **Rakipten uzak.** Şu sözcükler kullanılmaz:
   - "Files" (Secret State Files'a benziyor)
   - "Market(s)"
   - "Past"
   - "Uncover"
   - "After the …"
   - "Real Reason / True Origin"
3. **Kısa.** En fazla 2–3 sözcük olmalı ve kapak mührüne sığmalı.
4. **Kolay.** Söylenince yazılabilmeli.
5. **Boş handle.** YouTube'da `@Ad` ya da `@AdHistory` boş olmalı.
6. **Çakışma yok.** Aynı adla tarih, belgesel ya da podcast markası bulunmamalı.

## Handle denetimi

Yöntem: `yt-dlp -J --flat-playlist --playlist-items 0 https://www.youtube.com/@X`. Çıkış kodu 0 ise handle dolu sayılır.

**Dolu çıktılar (tarih alanında elenen adlar):**
- Paper Trail History, ThePaperTrail
- Exhibit A (62,9 B), Exhibit A History
- The Registry
- Record Room
- Primary Source
- Second Draft (+History)
- Margin & Map
- Marginalia History
- Footnote History
- Annotated History
- Minute Book (×3)
- Ink & Ledger
- Under the Ledger
- The Ledger Room
- Onionskin
- Stamped & Filed
- Dead Letter Office
- The Margin
- File Seventeen
- Blue Folder
- Archive Desk

**Tamamen boş çıktılar:**
- Blue Ink (`@BlueInk`, `@BlueInkHistory`)
- Second Copy (`@SecondCopy`, `@SecondCopyHistory`)
- Cable Room (`@CableRoom`, `@TheCableRoom`, `@CableRoomHistory`, `@TheCableRoomHistory`)
- Folio & Map (`@FolioAndMap`)
- Carbon and Ink
- Cable and Seal
- Night Cable
- Ink Cable
- Folder Seventeen

Ham tablo, oturumun geçici klasöründeki `handle_sonuc.tsv` dosyasındadır.

## Web çakışması

- **The Cable Room.** Aynı adla tarih kanalı ya da podcast çıkmadı. Ancak "cable" İngilizcede önce kablo TV'yi çağırıyor. Yakın sonuçların hepsi kablo TV tarihi üzerine:
  - SiriusXM *Basic!*
  - Cable Center sözlü tarih serisi
- **Blue Ink.** Tarih ya da belgesel markası çıkmadı. Başka sınıflarda tescilli markalar var:
  - Blue Ink Technology (Sınıf 9/42)
  - BLUEINK (Sınıf 42)
  - Sınıf 41'de (eğitim/eğlence) "Blue Ink" kaydı DEAD görünüyor.
  - Kesin durum için USPTO TSDR'den bakılmalı.
- **Second Copy.** Kanal, podcast ya da yayın markası çıkmadı.
- **Folio & Map.** Bu adla bir şey çıkmadı. Yakın tek sonuç D&D / Pathfinder'ın "Map Folio" ürün serisi; farklı alan.
- **Carbon and Ink.** Sonuçların hepsi mürekkep tarihi üzerine; marka yok.
- **Cable and Seal.** Sonuçlar güvenlik mührü ürünleri üzerine; marka yok.
- **Night Cable.** Sonuç yok.

## Kısa liste ve değerlendirme

| # | Ad | Artısı | Eksisi |
|---|---|---|---|
| 1 | **Second Copy** | Kanalın tezi adın içinde: resmî hikâyenin yanında kalan ikinci nüsha. Handle'ın iki biçimi de boş, çakışma yok. Seri biçimine doğal bağlanır ("Copy 017"). | Ad tek başına "tarih" demiyor; açıklama ve kapak taşımalı. |
| 2 | **Blue Ink** | En kısa ad; petrol mavisiyle doğrudan bağ kurar. "İmzalı asıl belge" anlamı taşır. `@BlueInk` boş. | Jenerik; başka sektörlerde aynı adlı markalar var. Aramada öne çıkması zor. |
| 3 | **The Cable Room** | Diplomatik telgraf odası çağrışımı güçlü: gizli, belgeli, soğuk savaş havası. | "Cable" kablo TV diye okunabilir. Ekonomi/ticaret konularından çok casusluk vaadi verir. |
| 4 | **Folio & Map** | Belge ile haritayı (topo dilimizi) birlikte söyler. | "&" adlar zayıf akılda kalır. Margin & Map'e benzer bir kalıp. |

**Öneri: Second Copy.**
- Ad vaadi kendisi söylüyor: *"Every deal left a second copy."*
- Açılış ritüeliyle tutarlı: dosya etiketi videoyu "bu dosyanın ikinci nüshası" olarak açar.
- Kapanış mührü kolayca bağlanır: "COPY 2 · FILED" damgası.
- Handle'ın iki biçimi de boş, web çakışması bulunmadı.

İkinci sıra **Blue Ink**: kısa ve renkle bağlı, ama jenerik.

## Karar sonrası yapılacaklar

- [ ] Kanalı açmadan hemen önce handle'ı yeniden denetle (boş durumu değişebilir).
- [ ] `KIMLIK.md` İmza tablosunu doldur:
  - kanal adı
  - vaat
  - seri biçimi
  - mühür
  - CTA
  - anlatıcı sesi
- [ ] `senaryo.json → "seri"` alanını ayarla.
- [ ] Kapak mührünü ve kanal banner'ını ad_adaylari.py çizgisinde üret.

## 2. tur (2026-11-18): belge adları kullanıcıya oturmadı

Bu turda ad yönü belge/ofisten para ve imparatorluk diline çevrildi; nişin konusu ekonomi tarihi ve savaş ekonomisi.

**Dolu çıkanlar.** Bu dil çok kalabalık:
- Coin & Crown, Crown and Coin, Copper & Crown, Gold & Iron, Gold & Grain
- Salt & Steel, Bread & Bullets
- Price of Empire, Cost of Empire, Empire Ledger, Ledger of Empires
- Fortune and Ruin, Boom & Ruin, Lost Fortunes
- War Chest, The War Ledger, Hidden Ledger
- Empire Economics, Paymaster History (8,7 B — rakip), Ducats & Dynasties, The Counting House, History's Receipts

**Nişte benzer adlı kanallar var:** Hidden Economy, Empires and History, Debt of Nations, The Financial Historian. Bu yüzden "Debts of Empire" elendi.

**Handle'ı boş çıkanlar:**

| Yön | Ad | Handle |
|---|---|---|
| Tek sikke adı | Ducat | `@Ducat`, `@DucatHistory` |
| | Florin | `@Florin`, `@FlorinHistory` |
| | Thaler | `@Thaler` |
| İkili | Mint & Musket | `@MintAndMusket` |
| | Iron & Gold | `@IronAndGoldHistory` |
| | Iron Purse | `@IronPurse` |
| Savaş ekonomisi | Supply Lines | `@SupplyLinesHistory` |
| | The Economy of War | `@TheEconomyOfWar` |
| | Wartime Economy | `@WartimeEconomy` |
| Diğer | Follow the Silver | — |
| | Contraband History | — |
| | Tribute History | — |
| | Bullion History | — |
| | Silver Road History | — |
| | Tollgate History | — |
| | Balance Sheet History | — |

**Web çakışması:**
- Mint & Musket: çakışma yok.
- Iron Purse: çakışma yok.
- Ducat: çakışma yok; aynı adla bir tarih kanalı çıkmadı.

## 3. tur (2026-11-18): tek sikke adı

Çizim: `ad_adaylari_sikke.jpg`. Üretmek için: `ad_adaylari.py sikke`.

**Boş handle'lar:**
- @Ducat
- @Florin
- @Thaler
- @Solidus
- @Denarius
- @Bezant
- @Groat
- @Kreuzer
- @Sestertius
- @DoubloonHistory
- @PieceOfEightHistory
- @RentenmarkHistory
- @ReichsmarkHistory
- @DrachmaHistory
- @DinarHistory
- @StaterHistory
- @PistoleHistory
- @GroschenHistory
- @TaelHistory
- @PiastreHistory
- @AkceHistory

**Dolu handle'lar:**
- @SovereignHistory
- @Doubloon
- @Obol
- @Tael
- @Piastre
- @Akce
- @Ducaton
- @PiecesOfEight
- @SolidusHistory
- @BezantHistory

## 4. tur (2026-11-18): savaşa yakın adlar

Kullanıcı istedi: "daha savaşa yakın". Çizim: `ad_adaylari_savas.jpg`. Üretmek için: `ad_adaylari.py savas`.

**Boş handle'lar:**
- @WarFooting
- @Materiel
- @AttritionHistory
- @RationBook
- @IronRationHistory
- @SteelAndBread
- @BloodAndTreasure
- @GunsAndButterHistory
- @GunsAndGoldHistory
- @SpoilsOfWarHistory
- @WarBondsHistory
- @LendLeaseHistory
- @RequisitionHistory
- @ConvoyHistory
- @TotalWarEconomics
- @Reparations
- @ArmisticeHistory
- @EmbargoHistory
- @OrdnanceHistory
- @TheLongWarHistory

**Dolu handle'lar:**
- Price of War, Cost of War
- Iron & Blood, War Economy, Logistics of War, Arsenal of Empire
- Gold and Guns, Bread & Iron, Field Ledger
- @Attrition, @WarBonds, @LendLease

**Web çakışması:**
- Blood & Treasure: CBS dizisi (2019–22), aramada boğulur.
- Guns and Butter: aynı adla, kapitalizm ve militarizm üzerine bir radyo programı/podcast var. Niş çakışması.
- Reparations: güncel siyasi tartışma, uzak durulur.
- War Footing: çakışma yok.
- Materiel: çakışma yok.

## KARAR (2026-11-18): War Footing

Kullanıcı seçti.

- **Anlamı:** "on a war footing", bir ülkenin ekonomisini savaşa göre kurması. Kanalın savaş ekonomisi konusunu doğrudan söyler.
- **Handle:** 18 Kasım'da yeniden denetlendi; `@WarFooting`, `@WarFootingHistory` ve `@TheWarFooting` boş.
- **Web çakışması:** aynı adla kanal, podcast ya da marka yok.
- **Sıradaki imza kararları** (KIMLIK.md):
  - vaat cümlesi
  - seri / dosya biçimi
  - kapanış mührü
  - CTA
  - anlatıcı sesi
