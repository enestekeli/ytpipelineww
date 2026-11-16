# Kelime zamanlaması üretmeyen seslendirme sağlayıcıları (ai33) için yerel, çevrimdışı hizalama.
# Türkçe yazıldığı gibi okunur: kelime süresi hece (ünlü) sayısıyla orantılıdır. Noktalama sonrası duraklamalar
# sesteki sessizliklerden (ffmpeg silencedetect) bulunup çapa olarak kullanılır; aradaki kelimeler hecelerine göre
# paylaştırılır. Dönüş biçimi diğer sağlayıcılarla aynı: [{t, d, w}] (saniye).
import re, subprocess, tempfile
from pathlib import Path

UNLU = set("aeıioöuüâîûäAEIİOÖUÜÂÎÛÄ")
NOKTALAMA = ".,;:!?…—–\"'“”‘’()"
DURAK = re.compile(r"[.,;:!?…—–)]$")
SAYI_HECE = 1.7                    # rakam başına ortalama hece ("1945" → bin dokuz yüz kırk beş ≈ 6–7)
SAYI_HECE_DE = 2.2                 # Almanca ("1945" → neun-zehn-hun-dert-fünf-und-vier-zig ≈ 8–9)
SAYI_HECE_EN = 1.6                 # İngilizce ("1945" → nine-teen-for-ty-five ≈ 5–6)


def _hece(kelime, dil="tr"):
    """Kelimenin tahmini hece sayısı. Türkçe yazıldığı gibi okunur: her ünlü bir hece. Almancada ardışık ünlüler
    (ei, ie, au, eu, äu, aa, ee, oo) tek hece; sayılar Almancada daha uzun okunur ("1945" ≈ neunzehnhundertfünfundvierzig)."""
    rakam = sum(c.isdigit() for c in kelime)
    if dil == "en":                                # ünlü grupları; sondaki sessiz e (make, there) sayılmaz
        k = kelime.lower()
        unlu = len(re.findall(r"[aeiouy]+", k)) - (1 if re.search(r"[^aeiouy]e$", k) and len(k) > 3 else 0)
        return max(1.0, unlu + rakam * SAYI_HECE_EN)
    if dil == "de":
        unlu = len(re.findall(r"[aeiouyäöü]+", kelime.lower()))
        return max(1.0, unlu + rakam * SAYI_HECE_DE)
    unlu = sum(c in UNLU for c in kelime)
    return max(1.0, unlu + rakam * SAYI_HECE)


def _sessizlikler(yol, esik_db=-35, en_kisa=0.12):
    cikti = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(yol), "-af",
                            f"silencedetect=noise={esik_db}dB:d={en_kisa}", "-f", "null", "-"],
                           capture_output=True, text=True, encoding="utf-8", errors="replace").stderr
    bas = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", cikti)]
    bit = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", cikti)]
    sure = float(re.search(r"Duration: (\d+):(\d+):([\d.]+)", cikti).group(3)) + \
        60 * float(re.search(r"Duration: (\d+):(\d+):([\d.]+)", cikti).group(2)) + \
        3600 * float(re.search(r"Duration: (\d+):(\d+):([\d.]+)", cikti).group(1))
    if len(bit) < len(bas):
        bit.append(sure)
    return list(zip(bas, bit)), sure


def _capalar(hece, durak, sessiz, bas, son):
    """Sessizlikleri kelime aralarına sırayı koruyarak eşler (dinamik programlama).
    Konum ölçüsü: kelime arası için hecelerin birikimli oranı, sessizlik için o ana kadarki konuşma süresinin
    (sessizlikler hariç) oranı. Noktalamadan sonraki ara ucuz, uzun bir sessizliği açıklamamak pahalıdır."""
    toplam = sum(hece)
    f, b = [], 0.0
    for h in hece[:-1]:
        b += h; f.append(b / toplam)
    konusma = (son - bas) - sum(s1 - s0 for s0, s1 in sessiz)
    g, gecen, onceki = [], 0.0, bas
    for s0, s1 in sessiz:
        gecen += s0 - onceki; g.append(gecen / max(1e-6, konusma)); onceki = s1
    J, N = len(f), len(sessiz)
    INF = float("inf")
    dp = [[INF] * (N + 1) for _ in range(J + 1)]
    yol = [[None] * (N + 1) for _ in range(J + 1)]
    dp[0][0] = 0.0
    for j in range(J + 1):
        for n in range(N + 1):
            c = dp[j][n]
            if c == INF:
                continue
            if j < J:                      # kelime arası j'de duraklama yok
                y = c + (0.8 if durak[j] else 0.0)
                if y < dp[j + 1][n]:
                    dp[j + 1][n], yol[j + 1][n] = y, (j, n, False)
            if n < N:                      # sessizlik n hiçbir araya düşmüyor
                y = c + 1.0 + 3 * (sessiz[n][1] - sessiz[n][0])
                if y < dp[j][n + 1]:
                    dp[j][n + 1], yol[j][n + 1] = y, (j, n, False)
            if j < J and n < N:            # eşleşme
                y = c + 20 * abs(f[j] - g[n]) + (0.0 if durak[j] else 0.4)
                if y < dp[j + 1][n + 1]:
                    dp[j + 1][n + 1], yol[j + 1][n + 1] = y, (j, n, True)
    capalar, j, n = {}, J, N
    while yol[j][n]:
        pj, pn, es = yol[j][n]
        if es:
            capalar[pj] = sessiz[pn]
        j, n = pj, pn
    return capalar


def kelime_zamanlari(ses, metin, dil="tr"):
    """ses: mp3 baytları ya da dosya yolu. Dönüş: [{t, d, w}]."""
    if isinstance(ses, (bytes, bytearray)):
        with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as f:
            f.write(ses); yol = Path(f.name)
        try:
            return kelime_zamanlari(yol, metin, dil)
        finally:
            yol.unlink(missing_ok=True)
    ham = metin.split()
    kelimeler = [k.strip(NOKTALAMA) for k in ham]
    secili = [(i, k) for i, k in enumerate(kelimeler) if k]
    if not secili:
        return []
    sessiz, sure = _sessizlikler(ses)
    # konuşmanın başı/sonu: baştaki ve sondaki sessizlik
    bas, son = 0.0, sure
    if sessiz and sessiz[0][0] <= 0.05:
        bas = sessiz[0][1]; sessiz = sessiz[1:]
    if sessiz and sessiz[-1][1] >= sure - 0.05:
        son = sessiz[-1][0]; sessiz = sessiz[:-1]
    hece = [_hece(k, dil) for _, k in secili]
    durak = [bool(DURAK.search(ham[i])) for i, _ in secili[:-1]]           # kelimeden sonra duraklama beklenir mi
    capalar = _capalar(hece, durak, sessiz, bas, son)    # kelime j'nin bitişi → (sessizlik başı, sessizlik sonu)
    # çapalar arasındaki dilimlerde heceye göre paylaştır
    sonuc, i0, t0 = [], 0, bas
    for j in sorted(capalar) + [len(hece) - 1]:
        t1 = capalar[j][0] if j in capalar else son
        dilim = hece[i0:j + 1]; tp = sum(dilim); t = t0
        for m, h in enumerate(dilim):
            d = (t1 - t0) * h / tp
            sonuc.append(dict(t=round(t, 3), d=round(d, 3), w=secili[i0 + m][1])); t += d
        if j in capalar:
            t0 = capalar[j][1]
        i0 = j + 1
    return sonuc


# ------------------------------------------------------------------ Whisper ile hizalama (tam metin seslendirmesi)
# Çok dilli faster-whisper modeli sesi kelime zamanlarıyla yazıya döker; tanınan kelimeler senaryonun kelimelerine
# sıra korunarak eşlenir (difflib). Eşlenemeyen kelimeler (sayılar, özel adlar) komşu çapalar arasında heceye göre
# yerleştirilir. Eşleşme oranı düşükse hece yöntemine (kelime_zamanlari) düşülür.
_MODEL = None


def _tr(s):
    return s.replace("İ", "i").replace("I", "ı").lower().replace("â", "a").replace("î", "i").replace("û", "u")


def _norm(w):
    return re.sub(r"[^\wçğıöşü]", "", _tr(w))


def _model():
    global _MODEL
    if _MODEL is None:
        import os
        from faster_whisper import WhisperModel
        import ayarlar as A
        # GPU (cuda) yalnızca ayarla açılır: cuDNN/cuBLAS eksikse Windows'ta süreç uyarısız çökebilir
        if A.HIZALAMA_CIHAZ == "cuda":
            _MODEL = WhisperModel(A.HIZALAMA_MODELI, device="cuda", compute_type="int8_float16")
        else:
            _MODEL = WhisperModel(A.HIZALAMA_MODELI, device="cpu", compute_type="int8", cpu_threads=os.cpu_count() or 4)
    return _MODEL


def _pcm(yol):
    import numpy as np
    ham = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", str(yol), "-f", "f32le", "-ac", "1", "-ar", "16000", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(ham, np.float32)


def whisper_kelimeleri(yol, ipucu_metin="", dil="tr"):
    """[(kelime, başlangıç, bitiş)] — sesin tamamı; dil: projenin dili ("tr" | "de")."""
    parcalar, _ = _model().transcribe(_pcm(yol), language=dil, word_timestamps=True, beam_size=5,
                                      condition_on_previous_text=True, vad_filter=False,
                                      initial_prompt=ipucu_metin[:400] or None)
    return [(w.word.strip(), w.start, w.end) for p in parcalar for w in (p.words or []) if w.word.strip()]


def metne_esle(metin_kelimeleri, tanınan, bas, son, dil="tr", capa_listesi=False):
    """Senaryo kelimelerine (ham, noktalamalı) zaman ver. Dönüş: ([{t, d, w}], eşleşme oranı) — capa_listesi=True ise
    üçüncü öğe: her kelime Whisper'dan mı (True) yoksa heceyle mi dolduruldu."""
    import difflib
    a = [_norm(k) for k in metin_kelimeleri]
    b = [_norm(w) for w, _, _ in tanınan]
    zaman = [None] * len(a)
    for blok in difflib.SequenceMatcher(None, a, b, autojunk=False).get_matching_blocks():
        for k in range(blok.size):
            _, t0, t1 = tanınan[blok.b + k]
            zaman[blok.a + k] = (t0, t1)
    # Whisper bazen uzun seste bir bölgenin zamanlarını çökertir (art arda kelimeler aynı anda, ~0 süre):
    # bu kelimeler ve geriye giden zamanlar çapa sayılmaz
    for i in range(len(zaman)):
        if zaman[i] is None:
            continue
        ayni = any(0 <= k < len(zaman) and k != i and zaman[k] is not None and abs(zaman[k][0] - zaman[i][0]) < 0.02
                   for k in (i - 1, i + 1))
        if ayni and zaman[i][1] - zaman[i][0] < 0.05:
            zaman[i] = None
    # çöken bölgenin sınırındaki kelime bütün boşluğa yayılır (2026-11-03, Video 5 başı: "few" 6,7 sn sürdü, başlangıcı
    # 8 sn erken): 1,5 sn'den uzun "kelime" çapa sayılmaz; komşu bölge kendi sesinde yeniden hizalanır
    for i in range(len(zaman)):
        if zaman[i] is not None and zaman[i][1] - zaman[i][0] > 1.5:
            zaman[i] = None
    son_t = -1.0
    for i in range(len(zaman)):
        if zaman[i] is not None:
            if zaman[i][0] < son_t:
                zaman[i] = None
            else:
                son_t = zaman[i][0]
    # çökmeden kaçan tek tük çapalar (2026-10-29: tam sesin ilk 20 sn'si 0,1 sn'ye sıkıştı): art arda 6 çapa insanın
    # konuşamayacağı hızdaysa (saniyede 10 kelimeden fazla) hepsi düşer
    capa = [i for i, z in enumerate(zaman) if z is not None]
    dusur = set()
    for k in range(len(capa) - 5):
        i, j = capa[k], capa[k + 5]
        if zaman[j][0] - zaman[i][0] < 0.1 * (j - i):
            dusur.update(capa[k:k + 6])
    for i in dusur:
        zaman[i] = None
    oran = sum(z is not None for z in zaman) / max(1, len(a))
    capali = [z is not None for z in zaman]
    # eşlenmeyen dizileri komşu çapalar arasında heceye göre doldur
    i = 0
    while i < len(a):
        if zaman[i] is not None:
            i += 1; continue
        j = i
        while j < len(a) and zaman[j] is None:
            j += 1
        sol = zaman[i - 1][1] if i > 0 else bas
        sag = zaman[j][0] if j < len(a) else son
        hece = [_hece(metin_kelimeleri[k], dil) for k in range(i, j)]
        t = sol
        for k, h in zip(range(i, j), hece):
            d = max(0.0, sag - sol) * h / sum(hece)
            zaman[k] = (t, t + d); t += d
        i = j
    kelimeler = [dict(t=round(z[0], 3), d=round(max(0.02, z[1] - z[0]), 3), w=k.strip(NOKTALAMA))
                 for k, z in zip(metin_kelimeleri, zaman)]
    return (kelimeler, oran, capali) if capa_listesi else (kelimeler, oran)


HIZALAMA_SURUM = 5      # tam ses önbelleği (ses/tam_NN.json) bundan eskiyse ses yeniden üretilmeden yalnız yeniden hizalanır


def _bolge_hizala(yol, ham, kelimeler, capali, dil, en_az=12):
    """Çapasız kalan uzun bölgeleri (Whisper o bölgeyi çökertmiş) sesin yalnız o parçasında yeniden hizalar."""
    i = 0
    while i < len(ham):
        if capali[i]:
            i += 1; continue
        j = i
        while j < len(ham) and not capali[j]:
            j += 1
        if j - i >= en_az:
            bas = max(0.0, (kelimeler[i - 1]["t"] + kelimeler[i - 1]["d"]) if i > 0 else 0.0)
            son = kelimeler[j]["t"] if j < len(ham) else kelimeler[-1]["t"] + kelimeler[-1]["d"] + 1.0
            if son - bas < 0.3 * (j - i):
                # bölgeye kelimelerini söyleyecek kadar zaman düşmüyor (önceki çapanın süresi boşluğa taşmış ya da
                # bölge atlanmış cümle): yeniden hizalama anlamsız; ffmpeg -to < -ss hatası tüm grubu hece yöntemine
                # düşürüyordu (2026-11-10, V9 tam_01)
                i = j
                continue
            try:
                yeni, oran = _parca_hizala(yol, ham[i:j], bas, son, dil)
            except Exception as e:                       # tek bölgenin hatası grubun tüm hizalamasını götürmesin
                print(f"  hizalama: {bas:.1f}–{son:.1f} sn bölgesi yeniden hizalanamadı ({str(e)[:60]})", flush=True)
                i = j
                continue
            if oran >= 0.6 and not supheli_mi(yeni, dil=dil):
                for k, w in zip(range(i, j), yeni):
                    kelimeler[k] = dict(w, t=round(w["t"] + bas, 3))
                    capali[k] = True                          # bölge artık Whisper'dan (atlanan cümle sayılmaz)
                print(f"  hizalama: {j - i} kelimelik çökmüş bölge ({bas:.1f}–{son:.1f} sn) yeniden hizalandı", flush=True)
        i = j
    return kelimeler


def _parca_hizala(yol, kelimeler_ham, bas, son, dil):
    """Sesin [bas, son] parçasını Whisper'la kelimelere eşler. Dönüş: (kelimeler, eşleşme oranı) — parça başına göre."""
    with tempfile.TemporaryDirectory() as td:
        parca = Path(td) / "p.wav"
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", str(yol), "-ss", f"{bas:.3f}", "-to", f"{son:.3f}",
                        "-ac", "1", "-ar", "16000", str(parca)], check=True)
        tanınan = whisper_kelimeleri(parca, " ".join(kelimeler_ham), dil)
        yeni, oran = metne_esle(kelimeler_ham, tanınan, 0.0, son - bas, dil)
        if oran < 0.6 or supheli_mi(yeni, dil=dil):
            # ipucu metni parçanın tamamını kapsayınca Whisper onu "söylenmiş" sayıp atlıyor (2026-11-10, V8
            # tam_01 başı: 85 kelime çapasız kaldı, eşleşme ipuculu %46 / ipucusuz %98) → ipucusuz bir kez daha
            tanınan = whisper_kelimeleri(parca, "", dil)
            yeni, oran = metne_esle(kelimeler_ham, tanınan, 0.0, son - bas, dil)
    return yeni, oran


def tam_hizala(yol, metin, en_az_oran=0.6, dil="tr", ayrinti=False):
    """Uzun bir sesin kelime zamanları. Dönüş: (kelimeler [{t, d, w}] — noktalamasız boş kelimeler hariç, yöntem, oran);
    ayrinti=True ise dördüncü öğe: sesten atlanmış görünen bölgeler (atlanan_bolgeler)."""
    ham = [k for k in metin.split() if k.strip(NOKTALAMA)]
    try:
        tanınan = whisper_kelimeleri(yol, metin, dil)
        sure = len(_pcm(yol)) / 16000
        kelimeler, oran, capali = metne_esle(ham, tanınan, 0.0, sure, dil, capa_listesi=True)
        if oran < en_az_oran:
            # kısa seste ipucu metni sesin tamamını kapsar; Whisper onu "söylenmiş" sayıp çöker (2026-11-05, Video 6
            # CTA grubu, 30 sn: eşleşme %16, ipucusuz %100) → ipucusuz bir kez daha
            tanınan = whisper_kelimeleri(yol, "", dil)
            kelimeler, oran, capali = metne_esle(ham, tanınan, 0.0, sure, dil, capa_listesi=True)
        if oran >= en_az_oran:
            kelimeler = _bolge_hizala(yol, ham, kelimeler, capali, dil)
            sonuc = (kelimeler, "whisper", oran)
            return sonuc + (atlanan_bolgeler(kelimeler, capali, dil),) if ayrinti else sonuc
    except Exception as e:                                     # model yok / çözülemedi → hece yöntemi
        print(f"  ! Whisper hizalaması yapılamadı ({str(e)[:80]}); hece yöntemi kullanılıyor", flush=True)
        oran = 0.0
    sonuc = (kelime_zamanlari(yol, metin, dil), "hece", oran)
    return sonuc + ([],) if ayrinti else sonuc


def atlanan_bolgeler(kelimeler, capali, dil="en", en_az=4, oran_esik=0.55):
    """Seslendirmede atlanmış görünen metin bölgeleri. Whisper'ın hiç duymadığı (çapasız) en az `en_az` kelimelik dizi,
    iki komşu çapa arasındaki boşluğa sığamıyorsa söylenmemiştir: hece dolgusu onu cümle arası duraklamaya sıkıştırır.
    Ölçüt hece temellidir ve sesin kendi konuşma hızından ölçülür (çapalı kelimelerin hece başına süresinin medyanı):
    boşluk < oran_esik × hece sayısı × hız ise atlanmış. Yanlış duyulan ama söylenen kelimeler kendi hecelerine yetecek
    süreyi alır (oran ≈ 1). Kelime başına sabit eşik işe yaramadı: Whisper önceki kelimenin bitişini duraklamaya uzatıyor
    (2026-11-01 denemesi: 6 kelimelik sahte cümle 0,62 sn'lik boşlukta kelime başına 0,10 sn göründü).
    GenAIPro uzun metinde ara sıra bir cümle atlıyor (kullanıcı notu 2026-11-01).
    Dönüş: [(ilk kelime sırası, son+1, "metin parçası")]."""
    import statistics
    hizlar = [w["d"] / _hece(w["w"], dil) for w, c in zip(kelimeler, capali) if c and w["d"] > 0.03]
    if len(hizlar) < 5:
        return []
    hiz = statistics.median(hizlar)                       # hece başına sn (bu sesin konuşma hızı)
    bolgeler, i = [], 0
    while i < len(kelimeler):
        if capali[i]:
            i += 1; continue
        j = i
        while j < len(kelimeler) and not capali[j]:
            j += 1
        n = j - i
        sol = kelimeler[i - 1]["t"] + kelimeler[i - 1]["d"] if i > 0 else 0.0
        sag = kelimeler[j]["t"] if j < len(kelimeler) else kelimeler[-1]["t"] + kelimeler[-1]["d"]
        if i > 0 and j < len(kelimeler):                 # önceki çapanın süresi duraklamaya taşmış olabilir: çapanın
            sol = kelimeler[i - 1]["t"] + min(kelimeler[i - 1]["d"], 1.5 * hiz * _hece(kelimeler[i - 1]["w"], dil))
        hece = sum(_hece(w["w"], dil) for w in kelimeler[i:j])
        if n >= en_az and (sag - sol) < oran_esik * hece * hiz:
            bolgeler.append((i, j, " ".join(w["w"] for w in kelimeler[i:j])))
        i = j
    return bolgeler


def belirtec_zamanlari(parcalar, kelimeler, sure, dil="tr"):
    """Senaryo belirteçlerine (metin.split(), noktalamalı) başlangıç zamanı ver; metin hep senaryodan kalır,
    zaman kelimeler listesinden (Whisper/Edge/ElevenLabs/hece) gelir. Sayılar farklı bölünse ya da tek başına
    noktalama ("—") olsa da kelime kelime eşlenir; eşlenemeyen belirteç komşuları arasında heceye göre yerleşir."""
    import difflib
    a = [_norm(p) for p in parcalar]
    b = [_norm(w["w"]) for w in kelimeler]
    t = [None] * len(parcalar)
    for blok in difflib.SequenceMatcher(None, a, b, autojunk=False).get_matching_blocks():
        for k in range(blok.size):
            t[blok.a + k] = kelimeler[blok.b + k]["t"]
    i = 0
    while i < len(t):
        if t[i] is not None:
            i += 1; continue
        j = i
        while j < len(t) and t[j] is None:
            j += 1
        sol = t[i - 1] if i > 0 else 0.0
        sag = t[j] if j < len(t) else sure
        hece = [_hece(parcalar[k], dil) if a[k] else 0.0 for k in range(i, j)]   # yalnız noktalama: süre almaz
        top = sum(hece) or 1.0; acc = 0.0
        for k, h in zip(range(i, j), hece):
            t[k] = sol + (sag - sol) * acc / top
            acc += h
        i = j
    return t


def supheli_mi(kelimeler, en_hizli=11.0, dil="tr"):
    """Zamanlar güvenilmez mi: art arda aynı anda başlayan kelimeler ya da insan için imkânsız hız
    (5 kelimelik pencerede saniyede en_hizli heceden fazla)."""
    if any(abs(a["t"] - b["t"]) < 0.02 for a, b in zip(kelimeler, kelimeler[1:])):
        return True
    for i in range(len(kelimeler) - 5):
        sure = kelimeler[i + 5]["t"] - kelimeler[i]["t"]
        if sure <= 0 or sum(_hece(w["w"], dil) for w in kelimeler[i:i + 5]) / sure > en_hizli:
            return True
    return False


def yazim_uygula(metin, yazim):
    """Seslendirme için fonetik yazılmış adları okunan metinde doğru yazımla değiştirir (senaryo.json → "yazim":
    {"Keh-deev": "Khedive", "duh Leh-seps": "de Lesseps"}): altyazı ve dışa aktarılan m<n>.txt için. Ses ve hizalama
    özgün (fonetik) metinle yapılır; anahtar ile değer aynı sayıda kelimedir (senaryo.dogrula)."""
    for eski, yeni in (yazim or {}).items():
        metin = re.sub(rf"(?<!\w){re.escape(eski)}(?!\w)", yeni, metin)
    return metin
