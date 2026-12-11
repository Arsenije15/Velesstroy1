/// <reference path="../pb_data/types.d.ts" />
// VELESSTROY 1.9.71 — номенклатурный номер из МПЗ к позиции заявки: 🟢 уверенно / запомнено, 🟡 несколько вариантов — выбрать, ⚪ нет — вписать
function rows(app, sql, model, P) { const R = arrayOf(new DynamicModel(model)); const q = app.db().newQuery(sql); if (P) q.bind(P); q.all(R); return JSON.parse(JSON.stringify(R)); }
const norm = (s) => String(s || "").toLowerCase().replace(/ё/g, "е").replace(/(\d)\s*[xх×*]\s*(?=\d)/g, "$1x").replace(/,/g, ".").replace(/[^0-9a-zа-я.x]+/g, " ").replace(/\s+/g, " ").trim();
const toks = (s) => norm(s).split(" ").filter((t) => t.length >= 2 || /\d/.test(t));
const isNum = (t) => /\d/.test(t);

// 1.9.102: артикул / код поставщика (8x10PVC630DBL, «код 27281208») — в 1С их нет: не искать по ним и не требовать их
const isArt = (t) => (/[a-zа-я]/.test(t) && /\d/.test(t) && t.length >= 7 && !/^[\dx.]+(мм|м2|м3|м|кг|т|л)?$/.test(t)) || /^\d{7,}$/.test(t);
const cleanMat = (s) => String(s || "").replace(/\(\s*(код|арт\.?|артикул)[^)]*\)/gi, " ");
function cands(app, material) {
  const T0 = toks(material); if (!T0.length) return [];
  const T = toks(cleanMat(material)).filter((t) => !isArt(t)); if (!T.length) T.push(...T0);
  // для поиска — самые «редкие» слова: с цифрами и длинные
  const key = T.slice().sort((a, b) => (isNum(b) - isNum(a)) || (b.length - a.length)).slice(0, 3);
  const P = {}; const W = key.map((t, i) => { P["t" + i] = "%" + t.replace(/[x.]/g, "_") + "%"; return "search_lc LIKE {:t" + i + "}"; });
  let R = rows(app, "SELECT COALESCE(code,'') AS code, COALESCE(name,'') AS name, COALESCE(unit,'') AS unit, COALESCE(qty_end,0) AS q FROM mpz_stock WHERE " + W.join(" AND ") + " LIMIT 300", { code: "", name: "", unit: "", q: 0.5 }, P);
  if (!R.length && key.length > 1) { const P2 = { t0: P.t0 }; R = rows(app, "SELECT COALESCE(code,'') AS code, COALESCE(name,'') AS name, COALESCE(unit,'') AS unit, COALESCE(qty_end,0) AS q FROM mpz_stock WHERE search_lc LIKE {:t0} LIMIT 300", { code: "", name: "", unit: "", q: 0.5 }, P2); }
  // 1.9.102: всё ещё пусто — первое слово (что это: «тент») + размер
  if (!R.length) { const w = T.find((t) => !isNum(t) && t.length >= 3), d = T.find(isNum);
    if (w && d) R = rows(app, "SELECT COALESCE(code,'') AS code, COALESCE(name,'') AS name, COALESCE(unit,'') AS unit, COALESCE(qty_end,0) AS q FROM mpz_stock WHERE search_lc LIKE {:a} AND search_lc LIKE {:b} LIMIT 300", { code: "", name: "", unit: "", q: 0.5 }, { a: "%" + w + "%", b: "%" + d.replace(/[x.]/g, "_") + "%" }); }
  const by = {};
  R.filter((r) => r.code).forEach((r) => { const k = r.code + "|" + r.name; if (!by[k]) by[k] = { code: r.code, name: r.name, unit: r.unit, qty: 0 }; by[k].qty += r.q || 0; });
  const nm = norm(material); const NT = T.filter(isNum);
  return Object.keys(by).map((k) => by[k]).map((c) => {
    const cn = norm(c.name); const CT = cn.split(" ");
    let hit = 0; T.forEach((t) => { if (CT.indexOf(t) >= 0) hit += 1; else if (cn.indexOf(t) >= 0) hit += 0.7; });
    const numsOk = NT.every((t) => CT.indexOf(t) >= 0 || cn.indexOf(t) >= 0);
    const extra = Math.max(0, CT.length - T.length);
    c.score = cn === nm ? 1 : Math.round((hit / T.length) * (numsOk ? 1 : 0.6) * (1 - Math.min(0.3, extra * 0.03)) * 1000) / 1000;
    // 1.9.102: и с другой стороны — сколько слов названия в 1С есть в заявке (у поставщика название длиннее: «полог, влагостойкой, синий…»)
    const CW = CT.filter((t) => t.length >= 2 || isNum(t)), mn = norm(cleanMat(material)), MT = mn.split(" ");
    if (CW.length) { let h2 = 0; CW.forEach((t) => { if (MT.indexOf(t) >= 0) h2 += 1; else if (mn.indexOf(t) >= 0) h2 += 0.7; });
      const n2 = CW.filter(isNum).every((t) => MT.indexOf(t) >= 0 || mn.indexOf(t) >= 0) && NT.filter((t) => !isArt(t)).some((t) => CT.indexOf(t) >= 0 || cn.indexOf(t) >= 0);
      const s2 = Math.min(0.9, Math.round((h2 / CW.length) * (n2 ? 1 : 0.5) * 1000) / 1000);   // не выше 0,9 — только «выберите», не «уверенно»
      if (s2 > c.score) c.score = s2; }
    return c;
  }).filter((c) => c.score >= 0.5).sort((a, b) => b.score - a.score || b.qty - a.qty).slice(0, 8);
}
function memo(app, material) { try { const r = app.findFirstRecordByFilter("mpz_memo", "key = {:k}", { k: norm(material).slice(0, 500) }); return { code: r.getString("code"), name: r.getString("name") }; } catch (_) { return null; } }
function suggest(app, material) {
  const m = memo(app, material); const C = cands(app, material);
  if (m && m.code) return { state: "saved", code: m.code, name: m.name, cands: C };
  if (C.length && (C[0].score === 1 || (C[0].score >= 0.95 && (C.length === 1 || C[1].score < C[0].score - 0.15)))) return { state: "sure", code: C[0].code, name: C[0].name, cands: C };
  if (C.length) return { state: "multi", code: "", name: "", cands: C };
  return { state: "none", code: "", name: "", cands: [] };
}
// по заявке: что уже стоит у позиций и что предлагает МПЗ
function forRequest(app, rid) {
  return app.findRecordsByFilter("request_items", "request = {:r}", "sort", 0, 0, { r: rid }).map((it) => {
    const s = suggest(app, it.getString("material"));
    return { id: it.id, material: it.getString("material"), unit: it.getString("unit"), issued: it.getFloat("qty_issued"), mpz_code: it.getString("mpz_code"), mpz_name: it.getString("mpz_name"),
      state: it.getString("mpz_code") ? "set" : s.state, sug: { code: s.code, name: s.name }, cands: s.cands };
  });
}
// сохранить выбор по позициям; remember — запомнить для этого материала
function setCodes(app, a, b) {
  const L = require(`${__hooks}/lib.js`); const list = Array.isArray(b.items) ? b.items : []; let n = 0; let rid = "";
  app.runInTransaction((tx) => {
    list.forEach((x) => {
      const it = tx.findRecordById("request_items", String(x.id || "")); rid = it.getString("request");
      const code = String(x.code || "").trim().slice(0, 100), name = String(x.name || "").trim().slice(0, 500);
      if (code === it.getString("mpz_code") && name === it.getString("mpz_name")) return;
      it.set("mpz_code", code); it.set("mpz_name", name); tx.save(it); n++;
      if (code && x.remember !== false) {
        const k = norm(it.getString("material")).slice(0, 500); if (!k) return;
        let m; try { m = tx.findFirstRecordByFilter("mpz_memo", "key = {:k}", { k }); } catch (_) { m = new Record(tx.findCollectionByNameOrId("mpz_memo")); m.set("key", k); }
        m.set("code", code); m.set("name", name); m.set("by_name", L.userName(a)); tx.save(m);
      }
    });
    if (n && rid) { const r = tx.findRecordById("requests", rid); L.log(tx, a, "mpz_code", "requests", rid, "Заявка № " + r.getString("number") + ": номенклатурные номера МПЗ — " + n + " поз.", {}); }
  });
  return { saved: n };
}
// автоматически — только уверенные и запомненные (при передаче в учёт / в реестр)
function autoFill(app, rid) {
  let n = 0;
  app.findRecordsByFilter("request_items", "request = {:r} && mpz_code = ''", "sort", 0, 0, { r: rid }).forEach((it) => {
    const s = suggest(app, it.getString("material"));
    if ((s.state === "sure" || s.state === "saved") && s.code) { it.set("mpz_code", s.code); it.set("mpz_name", s.name); app.save(it); n++; }
  });
  return n;
}
module.exports = { norm, cands, suggest, forRequest, setCodes, autoFill };
