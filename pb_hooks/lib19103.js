/// <reference path="../pb_data/types.d.ts" />
// VELESSTROY 1.9.103 — ⚡ быстрый ввод чужих заявок: вставили строки из Excel (№ · материал · кол-во · ед. · кому [· кто выдал · дата])
// — нет заявки → создаётся (без бланка и шагов), нет позиции → добавляется, выдача пишется в журнал «🤝 Чужие» как обычно.
const r3 = (x) => Math.round(x * 1000) / 1000;
// 1.9.128: + PID, поставщик, документ поставки (УПД), наименование в 1С — из «📄 Из PDF» / текста заявок
const HD = [["reqdate", /^дата заявк/i], ["pid", /^(pid|пид)/i], ["supplier", /(поставщ|контраг)/i], ["doc", /^(упд|документ пост|док)/i], ["name1c", /(в 1с|1с\b)/i],
  ["no", /^(№|n|номер|заявк|zajavk)/i], ["material", /(матер|наимен|позиц|товар)/i], ["qty", /(кол|выдан|qty)/i], ["unit", /^(ед|изм|unit)/i],
  ["recipient", /(кому|получат|бригад|прораб)/i], ["keeper", /(выдал|кладовщ)/i], ["date", /^дата/i], ["object", /объект/i], ["note", /(примеч|коммент)/i]];
const DEF = ["no", "material", "qty", "unit", "recipient", "keeper", "date"];
const num = (s) => { const m = String(s || "").replace(/\s/g, "").replace(",", ".").match(/^-?\d+(?:\.\d+)?/); return m ? parseFloat(m[0]) : NaN; };
function isoDate(s) {
  s = String(s || "").trim(); let m;
  if ((m = /^(\d{4})-(\d{2})-(\d{2})/.exec(s))) return m[1] + "-" + m[2] + "-" + m[3];
  if ((m = /^(\d{1,2})[.\/](\d{1,2})(?:[.\/](\d{2,4}))?$/.exec(s))) {
    const y = m[3] ? (m[3].length === 2 ? "20" + m[3] : m[3]) : String(new Date().getFullYear());
    return y + "-" + ("0" + m[2]).slice(-2) + "-" + ("0" + m[1]).slice(-2);
  }
  return "";
}
function cells(line) {
  let c = line.indexOf("\t") >= 0 ? line.split("\t") : line.indexOf("|") >= 0 ? line.split("|") : line.indexOf(";") >= 0 ? line.split(";") : null;
  if (!c) return null;
  if (line.indexOf("|") >= 0 && line.indexOf("\t") < 0) { if (!c[0].trim()) c.shift(); if (c.length && !c[c.length - 1].trim()) c.pop(); }
  return c.map((x) => x.trim());
}
// разбор вставленного текста → строки
function parse(text) {
  const out = []; let map = DEF.slice();
  String(text || "").split(/\r?\n/).forEach((raw, k) => {
    if (!raw.trim()) return;
    const c = cells(raw);
    const o = { line: k + 1, raw: raw.trim().slice(0, 300), err: "" };
    if (!c) { o.err = "Не таблица — вставьте строки из Excel (колонки: № · материал · кол-во · ед. · кому)"; out.push(o); return; }
    // строка заголовков — запомнить порядок колонок
    if (!c.some((x) => /^\d/.test(x)) && c.some((x) => HD.some((h) => h[1].test(x)))) {
      map = c.map((x) => { const h = HD.find((h) => h[1].test(x)); return h ? h[0] : ""; }); return;
    }
    if (/^(итого|всего)/i.test(c[0] || "")) return;
    const v = {}; map.forEach((key, i) => { if (key && c[i] !== undefined && v[key] === undefined) v[key] = c[i]; });
    o.no = String(v.no || "").replace(/^№\s*/, "").trim(); o.material = String(v.material || "").trim().slice(0, 1000);
    o.qty = r3(num(v.qty)); if (!isFinite(o.qty)) o.qty = 0; /* 1.9.128: пустое кол-во давало NaN — ответ сервера был пустым */ o.unit = String(v.unit || "").trim().slice(0, 20); o.recipient = String(v.recipient || "").trim().slice(0, 300);
    o.keeper = String(v.keeper || "").trim().slice(0, 200); o.date = isoDate(v.date); o.object = String(v.object || "").trim().slice(0, 300); o.note = String(v.note || "").trim().slice(0, 500);
    o.pid = String(v.pid || "").trim().slice(0, 100); o.supplier = String(v.supplier || "").trim().slice(0, 300); o.doc = String(v.doc || "").trim().slice(0, 200); o.name1c = String(v.name1c || "").trim().slice(0, 500); o.reqdate = isoDate(v.reqdate);   // 1.9.128
    if (!o.no) o.err = "Нет номера заявки";
    else if (!o.material) o.err = "Нет материала";
    else if (!(o.qty > 0)) o.err = "Количество должно быть больше нуля";
    else if (o.qty > 10000000) o.err = "Количество «" + v.qty + "» — невозможно большое (больше 10 000 000). Проверьте число";   // 1.9.107
    else if (o.qty >= 100000) o.big = 1;   // 1.9.107: большое, но возможное — предупреждение
    out.push(o);
  });
  out.cut = Math.max(0, out.length - 2000); return out.slice(0, 2000);   // 1.9.104: было 500 (молча обрезало)
}
const normNo = (no) => String(no || "").toUpperCase().replace(/[^0-9A-ZА-ЯЁ]/g, "");
// проверка по базе (без записи): что есть, что будет создано
function resolve(app, b) {
  const rows = parse(b.text), only = !!b.only, X66 = require(`${__hooks}/lib1966.js`), RQ = {}, IT = {}, NEWI = {}, acc = {};
  const X41 = require(`${__hooks}/lib19141.js`), pick = b.pick && typeof b.pick === "object" ? b.pick : null, G = {};
  rows.forEach((o) => {
    if (o.err) return;
    const n = normNo(o.no); if (!n) { o.err = "Нет номера заявки"; return; }
    if (!(n in RQ)) { const L = app.findRecordsByFilter("requests", "number_norm = {:n} && status != 'cancelled'", "-created", 1, 0, { n: n }); RQ[n] = L.length ? L[0] : null; }
    const r = RQ[n]; o.norm = n;
    // 1.9.104: такой номер уже есть как СВОЯ заявка — не дублируем и свою не трогаем
    if (r && !r.getString("keeper")) { o.own = 1; o.number = r.getString("number"); o.request = r.id; return; }
    if (r && r.getString("status") !== "open") { o.err = "Заявка № " + r.getString("number") + " закрыта — откройте её повторно, чтобы записать выдачу"; return; }
    o.newReq = !r; o.number = r ? r.getString("number") : o.no; if (r) { o.request = r.id; (G[r.id] = G[r.id] || []).push(o); }
  });
  // 1.9.141: заявка уже есть — позиции подбираются по PID, артикулу, названию 1С и названию сразу для всех её строк (раньше — только по похожему названию)
  Object.keys(G).forEach((id) => { const its = IT[id] = app.findRecordsByFilter("request_items", "request = {:r}", "sort,created", 0, 0, { r: id }); X41.match(G[id], its, X66, pick); if (!only) X41.dups(app, id, G[id], its); });
  rows.forEach((o) => {
    if (o.err || o.own) return;
    if (o.pskip || (o.newReq && pick && pick[o.line] === "skip")) { o.skip = 1; o.pskip = 1; return; }
    const n = o.norm, it = o.mi === undefined ? null : IT[o.request][o.mi];
    if (it) {
      o.item = it.id; o.pos = o.mi + 1; o.itemName = it.getString("material"); o.unitReq = it.getString("unit");
      const was = acc[it.id] !== undefined ? acc[it.id] : it.getFloat("qty_issued"); o.ordered = it.getFloat("qty_ordered"); o.issued = r3(was); o.after = r3(was + o.qty); acc[it.id] = o.after;
      o.over = o.after > o.ordered + 1e-9 ? r3(o.after - o.ordered) : 0;
      if (only) { o.skip = 1; o.over = 0; o.after = o.issued; acc[it.id] = was; }   // 1.9.104: «только завести» — позиция уже есть
      const u1 = o.unit.toLowerCase().replace(/[.\s]/g, ""), u2 = o.unitReq.toLowerCase().replace(/[.\s]/g, ""), W = [];
      if (u1 && u2 && u1 !== u2 && u1.slice(0, 3) !== u2.slice(0, 3)) W.push("единицы: вставлено «" + o.unit + "», в заявке «" + o.unitReq + "»");
      if (o.weak) W.push("названия не похожи — проверьте позицию"); if (o.share) W.push("на эту позицию уже идёт другая строка — проверьте");
      if (W.length) o.warn = W.join("; ");
    } else {
      const k = n + "|" + o.material.toLowerCase(); o.newItem = 1; NEWI[k] = r3((NEWI[k] || 0) + o.qty);
      if (o.amb) o.warn = "похожих позиций в заявке несколько — будет добавлена новая «" + o.material + "»";
    }
  });
  const its = {}; Object.keys(G).forEach((id) => { its[id] = IT[id].map((x, i) => ({ id: x.id, pos: i + 1, m: x.getString("material").slice(0, 90), o: x.getFloat("qty_ordered"), d: x.getFloat("qty_issued") })); }); rows.its = its;
  return { rows: rows, RQ: RQ, NEWI: NEWI, cut: rows.cut || 0 };
}
function preview(app, b) {
  const x = resolve(app, b);
  const nr = {}; x.rows.forEach((o) => { if (!o.err && o.newReq && !o.skip) nr[o.norm] = 1; });
  const own = {}; x.rows.forEach((o) => { if (o.own) own[o.number] = 1; });
  return { rows: x.rows, ok: x.rows.filter((o) => !o.err && !o.own && !o.skip).length, bad: x.rows.filter((o) => o.err).length, dup: x.rows.filter((o) => o.dup && !o.err && !o.own && !o.skip).length, its: x.rows.its || {}, newReq: Object.keys(nr).length, newItem: x.rows.filter((o) => !o.err && !o.own && o.newItem).length,
    own: Object.keys(own), skip: x.rows.filter((o) => o.skip).length, cut: x.cut, only: !!b.only };
}
// записать: {text, keeper, date, object, note}
function write(app, auth, L, X, b) {
  const x = resolve(app, b);
  if (!x.rows.length) throw new BadRequestError("Вставьте строки из Excel: № · материал · кол-во · ед. · кому.");
  if (x.cut) throw new BadRequestError("Строк больше 2000 (лишних " + x.cut + ") — вставьте частями.");
  const only = !!b.only, skipped = { own: {}, have: 0, pick: 0 };
  const bad = x.rows.filter((o) => o.err);
  if (bad.length) throw new BadRequestError("Исправьте строки:\n" + bad.map((o) => "строка " + o.line + " «" + o.raw + "»: " + o.err).join("\n"));
  const dKeeper = L.str(b.keeper).slice(0, 200); let dDate = L.str(b.date).slice(0, 10); if (!/^\d{4}-\d{2}-\d{2}$/.test(dDate)) dDate = L.todayLocal();
  const batch = "q" + Date.now().toString(36) + Math.floor(Math.random() * 1e4).toString(36), who = L.userName(auth), at = L.fmt(new Date()), out = [], made = { req: 0, item: 0 };
  app.runInTransaction((tx) => {
    const RQ = {}, NI = {}, col = tx.findCollectionByNameOrId("foreign_issues"), icol = tx.findCollectionByNameOrId("request_items");
    x.rows.forEach((o) => {
      if (o.own) { skipped.own[o.number] = 1; return; }   // 1.9.104: своя заявка — пропускаем
      if (o.skip) { if (!o.pskip) skipped.have++; else skipped.pick++; return; }   // «только завести»: позиция уже есть
      let r = RQ[o.norm];
      if (!r && o.request) r = RQ[o.norm] = tx.findRecordById("requests", o.request);
      if (!r) {   // заявки нет — создаём (без бланка), сразу «в работе», чужая
        r = new Record(tx.findCollectionByNameOrId("requests"));
        r.set("number", o.no.slice(0, 120)); r.set("number_norm", o.norm.slice(0, 120)); r.set("object", (o.object || L.str(b.object)).slice(0, 300)); r.set("recipient", o.recipient);
        r.set("keeper", o.keeper || dKeeper || "не указан"); /* 1.9.104: не выдумываем имя */ r.set("note", "🤝 Быстрый ввод (без бланка)"); r.set("status", "open"); r.set("signatures", {}); r.set("signed_all", false);
        r.set("handed_at", at); if (L.authId(auth)) { r.set("created_by", auth.id); r.set("handed_by", auth.id); } if (o.reqdate) r.set("req_date", o.reqdate + " 12:00:00.000Z");   /* 1.9.128: дата с бланка */
        r.set("warehouse", L.isSuper(auth) ? "" : auth.getString("warehouse")); tx.save(r); RQ[o.norm] = r; made.req++;
        L.log(tx, auth, "request_create", "requests", r.id, "Новая чужая заявка № " + r.getString("number") + " — быстрый ввод", {});
      }
      let it;
      if (o.item) it = tx.findRecordById("request_items", o.item);
      else {
        const k = o.norm + "|" + o.material.toLowerCase();
        if (NI[k]) it = tx.findRecordById("request_items", NI[k]);
        else {
          const cnt = tx.findRecordsByFilter("request_items", "request = {:r}", "", 0, 0, { r: r.id }).length;
          it = new Record(icol); it.set("request", r.id); it.set("sort", (cnt + 1) * 10); it.set("material", o.material); it.set("unit", o.unit);
          it.set("qty_ordered", x.NEWI[k] || o.qty); it.set("qty_issued", 0); tx.save(it); NI[k] = it.id; made.item++;
        }
      }
      // 1.9.128: PID / поставщик / УПД / 1С — дописываем в позицию, только если там пусто (ничего не затираем)
      { let ch = 0; [["rd", o.pid], ["supplier", o.supplier], ["supply_doc", o.doc], ["name1c", o.name1c]].forEach((f) => { if (f[1] && !it.getString(f[0])) { it.set(f[0], f[1]); ch = 1; } }); if (ch) tx.save(it); }
      if (only) { if (!out.some((q) => q.request === r.id)) out.push({ request: r.id, number: r.getString("number"), reg: 1 }); return; }   // 1.9.104: без выдачи
      const keeper = o.keeper || dKeeper || r.getString("keeper"), date = o.date || dDate;
      const old = it.getFloat("qty_issued"), nv = r3(old + o.qty);
      it.set("qty_issued", nv); it.set("issued_at", at); if (L.authId(auth)) it.set("issued_by", auth.id); tx.save(it);
      if (!r.getString("keeper") && keeper) { r.set("keeper", keeper); tx.saveNoValidate(r); }
      const pos = tx.findRecordsByFilter("request_items", "request = {:r}", "sort,created", 0, 0, { r: r.id }).findIndex((y) => y.id === it.id) + 1;
      const f = new Record(col);
      f.set("request", r.id); f.set("item", it.id); f.set("number", r.getString("number")); f.set("object", o.object || r.getString("object")); f.set("recipient", o.recipient || r.getString("recipient"));
      f.set("pos", pos); f.set("material", it.getString("material")); f.set("unit", it.getString("unit") || o.unit); f.set("qty", o.qty); f.set("ordered", it.getFloat("qty_ordered")); f.set("issued_after", nv);
      f.set("keeper", keeper); f.set("date", date); f.set("batch", batch); f.set("ph_cargo", 0); f.set("ph_doc", 0); f.set("note", (o.note || L.str(b.note)).slice(0, 1000));
      if (L.authId(auth)) f.set("by", auth.id); f.set("by_name", who); tx.save(f);
      L.log(tx, auth, "request_issue", "requests", r.id, "Заявка № " + r.getString("number") + ": " + it.getString("material") + " — выдано " + nv + " из " + it.getFloat("qty_ordered") + " " + it.getString("unit") +
        " (было " + old + "; 🤝 быстрый ввод" + (keeper ? ", кладовщик " + keeper : "") + ", " + date.split("-").reverse().join(".") + ")", { item: it.id, foreign: f.id });
      out.push({ id: f.id, request: r.id, number: r.getString("number") });
      if (keeper) X.remember(tx, "keeper", keeper);
    });
  });
  const reqs = []; out.forEach((o) => { if (!reqs.some((q) => q.id === o.request)) reqs.push({ id: o.request, number: o.number }); });
  return { batch: batch, rows: out.filter((o) => !o.reg), requests: reqs, made: made, only: only, own: Object.keys(skipped.own), have: skipped.have, picked: skipped.pick };
}
module.exports = { parse, preview, write, isoDate };
