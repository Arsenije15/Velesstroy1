/// <reference path="../pb_data/types.d.ts" />
// VELESSTROY 1.9.110 — 💬 Чат склада: вставка переписки (WhatsApp / Telegram) или своё сообщение + файлы.
// Каждое сообщение разбирается бесплатно, по правилам: строки выдачи «7401 1 20 ПЛ 8» → 📥 как вечерний отчёт (кто выдал = автор),
// слова-задачи («сделать», «проверить», «завтра»…) → 📌 в дневник, «заявка 7420» → ссылка. Слова меняются в программе.
const pad = (n) => ("0" + n).slice(-2);
const mskNow = () => { const d = new Date(Date.now() + 3 * 3600e3); return d.toISOString().slice(0, 16).replace("T", " "); };
function mkAt(dd, mm, yy, hh, mi, def) {
  if (!dd) return def; let y = String(yy || ""); if (y.length === 2) y = "20" + y; if (!y) y = def.slice(0, 4);
  return y + "-" + pad(mm) + "-" + pad(dd) + " " + pad(hh || 0) + ":" + pad(mi || 0);
}
const DEF_TASK = ["задача", "задание", "сделать", "сделай", "нужно", "надо", "проверить", "проверь", "завтра", "напомни", "не забыть", "zadatak", "uradi", "proveri", "sutra", "podseti", "treba"];
function cfgGet(app) {
  let c = {}; try { c = JSON.parse(app.findFirstRecordByFilter("org_settings", "key = 'chat'").getString("data") || "{}") || {}; } catch (_) {}
  return { task: Array.isArray(c.task) && c.task.length ? c.task : DEF_TASK.slice(), def: DEF_TASK.slice() };
}
function cfgSet(app, b) {
  const words = (Array.isArray(b.task) ? b.task : String(b.task || "").split(/[,\n;]+/)).map((x) => String(x).trim().toLowerCase()).filter(Boolean).slice(0, 200);
  let r; try { r = app.findFirstRecordByFilter("org_settings", "key = 'chat'"); } catch (_) { r = new Record(app.findCollectionByNameOrId("org_settings")); r.set("key", "chat"); }
  r.set("data", { task: b.reset ? [] : words }); app.save(r); return cfgGet(app);
}
// ---- разбор вставленной переписки ----
const H_BR = /^‎?\[(\d{1,2})[./](\d{1,2})[./](\d{2,4}),?\s+(\d{1,2}):(\d{2})(?::\d{2})?\]\s*([^:\n]{1,60}?):\s?(.*)$/;     /* [13.12.2026, 09:12:33] Имя: текст */
const H_DASH = /^‎?(\d{1,2})[./](\d{1,2})[./](\d{2,4}),?\s+(\d{1,2}):(\d{2})(?::\d{2})?\s*[-–—]\s*([^:\n]{1,60}?):\s?(.*)$/;   /* 13.12.2026, 09:12 - Имя: текст */
const H_SYS = /^‎?\d{1,2}[./]\d{1,2}[./]\d{2,4},?\s+\d{1,2}:\d{2}(?::\d{2})?\s*[-–—]\s*[^:]+$/;                                 /* служебная строка WhatsApp */
const H_TG = /^(.{1,60}?),\s*\[(?:(\d{1,2})[./](\d{1,2})[./](\d{2,4})\s+)?(\d{1,2}):(\d{2})(?::\d{2})?\]\s*$/;                        /* Имя, [13.12.2026 9:12] — текст ниже */
const MEDIA = /^\s*(?:<[^<>\n]{2,80}>|(?:image|video|audio|document|sticker|gif|media) omitted|(?:изображение|видео|аудио|документ|стикер|gif|медиафайл[ы]?) (?:отсутству(?:ет|ют)|не загружен[ыо]?)|(?:фото|видео|стикер|документ|photo|video))\s*$/i;   /* 1.9.111: только строка-заглушка целиком (раньше «фото Т…» стиралось) */
function split(text, me, defAt) {
  const out = []; let cur = null;
  const push = (o) => { if (cur) out.push(cur); cur = o; };
  String(text || "").replace(/\r/g, "").split("\n").forEach((raw) => {
    const s = raw.replace(/‎|‏/g, "");
    let m = s.match(H_BR) || s.match(H_DASH);
    if (m) { push({ author: m[6].trim(), at: mkAt(m[1], m[2], m[3], m[4], m[5], defAt), lines: [m[7]] }); return; }
    if (H_SYS.test(s)) return;
    m = s.match(H_TG);
    if (m && !/^\s*\d/.test(m[1])) { push({ author: m[1].trim(), at: m[2] ? mkAt(m[2], m[3], m[4], m[5], m[6], defAt) : defAt.slice(0, 11) + pad(m[5]) + ":" + pad(m[6]), lines: [] }); return; }
    if (!cur) cur = { author: me, at: defAt, lines: [] };
    cur.lines.push(s);
  });
  if (cur) out.push(cur);
  return out.map((o) => {
    let t = o.lines.join("\n").replace(/\s+$/g, "").replace(/^\s*\n/g, ""), media = 0;
    if (t && t.split("\n").every((x) => !x.trim() || MEDIA.test(x))) { media = 1; t = ""; }
    return { author: o.author.slice(0, 60), at: o.at, text: t.slice(0, 20000), media: media };
  }).filter((o) => o.text || o.media);
}
// ---- что в сообщении ----
const UNITS = "шт|штук[аи]?|м2|м²|м3|м³|пог\\.?\\s?м|п\\.?м|м|кг|т|тн|л|компл|к-т|уп|упак|рул|меш|пар[аы]?|лист(?:ов|а)?|бухт[аы]?";
const RX_ISSUE = new RegExp("^\\s*(?:(?:выдал[аи]?|выдано|отдал[аи]?|дал[аи]?|vydal|izdao|izdato)\\s+)?(?:№\\s*|з-\\s*|заявк[аеиу]\\s*№?\\s*)?(\\d{4,6}[а-яa-z]?)\\s*[,;:\\s]\\s*(?:поз(?:иция|\\.)?\\s*)?(\\d{1,3})\\s*[,;:\\s—–-]+\\s*(\\d+(?:[.,]\\d+)?(?:\\s*\\+\\s*\\d+(?:[.,]\\d+)?)*)\\s*(?:(" + UNITS + ")(?=\\s|$|[.,;]))?\\.?\\s*(.*)$", "i");
function issueLines(text) {
  const R = [];
  String(text || "").split("\n").forEach((ln) => {
    const m = ln.match(RX_ISSUE); if (!m) return;
    const src = String(m[5] || "").replace(/^(?:с|со|из|откуда|od|sa|iz)\s*[:\-]?\s+/i, "").replace(/[.;,]+$/, "").trim();
    R.push({ no: m[1].toUpperCase(), pos: parseInt(m[2], 10), qty: m[3].replace(/\s+/g, ""), unit: (m[4] || "").toLowerCase(), src: src.slice(0, 200), line: ln.trim().slice(0, 300) });
  });
  return R;
}
const refsOf = (t) => { const s = {}; String(t || "").replace(/(?:заявк[а-яё]*\s*№?\s*|з-\s*|z-\s*|№\s*)(\d{4,6})/gi, (x, n) => { s[n] = 1; return x; }); return Object.keys(s).slice(0, 10); };
function isTask(t, words) {
  const s = " " + String(t || "").toLowerCase().replace(/ё/g, "е").replace(/[^a-zа-я0-9\s]/g, " ") + " ";
  return words.some((w) => w && s.indexOf(" " + w.replace(/ё/g, "е") + " ") >= 0 || (w.length > 4 && s.indexOf(" " + w.replace(/ё/g, "е")) >= 0));
}
// 1.9.111: «пропуск 7401 7383», «пропуск 7401 поз 1,2», «propusk za 7401 prve dve», «пропуск 7401 без 6» → черновик пропуска
const NUMW = { "одн": 1, "одну": 1, "один": 1, "jedn": 1, "jednu": 1, "две": 2, "два": 2, "dve": 2, "dva": 2, "три": 3, "tri": 3, "четыре": 4, "četiri": 4, "cetiri": 4, "пять": 5, "pet": 5, "шесть": 6, "šest": 6, "sest": 6 };
function passOf(t) {
  const s = String(t || "").toLowerCase().replace(/ё/g, "е");
  if (!/(^|[^а-яa-z])(пропуск[аи]?|propusk[a]?)([^а-яa-z]|$)/.test(s)) return null;
  const nos = []; s.replace(/(?:^|[^\d])(\d{4,6})(?!\d)/g, (m, n) => { if (nos.indexOf(n) < 0) nos.push(n); return m; });
  if (!nos.length) return null;   /* «нужен пропуск» без номера — обычное сообщение */
  let pos = [], ex = [];
  if (nos.length === 1) {
    let m = s.match(/(?:поз(?:иции|иция|\.)?|poz(?:icije|icija|\.)?)\s*((?:\d{1,3}\s*(?:-|–|,|и|i|\s)\s*)*\d{1,3})/);
    if (m) m[1].replace(/(\d{1,3})\s*[-–]\s*(\d{1,3})|(\d{1,3})/g, (x, a, b, c) => { if (c) pos.push(+c); else for (let k = +a; k <= +b && k - a < 200; k++) pos.push(k); return x; });
    m = s.match(/(?:перв(?:ые|ую|ая)|prv(?:e|u|a|ih))\s+(\d{1,2}|[a-zа-яč]+)/);
    if (!pos.length && m) { const n = /^\d+$/.test(m[1]) ? +m[1] : (NUMW[m[1]] || NUMW[m[1].slice(0, 4)] || 0); for (let k = 1; k <= n; k++) pos.push(k); }
    m = s.match(/(?:без|bez)\s+(\d{1,3})/); if (m) ex.push(+m[1]);
  }
  return { nos: nos.slice(0, 10), pos: pos, ex: ex };
}
const rkeyOf = (o) => [o.author.toLowerCase(), o.at, String(o.text || "").slice(0, 200)].join("|");
function tsvOf(o) {
  return issueLines(o.text).map((x) => [x.no, x.pos, "", x.qty, x.unit, x.src, o.author, o.at.slice(8, 10) + "." + o.at.slice(5, 7) + "." + o.at.slice(0, 4), "💬 чат: " + x.line].join("\t")).join("\n");
}
function analyze(app, L, b, me) {
  const C = cfgGet(app), defAt = /^\d{4}-\d{2}-\d{2} \d{2}:\d{2}$/.test(String(b.at || "")) ? b.at : mskNow();
  const M = split(b.text, me, defAt); if (M.length > 2000) throw new BadRequestError("Больше 2000 сообщений — вставьте частями.");
  const L9 = require(`${__hooks}/lib19109.js`), seen = {};
  M.forEach((o) => {
    o.key = rkeyOf(o);
    o.dup = !!seen[o.key] || app.findRecordsByFilter("chat_msgs", "rkey = {:k}", "", 1, 0, { k: o.key }).length > 0; seen[o.key] = 1;
    const tsv = tsvOf(o);
    if (tsv) { const p = L9.preview(app, L, { text: tsv, date: o.at.slice(0, 10), add: 1 }); o.issues = p.rows.map((r) => ({ no: r.no, pos: r.pos, qty: r.qty, unit: r.itemUnit || r.unit, src: r.src, st: r.err ? "err" : r.skip ? "skip" : r.st, why: r.err || r.why || "", warn: r.warn || [], name: r.itemName || "" })); o.tsv = tsv; }
    const ps = passOf(o.text);
    if (ps) { o.pass = ps; delete o.issues; delete o.tsv; }
    o.task = !o.issues && !o.pass && isTask(o.text, C.task);
    o.refs = refsOf(o.text);
    o.kind = o.pass ? "pass" : o.issues ? "issue" : o.task ? "task" : o.media ? "media" : o.refs.length ? "ref" : "msg";
  });
  const S = { msgs: M.length, dup: M.filter((o) => o.dup).length, issue: 0, task: 0, ok: 0, wait: 0, pass: 0 };
  M.forEach((o) => { if (o.dup) return; if (o.kind === "issue") { S.issue++; o.issues.forEach((r) => { if (r.st === "ok") S.ok++; if (r.st === "wait") S.wait++; }); } if (o.kind === "task") S.task++; if (o.kind === "pass") S.pass++; });
  return { msgs: M, sum: S };
}
function makePass(app, auth, L, ps) {
  if (!ps || !ps.nos.length) return { err: "в сообщении нет номера заявки" };
  try {
    const L61 = require(`${__hooks}/lib1961.js`); let pos = ps.pos || [];
    if (ps.nos.length === 1 && ps.ex && ps.ex.length && !pos.length) {
      const f = L61.findRequest(app, ps.nos[0]); if (f.many) return { err: "по № " + ps.nos[0] + " несколько заявок — сделайте пропуск в программе" };
      const n = app.findRecordsByFilter("request_items", "request = {:r}", "", 0, 0, { r: f.r.id }).length; for (let k = 1; k <= n; k++) if (ps.ex.indexOf(k) < 0) pos.push(k);
    }
    const r = L61.passDraft(app, auth, L, { nos: ps.nos, pos: ps.nos.length === 1 ? pos : [], printWait: true, src: "chat" });
    if (r.many) return { err: "по № " + r.no + " несколько заявок — сделайте пропуск в программе" };
    return { pass: r.pass.id, title: r.pass.title, rows: (r.pass.rows || []).length, existed: !!r.existed };
  } catch (err) { return { err: "заявка не найдена или ошибка: " + String(err && err.message || err).slice(0, 150) }; }
}
function preview(app, L, auth, b) { return analyze(app, L, b, L.userName(auth) || "Я"); }
// сохранить в чат (и сразу разнести, если просили)
function save(app, e, L, auth) {
  const b = e.requestInfo().body || {}; let files = []; try { files = e.findUploadedFiles("f") || []; } catch (_) {}
  const me = L.userName(auth) || "Я", A = analyze(app, L, b, me), W = L.WRITE_ROLES.indexOf(auth.getString("role")) >= 0 || L.isSuper(auth);
  const doApply = W && String(b.apply) !== "0" && b.apply !== false, batch = "c" + Date.now().toString(36);
  if (!A.msgs.length && files.length) A.msgs.push({ author: me, at: mskNow(), text: "", media: 1, kind: "media", key: me.toLowerCase() + "|" + Date.now(), refs: [] });
  if (!A.msgs.length) throw new BadRequestError("Пусто — напишите сообщение, вставьте переписку или добавьте файл.");
  const col = app.findCollectionByNameOrId("chat_msgs"), R = { saved: 0, dup: 0, wrote: 0, waited: 0, tasks: 0, files: files.length };
  A.msgs.forEach((o, i) => {
    if (o.dup && !(i === A.msgs.length - 1 && files.length)) { R.dup++; return; }   /* 1.9.111: с файлами — сохраняем, иначе файлы пропадали */
    if (o.dup) o.key = o.key + "|" + Date.now();
    const r = new Record(col); r.set("author", o.author); r.set("at", o.at); r.set("text", o.text); r.set("kind", o.kind); r.set("rkey", o.key); r.set("batch", batch);
    r.set("refs", o.refs.join(",")); r.set("by", auth.id); r.set("by_name", me); r.set("src", b.mode === "paste" ? "paste" : "typed");
    if (i === A.msgs.length - 1 && files.length) r.set("files", files);   /* файлы — к последнему сообщению */
    const res = {};
    if (doApply && o.kind === "issue" && o.tsv) {
      const a = require(`${__hooks}/lib19109.js`).apply(app, auth, L, { text: o.tsv, date: o.at.slice(0, 10), add: 1 });
      res.wrote = a.wrote; res.waited = a.waited; res.dup = a.sum.dup; res.err = a.sum.err; res.need = a.sum.need.map((x) => x.no); R.wrote += a.wrote; R.waited += a.waited;
    }
    if (doApply && o.kind === "pass") { Object.assign(res, makePass(app, auth, L, o.pass)); if (res.pass) R.passes = (R.passes || 0) + 1; }
    if (doApply && o.kind === "task") {
      const d = new Record(app.findCollectionByNameOrId("diary")); d.set("user", auth.id); d.set("cat", "todo");
      d.set("text", ("💬 " + o.author + " (" + o.at.slice(8, 10) + "." + o.at.slice(5, 7) + " " + o.at.slice(11) + "): " + o.text).slice(0, 20000)); app.save(d); res.task = d.id; R.tasks++;
    }
    r.set("status", doApply && (o.kind === "issue" || o.kind === "task" || (o.kind === "pass" && res.pass)) ? "done" : "");
    r.set("result", res); app.save(r); R.saved++;
  });
  if (R.saved) L.log(app, auth, "chat", "chat_msgs", "", "💬 Чат: сообщений " + R.saved + (R.wrote ? ", выдач записано " + R.wrote : "") + (R.waited ? ", ждут заявки " + R.waited : "") + (R.tasks ? ", задач " + R.tasks : "") + (R.passes ? ", пропусков " + R.passes : "") + (R.files ? ", файлов " + R.files : ""), { batch: batch });
  R.sum = A.sum; return R;
}
const jres = (r) => { try { return JSON.parse(r.getString("result") || "{}") || {}; } catch (_) { return {}; } };
function list(app, q) {
  const days = Math.min(3650, Math.max(1, parseInt(q.days, 10) || 30)), from = new Date(Date.now() - days * 864e5).toISOString().slice(0, 10);
  const s = String(q.q || "").trim().slice(0, 100), who = String(q.who || "").trim().slice(0, 60);
  let f = "at >= {:f}", P = { f: from };
  if (/^\d{4}-\d{2}-\d{2}$/.test(String(q.day || ""))) { f = "at >= {:f} && at <= {:t}"; P = { f: q.day, t: q.day + " 23:59" }; }   /* 1.9.111: один день — для «📤 Для Claude» */
  if (s) { f += " && (text ~ {:s} || author ~ {:s} || refs ~ {:s})"; P.s = s; }
  if (who) { f += " && author = {:w}"; P.w = who; }
  if (q.kind) { f += " && kind = {:k}"; P.k = String(q.kind); }
  const R = app.findRecordsByFilter("chat_msgs", f, "-at,-created", 1000, 0, P);
  const A = {}; app.findRecordsByFilter("chat_msgs", "at >= {:f}", "", 5000, 0, { f: from }).forEach((r) => { A[r.getString("author")] = 1; });
  return { authors: Object.keys(A).sort(), rows: R.map((r) => ({ id: r.id, author: r.getString("author"), at: r.getString("at"), text: r.getString("text"), kind: r.getString("kind"), status: r.getString("status"),
    refs: r.getString("refs") ? r.getString("refs").split(",") : [], files: r.getStringSlice("files") || [], result: jres(r), by_name: r.getString("by_name") })) };
}
// разнести позже (если сохранили без «сразу разнести»)
function applyOne(app, L, auth, id) {
  const r = app.findRecordById("chat_msgs", L.str(id)); if (r.getString("status") === "done") throw new BadRequestError("Уже разнесено.");
  const o = { author: r.getString("author"), at: r.getString("at"), text: r.getString("text") }, res = {};
  const tsv = tsvOf(o), kind = r.getString("kind");
  if (kind === "pass") { Object.assign(res, makePass(app, auth, L, passOf(o.text))); if (!res.pass) throw new BadRequestError("Пропуск не сделан: " + (res.err || "")); }
  else if (kind === "issue" && tsv) { const a = require(`${__hooks}/lib19109.js`).apply(app, auth, L, { text: tsv, date: o.at.slice(0, 10), add: 1 }); res.wrote = a.wrote; res.waited = a.waited; res.dup = a.sum.dup; res.need = a.sum.need.map((x) => x.no); }
  else {
    const d = new Record(app.findCollectionByNameOrId("diary")); d.set("user", auth.id); d.set("cat", "todo");
    d.set("text", ("💬 " + o.author + " (" + o.at.slice(8, 10) + "." + o.at.slice(5, 7) + " " + o.at.slice(11) + "): " + o.text).slice(0, 20000)); app.save(d); res.task = d.id; r.set("kind", "task");
  }
  r.set("status", "done"); r.set("result", res); app.save(r);
  L.log(app, auth, "chat", "chat_msgs", r.id, "💬 Чат: разнесено сообщение " + o.author + " " + o.at + (res.pass ? " — 🎫 пропуск «" + res.title + "»" : res.wrote != null ? " — выдач " + res.wrote + ", ждут " + res.waited : " — 📌 в дневник"), {});
  return { ok: true, result: res };
}
function del(app, L, auth, id) {
  const r = app.findRecordById("chat_msgs", L.str(id));
  L.log(app, auth, "chat", "chat_msgs", r.id, "💬 Чат: удалено сообщение " + r.getString("author") + " " + r.getString("at") + ": " + r.getString("text").slice(0, 200) + (r.getString("status") === "done" ? " (записанное по нему остаётся)" : ""), {});
  app.delete(r); return { ok: true };
}
module.exports = { passOf, split, issueLines, isTask, cfgGet, cfgSet, preview, save, list, applyOne, del, DEF_TASK };
