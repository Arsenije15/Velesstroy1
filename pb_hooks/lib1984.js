/// <reference path="../pb_data/types.d.ts" />
// VELESSTROY 1.9.84 — «📍 Где лежит» у позиции заявки: флажки карты склада по поставщику + № УПД позиции (как проверка акта)
// и по названию материала — без ограничения по дате (флажок мог появиться и до заявки, и после).
function rows(app, sql, model, P) { const R = arrayOf(new DynamicModel(model)); const q = app.db().newQuery(sql); if (P) q.bind(P); q.all(R); return JSON.parse(JSON.stringify(R)); }
const X = () => require(`${__hooks}/lib_ext.js`);
const Z = () => require(`${__hooks}/lib19.js`);
const MODEL = { id: "", no: 0, material: "", items: "", zone: "", upd: "", photo: "", note: "", created: "", sup: "", rno: "" };
function jparse(s) { try { const v = JSON.parse(s || "[]"); return Array.isArray(v) ? v : []; } catch (_) { return []; } }
const digits = (k) => String(k || "").replace(/^[А-Я]+/, "");
// старые флажки без приёмки: «УПД № 9573 — ТЕХНОСОНУС»
function legacy(material) {
  const m = /УПД\s*№?\s*([^\s—–]+(?:\s+[^\s—–]+)?)\s*(?:[—–]\s*(.*))?$/i.exec(String(material || ""));
  return m ? { num: String(m[1] || "").replace(/[.,;]$/, ""), sup: m[2] ? m[2].trim() : "" } : { num: "", sup: "" };
}
function pool(app) {
  const F = rows(app, "SELECT f.id AS id, COALESCE(f.no,0) AS no, COALESCE(f.material,'') AS material, COALESCE(f.items,'') AS items, COALESCE(f.zone,'') AS zone, " +
    "COALESCE(f.upd,'') AS upd, COALESCE(f.photo,'') AS photo, COALESCE(f.note,'') AS note, f.created AS created, COALESCE(r.supplier,'') AS sup, COALESCE(r.upd_number,'') AS rno " +
    "FROM smap_flags f LEFT JOIN receipts r ON r.id = f.receipt WHERE COALESCE(f.icon,'') = '' ORDER BY f.created DESC LIMIT 3000", MODEL);
  const P = { F: [], byKey: {}, byDig: {}, M: [], IX: {} };
  F.forEach((f) => {
    const lg = legacy(f.material), upd = f.upd || f.rno || lg.num, sup = f.sup || lg.sup;
    const o = { id: f.id, no: f.no, zone: f.zone, note: f.note, created: f.created, upd, sup, sk: X().supplierKey(sup), ph: jparse(f.photo).slice(0, 3), n_ph: jparse(f.photo).length,
      items: jparse(f.items).filter((x) => x && x.m), material: f.material };
    o.keys = X().updKeys(upd);
    const k = P.F.length; P.F.push(o);
    o.keys.forEach((key) => { (P.byKey[key] = P.byKey[key] || []).push(k); const d = digits(key); if (d.length >= 3) (P.byDig[d] = P.byDig[d] || []).push(k); });
    const mats = o.items.length ? o.items : (o.material && !/^УПД/i.test(o.material) ? [{ m: o.material, q: "", u: "" }] : []);
    mats.forEach((x) => {
      const T = Z().toks(x.m), j = P.M.length;
      P.M.push({ k, m: x.m, q: x.q || "", u: x.u || "", T, S: Z().tokset(x.m) });
      T.filter((w) => w.length >= 4 && !/^\d/.test(w)).forEach((w) => { const p = w.slice(0, 5); (P.IX[p] = P.IX[p] || []).push(j); });
    });
  });
  return P;
}
function poolCached(app) {
  const one = (sql) => { const r = rows(app, sql, { v: "" }); return r.length ? r[0].v : ""; };
  const s = one("SELECT COALESCE(MAX(updated),'') || ':' || COUNT(*) AS v FROM smap_flags") + "|" + one("SELECT COALESCE(MAX(updated),'') || ':' || COUNT(*) AS v FROM receipts");
  const st = app.store(), c = st.get("vs_flagpool");
  if (c && c.s === s && Date.now() - c.t < 3600 * 1000) { try { return JSON.parse(c.v); } catch (_) {} }
  const v = pool(app); st.set("vs_flagpool", { s, t: Date.now(), v: JSON.stringify(v) }); return v;   // строкой — между запросами без сюрпризов
}
// флажки, где лежит позиция: {material, supplier, supply_doc}
function whereOne(P, it) {
  const mat = String(it.material || ""), A = Z().toks(mat), SA = Z().tokset(mat), out = {};
  const hit = (k, x, why, s) => { const f = P.F[k]; const prev = out[f.id];
    if (prev && (prev.why === "УПД" || why !== "УПД") && prev.s >= s) return;
    out[f.id] = { flag: f.id, no: f.no, zone: f.zone, note: f.note, created: f.created, upd: f.upd, sup: f.sup, ph: f.ph, n_ph: f.n_ph, n_items: f.items.length,
      m: x ? x.m : f.material, q: x ? x.q || "" : "", u: x ? x.u || "" : "", why, s: Math.round(s * 100) / 100 }; };
  // 1) поставщик + № УПД позиции (как проверка акта: номер совпал, поставщик совпал; без поставщика — только точный номер)
  const uk = X().updKeys(it.supply_doc || ""), isk = X().supplierKey(it.supplier || "");
  if (uk.length) {
    const C = {};
    uk.forEach((key) => { (P.byKey[key] || []).forEach((k) => { C[k] = C[k] || "exact"; }); const d = digits(key); if (d.length >= 3) (P.byDig[d] || []).forEach((k) => { C[k] = C[k] || "dig"; }); });
    Object.keys(C).forEach((k) => {
      const f = P.F[k];
      const ok = isk && f.sk ? X().supplierMatch(isk, f.sk) : C[k] === "exact" && !(isk && f.sk);
      if (!ok) return;
      const its = f.items.map((x) => ({ x, s: A.length ? (Z().simT(A, Z().tokset(x.m)) + Z().simT(Z().toks(x.m), SA)) / 2 : 0 })).sort((a, b) => b.s - a.s);
      hit(+k, its.length ? its[0].x : null, "УПД", 1 + (its.length ? its[0].s : 0));
    });
  }
  // 2) по названию материала (слова в любом порядке)
  if (A.length >= 2) {
    const C = {};
    A.filter((w) => w.length >= 4 && !/^\d/.test(w)).forEach((w) => (P.IX[w.slice(0, 5)] || []).forEach((j) => { C[j] = 1; }));
    Object.keys(C).forEach((j) => { const x = P.M[j]; const s = (Z().simT(A, x.S) + Z().simT(x.T, SA)) / 2; if (s >= 0.72) hit(x.k, x, "материал", s); });
  }
  // УПД — первым; дальше по сходству; при равенстве — раньше поставленный (сначала старый материал)
  return Object.keys(out).map((k) => out[k]).sort((a, b) => (b.s - a.s) || (a.created < b.created ? -1 : 1)).slice(0, 4);
}
function where(app, items) { const P = poolCached(app); return (items || []).map((it) => whereOne(P, it || {})); }
// для уведомлений «📍 где материал по моей заявке»: совпал ли флажок с позицией по УПД и поставщику
function updHit(f, supplyDoc, supplier) {
  const uk = X().updKeys(supplyDoc || ""); if (!uk.length) return false;
  const lg = legacy(f.material), fk = X().updKeys(f.upd || f.rno || lg.num); if (!fk.length) return false;
  const isk = X().supplierKey(supplier || ""), fsk = X().supplierKey(f.sup || lg.sup);
  const exact = uk.some((k) => fk.indexOf(k) >= 0), dig = exact || uk.some((k) => digits(k).length >= 3 && fk.some((q) => digits(q) === digits(k)));
  return isk && fsk ? dig && X().supplierMatch(isk, fsk) : exact;
}
module.exports = { where, whereOne, pool, poolCached, updHit, legacy };
