// VELESSTROY 1.9.93 — закрытие заявки (своей и чужой): по каждой позиции ном. № МПЗ (🟢 уверенно / 🟡 выберите / вписать)
// и откуда взят материал — партия (флажок карты склада: дата прихода, поставщик, УПД, место). Не обязательно: можно пропустить.
const n3 = (v) => Math.round((+v || 0) * 1000) / 1000;
function dmy(s) { const m = /^(\d{4})-(\d{2})-(\d{2})/.exec(String(s || "")); return m ? m[3] + "." + m[2] + "." + m[1] : ""; }
function label(h) {
  return [dmy(h.created), h.sup || "", h.upd ? "УПД " + h.upd : "", h.zone ? h.zone : "", h.no ? "флажок №" + h.no : ""].filter(Boolean).join(" · ") + (h.q ? " — " + h.q + (h.u ? " " + h.u : "") : "");
}
function forClose(app, rid) {
  const M = require(`${__hooks}/lib1971m.js`).forRequest(app, rid);
  const W = require(`${__hooks}/lib1984.js`); const P = W.poolCached(app);
  return M.map((x) => {
    const it = app.findRecordById("request_items", x.id);
    let src = []; try { src = JSON.parse(it.getString("src") || "[]") || []; } catch (_) { src = []; }
    const hits = W.whereOne(P, { material: it.getString("material"), supplier: it.getString("supplier"), supply_doc: it.getString("supply_doc") });
    return Object.assign(x, { project_name: it.getString("project_name"), name1c: it.getString("name1c"), rd: it.getString("rd"), supplier: it.getString("supplier"), supply_doc: it.getString("supply_doc"),
      ordered: n3(it.getFloat("qty_ordered")), src: Array.isArray(src) ? src : [],
      sources: hits.map((h) => ({ flag: h.flag, label: label(h), why: h.why, first: !!h.first, old: !!h.old })) });
  });
}
// сохранить: ном. № (как «🔢 Ном. № МПЗ») и откуда взято — [{flag, label, qty}]
function save(app, a, b) {
  const L = require(`${__hooks}/lib.js`); const list = (Array.isArray(b.items) ? b.items : []).slice(0, 400);
  const r1 = require(`${__hooks}/lib1971m.js`).setCodes(app, a, { items: list.filter((x) => x && x.id && (x.code !== undefined || x.name !== undefined)).map((x) => ({ id: x.id, code: x.code || "", name: x.name || "", remember: x.remember !== false })) });
  let n = 0, rid = "";
  app.runInTransaction((tx) => {
    list.forEach((x) => {
      if (!x || !x.id || !Array.isArray(x.src)) return;
      const it = tx.findRecordById("request_items", String(x.id)); rid = it.getString("request");
      const src = x.src.slice(0, 6).map((s) => ({ flag: L.str(s && s.flag).slice(0, 40), label: L.str(s && s.label).slice(0, 300), qty: s && s.qty !== "" && s.qty != null && isFinite(+String(s.qty).replace(",", ".")) ? n3(String(s.qty).replace(",", ".")) : null }))
        .filter((s) => s.label);
      const txt = src.map((s) => s.label.replace(/ — [^—]*$/, "") + (s.qty != null ? " — " + s.qty + (it.getString("unit") ? " " + it.getString("unit") : "") : "")).join("; ").slice(0, 2000);
      if (txt === it.getString("src_text")) return;
      it.set("src", src); it.set("src_text", txt); tx.save(it); n++;
    });
    if (n && rid) { const r = tx.findRecordById("requests", rid); L.log(tx, a, "close_src", "requests", rid, "Заявка № " + r.getString("number") + ": откуда взят материал — " + n + " поз.", {}); }
  });
  return { saved: r1.saved, src: n };
}
module.exports = { forClose, save, label };
