# Bitmiş videonun dışa aktarımı: projenin dilinin klasörü (ayarlar.DISA_AKTAR_KLASORU_DIL) altında sıradaki V<n> klasörü; içine video<n>.mp4
# (final.mp4'ün kopyası), m<n>.txt (yalnız anlatım metni: başlık, sahne no, not, kaynak yok; düz UTF-8) ve
# video<n>.srt (altyazi.srt'nin kopyası).
# Render C:\dev\video-hatti içinde kalır; burası yalnızca bitmiş dosyayı kopyalar. Başka videonun klasörünün üzerine
# yazılmaz; --yeniden yalnız projenin kendi V<n> klasörünü günceller.
import json, re, shutil, time
from pathlib import Path

import ayarlar as A
import temizlik


def metin(p):
    """Seslendirilen metin. Metin ver projesinde kullanıcının kaynak metni (paragraflarıyla), yoksa sahne metinleri.
    Seslendirme için fonetik yazılmış adlar senaryonun "yazim" eşlemesiyle doğru yazıma çevrilir (altyazıyla aynı)."""
    from hizalama import yazim_uygula
    s = json.loads(p.yol("senaryo.json").read_text("utf-8"))
    if p.yol("kaynak_metin.txt").exists():
        return yazim_uygula(p.yol("kaynak_metin.txt").read_text("utf-8").strip(), s.get("yazim")) + "\n"
    return yazim_uygula("\n\n".join(sh["metin"].strip() for sh in s["sahneler"] if sh.get("metin", "").strip()),
                        s.get("yazim")) + "\n"


def sonraki_no(kok):
    nolar = [int(m.group(1)) for d in kok.iterdir() if d.is_dir() and (m := re.fullmatch(r"V(\d+)", d.name))]
    return max(nolar, default=0) + 1


def altyazi_kopyala(p, hedef, n):
    """altyazi.srt → V<n>/video<n>.srt (videoyla aynı ad: oynatıcılar kendiliğinden yükler; kullanıcı kararı 2026-10-29).
    Final silinse de altyazi.srt projede kalır; daha önce dışa aktarılmış projeye sonradan da eklenebilir."""
    kaynak = p.yol("altyazi.srt")
    if not kaynak.exists():
        print("  ! altyazi.srt yok — altyazı dışa aktarılmadı", flush=True)
        return None
    shutil.copyfile(kaynak, hedef / f"video{n}.srt")
    return hedef / f"video{n}.srt"


def disa_aktar(p, zorla=False):
    """Dönüş: dışa aktarılan klasör. Proje daha önce dışa aktarıldıysa ve klasör duruyorsa yeniden kopyalamaz (yalnız
    eksikse altyazıyı ekler). zorla=True (--yeniden): projenin kendi V<n> klasöründeki video, metin ve altyazı güncel
    final ile değiştirilir (kullanıcı kararı 2026-10-27; eski final projenin arsiv/ klasöründe durur). Başka bir V
    klasörüne hiçbir zaman yazılmaz."""
    video = p.yol("final.mp4")
    onceki = p.d.get("disa_aktarim")
    if onceki and Path(onceki["klasor"]).exists() and not zorla:
        hedef, n = Path(onceki["klasor"]), onceki["no"]
        if not (hedef / f"video{n}.srt").exists():
            altyazi_kopyala(p, hedef, n)
        return hedef
    if not video.exists():
        raise SystemExit("final.mp4 yok — önce son render (final) aşaması tamamlanmalı.")
    if onceki and Path(onceki["klasor"]).exists():
        hedef, n = Path(onceki["klasor"]), onceki["no"]
    else:
        kok = Path(A.disa_aktar_klasoru(p.dil))        # dile göre: en → K EN SVS, de → J DE SVS
        if not kok.exists():
            raise SystemExit(f"Dışa aktarma klasörü yok: {kok}")
        n = sonraki_no(kok)
        hedef = kok / f"V{n}"
        hedef.mkdir()                                  # başka videonun klasörünün üzerine yazılmaz (varsa hata verir)
    gecici = hedef / f"video{n}.mp4.kopyalaniyor"
    shutil.copyfile(video, gecici)
    if not temizlik.ayni_mi(video, gecici):            # kopya bayt bayt doğrulanmadan yerine konmaz (ve final silinmez)
        gecici.unlink(missing_ok=True)
        raise SystemExit(f"Dışa aktarılan kopya final.mp4 ile aynı değil: {gecici} — tekrar deneyin.")
    gecici.replace(hedef / f"video{n}.mp4")
    (hedef / f"m{n}.txt").write_text(metin(p), "utf-8")
    altyazi_kopyala(p, hedef, n)
    p.d["disa_aktarim"] = dict(klasor=str(hedef), no=n, tarih=time.strftime("%Y-%m-%d %H:%M"),
                               boyut_mb=round(video.stat().st_size / 1e6, 1))
    p.olay(f"dışa aktarıldı: {hedef}")
    print(f"  {temizlik.disa_aktarim_sonrasi(p)}", flush=True)   # kullanıcı kararı 2026-10-27: final/ara dosyalar silinir
    return hedef
