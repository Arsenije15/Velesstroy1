/// <reference path="../pb_data/types.d.ts" />
// VELESSTROY 1.9.109 — 📥 Вечерний отчёт: строки «№ · поз · материал · выдано · ед · откуда · кто выдал · дата · заметка»
// 🟢 заявка есть → журнал «🤝 Чужие» (поле «Откуда»); 🔴 заявки нет → «⏳ Ждут заявки», запишется само, когда заявку заведут
// 1.9.113: «выдано» в отчёте = ВСЕГО выдано по позиции (переписывают то, что стоит на заявке сейчас) → записывается только разница
//          с уже записанным («было 5 → на листе 9 → +4»); на листе столько же или меньше — ничего не пишется (⚪), без блокировок
const r3 = (x) => Math.round(x * 1000) / 1000;
const normNo = (no) => String(no || "").toUpperCase().replace(/[^0-9A-ZА-ЯЁ]/g, "");
const DASH = /^[\s—–\-−_.]*$/;
function num(s) {
  s = String(s || "").replace(/\s+/g, "").replace(/,/g, ".");
  if (!s) return NaN;
  if (/^[\d.]+(\+[\d.]+)+$/.test(s)) return r3(s.split("+").reduce((a, x) => a + parseFloat(x), 0));   /* «144+72» = 216 */
  return /^\d+(\.\d+)?$/.test(s) ? parseFloat(s) : NaN;
}
function isoDate(s, def) {
  s = String(s || "").trim(); let m = s.match(/^(\d{1,2})\.(\d{1,2})\.(\d{2,4})$/);
  if (m) { const y = m[3].length === 2 ? "20" + m[3] : m[3]; return y + "-" + ("0" + m[2]).slice(-2) + "-" + ("0" + m[1]).slice(-2); }
  m = s.match(/^\d{4}-\d{2}-\d{2}/); return m ? m[0] : def;
}
// разбор текста отчёта; колонки: № · поз · материал · выдано · ед · откуда · кто выдал · дата · заметка (можно короче: «7401 1 20 Ангар»)
function parse(text, def) {
  const out = [], lines = String(text || "").replace(/\r/g, "").split("\n");
  lines.forEach((raw, i) => {
    const s = raw.trim(); if (!s || s[0] === "#") return;
    let c;
    if (raw.indexOf("\t") >= 0) c = raw.split("\t").map((x) => x.trim());
    else if (/[;·|]/.test(s)) c = s.split(/\s*[;·|]\s*/);
    else { const m = s.match(/^(\S+)\s+(\d{1,3})\s+(\S+)\s*(.*)$/); if (!m) { out.push({ line: i + 1, raw: s, err: "Не понял строку. Нужно: № заявки · позиция · количество" }); return; } c = [m[1], m[2], "", m[3], "", m[4]]; }
    if (/заявк|^№/i.test(c[0]) && !/\d{3}/.test(c[0])) return;   /* заголовок */
    const o = { line: i + 1, raw: s.slice(0, 300), no: String(c[0] || "").replace(/^№\s*/, "").trim(), pos: parseInt(c[1], 10), mat: (c[2] || "").slice(0, 1500), qtyRaw: c[3] || "", unit: (c[4] || "").slice(0, 30),
      src: (c[5] || "").slice(0, 200), kp: (c[6] || "").slice(0, 200), date: isoDate(c[7], def), note: (c[8] || "").slice(0, 1000) };
    if (DASH.test(o.qtyRaw)) { o.skip = 1; out.push(o); return; }   /* «—» = не выдано */
    o.qty = num(o.qtyRaw);
    if (!normNo(o.no)) o.err = "Нет номера заявки";
    else if (!(o.pos > 0)) o.err = "Нет номера позиции";
    else if (!(o.qty > 0)) o.err = "Количество «" + o.qtyRaw + "» — не число";
    else if (o.qty > 1e7) o.err = "Невозможно большое количество";
    if (!isFinite(o.qty)) o.qty = null;   /* NaN не уходит в JSON */
    out.push(o);
  });
  return out;
}
const rkey = (o) => [normNo(o.no), o.pos, o.qty, o.date, String(o.src || "").toLowerCase()].join("|");
const stem = (w) => (w.length > 5 ? w.slice(0, -2) : w);
const words = (s) => (String(s || "").toLowerCase().replace(/ё/g, "е").match(/[a-zа-я]{3,}|\d+/g) || []).map(stem);
function alike(a, b) { const A = words(a); if (!A.length) return true; const B = new Set(words(b)); return A.some((w) => B.has(w)); }
function reqOf(app, no) {
  const L = app.findRecordsByFilter("requests", "number_norm = {:n} && status != 'cancelled'", "-created", 5, 0, { n: normNo(no) });
  if (!L.length) return null;
  return L.find((r) => r.getString("keeper")) || { own: L[0] };
}
const itemsOf = (app, r) => app.findRecordsByFilter("request_items", "request = {:r}", "sort,created", 0, 0, { r: r.id });
function seen(app, key) {
  return app.findRecordsByFilter("foreign_issues", "rkey = {:k}", "", 1, 0, { k: key }).length > 0 ||
    app.findRecordsByFilter("foreign_pending", "rkey = {:k} && status != 'del'", "", 1, 0, { k: key }).length > 0;
}
// классификация строк (без записи)
function classify(app, rows, add) {   /* add = прибавкой (чат: «выдал 5»), иначе — «всего на листе» (вечерний отчёт) */
  const cache = {}, batchSeen = {};
  rows.forEach((o) => {
    if (o.err || o.skip) return;
    o.key = rkey(o);
    if (batchSeen[o.key] || seen(app, o.key)) { o.st = "dup"; return; }
    batchSeen[o.key] = 1;
    const n = normNo(o.no);
    if (!(n in cache)) { const r = reqOf(app, o.no); cache[n] = r ? (r.own ? { own: r.own } : { r: r, its: itemsOf(app, r) }) : null; }
    const c = cache[n];
    if (!c) { o.st = "wait"; o.why = "нет заявки"; return; }
    if (c.own) { o.st = "own"; return; }
    o.number = c.r.getString("number"); o.closed = c.r.getString("status") !== "open";
    const it = c.its[o.pos - 1];
    if (!it) { o.st = "wait"; o.why = "в заявке " + c.its.length + " поз., нет поз. " + o.pos; return; }
    o.item = it.id; o.itemName = it.getString("material"); o.itemUnit = it.getString("unit"); o.ordered = it.getFloat("qty_ordered"); o.issued = it.getFloat("qty_issued");
    /* 1.9.113: на листе — всего; пишем разницу с уже записанным (и с предыдущими строками этой же вставки) */
    c.used = c.used || {}; const base = r3(o.issued + (c.used[it.id] || 0));
    if (!add) { o.total = o.qty; o.base = base; if (o.total <= base + 1e-9) { o.st = "dup"; o.less = o.total < base - 1e-9; return; } o.qty = r3(o.total - base); }
    c.used[it.id] = r3((c.used[it.id] || 0) + o.qty);
    o.st = "ok"; o.warn = [];
    if (o.mat && !alike(o.mat, o.itemName + " " + it.getString("project_name") + " " + it.getString("name1c"))) o.warn.push("материал не похож: в заявке «" + o.itemName + "»");
    if (o.unit && o.itemUnit && o.unit.toLowerCase().replace(/[.\s]/g, "") !== o.itemUnit.toLowerCase().replace(/[.\s]/g, "")) o.warn.push("ед. в отчёте «" + o.unit + "», в заявке «" + o.itemUnit + "»");
    if (o.closed) o.warn.push("заявка закрыта — запишется всё равно");
    const after = add ? r3(base + o.qty) : o.total;
    if (after > o.ordered + 1e-9) { o.over = r3(after - o.ordered); o.warn.push("больше заявки на " + o.over); }
  });
  return rows;
}
function summary(rows) {
  const S = { ok: 0, wait: 0, own: 0, dup: 0, skip: 0, err: 0, over: 0, need: [] }, need = {};
  rows.forEach((o) => { if (o.err) S.err++; else if (o.skip) S.skip++; else { S[o.st]++; if (o.over) S.over++; if (o.st === "wait" && o.why === "нет заявки") need[o.no] = (need[o.no] || 0) + 1; } });
  S.need = Object.keys(need).sort().map((k) => ({ no: k, lines: need[k] }));
  return S;
}
function preview(app, L, b) {
  const rows = classify(app, parse(b.text, isoDate(b.date, L.todayLocal())), !!b.add);
  if (rows.length > 3000) throw new BadRequestError("Строк больше 3000 — вставьте частями.");
  return { rows: rows, sum: summary(rows) };
}
// одна запись выдачи (журнал + «выдано» в заявке)
function writeIssue(tx, auth, L, r, its, pos, o, batch, tag) {
  const it = its[pos - 1], old = it.getFloat("qty_issued"), nv = r3(old + o.qty), who = L.userName(auth), kp = o.kp || r.getString("keeper");
  it.set("qty_issued", nv); it.set("issued_at", L.fmt(new Date())); if (L.authId(auth)) it.set("issued_by", auth.id); tx.save(it);
  const f = new Record(tx.findCollectionByNameOrId("foreign_issues"));
  f.set("request", r.id); f.set("item", it.id); f.set("number", r.getString("number")); f.set("object", r.getString("object")); f.set("recipient", r.getString("recipient"));
  f.set("pos", pos); f.set("material", it.getString("material")); f.set("unit", it.getString("unit")); f.set("qty", o.qty); f.set("ordered", it.getFloat("qty_ordered")); f.set("issued_after", nv);
  f.set("keeper", kp); f.set("date", o.date); f.set("batch", batch); f.set("ph_cargo", 0); f.set("ph_doc", 0); f.set("note", o.note || ""); f.set("source", o.src || ""); f.set("rkey", o.key || "");
  if (L.authId(auth)) f.set("by", auth.id); f.set("by_name", who); tx.save(f);
  L.log(tx, auth, "request_issue", "requests", r.id, "Заявка № " + r.getString("number") + ": " + it.getString("material") + " — выдано " + nv + " из " + it.getFloat("qty_ordered") + " " + it.getString("unit") +
    " (было " + old + "; " + tag + (kp ? ", кладовщик " + kp : "") + (o.src ? ", откуда: " + o.src : "") + ", " + o.date.split("-").reverse().join(".") + ")", { item: it.id, foreign: f.id });
  return f;
}
const newBatch = () => "t" + Date.now().toString(36) + Math.floor(Math.random() * 1e4).toString(36);
function apply(app, auth, L, b) {
  const rows = classify(app, parse(b.text, isoDate(b.date, L.todayLocal())), !!b.add);
  const batch = (b.add ? "e" : "t") + newBatch().slice(1), who = L.userName(auth), at = L.fmt(new Date()); let wrote = 0, waited = 0;
  app.runInTransaction((tx) => {
    const R = {};
    rows.forEach((o) => {
      if (o.st === "ok") {
        const n = normNo(o.no); if (!R[n]) { const r = reqOf(tx, o.no); R[n] = { r: r, its: itemsOf(tx, r) }; }
        writeIssue(tx, auth, L, R[n].r, R[n].its, o.pos, o, batch, "📥 вечерний отчёт" + (o.base ? ", на листе всего " + o.total : "")); wrote++;
      } else if (o.st === "wait") {
        const p = new Record(tx.findCollectionByNameOrId("foreign_pending"));
        p.set("number", o.no); p.set("number_norm", normNo(o.no)); p.set("pos", o.pos); p.set("material", o.mat); p.set("qty", o.qty); p.set("unit", o.unit); p.set("source", o.src);
        p.set("keeper", o.kp); p.set("date", o.date); p.set("note", o.note); p.set("rkey", o.key); p.set("status", "wait"); p.set("why", o.why || ""); p.set("batch", batch);
        if (L.authId(auth)) p.set("by", auth.id); p.set("by_name", who); tx.save(p); waited++;
      }
    });
    if (wrote || waited) L.log(tx, auth, "foreign_report", "foreign_issues", "", "📥 Вечерний отчёт: записано " + wrote + ", ждут заявки " + waited, { batch: batch, at: at });
  });
  return { batch: batch, wrote: wrote, waited: waited, sum: summary(rows), rows: rows };
}
// ждущие строки этой заявки → в журнал (вызывается при появлении позиций и кнопкой «Проверить снова»)
function applyPending(app, auth, L, n) {
  const P = app.findRecordsByFilter("foreign_pending", "status = 'wait' && number_norm = {:n}", "created", 0, 0, { n: n });
  if (!P.length) return 0;
  const r0 = reqOf(app, n); if (!r0 || r0.own) return 0;
  let done = 0;
  app.runInTransaction((tx) => {
    const r = tx.findRecordById("requests", r0.id), its = itemsOf(tx, r), batch = newBatch();
    P.forEach((p0) => {
      const p = tx.findRecordById("foreign_pending", p0.id); if (p.getString("status") !== "wait") return;
      const pos = p.getInt("pos"); if (pos < 1 || pos > its.length) { p.set("why", "в заявке " + its.length + " поз., нет поз. " + pos); tx.save(p); return; }
      /* 1.9.113: строки из отчётов с 1.9.113 (партия «t…») — «всего на листе», пишем разницу; старые («e…») — как было, прибавкой */
      let q = p.getFloat("qty");
      if (/^t/.test(p.getString("batch"))) { const done0 = its[pos - 1].getFloat("qty_issued"); if (q <= done0 + 1e-9) { p.set("status", "done"); p.set("done_at", L.fmt(new Date())); p.set("why", "уже внесено (на листе " + q + ", записано " + done0 + ")"); tx.save(p); return; } q = r3(q - done0); }
      const f = writeIssue(tx, auth, L, r, its, pos, { qty: q, kp: p.getString("keeper"), date: p.getString("date"), note: p.getString("note"), src: p.getString("source"), key: p.getString("rkey") }, batch, "📥 из «ждут заявки»");
      p.set("status", "done"); p.set("issue", f.id); p.set("done_at", L.fmt(new Date())); p.set("why", ""); tx.save(p); done++;
    });
  });
  return done;
}
function retry(app, auth, L) {
  const P = app.findRecordsByFilter("foreign_pending", "status = 'wait'", "created", 0, 0, {}); const ns = {}; P.forEach((p) => ns[p.getString("number_norm")] = 1);
  let done = 0; Object.keys(ns).forEach((n) => { done += applyPending(app, auth, L, n); });
  return { done: done, left: app.findRecordsByFilter("foreign_pending", "status = 'wait'", "", 0, 0, {}).length };
}
function list(app) {
  const P = app.findRecordsByFilter("foreign_pending", "status = 'wait'", "number_norm,pos", 2000, 0, {});
  const rows = P.map((p) => ({ id: p.id, number: p.getString("number"), pos: p.getInt("pos"), material: p.getString("material"), qty: p.getFloat("qty"), unit: p.getString("unit"), source: p.getString("source"),
    keeper: p.getString("keeper"), date: p.getString("date"), note: p.getString("note"), why: p.getString("why") }));
  const need = {}; rows.forEach((r) => { need[r.number] = (need[r.number] || 0) + 1; });
  return { rows: rows, need: Object.keys(need).sort().map((k) => ({ no: k, lines: need[k], has: !!reqOf(app, k) })) };
}
function del(app, auth, L, id) {
  const p = app.findRecordById("foreign_pending", L.str(id)); if (p.getString("status") !== "wait") throw new BadRequestError("Строка уже записана или удалена.");
  p.set("status", "del"); app.save(p);
  L.log(app, auth, "foreign_report", "foreign_pending", p.id, "⏳ Убрана строка «ждут заявки»: № " + p.getString("number") + " поз. " + p.getInt("pos") + " — " + p.getFloat("qty") + " " + p.getString("unit"), {});
  return { ok: true };
}
// хук: появилась позиция в заявке — вдруг по ней ждут строки отчёта
function onItem(app, item) {
  if (!app.findRecordsByFilter("foreign_pending", "status = 'wait'", "", 1, 0, {}).length) return 0;
  const r = app.findRecordById("requests", item.getString("request")); if (!r.getString("keeper")) return 0;
  return applyPending(app, null, require(`${__hooks}/lib.js`), r.getString("number_norm") || normNo(r.getString("number")));
}
module.exports = { parse, preview, apply, applyPending, retry, list, del, onItem, normNo };
