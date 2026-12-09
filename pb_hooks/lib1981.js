/// <reference path="../pb_data/types.d.ts" />
// VELESSTROY 1.9.81 — «🤝 Чужие заявки»: заявки коллег-кладовщиков; выдача строкой «заявка позиция количество» (7015 2 15),
// количество прибавляется к выданному по заявке (в ноль не обязательно, больше — с пометкой), фото груза и заявки, журнал → Excel
const r3 = (v) => Math.round(v * 1000) / 1000;
const fq = (v) => String(r3(v)).replace(".", ",");
const NUM = /^(\d+(?:[.,]\d+)?)/;
// 1.9.95: служебные слова в строке выдачи (не название материала)
const SVC = /^(?:заявк\S*|zajavk\S*|поз\S*|кол\S*|шт\S*|штук\S*|м\d?|м\.|кг|тн?|т\.|меш\S*|упак\S*|рул\S*|компл\S*|л|пог\S*|п\.?м\.?|ед\S*|выдан\S*|выдать)$/i;

// «7015 2 15» · «7015; 2; 15» · «7015/2/15» · «заявка 7015 поз 2 кол 15 шт» · «Ф18-00022 1 2,5»
function parseText(text) {
  const out = []; let cur = "";   // 1.9.95: «Заявка 7112:» отдельной строкой — номер для следующих строк с материалом
  String(text || "").split(/\r?\n/).forEach((raw, k) => {
    const line = raw.replace(/№/g, " ").replace(/\*\*/g, "").replace(/^\s*(?:[-•*]|\d+[.)])\s+(?=\D)/, "").trim(); if (!line) return;
    if (/^(?:чуж\S*|заявк\S*)(?:\s+(?:чуж\S*|заявк\S*))*[\s:.]*$/i.test(line)) return;   // 1.9.97: строка «Чужая» / «Чужая заявка» — заголовок письма
    const hd = /^(?:(?:заявк\S*|zajavk\S*|чуж\S*)\s*)+№?\s*([0-9][^\s:]*)\s*[:\-–—]?\s*$/i.exec(line) || /^№?\s*([0-9][0-9A-Za-zА-Яа-яЁё\-\/]{2,})\s*[:\-–—]?\s*$/.exec(line);
    if (hd) { cur = hd[1].replace(/[,.:]+$/, ""); return; }   // 1.9.97: и просто номер в строке («7015») — номер заявки для строк ниже
    // 1.9.97: под номером заявки — «1. 100 м2», «2) 200 шт», «3 15» (позиция, количество, единица) — как пишут на листке
    let uin = ""; const pl = cur ? /^(\d{1,3})\s*(?:[.)]\s*|\s+)[-–—]?\s*(\d+(?:[.,]\d+)?)\s*([A-Za-zА-Яа-яЁё][A-Za-zА-Яа-яЁё.]*[0-9²³]?)?\s*$/.exec(line) : null;
    let t = pl ? [cur, pl[1], pl[2]] : line.split(/[\s;\t|]+/).filter(Boolean); if (pl) uin = String(pl[3] || "").replace(/²/g, "2").replace(/³/g, "3").replace(/\.$/, "");
    if (cur && t.length && !/\d/.test(t[0]) && /[A-Za-zА-Яа-яЁё]{3,}/.test(t[0]) && !/^(?:заявк|zajavk)/i.test(t[0])) t = [cur].concat(t);
    else if (cur && t.length === 2 && t.every((x) => /^\d+(?:[.,]\d+)?$/.test(x))) t = [cur].concat(t);   // «2 15» под «Заявка 7015:»
    if (t.length === 1 && t[0].indexOf("/") > 0) t = t[0].split("/").filter(Boolean);
    else if (t.length === 1 && (t[0].match(/,/g) || []).length >= 2) { const p = t[0].split(","); t = [p[0], p[1], p.slice(2).join(",")]; }   // «7015,2,15» и «7015,2,4,5»
    const i0 = t.findIndex((x) => /\d/.test(x));
    const o = { line: k + 1, raw: line, no: "", pos: 0, qty: 0, err: "" }; if (uin) o.uin = uin;
    if (i0 < 0) { o.err = "Не понял строку — нужно: заявка позиция количество (например: 7015 2 15)"; out.push(o); return; }
    o.no = t[i0].replace(/[,.:]+$/, "");
    // 1.9.95: позиция названием — «Заявка 7112 - Основит Т-80 - 20 меш» (Алиса / DeepSeek в письме «Чужая»): ищется в заявке по словам
    const rest = t.slice(i0 + 1).map((x) => x.replace(/^[:\-–—]+|[:]+$/g, "")).filter(Boolean);
    if (rest.some((x) => /[A-Za-zА-Яа-яЁё]{3,}/.test(x) && !SVC.test(x))) {
      let j = -1; rest.forEach((x, i) => { if (/^\d+(?:[.,]\d+)?$/.test(x)) j = i; });
      if (j < 0) { o.err = "Не вижу количества — напишите: заявка - материал - количество (например: 7112 - Основит - 20)"; out.push(o); return; }
      o.qty = r3(parseFloat(rest[j].replace(",", "."))); o.unit = rest[j + 1] && /^[A-Za-zА-Яа-яЁё]/.test(rest[j + 1]) ? rest[j + 1].replace(/\.$/, "") : "";
      o.name = rest.slice(0, j).filter((x) => !/^(поз\S*|наим\S*|материал\S*)$/i.test(x)).join(" ").trim();
      if (!o.name) o.err = "Не вижу материала — напишите: заявка - материал - количество";
      else if (!(o.qty > 0)) o.err = "Количество должно быть больше нуля";
      out.push(o); return;
    }
    const nums = t.slice(i0 + 1).map((x) => { const m = x.match(NUM); return m ? parseFloat(m[1].replace(",", ".")) : null; }).filter((x) => x !== null);
    if (nums.length < 2) { o.err = "Нужно три числа: заявка, позиция, количество (например: 7015 2 15)"; out.push(o); return; }
    o.pos = nums[0]; o.qty = r3(nums[1]);
    if (!(o.pos >= 1) || Math.floor(o.pos) !== o.pos) o.err = "Позиция — номер строки в заявке: 1, 2, 3…";
    else if (!(o.qty > 0)) o.err = "Количество должно быть больше нуля";
    out.push(o);
  });
  return out.slice(0, 300);
}

function findReq(app, no) {
  const n = String(no || "").toUpperCase().replace(/[^0-9A-ZА-ЯЁ]/g, "");
  if (!n) return { err: "Нет номера заявки" };
  let L = app.findRecordsByFilter("requests", "number_norm = {:n} && status != 'cancelled'", "-created", 5, 0, { n: n });
  if (!L.length && /^\d{3,}$/.test(n)) L = app.findRecordsByFilter("requests", "number_norm ~ {:n} && status = 'open'", "-created", 6, 0, { n: n });
  if (!L.length) return { err: "Заявка № " + no + " не найдена — сначала добавьте её (как свою, из PDF)" };
  const ex = L.filter((r) => r.getString("number_norm") === n);
  if (!ex.length && L.length > 1) return { err: "По номеру «" + no + "» несколько заявок: " + L.map((r) => r.getString("number")).join(", ") + " — напишите полностью" };
  const r = ex.length ? ex[0] : L[0];
  if (r.getString("status") !== "open") return { err: "Заявка № " + r.getString("number") + " закрыта — откройте её повторно, чтобы записать выдачу", r: r };
  return { r: r };
}

// разбор + проверка по базе (без записи)
function resolve(app, text) {
  const rows = parseText(text), R = {}, IT = {}, acc = {};
  rows.forEach((o) => {
    if (o.err) return;
    const f = findReq(app, o.no);
    if (f.err) { o.err = f.err; return; }
    const r = f.r; R[r.id] = r;
    if (!IT[r.id]) IT[r.id] = app.findRecordsByFilter("request_items", "request = {:r}", "sort,created", 0, 0, { r: r.id });
    const its = IT[r.id];
    if (o.name) {   // 1.9.95: позиция по названию
      const X66 = require(`${__hooks}/lib1966.js`); let bi = -1, bs = 0, second = 0;
      its.forEach((x, i) => { const sc = X66.score(o.name, [x.getString("material"), x.getString("name1c"), x.getString("project_name")].join(" ")); if (sc > bs) { second = bs; bs = sc; bi = i; } else if (sc > second) second = sc; });
      if (bi < 0 || bs <= 0) { o.err = "В заявке № " + r.getString("number") + " не нашёл «" + o.name + "» — напишите номер позиции (например: " + r.getString("number") + " 2 " + fq(o.qty) + ")"; o.request = r.id; o.number = r.getString("number"); return; }
      if (second >= bs - 0.01) { o.err = "В заявке № " + r.getString("number") + " похожих позиций несколько для «" + o.name + "» — напишите номер позиции"; o.request = r.id; o.number = r.getString("number"); return; }
      o.pos = bi + 1; o.byname = 1;
      const u1 = String(o.unit || "").toLowerCase().replace(/[.\s]/g, ""), u2 = its[bi].getString("unit").toLowerCase().replace(/[.\s]/g, "");
      if (u1 && u2 && u1 !== u2 && u1.slice(0, 3) !== u2.slice(0, 3)) o.warn = "единицы: в письме «" + o.unit + "», в заявке «" + its[bi].getString("unit") + "» — проверьте количество";
    }
    const it = its[o.pos - 1];
    if (!it) { o.err = "В заявке № " + r.getString("number") + " нет позиции " + o.pos + " (всего позиций: " + its.length + ")"; o.request = r.id; o.number = r.getString("number"); return; }
    if (o.uin && !o.byname) {   // 1.9.97: «1. 100 м2» — единица из листка не совпадает с заявкой → предупреждение, не запрет
      const u1 = o.uin.toLowerCase().replace(/[.\s]/g, ""), u2 = it.getString("unit").toLowerCase().replace(/[.\s²]/g, (c) => c === "²" ? "2" : "");
      if (u1 && u2 && u1 !== u2 && u1.slice(0, 3) !== u2.slice(0, 3)) o.warn = "единицы: в тексте «" + o.uin + "», в заявке «" + it.getString("unit") + "» — проверьте количество";
    }
    const ord = it.getFloat("qty_ordered"), was = acc[it.id] !== undefined ? acc[it.id] : it.getFloat("qty_issued"), after = r3(was + o.qty);
    acc[it.id] = after;
    Object.assign(o, { request: r.id, number: r.getString("number"), object: r.getString("object"), recipient: r.getString("recipient"), keeper: r.getString("keeper"), mail: !r.getString("handed_at"),
      item: it.id, material: it.getString("material"), unit: it.getString("unit"), ordered: ord, issued: r3(was), after: after, over: after > ord + 1e-9 ? r3(after - ord) : 0, left: after < ord ? r3(ord - after) : 0 });
  });
  return { rows: rows, R: R };
}
function preview(app, b) {
  const x = resolve(app, b.text);
  const reqs = Object.keys(x.R).map((id) => ({ id: id, number: x.R[id].getString("number"), keeper: x.R[id].getString("keeper"), mail: !x.R[id].getString("handed_at") }));
  return { rows: x.rows, requests: reqs, ok: x.rows.filter((o) => !o.err).length, bad: x.rows.filter((o) => o.err).length };
}

// записать выдачу: {text, keeper, date, note}
function issue(app, auth, L, X, b) {
  const x = resolve(app, b.text);
  if (!x.rows.length) throw new BadRequestError("Напишите строки: заявка позиция количество — например «7015 2 15».");
  const bad = x.rows.filter((o) => o.err);
  if (bad.length) throw new BadRequestError("Исправьте строки:\n" + bad.map((o) => "строка " + o.line + " «" + o.raw + "»: " + o.err).join("\n"));
  const keeper = L.str(b.keeper).slice(0, 200);
  let date = L.str(b.date).slice(0, 10); if (!/^\d{4}-\d{2}-\d{2}$/.test(date)) date = L.todayLocal();
  const batch = "f" + Date.now().toString(36) + Math.floor(Math.random() * 1e4).toString(36);
  const who = L.userName(auth), at = L.fmt(new Date());
  const out = [];
  app.runInTransaction((tx) => {
    const col = tx.findCollectionByNameOrId("foreign_issues"), seen = {};
    x.rows.forEach((o) => {
      const r = tx.findRecordById("requests", o.request), it = tx.findRecordById("request_items", o.item);
      if (!seen[r.id]) {
        seen[r.id] = 1;
        if (!r.getString("handed_at")) { r.set("handed_at", at); if (L.authId(auth)) r.set("handed_by", auth.id); L.log(tx, auth, "request_handed", "requests", r.id, "Заявка № " + r.getString("number") + " передана на склад (чужая заявка, выдача строкой)"); }
        if (keeper && !r.getString("keeper")) r.set("keeper", keeper);
        tx.saveNoValidate(r);
      }
      const old = it.getFloat("qty_issued"), nv = r3(old + o.qty);
      it.set("qty_issued", nv); it.set("issued_at", at); if (L.authId(auth)) it.set("issued_by", auth.id); tx.save(it);
      const k = keeper || r.getString("keeper");
      const f = new Record(col);
      f.set("request", r.id); f.set("item", it.id); f.set("number", r.getString("number")); f.set("object", r.getString("object")); f.set("recipient", r.getString("recipient"));
      f.set("pos", o.pos); f.set("material", it.getString("material")); f.set("unit", it.getString("unit")); f.set("qty", o.qty); f.set("ordered", it.getFloat("qty_ordered")); f.set("issued_after", nv);
      f.set("keeper", k); f.set("date", date); f.set("batch", batch); f.set("ph_cargo", 0); f.set("ph_doc", 0); f.set("note", L.str(b.note).slice(0, 1000));
      if (L.authId(auth)) f.set("by", auth.id); f.set("by_name", who);
      tx.save(f);
      L.log(tx, auth, "request_issue", "requests", r.id, "Заявка № " + r.getString("number") + ": " + it.getString("material") + " — выдано " + nv + " из " + it.getFloat("qty_ordered") + " " + it.getString("unit") +
        " (было " + old + "; 🤝 чужая заявка" + (k ? ", кладовщик " + k : "") + ", " + date.split("-").reverse().join(".") + ")", { item: it.id, foreign: f.id });
      out.push({ id: f.id, request: r.id, number: r.getString("number"), item: it.id, material: it.getString("material"), qty: o.qty, after: nv, over: o.over });
    });
    if (keeper) X.remember(tx, "keeper", keeper);
  });
  const reqs = []; out.forEach((o) => { if (!reqs.some((q) => q.id === o.request)) reqs.push({ id: o.request, number: o.number }); });
  return { batch: batch, rows: out, requests: reqs };
}

// сколько фото приложили (по заявке): {batch, per:{reqId:{cargo,doc}}}
function photos(app, b) {
  const per = b && typeof b.per === "object" && b.per ? b.per : {};
  let n = 0;
  app.findRecordsByFilter("foreign_issues", "batch = {:b}", "", 0, 0, { b: String(b.batch || "") }).forEach((f) => {
    const p = per[f.getString("request")] || {}; f.set("ph_cargo", parseInt(p.cargo, 10) || 0); f.set("ph_doc", parseInt(p.doc, 10) || 0); app.save(f); n++;
  });
  return { ok: true, n: n };
}

// отменить строку журнала: выданное уменьшается обратно
function undo(app, auth, L, b) {
  let out = null;
  app.runInTransaction((tx) => {
    const f = tx.findRecordById("foreign_issues", L.str(b.id));
    const M = L.isSuper(auth) || ["admin", "manager"].indexOf(L.role(auth)) >= 0;
    if (!M && f.getString("by") !== L.authId(auth)) throw new ForbiddenError("Отменить можно свою запись. Чужую — руководитель или администратор.");
    let it = null; try { it = tx.findRecordById("request_items", f.getString("item")); } catch (_) {}
    if (it) {
      const r = tx.findRecordById("requests", it.getString("request"));
      if (r.getString("status") !== "open") throw new BadRequestError("Заявка № " + r.getString("number") + " закрыта — откройте её повторно, чтобы отменить выдачу.");
      const nv = Math.max(0, r3(it.getFloat("qty_issued") - f.getFloat("qty"))); it.set("qty_issued", nv); tx.save(it);
    }
    L.log(tx, auth, "foreign_undo", "requests", f.getString("request"), "🤝 Отменена выдача по чужой заявке № " + f.getString("number") + ": " + f.getString("material") + " — " + fq(f.getFloat("qty")) + " " + f.getString("unit") +
      (f.getString("keeper") ? " (кладовщик " + f.getString("keeper") + ")" : ""), {});
    tx.delete(f); out = { ok: true };
  });
  return out;
}

function auth(e, roles) { const L = require(`${__hooks}/lib.js`); const a = L.requireRole(e, roles || L.WRITE_ROLES); if (a.getString && a.getString("scope")) throw new ForbiddenError("Нет доступа."); return a; }
module.exports = { auth, parseText, resolve, preview, issue, photos, undo };
