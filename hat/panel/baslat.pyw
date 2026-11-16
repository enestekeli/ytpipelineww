# Masaüstü kısayolunun ("Video Hattı") çalıştırdığı başlatıcı. pythonw ile çalışır: konsol penceresi açılmaz.
#   - Panel zaten çalışıyorsa ikinci kez başlatmaz.
#   - Çalışmıyorsa sunucuyu arka planda (penceresiz) başlatır, hazır olmasını bekler.
#   - Panelin açık olduğu tarayıcı penceresi varsa ("Arşiv Masası" sekmesi önde) onu öne getirir; yoksa tarayıcıda açar.
#   Denemek için: pythonw baslat.pyw --kuru  → hiçbir şey açmadan ne yapacağını baslat.log'a yazar.
import ctypes, subprocess, sys, time, urllib.request, webbrowser
from ctypes import wintypes
from pathlib import Path

PANEL = Path(__file__).resolve().parent
KOK = PANEL.parent.parent
ADRES = "http://127.0.0.1:8765"
BASLIK = "Arşiv Masası"                      # statik/index.html <title>
GUNLUK = PANEL / "baslat.log"
PYTHON = Path(sys.executable).with_name("python.exe")    # sunucu konsollu python ile (alt süreçleri için), penceresiz
KURU = "--kuru" in sys.argv


def yaz(mesaj):
    with GUNLUK.open("a", encoding="utf-8") as f:
        f.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')}  {mesaj}\n")


def calisiyor_mu():
    try:
        with urllib.request.urlopen(ADRES + "/api/ayarlar", timeout=1.5) as r:
            return r.status == 200
    except Exception:
        return False


def baslat():
    yaz(f"sunucu başlatılıyor: {PYTHON} hat\\panel\\sunucu.py")
    if KURU:
        return
    log = open(PANEL / "sunucu.log", "a", encoding="utf-8")
    subprocess.Popen([str(PYTHON), str(PANEL / "sunucu.py"), "--tarayici-yok"], cwd=KOK, stdout=log, stderr=log,
                     stdin=subprocess.DEVNULL, env=dict(__import__("os").environ, PYTHONIOENCODING="utf-8"),
                     creationflags=subprocess.CREATE_NO_WINDOW | subprocess.CREATE_NEW_PROCESS_GROUP)
    for _ in range(60):                       # en fazla ~15 sn
        if calisiyor_mu():
            return
        time.sleep(0.25)
    yaz("! sunucu 15 sn içinde yanıt vermedi (bkz. sunucu.log)")


def panel_penceresi():
    """Başlığında 'Arşiv Masası' geçen görünür üst düzey pencere (panel sekmesi önde olan tarayıcı penceresi)."""
    u32 = ctypes.windll.user32
    bulunan = []

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def her(hwnd, _):
        if u32.IsWindowVisible(hwnd):
            n = u32.GetWindowTextLengthW(hwnd)
            if n:
                tampon = ctypes.create_unicode_buffer(n + 1)
                u32.GetWindowTextW(hwnd, tampon, n + 1)
                if BASLIK in tampon.value:
                    bulunan.append((hwnd, tampon.value))
        return True
    u32.EnumWindows(her, 0)
    return bulunan[0] if bulunan else None


def one_getir(hwnd):
    u32 = ctypes.windll.user32
    if u32.IsIconic(hwnd):
        u32.ShowWindow(hwnd, 9)               # SW_RESTORE
    u32.SetForegroundWindow(hwnd)


def main():
    if calisiyor_mu():
        yaz("panel zaten çalışıyor; ikinci kez başlatılmadı")
    else:
        baslat()
    p = panel_penceresi()
    if p:
        yaz(f"açık panel penceresi öne getiriliyor: {p[1]!r}")
        if not KURU:
            one_getir(p[0])
    else:
        yaz(f"açık panel penceresi yok; tarayıcıda açılıyor: {ADRES}")
        if not KURU:
            webbrowser.open(ADRES)


if __name__ == "__main__":
    try:
        main()
    except Exception as e:                    # pythonw'da hata görünmez: günlüğe yaz
        yaz(f"! hata: {type(e).__name__}: {e}")
