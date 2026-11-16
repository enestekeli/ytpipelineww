# Seslendirme sağlayıcıları. Hangisinin kullanılacağı ayarlar.SES_SAGLAYICI'dan gelir.
# Her sağlayıcı (mp3 baytları, kelime zamanlamaları [{t, d, w}]) döndürür; kelime zamanları kart/plan ipuçları
# ve altyazı için kullanılır.
import asyncio, base64, os

import ayarlar as A

DIL = A.VIDEO_DIL          # seslendirilen projenin dili; senaryo aşaması dil_ayarla() ile belirler


def dil_ayarla(dil):
    global DIL
    DIL = dil


# ------------------------------------------------------------------ kanal geneli telaffuz sözlüğü (2026-11-17)
# Kök klasörde `telaffuz.json`: {"en": {"Khedive": "keh-DEEV", "Mannerheim": "MAN-er-hime"}, "de": {…}}. Seslendirmeye
# giden metne uygulanır (tam metin yolu: Chatterbox / GenAIPro / ai33); senaryo, ekran yazıları, altyazı ve hizalama asıl
# yazımla kalır. Anahtar büyük/küçük harfe duyarlı, tam kelime eşleşir; iyelik ("Mannerheim's") de yakalanır.
# Okunuş TEK kelime olmalı (tire serbest, boşluk yok) — kelime sayısı değişmesin. Edge ve doğrudan ElevenLabs yolunda
# uygulanmaz (kelime zamanlarını sağlayıcı verir). Eski yol `senaryo.json → "yazim"` (videoya özel) çalışmaya devam eder.
TELAFFUZ_DOSYA = A.HAT.parent / "telaffuz.json"


def telaffuz_sozlugu(dil=None):
    try:
        import json
        d = json.loads(TELAFFUZ_DOSYA.read_text("utf-8")).get(dil or DIL) or {}
    except (OSError, ValueError):
        return {}
    return {k: v for k, v in d.items() if isinstance(v, str) and v.strip() and " " not in v.strip() and not k.startswith("_")}


def telaffuz_uygula(metin, dil=None):
    import re
    for k, v in sorted(telaffuz_sozlugu(dil).items(), key=lambda x: -len(x[0])):
        metin = re.sub(rf"(?<![\w-]){re.escape(k)}(?![\w-])", lambda _m, v=v.strip(): v, metin)
    return metin


def edge_sesi():
    """Seçili Edge sesi projenin diline uymuyorsa o dilin varsayılan sesi."""
    return A.SES if A.SES.lower().startswith(DIL + "-") else A.EDGE_SES_DIL.get(DIL, A.SES)


def kimlik():
    """Önbellek anahtarı: sağlayıcı ya da ses değişince sesler yeniden üretilir."""
    if A.SES_SAGLAYICI == "elevenlabs":
        return f"elevenlabs:{_eleven_ses()}:{A.ELEVEN_MODEL}:{A.ELEVEN_AYAR}"
    if A.SES_SAGLAYICI == "ai33":
        return f"ai33{'-tam' if A.AI33_TEK_ISTEK else ''}:{ai33_ses()}:{A.AI33_MODEL}:{A.AI33_HIZ}"
    if A.SES_SAGLAYICI == "genaipro":
        ayar = ",".join(f"{k}={v}" for k, v in sorted(A.GENAIPRO_AYAR.items()))
        return f"genaipro-tam:{genaipro_ses()}:{A.GENAIPRO_MODEL}:{ayar}"
    if A.SES_SAGLAYICI == "chatterbox":
        ayar = ",".join(f"{k}={v}" for k, v in sorted((A.CHATTERBOX_AYAR or {}).items()))
        return f"chatterbox-tam:{chatterbox_ses()}:{DIL}:{ayar}"
    return f"edge:{edge_sesi()}:{A.SES_HIZ}:{A.SES_PERDE}"


def paralel():
    """Aynı anda seslendirilen sahne sayısı. Her sahne tek istektir (cümlelere bölünmez; ton sahne içinde korunur).
    Edge eşzamanlı isteklerde daha sık boş döner; onu 2 ile sınırla."""
    if A.SES_SAGLAYICI == "edge":
        return min(A.TTS_PARALEL, 2)
    if A.SES_SAGLAYICI == "ai33":
        return A.AI33_PARALEL
    if A.SES_SAGLAYICI == "genaipro":
        return A.GENAIPRO_PARALEL
    if A.SES_SAGLAYICI == "chatterbox":
        return 1                                    # tek GPU
    return A.TTS_PARALEL


async def uret(metin):
    if A.SES_SAGLAYICI == "elevenlabs":
        return await asyncio.to_thread(_elevenlabs, metin)
    if A.SES_SAGLAYICI == "ai33":
        return await asyncio.to_thread(_ai33, metin)
    if A.SES_SAGLAYICI == "genaipro":
        return await asyncio.to_thread(_genaipro, metin)
    if A.SES_SAGLAYICI == "chatterbox":
        return await asyncio.to_thread(_chatterbox, metin)
    return await _edge(metin)


def tam_metin_mi():
    """Senaryonun tamamı tek istekte (sahne sınırından bölünmüş gruplar hâlinde) seslendirilir mi."""
    return (A.SES_SAGLAYICI == "ai33" and A.AI33_TEK_ISTEK) or A.SES_SAGLAYICI in ("genaipro", "chatterbox")


def tam_azami_karakter():
    if A.SES_SAGLAYICI == "chatterbox":
        return A.CHATTERBOX_AZAMI_KARAKTER
    return A.GENAIPRO_AZAMI_KARAKTER if A.SES_SAGLAYICI == "genaipro" else A.AI33_AZAMI_KARAKTER


def tam_ses_uret(metin):
    """Tam metin yolunun sağlayıcıya göre ses üreticisi: mp3 baytları. Telaffuz sözlüğü burada uygulanır; hizalama
    çağıranda asıl metinle yapılır."""
    metin = telaffuz_uygula(metin)
    if A.SES_SAGLAYICI == "chatterbox":
        return chatterbox_ses_uret(metin)
    return genaipro_ses_uret(metin) if A.SES_SAGLAYICI == "genaipro" else ai33_ses_uret(metin)


# ------------------------------------------------------------------ Microsoft Edge TTS (ücretsiz, anahtarsız)
async def _edge(metin):
    import edge_tts
    for deneme in range(25):            # servis zaman zaman boş yanıt döndürüyor; artan beklemeyle dene
        try:
            com = edge_tts.Communicate(metin, edge_sesi(), rate=A.SES_HIZ, pitch=A.SES_PERDE, boundary="WordBoundary")
            ses, kelimeler = bytearray(), []
            async for c in com.stream():
                if c["type"] == "audio":
                    ses += c["data"]
                elif c["type"] == "WordBoundary":
                    kelimeler.append(dict(t=c["offset"] / 1e7, d=c["duration"] / 1e7, w=c["text"]))
            return bytes(ses), kelimeler
        except (edge_tts.exceptions.NoAudioReceived, edge_tts.exceptions.WebSocketError, OSError):
            await asyncio.sleep(min(12, 1.5 + deneme))
    raise SystemExit("Edge seslendirmesi başarısız")


# ------------------------------------------------------------------ ElevenLabs
KASA = ("tarih-video-hatti", "elevenlabs_api_key")    # Windows Kimlik Bilgisi Yöneticisi girdileri
KASA_AI33 = ("tarih-video-hatti", "ai33_api_key")
KASA_GENAIPRO = ("tarih-video-hatti", "genaipro_api_key")
ORTAM = {KASA: "ELEVENLABS_API_KEY", KASA_AI33: "AI33_API_KEY", KASA_GENAIPRO: "GENAIPRO_API_KEY"}


def api_anahtari(kasa=KASA):
    if os.environ.get(ORTAM[kasa]):
        return os.environ[ORTAM[kasa]]
    try:
        import keyring
        return keyring.get_password(*kasa)
    except Exception:
        return None


def _eleven_ses():
    ses = os.environ.get("ELEVENLABS_VOICE_ID") or A.ELEVEN_SES_ID
    if not ses:
        raise SystemExit("ElevenLabs ses kimliği yok: ELEVENLABS_VOICE_ID ortam değişkenini ya da "
                         "hat/ayarlar.py → ELEVEN_SES_ID'yi ayarlayın.")
    return ses


def _elevenlabs(metin):
    import time
    import requests
    anahtar = api_anahtari()
    if not anahtar:
        raise SystemExit("ElevenLabs API anahtarı yok: panelden (Ayarlar) girin ya da ELEVENLABS_API_KEY ortam değişkenini ayarlayın.")
    url = f"https://api.elevenlabs.io/v1/text-to-speech/{_eleven_ses()}/with-timestamps"
    govde = dict(text=metin, model_id=A.ELEVEN_MODEL, voice_settings=dict(A.ELEVEN_AYAR),
                 language_code=A.ELEVEN_DIL or DIL)
    for deneme in range(6):
        r = requests.post(url, json=govde, params={"output_format": "mp3_44100_128"},
                          headers={"xi-api-key": anahtar, "Content-Type": "application/json"}, timeout=180)
        if r.status_code == 200:
            break
        if r.status_code in (429, 500, 502, 503):          # eşzamanlılık / hız sınırı
            time.sleep(5 * (deneme + 1)); continue
        raise SystemExit(f"ElevenLabs hatası {r.status_code}: {r.text[:300]}")
    else:
        raise SystemExit("ElevenLabs: tekrar denemeler tükendi")
    j = r.json()
    hiza = j.get("alignment") or j.get("normalized_alignment") or {}
    return base64.b64decode(j["audio_base64"]), _harften_kelimeye(hiza)


def _harften_kelimeye(hiza):
    harfler = hiza.get("characters", [])
    bas, bit = hiza.get("character_start_times_seconds", []), hiza.get("character_end_times_seconds", [])
    kelimeler, w, t0, t1 = [], "", None, None
    for c, a, b in zip(harfler, bas, bit):
        if c.isspace():
            if w:
                kelimeler.append(dict(t=t0, d=t1 - t0, w=w.strip(".,;:!?\"'“”…"))); w = ""
            continue
        if not w:
            t0 = a
        w += c; t1 = b
    if w:
        kelimeler.append(dict(t=t0, d=t1 - t0, w=w.strip(".,;:!?\"'“”…")))
    return kelimeler


# ------------------------------------------------------------------ ai33.pro (OpenSpeaker) — ElevenLabs vb. aracı
# Belge: https://api.ai33.pro (v3). Kimlik: "xi-api-key" başlığı. Ses kimliği sağlayıcı önekli olmalı
# (elevenlabs_<id>, minimax_…, clone_…, edge_…). Görev eşzamansızdır: oluştur → /v1/task/{id} sorgula → audio_url.
# Kelime zamanları ai33'ten istenmez (with_transcript dakikalarca "processing" kalıyor); yerelde hizalanır.
# Bağlam (previous_text / next_text) DESTEKLENMİYOR: v3 bu alanları sessizce yok sayar (görev kaydında iletilen alanlar
# yalnızca model_id, multi_turn, with_loudnorm, with_transcript); v1 TTS kapalı ("please use api v3"). 2026-10-24'te denendi.
AI33 = "https://api.ai33.pro"
AI33_ONEKLER = ("elevenlabs_", "minimax_", "clone_", "edge_", "kokoro_", "vbee_", "fishaudio_")


def ai33_ses():
    ses = (os.environ.get("AI33_VOICE_ID") or A.ai33_ses_kimligi(DIL) or "").strip()     # projenin diline göre
    if not ses:
        raise SystemExit("ai33 ses kimliği yok: panelden (Ayarlar → ai33) girin, ör. elevenlabs_21m00Tcm4TlvDq8ikWAM.")
    return ses if ses.startswith(AI33_ONEKLER) else f"elevenlabs_{ses}"     # öneksiz ElevenLabs kimliği


def _ai33_istek(yontem, yol, **kw):
    """429 → Retry-After kadar bekle; 503 server_busy ve ağ hataları → üstel bekleme + titreşim."""
    import random, time
    import requests
    anahtar = api_anahtari(KASA_AI33)
    if not anahtar:
        raise SystemExit("ai33 API anahtarı yok: panelden (Ayarlar → ai33) girin ya da AI33_API_KEY ortam değişkenini ayarlayın.")
    for deneme in range(8):
        try:
            r = requests.request(yontem, AI33 + yol, headers={"xi-api-key": anahtar}, timeout=120, **kw)
        except requests.RequestException:
            time.sleep(min(30, 2 ** deneme) + random.random()); continue
        if r.status_code == 429 or r.status_code >= 500:
            bekle = float(r.headers.get("Retry-After") or min(30, 2 ** deneme))
            time.sleep(bekle + random.random()); continue
        if r.status_code in (401, 403):
            raise SystemExit(f"ai33 anahtarı reddedildi ({r.status_code}). Panelden (Ayarlar → ai33) anahtarı kontrol edin.")
        if r.status_code != 200:
            raise SystemExit(f"ai33 hatası {r.status_code}: {r.text[:300]}")
        return r.json()
    raise SystemExit("ai33: tekrar denemeler tükendi (sunucu meşgul)")


def ai33_kredi():
    return _ai33_istek("GET", "/v1/credits").get("credits")


def _ai33(metin):
    import hizalama
    ses = ai33_ses_uret(telaffuz_uygula(metin))
    return ses, hizalama.kelime_zamanlari(ses, metin, DIL)


def ai33_ses_uret(metin):
    """Metnin tamamı tek istekte; mp3 baytları döner (kelime zamanları çağıranın işi)."""
    import time
    import requests
    j = _ai33_istek("POST", "/v3/text-to-speech", data=dict(text=metin, voice_id=ai33_ses(), speed=str(A.AI33_HIZ),
                                                             model_id=A.AI33_MODEL, with_transcript="false"))
    if not j.get("success") or not j.get("task_id"):
        raise SystemExit(f"ai33 görev oluşturamadı: {str(j)[:300]}")
    gorev, t0 = j["task_id"], time.time()
    while True:
        time.sleep(1.5)
        g = _ai33_istek("GET", f"/v1/task/{gorev}")
        url = (g.get("metadata") or {}).get("audio_url")
        if g.get("status") == "done" and url:
            break
        if g.get("status") in ("error", "failed"):
            raise SystemExit(f"ai33 seslendirme başarısız: {g.get('error_message') or g.get('status')}")
        if time.time() - t0 > 1800:
            raise SystemExit(f"ai33: görev 30 dakikada bitmedi ({gorev})")
    for deneme in range(5):
        r = requests.get(url, timeout=120)
        if r.status_code == 200 and r.content:
            break
        time.sleep(2 * (deneme + 1))
    else:
        raise SystemExit(f"ai33 ses dosyası indirilemedi ({r.status_code})")
    return r.content


# ------------------------------------------------------------------ GenAIPro Labs (genaipro.io) — ElevenLabs aracı
# Kullanıcı belgesi (2026-11-01): taban https://genaipro.io/api, "Authorization: Bearer <anahtar>", JSON gövde.
# Anahtar önce GENAIPRO_API_KEY ortam değişkeninden (kullanıcının diğer projeleriyle ortak), yoksa Kimlik Bilgisi
# Yöneticisi'nden (tarih-video-hatti/genaipro_api_key) okunur; hiçbir dosyaya yazılmaz, ekrana basılmaz.
# Kredi: GET /v1/labs/credits → satırlar; süresi dolmamış (expire_at > şimdi) satırların amount toplamı. Karakter başına
# 1 kredi. Görev: POST /v1/labs/task {input, voice_id, model_id, stability, similarity, style, speed, use_speaker_boost}
# → task_id; GET /v1/labs/task/<id> → status "completed" ise result = mp3 adresi; "failed"/"error" → dur.
# Kelime zamanı vermez: Whisper ile yerelde hizalanır. Ses kimliği öneksiz ElevenLabs kimliğidir (21m00Tcm4TlvDq8ikWAM).
# Uzun metinde bazen bir cümle atlanıyor (kullanıcı notu): senaryo aşaması hizalamada sesi olmayan sıkışık bölge arar
# ve grubu bir kez yeniden üretir (hizalama.atlanan_bolgeler).
GENAIPRO = "https://genaipro.io/api"


def genaipro_ses():
    ses = (os.environ.get("GENAIPRO_VOICE_ID") or A.genaipro_ses_kimligi(DIL) or "").strip()
    if not ses:
        raise SystemExit("GenAIPro ses kimliği yok: panelden (Ayarlar → GenAIPro) girin, ör. 21m00Tcm4TlvDq8ikWAM.")
    return ses.removeprefix("elevenlabs_")                 # ai33 biçimindeki önekli kimlik de kabul


def _genaipro_istek(yontem, yol, govde=None, zaman_asimi=120):
    """429 → Retry-After kadar bekle; 5xx ve ağ hataları → üstel bekleme + titreşim."""
    import random, time
    import requests
    anahtar = api_anahtari(KASA_GENAIPRO)
    if not anahtar:
        raise SystemExit("GenAIPro API anahtarı yok: GENAIPRO_API_KEY ortam değişkenini ayarlayın ya da panelden "
                         "(Ayarlar → GenAIPro) girin.")
    baslik = {"Authorization": "Bearer " + anahtar.strip(), "Content-Type": "application/json",
              "User-Agent": "video-hatti/1.0"}
    for deneme in range(8):
        try:
            r = requests.request(yontem, GENAIPRO + yol, headers=baslik, json=govde, timeout=zaman_asimi)
        except requests.RequestException:
            time.sleep(min(30, 2 ** deneme) + random.random()); continue
        if r.status_code == 429 or r.status_code >= 500:
            bekle = float(r.headers.get("Retry-After") or min(30, 2 ** deneme))
            time.sleep(bekle + random.random()); continue
        if r.status_code in (401, 403):
            raise SystemExit(f"GenAIPro anahtarı reddedildi ({r.status_code}). GENAIPRO_API_KEY'i ya da panelden "
                             "girilen anahtarı kontrol edin.")
        if r.status_code not in (200, 201):
            raise SystemExit(f"GenAIPro hatası {r.status_code}: {r.text[:300]}")
        try:
            return r.json()
        except ValueError:
            raise SystemExit(f"GenAIPro: JSON olmayan yanıt: {r.text[:200]}")
    raise SystemExit("GenAIPro: tekrar denemeler tükendi (sunucu meşgul)")


def genaipro_kredi():
    """Kalan Labs kredisi: süresi dolmamış satırların toplamı (karakter başına 1 kredi)."""
    import time
    satirlar = _genaipro_istek("GET", "/v1/labs/credits")
    if isinstance(satirlar, dict):
        satirlar = satirlar.get("credits") or satirlar.get("data") or []
    simdi = time.strftime("%Y-%m-%dT%H:%M:%S")
    return sum(int(r.get("amount") or 0) for r in satirlar or [] if str(r.get("expire_at") or "9999")[:19] >= simdi)


def _genaipro(metin):
    import hizalama
    ses = genaipro_ses_uret(telaffuz_uygula(metin))
    return ses, hizalama.kelime_zamanlari(ses, metin, DIL)


def genaipro_ses_uret(metin, kredi_denetimi=True):
    """Metnin tamamı tek görevde; mp3 baytları döner. Üretmeden önce kalan kredi metne yetiyor mu bakılır."""
    import time
    import requests
    if kredi_denetimi:
        kalan = genaipro_kredi()
        if kalan < len(metin):
            raise SystemExit(f"GenAIPro kredisi yetmiyor: {len(metin):,} karakter gerekli, {kalan:,} kredi kaldı.")
    j = _genaipro_istek("POST", "/v1/labs/task", dict(input=metin, voice_id=genaipro_ses(), model_id=A.GENAIPRO_MODEL,
                                                      **A.GENAIPRO_AYAR))
    gorev = j.get("task_id") or j.get("id")
    if not gorev:
        raise SystemExit(f"GenAIPro görev açamadı: {str(j)[:300]}")
    t0 = time.time()
    while True:
        time.sleep(5)
        g = _genaipro_istek("GET", f"/v1/labs/task/{gorev}")
        if g.get("status") == "completed" and g.get("result"):
            break
        if g.get("status") in ("failed", "error"):
            raise SystemExit(f"GenAIPro seslendirme başarısız: {str(g)[:300]}")
        if time.time() - t0 > 2400:
            raise SystemExit(f"GenAIPro: görev 40 dakikada bitmedi ({gorev})")
    for deneme in range(5):
        r = requests.get(g["result"], headers={"User-Agent": "video-hatti/1.0"}, timeout=300)
        if r.status_code == 200 and r.content:
            return r.content
        time.sleep(2 * (deneme + 1))
    raise SystemExit(f"GenAIPro ses dosyası indirilemedi ({r.status_code})")


# ------------------------------------------------------------------ Chatterbox (yerel; kurulum 2026-11-16)
# Kullanıcının Masaüstü\tts klasöründeki motor: <dizin>\.venv\Scripts\python.exe speak.py -f metin -o x.mp3
# --lang <dil> --voice <ses>. Kredi yok. GPU tek: diğer YouTube Pipeline'ın yerel-tts.js'iyle aynı kilit dosyası
# (<dizin>\.ytp-kilit, {sahip, pid, zaman}); kilit canlı bir süreçteyse boşalana kadar beklenir (en çok 3 saat).
CHATTERBOX_KILIT_ESKIME = 3 * 60 * 60


def chatterbox_ses():
    ses = (A.CHATTERBOX_SES_DIL or {}).get(DIL)
    if not ses:
        raise SystemExit(f"Chatterbox: '{DIL}' dili için ses yok (ayarlar.CHATTERBOX_SES_DIL; ör. erkek_tok).")
    return ses


def _surec_canli(pid):
    import ctypes
    if not pid:
        return False
    k32 = ctypes.windll.kernel32
    h = k32.OpenProcess(0x1000, False, int(pid))           # PROCESS_QUERY_LIMITED_INFORMATION
    if not h:
        return ctypes.GetLastError() == 5                    # erişim reddi = süreç var
    kod = ctypes.c_ulong()
    try:
        return bool(k32.GetExitCodeProcess(h, ctypes.byref(kod))) and kod.value == 259   # STILL_ACTIVE
    finally:
        k32.CloseHandle(h)


def _chatterbox_kilit(dizin, sahip):
    """GPU kilidini alır (gerekirse bekler); bırakma işlevini döndürür."""
    import json, time
    from pathlib import Path
    y = Path(dizin) / ".ytp-kilit"
    t0, yazildi = time.time(), False
    while True:
        try:
            k = json.loads(y.read_text("utf-8"))
        except Exception:
            k = None
        if not (k and k.get("sahip") != sahip and _surec_canli(k.get("pid"))
                and time.time() - (k.get("zaman") or 0) / 1000 < CHATTERBOX_KILIT_ESKIME):
            break
        if not yazildi:
            print(f"  … Chatterbox meşgul ({Path(str(k.get('sahip'))).name}); GPU boşalınca başlayacak", flush=True)
            yazildi = True
        if time.time() - t0 > CHATTERBOX_KILIT_ESKIME:
            raise SystemExit("Chatterbox: GPU kilidi 3 saatte boşalmadı (tts/.ytp-kilit).")
        time.sleep(30)
    y.write_text(json.dumps(dict(sahip=sahip, pid=os.getpid(), zaman=int(time.time() * 1000))), "utf-8")

    def birak():
        try:
            if json.loads(y.read_text("utf-8")).get("sahip") == sahip:
                y.unlink()
        except Exception:
            pass
    return birak


def chatterbox_ses_uret(metin):
    """Metni yerel Chatterbox ile seslendirir; mp3 baytları döner."""
    import subprocess, tempfile, time
    from pathlib import Path
    dizin = Path(A.CHATTERBOX_DIZIN)
    py, betik = dizin / ".venv" / "Scripts" / "python.exe", dizin / "speak.py"
    if not (py.exists() and betik.exists()):
        raise SystemExit(f"Chatterbox bulunamadı: {dizin} içinde speak.py ve .venv olmalı (ayarlar.CHATTERBOX_DIZIN).")
    birak = _chatterbox_kilit(dizin, f"video-hatti:{A.HAT.parent}")
    try:
        with tempfile.TemporaryDirectory(prefix="hat-cb-") as g:
            girdi, cikis = Path(g) / "metin.txt", Path(g) / "ses.mp3"
            girdi.write_text(metin, "utf-8")
            arg = [str(py), str(betik), "-f", str(girdi), "-o", str(cikis), "--lang", DIL, "--voice", chatterbox_ses()]
            for k, bayrak in (("temperature", "--temperature"), ("exaggeration", "--exaggeration"), ("cfg", "--cfg")):
                if (A.CHATTERBOX_AYAR or {}).get(k) is not None:
                    arg += [bayrak, str(A.CHATTERBOX_AYAR[k])]
            print(f"  Chatterbox: {len(metin):,} karakter seslendiriliyor…", flush=True)
            t0, son = time.time(), []
            p = subprocess.Popen(arg, cwd=str(dizin), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                                 encoding="utf-8", errors="replace", creationflags=0x08000000,     # CREATE_NO_WINDOW
                                 env=dict(os.environ, PYTHONIOENCODING="utf-8"))
            for satir in p.stdout:
                son = (son + [satir.rstrip()])[-20:]
                if satir.startswith(("Cihaz", "Kaydedildi")):
                    print("  " + satir.rstrip(), flush=True)
            if p.wait() or not cikis.exists():
                raise SystemExit("Chatterbox başarısız (çıkış %s): %s" % (p.returncode, " | ".join(son[-4:])[-500:]))
            print(f"  Chatterbox bitti ({time.time() - t0:.0f} sn)", flush=True)
            return cikis.read_bytes()
    finally:
        birak()


def _chatterbox(metin):
    import hizalama
    ses = chatterbox_ses_uret(telaffuz_uygula(metin))
    return ses, hizalama.kelime_zamanlari(ses, metin, DIL)
