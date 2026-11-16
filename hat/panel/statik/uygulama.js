// Arşiv Masası — hattın yerel kontrol paneli
const ASAMA_AD = { hazirlik: "Hazırlık", senaryo: "Senaryo", gorsel: "Görseller", onizleme: "Önizleme", final: "Son render" };
const ASAMA_ACIK = {
  hazirlik: "Metnin kelime bütünlüğü denetlenir; sahne bölmesi, stil uyarıları ve iddia tablosu çıkarılır.",
  senaryo: "Senaryo doğrulanır ve her sahne seslendirilir.",
  gorsel: "Her sahne için arşivlerde görsel ve klip adayları aranır.",
  onizleme: "Seçilenler indirilir, hızlı bir önizleme videosu çıkar.",
  final: "Tam kalite render, ses miksajı ve altyazı.",
};
const HARF = "abcd";
const ana = document.getElementById("ana");
let durum = { proje: null, sekme: null, izleyici: null };

// ------------------------------------------------ yardımcılar
function h(etiket, ozellik = {}, ...cocuklar) {
  const el = document.createElement(etiket);
  for (const [k, v] of Object.entries(ozellik || {})) {
    if (k === "class") el.className = v;
    else if (k.startsWith("on")) el.addEventListener(k.slice(2), v);
    else if (k === "html") el.innerHTML = v;
    else if (v !== undefined && v !== null && v !== false) el.setAttribute(k, v === true ? "" : v);
  }
  for (const c of cocuklar.flat()) if (c !== null && c !== undefined && c !== false) el.append(c.nodeType ? c : String(c));
  return el;
}
async function api(yol, govde) {
  const r = await fetch(yol, govde === undefined ? {} : { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(govde) });
  const j = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(j.hata || `HTTP ${r.status}`);
  return j;
}
function bildir(metin, hata = false) {
  const b = h("div", { class: "bildirim" + (hata ? " hata" : "") }, metin);
  document.getElementById("bildirimler").append(b);
  setTimeout(() => b.remove(), hata ? 7000 : 3500);
}
function sure(sn) { sn = Math.round(sn || 0); return `${Math.floor(sn / 60)}:${String(sn % 60).padStart(2, "0")}`; }
function onayIste(baslik, metin, dugme = "Onayla") {
  return new Promise((coz) => {
    const d = h("dialog", {}, h("form", { method: "dialog", class: "pencere" },
      h("div", { class: "ust-etiket" }, "ONAY"), h("h2", {}, baslik), h("p", { class: "soluk" }, metin),
      h("div", { class: "pencere-dugmeler" }, h("button", { value: "h", class: "dugme" }, "Vazgeç"),
        h("button", { value: "e", class: "dugme birincil" }, dugme))));
    document.body.append(d);
    d.addEventListener("close", () => { coz(d.returnValue === "e"); d.remove(); });
    d.showModal();
  });
}
function mdTablo(md) {
  const satirlar = md.split("\n").filter((s) => s.trim().startsWith("|"));
  if (satirlar.length < 2) return h("pre", {}, md);
  const hucre = (s) => s.trim().replace(/^\||\|$/g, "").split("|").map((x) => x.trim());
  const bas = hucre(satirlar[0]);
  const t = h("table", { class: "kaynak" }, h("thead", {}, h("tr", {}, bas.map((x) => h("th", {}, x)))));
  const g = h("tbody");
  for (const s of satirlar.slice(2)) {
    g.append(h("tr", {}, hucre(s).map((x) => h("td", {}, /^https?:\/\//.test(x) ? h("a", { href: x, target: "_blank" }, "kaynak ↗") : x))));
  }
  t.append(g);
  return t;
}

// ------------------------------------------------ kenar çubuğu
async function kenarYenile() {
  const liste = document.getElementById("projeListesi");
  const ps = await api("/api/projeler").catch(() => []);
  liste.replaceChildren(...ps.map((p) => h("a", {
    class: "proje-oge" + (durum.proje === p.slug ? " aktif" : ""), href: `#/proje/${p.slug}`,
  }, h("span", { class: "p-ad" }, p.baslik && p.baslik !== "Videonun başlığı" ? p.baslik : p.konu),
    h("span", { class: "p-durum soluk" }, h("span", { class: "nokta " + noktaSinif(p) }), durumYazi(p)))));
  if (!ps.length) liste.append(h("div", { class: "soluk", style: "padding:4px 10px;font-size:13px" }, "Henüz proje yok"));
  const sayfa = location.hash.split("/")[1] || "";
  document.querySelectorAll(".nav-oge").forEach((n) => n.classList.toggle("aktif",
    n.dataset.sayfa === sayfa || (n.dataset.sayfa === "" && sayfa === "proje")));
  return ps;
}
function noktaSinif(p) { return p.calisiyor ? "calisiyor" : p.durum === "onay_bekliyor" ? "bekliyor" : p.durum === "bitti" ? "bitti" : ""; }
function durumYazi(p) {
  if (p.calisiyor) return `${ASAMA_AD[p.asama]} çalışıyor`;
  if (p.durum === "bitti") return "Tamamlandı";
  if (p.durum === "onay_bekliyor") return `${ASAMA_AD[p.asama]} · onay bekliyor`;
  return `${ASAMA_AD[p.asama]} · hazır`;
}

// ------------------------------------------------ yönlendirme
async function git() {
  clearInterval(durum.izleyici);
  const [, sayfa, slug] = location.hash.split("/");
  durum.proje = sayfa === "proje" ? slug : null;
  await kenarYenile();
  try {
    if (sayfa === "proje" && slug) await projeSayfasi(slug);
    else if (sayfa === "ayarlar") await ayarlarSayfasi();
    else if (sayfa === "kutuphane") await kutuphaneSayfasi();
    else await anaSayfa();
  } catch (e) {
    ana.replaceChildren(h("div", { class: "bos" }, h("h2", {}, "Bir sorun oluştu"), e.message));
  }
}
// adres çubuğu, geri/ileri ve dışarıdan yapılan adres değişikliklerinde de yeniden yönlendir
let sonAdres = location.hash;
function adresDegisti() { if (location.hash !== sonAdres) { sonAdres = location.hash; git(); } }
window.addEventListener("hashchange", adresDegisti);
window.addEventListener("popstate", adresDegisti);
setInterval(adresDegisti, 400);

// ------------------------------------------------ ana sayfa
async function anaSayfa() {
  const ps = await api("/api/projeler");
  ana.replaceChildren(
    h("div", { class: "sayfa-ust" }, h("div", {}, h("div", { class: "ust-etiket" }, "MASADAKİ DOSYALAR"), h("h1", {}, "Projeler"),
      h("div", { class: "alt-baslik" }, "Her video dört aşamadan geçer; her aşama sizin onayınızla ilerler.")),
      h("button", { class: "dugme birincil", onclick: yeniProje }, "+ Yeni proje")),
    ps.length ? h("div", { class: "kartlar" }, ps.map((p) => h("div", { class: "p-kart", onclick: () => (location.hash = `#/proje/${p.slug}`) },
      p.kapak ? h("div", { class: "kapak", style: `background-image:url(${p.kapak}?v=${Date.now()})` }) : h("div", { class: "kapak yok" }, "Arşiv bekleniyor"),
      h("div", { class: "govde" }, h("h3", {}, p.baslik && p.baslik !== "Videonun başlığı" ? p.baslik : p.konu),
        h("div", { class: "soluk", style: "font-size:13px" }, h("span", { class: "nokta " + noktaSinif(p) }), " ", durumYazi(p)),
        h("div", { class: "mini-serit" }, ["senaryo", "gorsel", "onizleme", "final"].map((a, i, l) => {
          const k = l.indexOf(p.asama);
          return h("span", { class: p.durum === "bitti" || i < k ? "bitti" : i === k ? "simdi" : "" });
        }))))))
      : h("div", { class: "bos" }, h("h2", {}, "Masa boş"), h("p", {}, "İlk videonuz için bir konu girin."),
        h("button", { class: "dugme birincil", onclick: yeniProje }, "+ Yeni proje")));
}

let yeniMod = "konu";
function modSec(mod) {
  yeniMod = mod;
  document.querySelectorAll("#modSec .secenek").forEach((x) => x.classList.toggle("secili", x.dataset.mod === mod));
  document.getElementById("konuAlani").hidden = mod !== "konu";
  document.getElementById("metinAlani").hidden = mod !== "metin";
  document.getElementById("yeniPencere").querySelector("form").classList.toggle("genis", mod === "metin");
}
document.querySelectorAll("#modSec .secenek").forEach((x) => (x.onclick = () => modSec(x.dataset.mod)));
function metinSay() {
  const m = document.getElementById("yeniMetin").value;
  const kelime = m.split(/\s+/).filter(Boolean).length;
  const blok = m.split(/\n\s*\n/).filter((b) => b.trim()).length;
  const dk = kelime / 125;
  document.getElementById("metinSayac").textContent = kelime
    ? `${kelime} kelime · ~${Math.floor(dk)}:${String(Math.round((dk % 1) * 60)).padStart(2, "0")} dk · ${blok} paragraf` : "";
}
document.getElementById("yeniMetin").addEventListener("input", metinSay);
document.getElementById("yeniDosya").addEventListener("change", async (e) => {
  const f = e.target.files[0]; e.target.value = "";
  if (!f) return;
  const b64 = await new Promise((ok) => { const r = new FileReader(); r.onload = () => ok(r.result.split(",")[1]); r.readAsDataURL(f); });
  try {
    const r = await api("/api/metin-oku", { ad: f.name, icerik: b64 });
    document.getElementById("yeniMetin").value = r.metin; metinSay();
    const bas = document.getElementById("yeniBaslik");
    if (!bas.value.trim()) bas.value = f.name.replace(/\.(txt|docx)$/i, "");
    bildir(`${f.name} okundu — metni kontrol edin.`);
  } catch (err) { bildir(err.message, true); }
});
function yeniProje() {
  const d = document.getElementById("yeniPencere");
  for (const id of ["yeniKonu", "yeniBaslik", "yeniMetin"]) document.getElementById(id).value = "";
  document.getElementById("yeniSinir").checked = false;
  metinSay(); modSec("konu");
  d.showModal();
}
document.getElementById("yeniDugme").onclick = yeniProje;
document.getElementById("yeniPencere").addEventListener("close", async (e) => {
  const d = e.target;
  if (d.returnValue !== "tamam") return;
  let govde;
  if (yeniMod === "konu") {
    const konu = document.getElementById("yeniKonu").value.trim();
    if (!konu) return bildir("Konu boş.", true);
    govde = { konu };
  } else {
    const baslik = document.getElementById("yeniBaslik").value.trim(), metin = document.getElementById("yeniMetin").value;
    if (!baslik || !metin.trim()) return bildir("Başlık ve metin gerekli.", true);
    govde = { mod: "metin", baslik, metin, sinir: document.getElementById("yeniSinir").checked ? "kullanici" : "otomatik" };
  }
  try {
    const p = await api("/api/proje", govde);
    bildir(yeniMod === "konu" ? "Proje oluşturuldu. Senaryoyu Claude'a yazdırın." : "Metin alındı ve sahnelere bölündü. Hazırlığı Claude'a yaptırın.");
    location.hash = `#/proje/${p.slug}`;
  } catch (err) { bildir(err.message, true); }
});

// ------------------------------------------------ proje sayfası
async function projeSayfasi(slug, sekme) {
  const v = await api(`/api/proje/${slug}`);
  const p = v.proje;
  const sablon = !v.senaryo || v.senaryo.baslik === "Videonun başlığı";
  durum.sekme = sekme || durum.sekme && durum.sekmeProje === slug && durum.sekme || varsayilanSekme(p);
  durum.sekmeProje = slug;

  const k = v.asamalar.indexOf(p.asama);
  const serit = h("div", { class: "serit", style: `--asama-sayisi:${v.asamalar.length}` }, v.asamalar.map((a, i) => {
    let sinif = "", yazi = "Sırada";
    if (p.durum === "bitti" || i < k) { sinif = "bitti"; yazi = "Onaylandı"; }
    else if (i === k) { sinif = "simdi" + (p.durum === "onay_bekliyor" ? " bekliyor" : ""); yazi = v.is_.calisiyor ? "Çalışıyor…" : p.durum === "onay_bekliyor" ? "Onayınızı bekliyor" : "Hazır"; }
    return h("div", { class: "kare " + sinif }, h("div", {}, h("div", { class: "k-no" }, `AŞAMA ${i + 1}`), h("div", { class: "k-ad" }, ASAMA_AD[a])),
      h("div", { class: "k-durum" }, yazi));
  }));

  const eylem = eylemCubugu(v, sablon);
  const gunluk = h("div", { class: "gunluk", id: "gunluk", style: v.is_.satirlar.length ? "" : "display:none" });
  gunlukYaz(gunluk, v.is_.satirlar);

  const sekmeler = [...(v.hazirlik ? [["hazirlik", "Hazırlık"]] : []), ["senaryo", "Senaryo"], ["gorsel", "Görseller"], ["onizleme", "Önizleme"], ["final", "Son video"], ["kaynaklar", "Kaynaklar"]];
  const icerik = h("div");
  const sekmeCubugu = h("div", { class: "sekmeler" }, sekmeler.map(([id, ad]) => h("button", {
    class: "sekme" + (durum.sekme === id ? " aktif" : ""), onclick: () => projeSayfasi(slug, id),
  }, ad)));

  ana.replaceChildren(
    h("div", { class: "sayfa-ust" }, h("div", {}, h("div", { class: "ust-etiket daktilo" }, p.slug),
      h("h1", {}, !sablon ? v.senaryo.baslik : p.konu),
      h("div", { class: "alt-baslik" }, !sablon && v.senaryo.aciklama ? v.senaryo.aciklama : `Oluşturuldu: ${p.olusturma}`))),
    serit, eylem, gunluk, sekmeCubugu, icerik);
  icerik.append(sekmeIcerigi(v, durum.sekme, sablon));

  if (v.is_.calisiyor) izle(slug);
}
function varsayilanSekme(p) {
  if (p.durum === "bitti") return "final";
  return { hazirlik: "hazirlik", senaryo: "senaryo", gorsel: "gorsel", onizleme: "onizleme", final: "final" }[p.asama];
}

function eylemCubugu(v, sablon) {
  const p = v.proje, a = p.asama;
  const geriSec = h("select", { class: "dugme kucuk", style: "text-transform:none", onchange: async (e) => {
    const hedef = e.target.value; e.target.value = "";
    if (!hedef) return;
    if (!(await onayIste(`${ASAMA_AD[hedef]} aşamasına dön?`, "Sonraki aşamaların onayı geçersiz olur ve yeniden çalıştırılmaları gerekir.", "Geri dön"))) return;
    try { await api(`/api/proje/${p.slug}/geri`, { asama: hedef }); bildir("Geri dönüldü."); projeSayfasi(p.slug); } catch (err) { bildir(err.message, true); }
  } }, h("option", { value: "" }, "↺ Aşamaya dön…"), v.asamalar.filter((x, i) => i <= v.asamalar.indexOf(a)).map((x) => h("option", { value: x }, ASAMA_AD[x])));

  if (v.is_.calisiyor) {
    return h("div", { class: "eylem" }, h("span", { class: "nokta calisiyor" }),
      h("div", { class: "mesaj", id: "eylemMesaj" }, h("b", {}, `${ASAMA_AD[a]} çalışıyor`), ` · ${sure(v.is_.gecen)} geçti. ${ASAMA_ACIK[a]}`));
  }
  if (p.durum === "bitti") {
    const da = p.disa_aktarim;
    return h("div", { class: "eylem" }, h("span", { class: "nokta bitti" }),
      h("div", { class: "mesaj" }, h("b", {}, "Video tamamlandı."),
        da ? ` Dışa aktarıldı (V${da.no}): ${da.klasor}` : " Son video, altyazı ve kaynak listesi hazır."),
      h("button", { class: "dugme birincil", onclick: async (e) => {
        if (da && !(await onayIste("Yeniden dışa aktarılsın mı?", `Bu video zaten V${da.no} olarak aktarıldı. V${da.no} klasöründeki video ve metin güncel final ile değiştirilir (eski final projenin arsiv/ klasöründe kalır).`, "Yeniden aktar"))) return;
        e.target.disabled = true; e.target.textContent = "Kopyalanıyor…";
        try { const r = await api(`/api/proje/${p.slug}/disa_aktar`, { yeniden: !!da }); bildir(`Dışa aktarıldı: ${r.proje.disa_aktarim.klasor}`); projeSayfasi(p.slug); }
        catch (err) { bildir(err.message, true); e.target.disabled = false; e.target.textContent = "Dışa aktar"; }
      } }, da ? "Yeniden dışa aktar" : "Dışa aktar"),
      h("a", { class: "dugme", href: `/dosya/${p.slug}/final.mp4`, download: "" }, "Videoyu indir"), geriSec);
  }
  if (p.durum === "onay_bekliyor") {
    const uyari = (p.inceleme && p.inceleme.uyarilar || []);
    const inc = p.inceleme || {};
    const sureYazi = inc.sure_rapor || (inc.sure_sn !== undefined ? `Süre: ${Math.floor(inc.sure_sn / 60)} dk ${String(inc.sure_sn % 60).padStart(2, "0")} sn` : null);
    return h("div", { class: "eylem" }, h("span", { class: "nokta bekliyor" }),
      h("div", { class: "mesaj" }, h("b", {}, `${ASAMA_AD[a]} hazır — inceleyin.`),
        ` Uygunsa onaylayın; ${a === "final" ? "proje tamamlanır." : `sonraki aşama: ${ASAMA_AD[v.asamalar[v.asamalar.indexOf(a) + 1]]}.`}`,
        sureYazi ? h("div", { class: "daktilo", style: "margin-top:6px;font-size:12px;color:var(--metin)" }, "⏱ " + sureYazi) : null,
        uyari.length ? h("div", { style: "color:var(--sari);margin-top:6px" }, uyari.map((u) => h("div", {}, "⚠ " + u))) : null),
      h("button", { class: "dugme", onclick: () => yenidenCalistir(p) }, "Yeniden çalıştır"),
      h("button", { class: "dugme onay", onclick: () => onayla(p, v.asamalar) }, "✓ Onayla"), geriSec);
  }
  if (a === "hazirlik" && v.hazirlik && v.hazirlik.eksikler.length) {
    return h("div", { class: "eylem" }, h("span", { class: "nokta" }),
      h("div", { class: "mesaj" }, h("b", {}, "Hazırlık bekleniyor."),
        ` Metin ${v.hazirlik.sinir === "kullanici" ? "boş satırlarınıza göre" : "otomatik olarak"} sahnelere bölündü; görsel tipi, arama sorguları, harita ayı ve iddia kaynakları eksik (${v.hazirlik.eksikler.length}). Claude'a şunu yazın: `,
        h("span", { class: "daktilo", style: "color:var(--metin)" }, `“${p.slug} metnini hazırla”`), "."));
  }
  if (a === "senaryo" && sablon) {
    return h("div", { class: "eylem" }, h("span", { class: "nokta" }),
      h("div", { class: "mesaj" }, h("b", {}, "Senaryo henüz yazılmadı."),
        " Claude'a şunu yazın: ", h("span", { class: "daktilo", style: "color:var(--metin)" }, `“${p.slug} için senaryo yaz”`),
        ". Senaryo hazır olunca buradan çalıştırabilirsiniz."));
  }
  return h("div", { class: "eylem" }, h("span", { class: "nokta" }),
    h("div", { class: "mesaj" }, h("b", {}, `${ASAMA_AD[a]} çalıştırılmaya hazır.`), " " + ASAMA_ACIK[a]),
    h("button", { class: "dugme birincil", onclick: () => calistir(p) }, "▶ Aşamayı çalıştır"), a !== "senaryo" ? geriSec : null);
}

async function calistir(p) {
  try { await api(`/api/proje/${p.slug}/devam`, {}); bildir(`${ASAMA_AD[p.asama]} başladı.`); projeSayfasi(p.slug); kenarYenile(); }
  catch (e) { bildir(e.message, true); }
}
async function yenidenCalistir(p) {
  if (!(await onayIste(`${ASAMA_AD[p.asama]} yeniden çalıştırılsın mı?`, "Bu aşamanın çıktıları yeniden üretilir.", "Çalıştır"))) return;
  try { await api(`/api/proje/${p.slug}/geri`, { asama: p.asama }); await calistir({ ...p, durum: "hazirlaniyor" }); }
  catch (e) { bildir(e.message, true); }
}
async function onayla(p, asamalar) {
  const sonraki = asamalar[asamalar.indexOf(p.asama) + 1];
  const metin = !sonraki ? "Proje tamamlandı olarak işaretlenecek." :
    `${ASAMA_AD[p.asama]} onaylanacak ve “${ASAMA_AD[sonraki]}” aşamasının kilidi açılacak.`;
  if (!(await onayIste(`${ASAMA_AD[p.asama]} onaylansın mı?`, metin))) return;
  try { await api(`/api/proje/${p.slug}/onayla`, {}); bildir("Onaylandı."); durum.sekme = null; projeSayfasi(p.slug); kenarYenile(); }
  catch (e) { bildir(e.message, true); }
}

function gunlukYaz(el, satirlar) {
  el.replaceChildren(...satirlar.map((s) => h("div", { class: /hata|error|traceback|başarısız/i.test(s) ? "hata" : "" }, s)));
  el.scrollTop = el.scrollHeight;
}
function izle(slug) {
  clearInterval(durum.izleyici);
  durum.izleyici = setInterval(async () => {
    if (durum.proje !== slug) return clearInterval(durum.izleyici);
    const is = await api(`/api/proje/${slug}/is`).catch(() => null);
    if (!is) return;
    const g = document.getElementById("gunluk");
    if (g) { g.style.display = ""; gunlukYaz(g, is.satirlar); }
    const m = document.getElementById("eylemMesaj");
    if (m && is.calisiyor) m.lastChild.textContent = ` · ${sure(is.gecen)} geçti.`;
    if (!is.calisiyor) {
      clearInterval(durum.izleyici);
      is.kod === 0 ? bildir("Aşama tamamlandı — inceleme bekliyor.") : bildir("Aşama hata ile durdu; günlüğe bakın.", true);
      durum.sekme = null; projeSayfasi(slug); kenarYenile();
    }
  }, 1500);
}

// ------------------------------------------------ sekmeler
function sekmeIcerigi(v, sekme, sablon) {
  if (sekme === "hazirlik") return hazirlikSekmesi(v);
  if (sekme === "senaryo") return senaryoSekmesi(v, sablon);
  if (sekme === "gorsel") return gorselSekmesi(v);
  if (sekme === "onizleme") return videoSekmesi(v, "onizleme.mp4", "Önizleme henüz yok", "Görseller onaylanınca önizleme üretilir (640×360, hızlı).");
  if (sekme === "final") return videoSekmesi(v, "final.mp4", "Son video henüz yok", "Önizleme onaylanınca tam kalite render yapılır.", true);
  if (sekme === "kaynaklar") return v.kaynaklar ? h("div", {}, h("p", { class: "soluk" }, "Her görsel ve klibin kaynağı, lisansı ve videoda kullanıldığı saniyeler."), mdTablo(v.kaynaklar))
    : h("div", { class: "bos" }, h("h2", {}, "Kaynak listesi henüz yok"), "Önizleme ya da son render sırasında otomatik yazılır.");
}

function hazirlikSekmesi(v) {
  const z = v.hazirlik, s = v.senaryo, p = v.proje;
  const durumSinif = { dogru: "var", supheli: "yok", yanlis: "hata", dogrulanamadi: "yok", bekliyor: "" };
  const say = (d) => z.iddialar.filter((x) => x.durum === d).length;
  const kutu = h("div");
  kutu.append(h("div", { class: "istatistik" },
    h("div", { class: "ist" }, h("div", { class: "d" }, z.kelime), h("div", { class: "e" }, `kelime (değişmez) · ${z.dil || "Türkçe"}`)),
    h("div", { class: "ist" }, h("div", { class: "d" }, s.sahneler.length), h("div", { class: "e" }, z.sinir === "kullanici" ? "sahne · boş satırlarınız" : "sahne · otomatik bölme")),
    h("div", { class: "ist" }, h("div", { class: "d" }, z.iddialar.length), h("div", { class: "e" }, `iddia · ${say("dogru")} doğrulandı`)),
    h("div", { class: "ist" }, h("div", { class: "d", style: "color:var(--sari)" }, say("supheli") + say("yanlis") + say("dogrulanamadi")), h("div", { class: "e" }, "işaretli iddia"))));
  if (z.eksikler.length) {
    kutu.append(h("div", { class: "panel", style: "margin-bottom:18px" }, h("h3", {}, `Hazırlıkta eksik: ${z.eksikler.length}`),
      h("p", { class: "soluk" }, "Claude bunları doldurur; metne dokunmaz. Sahne bölmesini aşağıda ve Senaryo sekmesinde görebilirsiniz."),
      h("ul", { class: "soluk", style: "font-size:13px" }, z.eksikler.slice(0, 8).map((e) => h("li", {}, e)),
        z.eksikler.length > 8 ? h("li", {}, `… ${z.eksikler.length - 8} tane daha`) : null)));
  }
  if (z.oneriler.length) {
    kutu.append(h("div", { class: "panel", style: "margin-bottom:18px" }, h("h3", {}, "Düzeltme önerileri"),
      h("p", { class: "soluk" }, "Uygulanmadı. Uygulanmasını istediğiniz öneriyi Claude'a numarasıyla söyleyin (ör. “öneri 2'yi uygula”)."),
      h("ol", {}, z.oneriler.map((o) => h("li", { style: "margin:6px 0" }, h("b", {}, o.sahne + ": "), o.oneri, o.neden ? h("div", { class: "soluk", style: "font-size:13px" }, o.neden) : null)))));
  }
  const tablo = h("table", { class: "kaynak" }, h("thead", {}, h("tr", {}, ["#", "Sahne", "Metindeki ifade", "İddia", "Durum", "Kaynak", "Not"].map((x) => h("th", {}, x)))));
  const g = h("tbody");
  for (const x of z.iddialar) {
    g.append(h("tr", { class: x.durum === "dogru" ? "" : "isaretli" },
      h("td", {}, x.id), h("td", {}, x.sahne), h("td", {}, (x.alintilar || []).join(" · ")), h("td", {}, x.iddia || h("span", { class: "soluk" }, x.cumle)),
      h("td", {}, h("span", { class: "durum-cip " + (durumSinif[x.durum] || "") }, z.durumlar[x.durum] || x.durum)),
      h("td", {}, x.kaynak ? h("a", { href: x.kaynak, target: "_blank" }, (x.kaynak_baslik || "kaynak") + " ↗") : "—"),
      h("td", { class: "soluk" }, x.not_ || "")));
  }
  tablo.append(g);
  kutu.append(h("h3", { style: "margin:8px 0 10px" }, "İddia tablosu"),
    h("p", { class: "soluk" }, "Metindeki tarih, rakam ve iddialar; kaynaklarıyla. İşaretliler metinde değiştirilmedi — kararı siz verirsiniz."), tablo);
  kutu.append(h("h3", { style: "margin:22px 0 10px" }, "Sahne bölmesi"), senaryoSekmesi(v, false));
  return kutu;
}

function senaryoSekmesi(v, sablon) {
  if (sablon) return h("div", { class: "bos" }, h("h2", {}, "Senaryo bekleniyor"),
    h("p", {}, "Senaryoyu Claude, stil rehberine göre yazar ve ", h("span", { class: "daktilo" }, "senaryo.json"), " dosyasına kaydeder."));
  const s = v.senaryo, p = v.proje;
  const duzenlenir = (p.asama === "senaryo" || p.asama === "hazirlik") && !v.is_.calisiyor;
  const toplam = Object.values(v.sesler).reduce((a, x) => a + x.sure, 0);
  const kelime = s.sahneler.reduce((a, x) => a + (x.metin || "").split(/\s+/).filter(Boolean).length, 0);
  const kutu = h("div");
  kutu.append(h("div", { class: "istatistik" },
    h("div", { class: "ist" }, h("div", { class: "d" }, s.sahneler.length), h("div", { class: "e" }, "sahne")),
    h("div", { class: "ist" }, h("div", { class: "d" }, toplam ? sure(toplam) : "–"), h("div", { class: "e" }, "anlatım süresi")),
    h("div", { class: "ist" }, h("div", { class: "d" }, kelime), h("div", { class: "e" }, "kelime")),
    h("div", { class: "ist" }, h("div", { class: "d" }, toplam ? Math.round(kelime / (toplam / 60)) : "–"), h("div", { class: "e" }, "kelime / dk"))));
  for (const sh of s.sahneler) {
    const ses = v.sesler[sh.id];
    const alan = duzenlenir && sh.metin !== undefined ? h("textarea", {}, sh.metin || "") : null;
    const kaydet = alan ? h("button", { class: "dugme kucuk", onclick: async () => {
      try { await api(`/api/proje/${p.slug}/metin`, { sahne: sh.id, metin: alan.value }); bildir(`${sh.id} kaydedildi — seslendirme için aşamayı çalıştırın.`); projeSayfasi(p.slug, "senaryo"); }
      catch (e) { bildir(e.message, true); }
    } }, "Kaydet") : null;
    kutu.append(h("div", { class: "sahne" },
      h("div", {}, h("div", { class: "s-id" }, sh.id), h("span", { class: "rozet" + (sh.flas ? " flas" : "") }, sh.tip + (sh.flas ? " · flaş" : ""))),
      h("div", {}, alan || h("div", { class: "s-metin" }, sh.metin || h("i", { class: "soluk" }, `(sessiz · ${sh.satir1 || ""} ${sh.satir2 || ""})`)),
        (sh.medya || []).length ? h("div", { class: "s-medya" }, sh.medya.map((m) => `${m.tur === "klip" ? "🎞" : "🖼"} ${m.sorgu || m.kutuphane_id}${m.etiket ? " — " + m.etiket : ""}`).join("   ·   ")) : null),
      h("div", { class: "s-sag" }, ses ? h("audio", { controls: true, preload: "none", src: ses.mp3 + "?v=" + Date.now() }) : h("span", { class: "soluk", style: "font-size:13px" }, "Seslendirme yok"),
        ses ? h("span", { class: "soluk", style: "font-size:13px" }, `${ses.sure.toFixed(1)} sn${ses.guncel ? "" : " · metin değişti, yeniden seslendirilecek"}`) : null, kaydet)));
  }
  return kutu;
}

function gorselSekmesi(v) {
  const p = v.proje;
  if (!Object.keys(v.adaylar).length) return h("div", { class: "bos" }, h("h2", {}, "Henüz aday yok"), "Görseller aşaması çalışınca her sahne için arşiv adayları burada listelenir.");
  const secilebilir = p.asama === "gorsel" && !v.is_.calisiyor;
  const kutu = h("div", { class: secilebilir ? "" : "kilitli" });
  kutu.append(h("p", { class: "soluk" }, secilebilir ? "Bir kareye tıklayarak seçin. Kliplerde tıkladığınız kare, klibin başlangıç anıdır." :
    "Seçimler yalnızca Görseller aşamasında değiştirilebilir."));
  const sahneler = Object.fromEntries((v.senaryo?.sahneler || []).map((s) => [s.id, s]));
  for (const [yuva, adaylar] of Object.entries(v.adaylar)) {
    const [sid, i] = yuva.split(".");
    const m = sahneler[sid]?.medya?.[+i] || {};
    const sec = v.secim[yuva] || {};
    const kart = h("div", { class: "yuva" },
      h("div", { class: "yuva-ust" }, h("span", { class: "y-id" }, yuva), h("span", { class: "rozet" }, m.tur || ""),
        h("span", { class: "y-sorgu" }, "arama: ", h("b", {}, m.sorgu || "")), m.etiket ? h("span", { class: "daktilo soluk" }, m.etiket) : null),
      sahneler[sid]?.metin ? h("div", { class: "y-metin" }, "“" + sahneler[sid].metin + "”") : null);
    adaylar.forEach((a, ai) => {
      kart.append(h("div", { class: "aday" },
        h("div", { class: "aday-kareler" }, a.kareler.map(([t, adres], ki) => h("div", {
          class: "aday-kare" + (sec.aday === ai && (m.tur !== "klip" || sec.kare === ki) ? " secili" : ""),
          style: `background-image:url('${adres}')`,
          onclick: secilebilir ? async () => {
            try { const yeni = await api(`/api/proje/${p.slug}/sec`, { yuva, kod: m.tur === "klip" ? `${ai}${HARF[ki]}` : `${ai}` }); bildir(`${yuva} seçildi`); projeSayfasi(p.slug, "gorsel"); }
            catch (e) { bildir(e.message, true); }
          } : null,
        }, h("span", { class: "zaman" }, m.tur === "klip" ? `${ai}${HARF[ki]} · ${sure(t)}` : `#${ai}`)))),
        h("div", { class: "aday-bilgi" }, h("div", { class: "kaynak" }, a.kutuphane_id ? "KÜTÜPHANE · " + a.kaynak : a.kaynak),
          h("div", { class: "lisans" }, a.lisans || ""), h("div", {}, a.baslik || ""),
          a.sayfa ? h("a", { href: a.sayfa, target: "_blank" }, "kaynağı aç ↗") : null)));
    });
    kutu.append(kart);
  }
  return kutu;
}

function videoSekmesi(v, ad, bosBaslik, bosMetin, indir) {
  const p = v.proje;
  if (!v.dosyalar[ad]) return h("div", { class: "bos" }, h("h2", {}, bosBaslik), bosMetin);
  return h("div", {},
    h("div", { class: "video-kutu" }, h("video", { controls: true, preload: "metadata", src: `/dosya/${p.slug}/${ad}?v=${Date.now()}` })),
    indir ? h("div", { style: "display:flex;gap:10px;flex-wrap:wrap" },
      h("a", { class: "dugme birincil", href: `/dosya/${p.slug}/final.mp4`, download: "" }, "Videoyu indir"),
      v.dosyalar["altyazi.srt"] ? h("a", { class: "dugme", href: `/dosya/${p.slug}/altyazi.srt`, download: "" }, "Altyazı (.srt)") : null,
      v.dosyalar["kaynaklar.md"] ? h("a", { class: "dugme", href: `/dosya/${p.slug}/kaynaklar.md`, download: "" }, "Kaynak listesi") : null) : null);
}

// ------------------------------------------------ ayarlar
async function ayarlarSayfasi() {
  const a = await api("/api/ayarlar");
  const sag = (ad) => a.SES_SAGLAYICI === ad;
  const sesSec = (ad) => async () => { a.SES_SAGLAYICI = ad; await kaydet({ SES_SAGLAYICI: ad }, true); };
  const kaydet = async (veri, sessiz) => {
    try { Object.assign(a, await api("/api/ayarlar", veri)); if (!sessiz) bildir("Ayarlar kaydedildi."); ayarlarSayfasi(); }
    catch (e) { bildir(e.message, true); }
  };
  const anahtar = h("input", { type: "password", placeholder: a.anahtar_var ? "•••••••• (kayıtlı — değiştirmek için yazın)" : "API anahtarını yapıştırın", autocomplete: "off" });
  const sesId = h("input", { value: a.ELEVEN_SES_ID || "", placeholder: "ör. 21m00Tcm4TlvDq8ikWAM" });
  const model = h("select", {}, ["eleven_multilingual_v2", "eleven_v4", "eleven_v4_turbo", "eleven_turbo_v2_5", "eleven_flash_v2_5", "eleven_v3"].map((m) => h("option", { value: m, selected: a.ELEVEN_MODEL === m }, m)));
  const edgeSes = h("select", {}, ["en-US-AndrewNeural", "en-US-GuyNeural", "en-GB-RyanNeural", "de-DE-ConradNeural", "de-DE-KatjaNeural", "de-DE-FlorianMultilingualNeural", "de-DE-SeraphinaMultilingualNeural",
    "tr-TR-AhmetNeural", "tr-TR-EmelNeural"].map((m) => h("option", { value: m, selected: a.SES === m }, m)));
  const DENEME = { en: "By the spring of 1941, almost all of Europe had fallen. But one country upset every plan.",
                   de: "Im Frühjahr 1941 war fast ganz Europa gefallen. Doch ein Land durchkreuzte alle Pläne.",
                   tr: "1941 baharı. Avrupa'nın neredeyse tamamı düşmüştü. Ama bir ülke, herkesin hesabını bozdu." };
  const videoDil = h("select", { onchange: async (e) => { await kaydet({ VIDEO_DIL: e.target.value }); } },
    [["en", "İngilizce (English)"], ["de", "Almanca (Deutsch)"], ["tr", "Türkçe"]].map(([v, ad]) => h("option", { value: v, selected: (a.VIDEO_DIL || "en") === v }, ad)));
  const hiz = h("input", { value: a.SES_HIZ || "+0%" });
  const aiAnahtar = h("input", { type: "password", placeholder: a.ai33_anahtar_var ? "•••••••• (kayıtlı — değiştirmek için yazın)" : "ai33 API anahtarını yapıştırın", autocomplete: "off" });
  const naraAnahtar = h("input", { type: "password", placeholder: a.nara_anahtar_var ? "•••••••• (kayıtlı — değiştirmek için yazın)" : "NARA API anahtarını yapıştırın", autocomplete: "off" });
  const aiSes = h("input", { value: a.AI33_SES_ID || "", placeholder: "ör. elevenlabs_21m00Tcm4TlvDq8ikWAM" });
  const aiHiz = h("input", { type: "number", min: 0.5, max: 1.5, step: 0.05, value: a.AI33_HIZ ?? 1 });
  const aiKredi = h("span", { class: "soluk", style: "font-size:13px" });
  const aiModel = h("select", {}, ["eleven_multilingual_v2", "eleven_v4", "eleven_v4_turbo", "eleven_v3", "eleven_turbo_v2_5", "eleven_flash_v2_5"].map((m) => h("option", { value: m, selected: (a.AI33_MODEL || "eleven_multilingual_v2") === m }, m)));
  const hizaModel = h("select", {}, [["small", "small (hızlı)"], ["medium", "medium (daha doğru, ~2–3 kat yavaş)"]].map(([v, ad]) => h("option", { value: v, selected: (a.HIZALAMA_MODELI || "small") === v }, ad)));
  const gpAnahtar = h("input", { type: "password", placeholder: a.genaipro_anahtar_var ? "•••••••• (kayıtlı — değiştirmek için yazın)" : "GenAIPro API anahtarını yapıştırın", autocomplete: "off" });
  const gpSes = h("input", { value: a.GENAIPRO_SES_ID || "", placeholder: "ör. 21m00Tcm4TlvDq8ikWAM" });
  const gpModel = h("select", {}, ["eleven_v4", "eleven_v4_turbo", "eleven_v3", "eleven_multilingual_v2"].map((m) => h("option", { value: m, selected: (a.GENAIPRO_MODEL || "eleven_v4") === m }, m)));
  const gpKredi = h("span", { class: "soluk", style: "font-size:13px" });
  const SAGLAYICI_AD = { edge: "Edge TTS", elevenlabs: "ElevenLabs (doğrudan)", ai33: "ai33.pro", genaipro: "GenAIPro", chatterbox: "Chatterbox (yerel)" };
  const hazirMi = { edge: true, elevenlabs: a.anahtar_var && a.ELEVEN_SES_ID, ai33: a.ai33_anahtar_var && a.AI33_SES_ID,
                    genaipro: a.genaipro_anahtar_var && a.GENAIPRO_SES_ID, chatterbox: true };
  const deneMetin = h("textarea", { rows: 3 }, DENEME[a.VIDEO_DIL || "en"] || DENEME.en);
  const deneSes = h("audio", { controls: true, style: "width:100%;margin-top:10px;display:none" });
  const isci = h("input", { type: "number", min: 1, max: a.cekirdek, value: a.ISCI || "", placeholder: `otomatik (${a.cekirdek - 1})` });
  const EFEKTLER = [
    ["EFEKT_GENEL", "Genel güç", "Aşağıdakilerin hepsini birlikte ölçekler."],
    ["EFEKT_GREN", "Film greni", "%100 = ±12,8/255 ortalama sapma"],
    ["EFEKT_VINYET", "Vinyet", "%100 = köşelerde %62 kararma"],
    ["EFEKT_TITREME", "Parlaklık titremesi", "%100 = ±%3,5"],
    ["EFEKT_TOZ", "Toz zerreleri", "%100 = karelerin %35'inde 1–3 zerre"],
    ["EFEKT_CIZIK", "Dikey çizik", "%100 = karelerin %4'ünde"],
  ];
  const efekt = {};
  const efektSatiri = ([k, ad, ipucu]) => {
    const deger = h("span", { class: "kaydirici-deger" });
    const girdi = h("input", { type: "range", min: 0, max: 150, step: 5, value: Math.round((a[k] ?? 1) * 100) });
    const yaz = () => { deger.textContent = `%${girdi.value}`; };
    girdi.oninput = yaz; yaz(); efekt[k] = girdi;
    return h("div", { class: "alan kaydirici" + (k === "EFEKT_GENEL" ? " genel" : "") },
      h("label", {}, ad, deger), girdi, h("span", { class: "soluk ipucu" }, ipucu));
  };
  const efektAyarla = (genel) => { for (const [k] of EFEKTLER) efekt[k].value = k === "EFEKT_GENEL" ? genel : 100; for (const [k] of EFEKTLER) efekt[k].oninput(); };

  ana.replaceChildren(
    h("div", { class: "sayfa-ust" }, h("div", {}, h("div", { class: "ust-etiket" }, "YAPILANDIRMA"), h("h1", {}, "Ayarlar"),
      h("div", { class: "alt-baslik" }, "API anahtarı Windows Kimlik Bilgisi Yöneticisi'nde saklanır; proje klasörüne ya da OneDrive'a yazılmaz."))),
    h("div", { class: "ayar-izgara" },
      h("div", { class: "panel" }, h("h3", {}, "Seslendirme"), h("div", { class: "soluk" }, "Anlatımı hangi servis okusun? Seçim hemen kaydedilir."),
        h("div", { class: "alan" }, h("label", {}, "Video dili (yeni projeler)"), videoDil,
          h("span", { class: "soluk", style: "font-size:12.5px" }, "Senaryo, seslendirme, altyazı ve ekran yazıları bu dilde. Panel Türkçe kalır. “Metin ver” projelerinde dil metinden algılanır.")),
        h("div", { class: "secenekler uclu" },
          h("div", { class: "secenek" + (sag("edge") ? " secili" : ""), onclick: sesSec("edge") }, h("b", {}, "Edge TTS"), h("span", {}, "Ücretsiz, anahtar gerekmez. Deneme için.")),
          h("div", { class: "secenek" + (sag("elevenlabs") ? " secili" : ""), onclick: sesSec("elevenlabs") }, h("b", {}, "ElevenLabs"), h("span", {}, "Doğrudan api.elevenlabs.io (ElevenLabs anahtarı).")),
          h("div", { class: "secenek" + (sag("ai33") ? " secili" : ""), onclick: sesSec("ai33") }, h("b", {}, "ai33.pro"), h("span", {}, "OpenSpeaker aracılığıyla ElevenLabs vb. sesler (ai33 anahtarı).")),
          h("div", { class: "secenek" + (sag("genaipro") ? " secili" : ""), onclick: sesSec("genaipro") }, h("b", {}, "GenAIPro"), h("span", {}, "genaipro.io Labs üzerinden ElevenLabs sesleri (GenAIPro anahtarı).")),
          h("div", { class: "secenek" + (sag("chatterbox") ? " secili" : ""), onclick: sesSec("chatterbox") }, h("b", {}, "Chatterbox"), h("span", {}, "Yerel, ücretsiz (Masaüstü\\tts). EN: erkek_tok, ES: erkek_es."))),
        sag("edge")
          ? h("div", {},
            h("div", { class: "alan" }, h("label", {}, "Edge sesi"), edgeSes),
            h("div", { class: "alan" }, h("label", {}, "Hız (ör. +0%, -5%)"), hiz),
            h("div", { style: "margin-top:16px" }, h("button", { class: "dugme birincil", onclick: () => kaydet({ SES: edgeSes.value, SES_HIZ: hiz.value.trim() }) }, "Kaydet")))
          : h("p", { class: "soluk", style: "font-size:13px;margin-top:14px" },
              a.SES_SAGLAYICI === "chatterbox" ? "Chatterbox (yerel) kullanılıyor: Masaüstü\\tts motoru, kredi harcamaz. Ses ve klasör ayarlar.py → CHATTERBOX_*."
              : hazirMi[a.SES_SAGLAYICI] ? `${SAGLAYICI_AD[a.SES_SAGLAYICI]} kullanılıyor. Anahtar ve ses kimliği “${SAGLAYICI_AD[a.SES_SAGLAYICI]}” bölümünde.`
                : `⚠ ${SAGLAYICI_AD[a.SES_SAGLAYICI]} seçili ama anahtar ya da ses kimliği eksik — “${SAGLAYICI_AD[a.SES_SAGLAYICI]}” bölümünden girin.`)),
      h("div", { class: "panel" + (sag("genaipro") ? " vurgulu" : ""), id: "genaipro" }, h("h3", {}, "GenAIPro"),
        h("div", { class: "soluk" }, "genaipro.io Labs API. Karakter başına 1 kredi; seslendirmeden önce kredi kontrol edilir. Kullanmak için soldan “GenAIPro”yu seçin."),
        h("div", { class: "alan" }, h("label", {}, "GenAIPro API anahtarı"), gpAnahtar,
          h("span", { class: "durum-cip " + (a.genaipro_anahtar_var ? "var" : "yok") }, a.genaipro_anahtar_var ? (a.genaipro_anahtar_ortamda ? "✓ GENAIPRO_API_KEY ortam değişkeninden okunuyor" : "✓ kayıtlı") : "● henüz girilmedi")),
        h("div", { class: "alan" }, h("label", {}, `Ses kimliği (ElevenLabs voice ID) — ${({ en: "İngilizce", de: "Almanca", tr: "Türkçe" })[a.VIDEO_DIL || "en"]} videolar için`), gpSes,
          h("span", { class: "durum-cip " + (a.GENAIPRO_SES_ID ? "var" : "yok") }, a.GENAIPRO_SES_ID ? "✓ kayıtlı" : "● henüz girilmedi")),
        h("div", { class: "alan" }, h("label", {}, "Ses modeli (model_id)"), gpModel),
        h("div", { style: "display:flex;gap:10px;margin-top:16px;flex-wrap:wrap;align-items:center" },
          h("button", { class: "dugme birincil", onclick: () => kaydet({ GENAIPRO_SES_ID: gpSes.value.trim(), GENAIPRO_MODEL: gpModel.value, genaipro_api_anahtari: gpAnahtar.value }) }, "Kaydet"),
          a.genaipro_anahtar_var ? h("button", { class: "dugme", onclick: async (e) => {
            e.target.disabled = true; gpKredi.textContent = "kontrol ediliyor…";
            try { const r = await api("/api/genaipro-kredi"); gpKredi.textContent = `✓ anahtar geçerli · kalan kredi: ${Number(r.kredi).toLocaleString("tr-TR")}`; }
            catch (err) { gpKredi.textContent = ""; bildir(err.message, true); }
            e.target.disabled = false;
          } }, "Krediyi kontrol et") : null,
          a.genaipro_anahtar_var && !a.genaipro_anahtar_ortamda ? h("button", { class: "dugme", onclick: async () => { if (await onayIste("GenAIPro anahtarı silinsin mi?", "Kimlik Bilgisi Yöneticisi'nden kaldırılır.", "Sil")) kaydet({ genaipro_anahtar_sil: true }); } }, "Anahtarı sil") : null),
        h("div", { style: "margin-top:10px" }, gpKredi),
        h("p", { class: "soluk", style: "font-size:13px;margin-top:14px" }, "Ayarlar sabit: stability 0,5 · similarity 0,75 · style 0 · speed 1 · speaker boost açık. Kelime zamanları Whisper ile yerelde çıkarılır; seste atlanmış cümle bulunursa o bölüm bir kez yeniden üretilir.")),
      h("div", { class: "panel" + (sag("ai33") ? " vurgulu" : ""), id: "ai33" }, h("h3", {}, "ai33.pro"),
        h("div", { class: "soluk" }, "OpenSpeaker API (api.ai33.pro). Seslendirmede kullanmak için soldan “ai33.pro”yu seçin."),
        h("div", { class: "alan" }, h("label", {}, "ai33 API anahtarı"), aiAnahtar,
          h("span", { class: "durum-cip " + (a.ai33_anahtar_var ? "var" : "yok") }, a.ai33_anahtar_var ? (a.ai33_anahtar_ortamda ? "✓ ortam değişkeninden okunuyor" : "✓ kayıtlı") : "● henüz girilmedi")),
        h("div", { class: "alan" }, h("label", {}, `Ses kimliği (önekli) — ${({ en: "İngilizce", de: "Almanca", tr: "Türkçe" })[a.VIDEO_DIL || "en"]} videolar için`), aiSes,
          h("span", { class: "durum-cip " + (a.AI33_SES_ID ? "var" : "yok") }, a.AI33_SES_ID ? "✓ kayıtlı" : "● henüz girilmedi")),
        h("div", { class: "alan" }, h("label", {}, "Ses modeli (model_id)"), aiModel),
        h("div", { class: "alan" }, h("label", {}, "Hız (0,5–1,5)"), aiHiz),
        h("div", { class: "alan" }, h("label", {}, "Kelime zamanları (Whisper modeli)"), hizaModel),
        h("div", { style: "display:flex;gap:10px;margin-top:16px;flex-wrap:wrap;align-items:center" },
          h("button", { class: "dugme birincil", onclick: () => kaydet({ AI33_SES_ID: aiSes.value.trim(), AI33_MODEL: aiModel.value, HIZALAMA_MODELI: hizaModel.value, AI33_HIZ: Math.min(1.5, Math.max(0.5, +aiHiz.value || 1)), ai33_api_anahtari: aiAnahtar.value }) }, "Kaydet"),
          a.ai33_anahtar_var ? h("button", { class: "dugme", onclick: async (e) => {
            e.target.disabled = true; aiKredi.textContent = "kontrol ediliyor…";
            try { const r = await api("/api/ai33-kredi"); aiKredi.textContent = `✓ anahtar geçerli · kalan kredi: ${Number(r.kredi).toLocaleString("tr-TR")}`; }
            catch (err) { aiKredi.textContent = ""; bildir(err.message, true); }
            e.target.disabled = false;
          } }, "Krediyi kontrol et") : null,
          a.ai33_anahtar_var && !a.ai33_anahtar_ortamda ? h("button", { class: "dugme", onclick: async () => { if (await onayIste("ai33 anahtarı silinsin mi?", "Kimlik Bilgisi Yöneticisi'nden kaldırılır.", "Sil")) kaydet({ ai33_anahtar_sil: true }); } }, "Anahtarı sil") : null),
        h("div", { style: "margin-top:10px" }, aiKredi),
        h("p", { class: "soluk", style: "font-size:13px;margin-top:14px" }, "Ses kimliği sağlayıcı önekiyle yazılır: elevenlabs_<ElevenLabs ses kimliği>, minimax_…, clone_…, edge_… Öneksiz yazılan kimliğe elevenlabs_ eklenir. Anahtar Windows Kimlik Bilgisi Yöneticisi'nde saklanır.")),
      h("div", { class: "panel" + (sag("elevenlabs") ? " vurgulu" : ""), id: "elevenlabs" }, h("h3", {}, "ElevenLabs (doğrudan)"),
        h("div", { class: "soluk" }, "Yalnızca ElevenLabs'in kendi anahtarı içindir (api.elevenlabs.io). ai33 anahtarı buraya değil, “ai33.pro” bölümüne girilir."),
        h("div", { class: "alan" }, h("label", {}, "API anahtarı"), anahtar,
          h("span", { class: "durum-cip " + (a.anahtar_var ? "var" : "yok") }, a.anahtar_var ? (a.anahtar_ortamda ? "✓ ortam değişkeninden okunuyor" : "✓ kayıtlı") : "● henüz girilmedi")),
        h("div", { class: "alan" }, h("label", {}, "Ses kimliği (voice ID)"), sesId,
          h("span", { class: "durum-cip " + (a.ELEVEN_SES_ID ? "var" : "yok") }, a.ELEVEN_SES_ID ? "✓ kayıtlı" : "● henüz girilmedi")),
        h("div", { class: "alan" }, h("label", {}, "Model"), model),
        h("div", { style: "display:flex;gap:10px;margin-top:16px;flex-wrap:wrap" },
          h("button", { class: "dugme birincil", onclick: () => kaydet({ ELEVEN_SES_ID: sesId.value.trim(), ELEVEN_MODEL: model.value, api_anahtari: anahtar.value }) }, "Kaydet"),
          a.anahtar_var && !a.anahtar_ortamda ? h("button", { class: "dugme", onclick: async () => { if (await onayIste("Anahtar silinsin mi?", "Kimlik Bilgisi Yöneticisi'nden kaldırılır.", "Sil")) kaydet({ anahtar_sil: true }); } }, "Anahtarı sil") : null),
        h("p", { class: "soluk", style: "font-size:13px;margin-top:14px" }, "Anahtar Windows Kimlik Bilgisi Yöneticisi'nde saklanır; proje klasörüne ya da OneDrive'a yazılmaz. Ses kimliği ElevenLabs'te Voices → sesin yanındaki “ID” düğmesinden kopyalanır.")),
      h("div", { class: "panel" }, h("h3", {}, "Ses denemesi"), h("div", { class: "soluk" }, "Kayıtlı ayarlarla kısa bir örnek üretir."),
        h("div", { class: "alan" }, deneMetin),
        h("button", { class: "dugme", style: "margin-top:12px", onclick: async (e) => {
          e.target.disabled = true; e.target.textContent = "Üretiliyor…";
          try { const r = await api("/api/ses-dene", { metin: deneMetin.value }); deneSes.src = r.mp3; deneSes.style.display = ""; deneSes.play(); }
          catch (err) { bildir(err.message, true); }
          e.target.disabled = false; e.target.textContent = "▶ Dinle";
        } }, "▶ Dinle"), deneSes),
      h("div", { class: "panel" }, h("h3", {}, "Render ve kaynaklar"),
        h("div", { class: "alan" }, h("label", {}, "Kullanılacak çekirdek"), isci),
        h("div", { class: "alan" }, h("label", {}, "CC “türetilemez” (ND) lisanslar"),
          h("select", { id: "nd" }, h("option", { value: "0", selected: !a.IZIN_ND }, "Reddet (önerilen)"), h("option", { value: "1", selected: a.IZIN_ND }, "Kabul et"))),
        h("div", { class: "alan" }, h("label", {}, "NARA API anahtarı"), naraAnahtar,
          h("span", { class: "durum-cip " + (a.nara_anahtar_var ? "var" : "yok") }, a.nara_anahtar_var ? (a.nara_anahtar_ortamda ? "✓ ortam değişkeninden okunuyor" : "✓ kayıtlı") : "● henüz girilmedi")),
        h("div", { style: "display:flex;gap:10px;margin-top:16px;flex-wrap:wrap" },
          h("button", { class: "dugme birincil", onclick: () => kaydet({ ISCI: isci.value ? +isci.value : null, IZIN_ND: document.getElementById("nd").value === "1", nara_api_anahtari: naraAnahtar.value }) }, "Kaydet"),
          a.nara_anahtar_var && !a.nara_anahtar_ortamda ? h("button", { class: "dugme", onclick: async () => { if (await onayIste("NARA anahtarı silinsin mi?", "Kimlik Bilgisi Yöneticisi'nden kaldırılır.", "Sil")) kaydet({ nara_anahtar_sil: true }); } }, "Anahtarı sil") : null),
        h("p", { class: "soluk", style: "font-size:13px;margin-top:14px" }, "Kaynaklar: Internet Archive, NARA ve Wikimedia Commons. NARA anahtarı varsa NARA kataloğu doğrudan aranır (yoksa yalnız eksik Internet Archive aynası). YouTube, British Pathé, Wochenschau, renklendirilmiş görüntüler, kurmaca filmler ve ticari restorasyon kopyaları otomatik elenir. Anahtar Windows Kimlik Bilgisi Yöneticisi'nde saklanır.")),
      h("div", { class: "panel" }, h("h3", {}, "Eskitme efektleri"),
        h("div", { class: "soluk" }, "Bir sonraki önizleme ve son renderda uygulanır. Uygulanan güç = genel × efektin kendi değeri."),
        ...EFEKTLER.map(efektSatiri),
        h("div", { style: "display:flex;gap:8px;margin-top:16px;flex-wrap:wrap" },
          h("button", { class: "dugme birincil", onclick: () => kaydet(Object.fromEntries(EFEKTLER.map(([k]) => [k, +efekt[k].value / 100]))) }, "Kaydet"),
          ...[100, 70, 50].map((g) => h("button", { class: "dugme", onclick: () => efektAyarla(g) }, `Hepsi %${g}`))))));
}

// ------------------------------------------------ kütüphane
async function kutuphaneSayfasi() {
  const k = await api("/api/kutuphane");
  ana.replaceChildren(
    h("div", { class: "sayfa-ust" }, h("div", {}, h("div", { class: "ust-etiket" }, "BİRİKEN ARŞİV"), h("h1", {}, "Kütüphane"),
      h("div", { class: "alt-baslik" }, "İndirilen her görsel ve klip burada birikir; yeni videolarda önce buradan aday önerilir."))),
    h("div", { class: "istatistik" },
      h("div", { class: "ist" }, h("div", { class: "d" }, k.toplam), h("div", { class: "e" }, "öğe")),
      h("div", { class: "ist" }, h("div", { class: "d" }, k.klip), h("div", { class: "e" }, "klip")),
      h("div", { class: "ist" }, h("div", { class: "d" }, k.foto), h("div", { class: "e" }, "fotoğraf"))),
    k.ogeler.length ? h("div", { class: "kut-izgara" }, k.ogeler.map((o) => h("div", { class: "kut-oge" },
      o.tur === "klip" ? h("video", { class: "medya", src: o.dosya, muted: true, preload: "metadata", loop: true,
        onmouseenter: (e) => e.target.play(), onmouseleave: (e) => e.target.pause() })
        : h("div", { class: "medya", style: `background-image:url('${o.dosya}')` }),
      h("div", { class: "bilgi" }, h("b", {}, o.baslik || o.id), `${o.kaynak} · ${o.lisans || ""}`,
        o.projeler.length ? h("div", {}, "Kullanıldı: " + o.projeler.join(", ")) : null,
        o.sayfa ? h("div", {}, h("a", { href: o.sayfa, target: "_blank" }, "kaynak ↗")) : null))))
      : h("div", { class: "bos" }, h("h2", {}, "Kütüphane boş"), "İlk önizleme render'ında seçilen görseller buraya iner."));
}

git();
setInterval(() => { if (!durum.proje) kenarYenile(); }, 8000);
