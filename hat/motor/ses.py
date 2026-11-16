# Ses: anlatım + müzik (dosyadan ya da sentez yatak; high-pass, konuşma altında ducking, bölüm geçişinde sessizlik) +
# geçiş gümbürtüsü + kart sesi; videoyla birleştirme ve altyazı.
import hashlib, json, subprocess, tempfile
from pathlib import Path

import numpy as np

import ayarlar as A
import hizalama
from motor.zaman import ipucu_zamani

SR = 44100


def _coz(yol):
    return np.frombuffer(subprocess.check_output(["ffmpeg", "-loglevel", "error", "-i", str(yol), "-f", "f32le",
                                                  "-ac", "1", "-ar", str(SR), "-"]), np.float32)


def kayan_ortalama(x, L):
    """np.convolve(x, np.ones(L) / L, "same") ile aynı sonuç, ama kümülatif toplamla O(n): 33 dk seste doğrudan
    evrişim (8.820 örneklik pencere) dakikalar sürüyordu."""
    n, off = len(x), (L - 1) // 2
    c = np.concatenate([[0.0], np.cumsum(x, dtype=np.float64)])
    i = np.arange(n)
    return ((c[np.minimum(i + off, n - 1) + 1] - c[np.maximum(i + off - L + 1, 0)]) / L).astype(np.float32)


def _drone(n):
    """Sentez yatak (müzik dosyası yoksa): orta registerde yumuşak re minör akor (2026-10-30; önce 73 Hz'den başlayan
    uğultulu drone — duraklamalarda enerjinin %40'ı 90 Hz altındaydı)."""
    t = np.arange(n) / SR
    o = np.zeros((n, 2), np.float32)
    for f, a in [(146.83, .42), (220.0, .34), (293.66, .24), (349.23, .16), (440.0, .08)]:
        lfo = 0.6 + 0.4 * np.sin(2 * np.pi * (0.03 + f / 9000) * t + f)
        o[:, 0] += a * lfo * np.sin(2 * np.pi * f * 0.998 * t)
        o[:, 1] += a * lfo * np.sin(2 * np.pi * f * 1.002 * t + 0.5)
    ruzgar = kayan_ortalama(np.random.default_rng(0).standard_normal(n), 60)
    o += (ruzgar * 0.5 * (0.5 + 0.5 * np.sin(2 * np.pi * 0.02 * t)))[:, None]
    return o / np.abs(o).max()


def _suz(x, af):
    """Stereo float32 sinyali ffmpeg süzgecinden geçirir (geçici dosya: 30 dk stereo boruya sığmıyor)."""
    with tempfile.TemporaryDirectory() as g:
        a, b = Path(g) / "a.f32", Path(g) / "b.f32"
        x.astype(np.float32).tofile(a)
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", str(a),
                        "-af", af, "-f", "f32le", "-ar", str(SR), "-ac", "2", str(b)], check=True)
        return np.fromfile(b, np.float32).reshape(-1, 2)


def _muzik_dosyasi(p):
    """Projenin müzik dosyaları (proje.json → muzik) ya da ayarlardakiler: tek yol ya da sıralı liste; bulunanların
    listesi (boşsa sentez yatak)."""
    yol = p.d.get("muzik") or A.MUZIK_DOSYASI
    yollar = yol if isinstance(yol, (list, tuple)) else [yol] if yol else []
    return [Path(y) for y in yollar if Path(y).exists()]


def _uclari_kirp(x, esik=25):
    """Parçanın başındaki ve sonundaki, medyanın `esik` dB altındaki solmayı kırpar (0,1 sn bloklarla)."""
    b = SR // 10
    k = len(x) // b
    if k < 20:
        return x
    db = 20 * np.log10(np.sqrt((x[:k * b].reshape(k, b, 2) ** 2).mean(axis=(1, 2))) + 1e-9)
    ses = np.where(db > np.median(db) - esik)[0]
    return x[ses[0] * b:(ses[-1] + 1) * b] if len(ses) else x


def _muzik(p, n):
    """n örneklik stereo müzik: dosya(lar) varsa sırayla, liste bitince baştan (her eklemde 3 sn çapraz geçiş), yoksa
    sentez; high-pass uygulanmış."""
    dosyalar = _muzik_dosyasi(p)
    hp = f"highpass=f={A.MUZIK_HIGHPASS}:poles=2"
    if not dosyalar:
        x = _suz(_drone(n), hp)[:n]
        return np.pad(x, ((0, n - len(x)), (0, 0)))
    # yavaş düzey dengeleme (dynaudnorm, en çok 12 dB): yatak parçanın sessiz bölgelerinde çukura düşmesin
    # (2026-11-04 ölçümü: Cryptic Sorrow p10 medyanın 12 dB altı); baştaki/sondaki solma kırpılır (döngüde boşluk olmasın)
    parcalar = [_uclari_kirp(np.frombuffer(subprocess.check_output(
        ["ffmpeg", "-loglevel", "error", "-i", str(d), "-af", f"{hp},dynaudnorm=f=1500:g=31:m=4:p=0.5", "-f", "f32le",
         "-ac", "2", "-ar", str(SR), "-"]), np.float32).reshape(-1, 2)) for d in dosyalar]
    hedef = np.mean([np.sqrt((x ** 2).mean()) for x in parcalar])       # parçalar aynı ortalama düzeye
    parcalar = [x * (hedef / (np.sqrt((x ** 2).mean()) + 1e-9)) for x in parcalar]
    xf = min(3 * SR, min(len(x) for x in parcalar) // 4)
    giris = np.linspace(0, 1, xf, dtype=np.float32)[:, None]
    tek = parcalar[0].copy()
    for x in parcalar[1:]:                                # liste tek parçaya çapraz geçişle birleşir
        tek[-xf:] = tek[-xf:] * giris[::-1] + x[:xf] * giris
        tek = np.concatenate([tek, x[xf:]])
    ilk = tek.copy(); ilk[-xf:] *= giris[::-1]            # her tekrarın sonu söner, sonrakilerin başı açılır
    tekrar = ilk.copy(); tekrar[:xf] *= giris
    out = np.zeros((n, 2), np.float32)
    i, parca = 0, ilk
    while i < n:
        j = min(n, i + len(parca))
        out[i:j] += parca[:j - i]
        i, parca = (j - xf if j < n else n), tekrar
    return out


def _duck_kazanci(anlatim):
    """Konuşma altında müziği kısan kazanç (örnek başına): 10 ms bloklarda konuşma tespiti, kelime arası kısa boşluklarda
    pompalamasın diye 0,3 sn tutma; hızlı kısma (MUZIK_ATAK), yavaş geri gelme (MUZIK_BIRAKMA)."""
    blok = SR // 100
    k = len(anlatim) // blok
    e = np.sqrt((anlatim[:k * blok].reshape(k, blok) ** 2).mean(1)) + 1e-9
    edb = 20 * np.log10(e)
    konus = edb > np.percentile(edb[edb > -90], 90) - 30
    konus = np.convolve(konus.astype(np.float32), np.ones(30), "same") > 0
    hedef = np.where(konus, 10 ** (-A.MUZIK_DUCK / 20), 1.0)
    g = np.empty(k, np.float32)
    a_at, a_bir = 1 - np.exp(-0.01 / A.MUZIK_ATAK), 1 - np.exp(-0.01 / A.MUZIK_BIRAKMA)
    x = 1.0
    for i in range(k):
        x += (hedef[i] - x) * (a_at if hedef[i] < x else a_bir)
        g[i] = x
    son = g[-1] if k else 1.0
    return np.concatenate([np.repeat(g, blok), np.full(len(anlatim) - k * blok, son, np.float32)]), konus


def _sessizlik(ogeler, n):
    """Dramatik sessizlik: bölüm geçişinde (flas) müzik 1 sn önceden söner, geçişten 1,2 sn sonra 1,8 sn'de geri gelir;
    `"muzik_sus": true` sahnede tüm sahne boyunca sessiz (0,6 sn solmalarla)."""
    t = np.arange(n) / SR
    g = np.ones(n, np.float32)
    for o in ogeler:
        b, sh = o["bas"], o["sahne"]
        if sh.get("flas"):
            g = np.minimum(g, np.interp(t, [b - 1.0, b - 0.4, b + 1.2, b + 3.0], [1, 0, 0, 1]).astype(np.float32))
        if sh.get("muzik_sus"):
            e = b + o["sure"]
            g = np.minimum(g, np.interp(t, [b - 0.6, b, e, e + 0.6], [1, 0, 0, 1]).astype(np.float32))
    return g


def _gumbur(sure=2.8):
    t = np.arange(int(sure * SR)) / SR
    f = 38 + 40 * np.exp(-t * 3)
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 1.6)
    g = np.convolve(np.random.default_rng(1).standard_normal(len(t)), np.ones(60) / 60, "same") * np.exp(-t * 7) * 2.5
    return (s + g).astype(np.float32)


def _tik():
    t = np.arange(int(0.09 * SR)) / SR
    g = np.random.default_rng(2).standard_normal(len(t)); g = g - np.convolve(g, np.ones(8) / 8, "same")
    return (g * np.exp(-t * 60) * 0.5 + np.sin(2 * np.pi * 120 * t) * np.exp(-t * 40) * 0.4).astype(np.float32)


def _ekle(buf, sig, an, kazanc):
    i = int(an * SR)
    if 0 <= i < len(buf):
        j = min(len(buf), i + len(sig)); buf[i:j] += sig[:j - i] * kazanc


def efekt_anlari(ogeler):
    gum, tik = [], []
    for o in ogeler:
        sh, b = o["sahne"], o["bas"]
        if sh.get("flas"):
            gum.append(b)
        if sh["tip"] == "kartlar":
            anlar = [ipucu_zamani(o, m.get("ipucu"), 0.3 + i * 0.9) - 0.15 for i, m in enumerate(sh["medya"])]
            anlar[:1] = [min(anlar[0], 0.45)] if anlar else []        # ilk kart sahne başında düşer (sahneler.kartlar)
            tik += [b + a + 0.4 for a in anlar]
        elif sh["tip"] == "rakam":
            tik += [b + 0.55 + 0.45 * i for i in range(len(sh.get("medya", [])))]
        elif sh["tip"] == "kisi":
            tik.append(b + 0.6)
    return gum, tik


def ses_normalize_filtresi(ham, pay=None):
    """İki geçişli EBU R128 normalizasyonu: önce ölç, sonra doğrusal (linear) uygula. Hedef ayarlar.SES_LUFS
    tümleşik ses yüksekliği ve SES_TRUE_PEAK gerçek tepe; tek geçişli loudnorm hedefi birkaç dB kaçırabilir.
    pay: AAC kodlamasının tepeyi yükseltmesine karşı loudnorm tepe hedefinden düşülen dB."""
    import re
    pay = A.SES_KODLAMA_PAYI if pay is None else pay
    hedef = f"I={A.SES_LUFS}:TP={A.SES_TRUE_PEAK - pay:.1f}:LRA={A.SES_LRA}"
    cikti = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", str(ham),
                            "-af", f"loudnorm={hedef}:print_format=json", "-f", "null", "-"],
                           capture_output=True, text=True, encoding="utf-8", errors="replace").stderr
    try:
        o = json.loads(re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", cikti).group(0))
        return (f"loudnorm={hedef}:measured_I={o['input_i']}:measured_TP={o['input_tp']}:measured_LRA={o['input_lra']}"
                f":measured_thresh={o['input_thresh']}:offset={o['target_offset']}:linear=true")
    except (AttributeError, KeyError, ValueError):
        return f"loudnorm={hedef}"                      # ölçüm okunamazsa tek geçiş


def miksle(p, ogeler, toplam, video, cikis, video_sure=None):
    sesi_bas(video, ses_hazirla(p, ogeler, toplam, video_sure or toplam), cikis)


def ses_hazirla(p, ogeler, toplam, video_sure, deneme=3):
    """Miks + normalize + AAC kodlaması (hazir/ses.m4a); görüntüden bağımsızdır: render'da kare çizimiyle paralel
    çalışır (uretim.uret), sonda yalnızca kopyalanarak videoya eklenir. Ses videonun süresinde kesilir (-shortest gibi).
    AAC'nin tepeyi yükseltmesi sinyale göre 0,4–1 dB değişir: kodlamadan sonra gerçek tepe ölçülür, hedefi aşıyorsa pay
    artırılıp yeniden kodlanır. Döner: dict(aac, tepe)."""
    aac, kayit = p.yol("hazir", "ses.m4a"), p.yol("hazir", "ses_iz.json")
    iz = _ses_izi(p, ogeler, toplam, video_sure)
    if aac.exists() and kayit.exists():                 # girdiler aynıysa önceki ses kullanılır (küçük görüntü düzeltmeleri)
        k = json.loads(kayit.read_text("utf-8"))
        if k.get("iz") == iz:
            return dict(aac=aac, tepe=k.get("tepe"))
    ham, pay = _miks_yaz(p, ogeler, toplam), A.SES_KODLAMA_PAYI
    for _ in range(deneme):
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", str(ham),
                        "-af", ses_normalize_filtresi(ham, pay), "-c:a", A.SES_KODEK, "-b:a", A.SES_BITHIZI,
                        "-ar", str(A.SES_ORNEKLEME), "-t", f"{video_sure:.3f}", str(aac)], check=True)
        tp = gercek_tepe(aac)
        if tp is None or tp <= A.SES_TRUE_PEAK:
            break
        pay += tp - A.SES_TRUE_PEAK + 0.2
    kayit.write_text(json.dumps(dict(iz=iz, tepe=tp)), "utf-8")
    return dict(aac=aac, tepe=tp)


def _ses_izi(p, ogeler, toplam, video_sure):
    """Sesi belirleyen her şey: sahne ses dosyaları ve başlangıçları, efekt anları, süre, ses ayarları, bu modülün kodu."""
    from pathlib import Path
    dosyalar = []
    for o in ogeler:
        if o.get("ses_bas") is not None:
            st = p.yol("ses", f"{o['sahne']['id']}.mp3").stat()
            dosyalar.append([o["sahne"]["id"], round(o["ses_bas"], 5), st.st_size, int(st.st_mtime)])
    muzik = _muzik_dosyasi(p)
    sus = [[o["sahne"]["id"], round(o["bas"], 3), round(o["sure"], 3)] for o in ogeler
           if o["sahne"].get("flas") or o["sahne"].get("muzik_sus")]
    veri = [dosyalar, round(toplam, 5), round(video_sure, 5), efekt_anlari(ogeler), A.SES_LUFS, A.SES_TRUE_PEAK,
            A.SES_KODLAMA_PAYI, A.SES_LRA, A.SES_KODEK, A.SES_BITHIZI, A.SES_ORNEKLEME,
            [[str(m), m.stat().st_size, int(m.stat().st_mtime)] for m in muzik], sus,
            A.MUZIK_ACIK, A.SES_EFEKT_ACIK, A.MUZIK_HIGHPASS, A.MUZIK_DUZEY, A.MUZIK_DUCK, A.MUZIK_ATAK, A.MUZIK_BIRAKMA,
            hashlib.sha1(Path(__file__).read_bytes()).hexdigest()]
    return hashlib.sha1(json.dumps(veri, default=str).encode()).hexdigest()


def _miks_yaz(p, ogeler, toplam):
    n = int(toplam * SR) + SR
    anlatim = np.zeros(n, np.float32)
    for o in ogeler:
        if o.get("ses_bas") is not None:
            _ekle(anlatim, _coz(p.yol("ses", f"{o['sahne']['id']}.mp3")), o["ses_bas"], 1.0)
    idx = np.arange(n)
    sol = np.minimum(np.clip(idx / SR, 0, 1), np.clip((toplam * SR - idx) / (SR * 2.5), 0, 1))
    if not A.MUZIK_ACIK:                                # yalnız anlatım (kullanıcı kararı 2026-10-30): müzik ve efekt yok
        mix = np.repeat((anlatim * sol)[:, None], 2, axis=1)
        mix /= max(1.0, np.abs(mix).max() / 0.95)
        ham = p.yol("hazir", "mix.f32"); ham.write_bytes(mix.astype(np.float32).tobytes())
        return ham
    duck, konus = _duck_kazanci(anlatim)
    muzik = _muzik(p, n)
    # düzey: konuşma yokken müzik, anlatımın konuşma bloklarındaki RMS'ine göre MUZIK_DUZEY dB
    blok = SR // 100
    k = len(konus)
    kb = anlatim[:k * blok].reshape(k, blok)[konus]
    konusma_rms = float(np.sqrt((kb ** 2).mean())) if len(kb) else 0.1
    muzik_rms = float(np.sqrt((muzik ** 2).mean())) + 1e-9
    muzik *= (konusma_rms * 10 ** (A.MUZIK_DUZEY / 20) / muzik_rms * duck * _sessizlik(ogeler, n))[:, None]
    fx = np.zeros(n, np.float32)
    gum, tik = efekt_anlari(ogeler) if A.SES_EFEKT_ACIK else ([], [])
    for g in gum:
        _ekle(fx, _gumbur(), g, 0.5)
    for k in tik:
        _ekle(fx, _tik(), k, 0.35)
    mix = (muzik + (anlatim + fx)[:, None]) * sol[:, None]
    mix /= max(1.0, np.abs(mix).max() / 0.95)
    ham = p.yol("hazir", "mix.f32"); ham.write_bytes(mix.astype(np.float32).tobytes())
    return ham


def gercek_tepe(dosya):
    """Dosyadaki sesin gerçek tepesi (dBTP, ffmpeg ebur128)."""
    import re
    e = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(dosya), "-map", "0:a", "-af", "ebur128=peak=true",
                        "-f", "null", "-"], capture_output=True, text=True, encoding="utf-8", errors="replace").stderr
    m = re.search(r"Peak:\s+(-?[\d.]+) dBFS", e[e.rfind("Summary:"):])
    return float(m.group(1)) if m else None


def sesi_bas(video, hazir, cikis):
    """Hazır AAC sesi (ses_hazirla) videoya ekler: iki akış da kopyalanır, yeniden kodlama yok."""
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", str(video), "-i", str(hazir["aac"]), "-map", "0:v",
                    "-map", "1:a", "-c", "copy", "-shortest", "-movflags", "+faststart", str(cikis)], check=True)
    return hazir["tepe"]


def altyazi(ogeler, yol, dil="tr", yazim=None):
    def ts(x):
        ms = int(round(x * 1000))
        return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"
    satirlar = []
    for o in ogeler:
        if o.get("ses_bas") is None:
            continue
        # metin her zaman senaryodan; Whisper/sağlayıcı yalnızca zaman verir (kelime kelime eşlenir). Zaman fonetik
        # özgün metinle bulunur, ekrana senaryonun "yazim" eşlemesiyle doğru yazım çıkar (Keh-deev → Khedive)
        parca = o["sahne"]["metin"].split()
        kel = [dict(t=x) for x in hizalama.belirtec_zamanlari(parca, o["kelimeler"], o["ses_sure"], dil)]
        yazili = hizalama.yazim_uygula(o["sahne"]["metin"], yazim).split()
        parca = yazili if len(yazili) == len(parca) else parca
        grup, bas = [], None
        for k, (tok, w) in enumerate(zip(parca, kel)):
            bas = o["ses_bas"] + w["t"] if bas is None else bas
            grup.append(tok)
            son = k == len(parca) - 1
            # satır ~38 karakterde bölünür; cümlenin son kelimesi tek başına alt satıra düşecekse (ekranda yarım
            # saniye kalan "yetim" satır) ya bu satıra alınır (en fazla 48 karakter) ya da satır bir kelime önce bölünür
            yetim = not son and parca[k + 1][-1] in ".?!:;"
            if son or tok[-1] in ".?!:":
                bol = True
            elif len(" ".join(grup)) > 38:
                if yetim and len(" ".join(grup + [parca[k + 1]])) <= 48:
                    bol = False
                elif yetim and len(grup) >= 3:          # son kelimeyi alt satıra taşı: alt satır iki kelime olur
                    satirlar.append((bas, o["ses_bas"] + w["t"], " ".join(grup[:-1])))
                    grup, bas = [tok], o["ses_bas"] + w["t"]
                    bol = False
                else:
                    bol = True
            else:
                bol = False
            if bol:
                bit = o["ses_bas"] + (kel[k + 1]["t"] if not son else o["ses_sure"])
                satirlar.append((bas, bit, " ".join(grup))); grup, bas = [], None
    yol.write_text("\n".join(f"{i + 1}\n{ts(a)} --> {ts(b)}\n{s}\n" for i, (a, b, s) in enumerate(satirlar)), "utf-8")
