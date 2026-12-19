// VELESSTROY 1.9.99 — 🕳 «Незакрытое» (что начато и не закрыто) + 🧠 «Дневник мыслей».
// Незакрытое: только запросы в базу, без нейросети. Расписание на сервере (по умолчанию каждые 2 ч, 9–19 по Москве), у каждого — свои
// «дыры» (админ и руководитель — все). Программа сама ничего не закрывает: «Открыть» / «Закрыть» (обычное окно) / «Отложить 2 ч» / «Не напоминать».
// Правила, пороги, часы и тексты меняются в программе («Инструменты» → «🕳 Незакрытое»).
const RULES = [
  ["ship", "🚚 Отгрузка начата и не завершена", 2],
  ["pass", "🛡 Пропуск не подтверждён / без отгрузки", 2],
  ["req_full", "📋 Всё выдано — заявка не закрыта", 0],
  ["req_one", "📋 Осталась одна невыданная позиция", 0],
  ["req_old", "📋 Заявка открыта больше 7 дней", 168],
  ["nom", "🔢 Выдано без ном. № или без прихода", 0],
  ["rcp", "▣ Приёмка / УПД без места выгрузки или фото груза", 2],
  ["inbox", "📥 Ждут подтверждения в папке (почта, УПД)", 2],
  ["fgn", "🤝 Чужие заявки без фото", 0],
  ["fneg", "📦 Фактический остаток меньше нуля", 0],
  ["skk", "🧾 Акт СКК открыт", 24],
  ["draft", "✏ Брошенный черновик", 2],
  ["sys", "⚙ Система: копии, облако, диск", 0],
  ["todo", "📌 Сделать (из дневника)", 0],
];
function defCfg() {
  const r = {}; RULES.forEach((x) => { r[x[0]] = { on: true, h: x[2], t: x[1] }; });
  return { on: true, from: 9, to: 19, every: 2, disk: 80, rules: r };
}
function cfgGet(app) {
  const d = defCfg(); let c = {};
  try { c = JSON.parse(app.findFirstRecordByFilter("org_settings", "key = 'holes'").getString("data") || "{}") || {}; } catch (_) {}
  const o = Object.assign({}, d, c); o.rules = {};
  RULES.forEach((x) => { o.rules[x[0]] = Object.assign({}, d.rules[x[0]], (c.rules || {})[x[0]] || {}); });
  return o;
}
function cfgSet(app, b) {
  const c = cfgGet(app), n = (v, lo, hi, def) => { v = parseFloat(v); return isNaN(v) ? def : Math.min(hi, Math.max(lo, v)); };
  if (b.on != null) c.on = !!b.on;
  c.from = Math.round(n(b.from, 0, 23, c.from)); c.to = Math.round(n(b.to, 0, 23, c.to)); c.every = Math.round(n(b.every, 1, 12, c.every)); c.disk = Math.round(n(b.disk, 50, 99, c.disk));
  if (c.to < c.from) c.to = c.from;
  Object.keys(b.rules || {}).forEach((k) => {
    if (!c.rules[k]) return; const x = b.rules[k] || {};
    if (x.on != null) c.rules[k].on = !!x.on;
    if (x.h != null) c.rules[k].h = n(x.h, 0, 24 * 60, c.rules[k].h);
    if (x.t != null && String(x.t).trim()) c.rules[k].t = String(x.t).trim().slice(0, 120);
  });
  let r; try { r = app.findFirstRecordByFilter("org_settings", "key = 'holes'"); } catch (_) { r = new Record(app.findCollectionByNameOrId("org_settings")); r.set("key", "holes"); }
  r.set("data", c); app.save(r); return c;
}
const iso = (ms) => new Date(ms).toISOString().replace("T", " ");
const msk = (s) => { const d = new Date(String(s || "").replace(" ", "T")); if (isNaN(d)) return ""; const m = new Date(d.getTime() + 3 * 3600e3); return m.toISOString().slice(0, 16).replace("T", " "); };
const age = (s) => { const d = Date.parse(String(s || "").replace(" ", "T")); return isNaN(d) ? 0 : Date.now() - d; };
function uname(app, id, cache) {
  if (!id) return ""; if (cache[id] != null) return cache[id];
  try { const u = app.findRecordById("users", id); cache[id] = u.getString("name") || u.getString("username"); } catch (_) { cache[id] = ""; }
  return cache[id];
}
const F = (app, col, flt, sort, lim, p) => { try { return app.findRecordsByFilter(col, flt, sort || "-created", lim || 300, 0, p || {}); } catch (_) { return []; } };
// все «дыры» сразу (с владельцем) — потом каждому своё
function computeAll(app) {
  const c = cfgGet(app), R = c.rules, out = [], U = {}, now = Date.now(), cut = (h) => iso(now - h * 3600e3);
  const add = (r, key, text, at, owner, href, act) => out.push({ r, key: r + ":" + key, text, at: at || "", owner: owner || "", who: uname(app, owner, U), href: href || "", act: act || null });
  const on = (k) => c.on !== false && R[k] && R[k].on;
  const reqNo = {}; const rno = (id) => { if (!id) return ""; if (reqNo[id] == null) { try { reqNo[id] = app.findRecordById("requests", id).getString("number"); } catch (_) { reqNo[id] = ""; } } return reqNo[id]; };
  if (on("ship")) {
    F(app, "request_shipments", "(status = 'preparing' && created < {:c}) || (status = 'sent' && issue_done != true && sent_at != '' && sent_at < {:c})", "-created", 200, { c: cut(R.ship.h) }).forEach((s) => {
      const st = s.getString("status"), no = rno(s.getString("request"));
      add("ship", s.id, (st === "preparing" ? "Погрузка начата, машина не отправлена" : "«На машине» — не записано как выдача / доставка") + (no ? " · заявка № " + no : "") + (s.getString("vehicle") ? " · " + s.getString("vehicle") : ""),
        st === "preparing" ? s.getString("created") : s.getString("sent_at"), s.getString("created_by"), s.getString("request") ? "#/request/" + s.getString("request") : "#/requests");
    });
  }
  if (on("pass")) {
    F(app, "passes", "status = 'draft' && created < {:c}", "-created", 200, { c: cut(R.pass.h) }).forEach((p) =>
      add("pass", p.id, "Пропуск-черновик не подтверждён" + (p.getString("no") ? " № " + p.getString("no") : "") + (p.getString("request_no") ? " · заявка № " + p.getString("request_no") : ""), p.getString("created"), p.getString("created_by"), "#/find/" + encodeURIComponent(p.getString("request_no") || p.getString("no") || "пропуск")));
    F(app, "passes", "status = 'confirmed' && shipment = '' && created < {:c}", "-created", 200, { c: cut(Math.max(24, R.pass.h)) }).forEach((p) =>
      add("pass", p.id + ":ns", "Пропуск подтверждён, а отгрузки нет" + (p.getString("no") ? " № " + p.getString("no") : "") + (p.getString("request_no") ? " · заявка № " + p.getString("request_no") : ""), p.getString("confirmed_at") || p.getString("created"), p.getString("created_by"), "#/find/" + encodeURIComponent(p.getString("request_no") || p.getString("no") || "пропуск")));
  }
  if (on("req_full") || on("req_one") || on("req_old")) {
    const RQ = F(app, "requests", "status = 'open' && keeper = ''", "-created", 1000), by = {};   // 1.9.102: чужие (коллег) — не ваша дыра
    if (RQ.length) F(app, "request_items", "request.status = 'open' && request.keeper = ''", "sort", 20000).forEach((i) => { (by[i.getString("request")] = by[i.getString("request")] || []).push(i); });
    RQ.forEach((r) => {
      const its = by[r.id] || [], short = its.filter((i) => i.getFloat("qty_issued") + 1e-9 < i.getFloat("qty_ordered")), no = r.getString("number");
      const act = { type: "qclose", no: no }, href = "#/request/" + r.id, own = r.getString("created_by");
      if (its.length && !short.length && on("req_full")) return add("req_full", r.id, "№ " + no + " — всё выдано, заявка не закрыта · " + r.getString("object"), r.getString("created"), own, href, act);
      if (its.length > 1 && short.length === 1 && its.some((i) => i.getFloat("qty_issued") > 0) && on("req_one")) return add("req_one", r.id, "№ " + no + " — осталась 1 позиция: «" + short[0].getString("material").slice(0, 60) + "»", r.getString("created"), own, href, act);
      if (on("req_old") && age(r.getString("created")) > R.req_old.h * 3600e3) add("req_old", r.id, "№ " + no + " открыта " + Math.floor(age(r.getString("created")) / 864e5) + " дн. · " + r.getString("object"), r.getString("created"), own, href, act);
    });
  }
  if (on("nom")) {
    const by = {};
    F(app, "request_items", "request.status = 'closed' && request.keeper = '' && request.closed_at >= {:d} && qty_issued > 0 && (mpz_code = '' || src = '')", "-created", 3000, { d: iso(now - 30 * 864e5) }).forEach((i) => { (by[i.getString("request")] = by[i.getString("request")] || []).push(i); });
    Object.keys(by).slice(0, 100).forEach((rid) => {
      let r; try { r = app.findRecordById("requests", rid); } catch (_) { return; }
      const L = by[rid], nn = L.filter((i) => !i.getString("mpz_code")).length, ns = L.filter((i) => !i.getString("src")).length;
      add("nom", rid, "№ " + r.getString("number") + " (закрыта): " + [nn ? "без ном. № — " + nn + " поз." : "", ns ? "без прихода — " + ns + " поз." : ""].filter(Boolean).join(", "), r.getString("closed_at"), r.getString("closed_by") || r.getString("created_by"), "#/request/" + rid, { type: "closeinfo", id: rid });
    });
  }
  if (on("rcp")) {
    F(app, "upd_docs", "status != 'draft' && unload_place = '' && created >= {:d} && created < {:c}", "-created", 100, { d: iso(now - 30 * 864e5), c: cut(R.rcp.h) }).forEach((u) =>
      add("rcp", "u" + u.id, "УПД № " + u.getString("number") + " — не указано место выгрузки" + (u.getString("supplier") ? " · " + u.getString("supplier") : ""), u.getString("created"), u.getString("uploaded_by"), "#/find/" + encodeURIComponent(u.getString("number"))));
    F(app, "receipts", "(status = 'completed' || status = 'completed_remarks') && finished_at >= {:d}", "-finished_at", 100, { d: iso(now - 30 * 864e5) }).forEach((r) => {
      if (F(app, "attachments", "receipt = {:r} && kind = 'material'", "", 1, { r: r.id }).length) return;
      add("rcp", "r" + r.id, "Приёмка УПД № " + r.getString("upd_number") + " — нет фото груза", r.getString("finished_at"), r.getString("storekeeper"), "#/receipt/" + r.id);
    });
  }
  if (on("inbox")) {
    F(app, "inbox_files", "status = 'ready' && read_at != '' && read_at < {:c}", "-created", 200, { c: cut(R.inbox.h) }).forEach((x) => {
      const k = x.getString("kind");
      add("inbox", x.id, (k === "upd" ? "УПД" : k === "fgn" ? "Чужая (письмо)" : "Заявка") + (x.getString("number") ? " № " + x.getString("number") : "") + " ждёт подтверждения" + (x.getString("by_name") === "✉ Почта" ? " · из почты" : ""), x.getString("read_at"), x.getString("uploaded_by"), k === "fgn" ? "#/foreign" : "#/inbox/" + (k === "upd" ? "upd" : "zay"));
    });
  }
  if (on("fgn")) {
    const by = {};
    F(app, "foreign_issues", "ph_cargo <= 0 && ph_doc <= 0 && created >= {:d}", "-created", 500, { d: iso(now - 30 * 864e5) }).forEach((x) => { const b = x.getString("batch") || x.id; (by[b] = by[b] || []).push(x); });
    Object.keys(by).slice(0, 60).forEach((b) => { const L = by[b];
      add("fgn", b, "Выдача по чужой заявке № " + [...new Set(L.map((x) => x.getString("number")))].join(", ") + " — без фото груза и заявки (" + L.length + " стр.)", L[0].getString("created"), L[0].getString("by"), "#/foreign"); });
  }
  if (on("fneg")) F(app, "fstock", "qty < 0", "qty", 100).forEach((x) => add("fneg", x.id, "«" + x.getString("name").slice(0, 70) + "»: фактический остаток " + String(Math.round(x.getFloat("qty") * 1000) / 1000).replace(".", ",") + " " + x.getString("unit"), x.getString("updated"), "", "#/find/" + encodeURIComponent(x.getString("name").split(/\s+/).slice(0, 3).join(" "))));
  if (on("skk")) {
    F(app, "skk_acts", "status = 'open' && created < {:c}", "-created", 100, { c: cut(R.skk.h) }).forEach((a) => {
      const ph = F(app, "skk_photos", "act = {:a}", "", 1, { a: a.id }).length;
      add("skk", a.id, "Акт СКК № " + a.getString("number") + " открыт" + (ph ? "" : ", без фото") + (a.getString("supplier") ? " · " + a.getString("supplier") : ""), a.getString("created"), a.getString("created_by"), "#/find/" + encodeURIComponent(a.getString("number") || "акт"));
    });
  }
  if (on("draft")) {
    F(app, "upd_docs", "status = 'draft' && created < {:c}", "-created", 100, { c: cut(R.draft.h) }).forEach((u) => add("draft", "u" + u.id, "Черновик УПД" + (u.getString("number") ? " № " + u.getString("number") : "") + " — не закончен", u.getString("created"), u.getString("uploaded_by"), "#/find/" + encodeURIComponent(u.getString("number") || "УПД")));
    F(app, "mz_docs", "status = 'draft' && created < {:c}", "-created", 100, { c: cut(Math.max(24, R.draft.h)) }).forEach((d) => add("draft", "m" + d.id, "Черновик документа МЗ" + (d.getString("number") ? " № " + d.getString("number") : "") + " — не отправлен", d.getString("created"), d.getString("created_by"), "#/mz"));
  }
  if (on("sys")) {
    try { require(`${__hooks}/lib1946.js`).status(app).alarm.forEach((m, i) => add("sys", "b" + i + ":" + m.slice(0, 40), m, "", "", "#/tools")); } catch (_) {}
    try {
      const o = toString($os.cmd("df", "-P", app.dataDir()).output()).split("\n")[1] || ""; const p = parseInt((o.match(/(\d+)%/) || [])[1] || "0", 10);
      if (p >= c.disk) add("sys", "disk", "Диск сервера заполнен на " + p + "% (порог " + c.disk + "%)", "", "", "#/tools");
    } catch (_) {}
  }
  if (on("todo")) F(app, "diary", "cat = 'todo' && done != true", "-created", 300).forEach((d) => add("todo", d.id, d.getString("text").slice(0, 160), d.getString("created"), d.getString("user"), "#/diary", { type: "todo", id: d.id }));
  return out;
}
function visible(L, u) {
  const role = u.getString("role"), all = role === "admin" || role === "manager";
  return L.filter((x) => x.r === "sys" ? role === "admin" : x.r === "todo" ? x.owner === u.id : all || x.owner === u.id || !x.owner);
}
function marks(app, uid) {
  const M = {}, now = iso(Date.now());
  F(app, "holes_marks", "user = {:u} && (mute = true || until > {:n})", "-created", 2000, { u: uid, n: now }).forEach((m) => { M[m.getString("key")] = m.getBool("mute") ? "mute" : "snooze"; });
  return M;
}
function mine(app, u, all) {
  const M = marks(app, u.id);
  return visible(all || computeAll(app), u).filter((x) => !M[x.key]).sort((a, b) => (a.at || "z") < (b.at || "z") ? -1 : 1);
}
function mark(app, u, b) {
  const L = require(`${__hooks}/lib.js`), key = String(b.key || "").slice(0, 300), kind = b.kind === "mute" ? "mute" : "snooze";
  if (!key) throw new BadRequestError("Нет ключа.");
  const r = new Record(app.findCollectionByNameOrId("holes_marks"));
  r.set("user", u.id); r.set("key", key); r.set("mute", kind === "mute"); r.set("until", iso(Date.now() + (kind === "mute" ? 3650 * 864e5 : (parseFloat(b.hours) || 2) * 3600e3)));
  r.set("reason", String(b.reason || "").slice(0, 500)); r.set("text", String(b.text || "").slice(0, 300)); app.save(r);
  if (kind === "mute") try { L.log(app, u, "holes_mute", "holes_marks", r.id, "🕳 Не напоминать: «" + String(b.text || key).slice(0, 120) + "»" + (b.reason ? " — причина: " + String(b.reason).slice(0, 200) : ""), {}); } catch (_) {}
  return { ok: true, kind };
}
// снимок на каждого — для 🔔 «🕳 Незакрытое: N» (новое с прошлой проверки) и вечернего итога (что закрыто за день)
function snap(app, u, L) {
  const day = msk(iso(Date.now())).slice(0, 10); let r; try { r = app.findFirstRecordByFilter("holes_snap", "user = {:u}", { u: u.id }); } catch (_) { r = new Record(app.findCollectionByNameOrId("holes_snap")); r.set("user", u.id); }
  let prev = []; try { prev = JSON.parse(r.getString("keys") || "[]") || []; } catch (_) {}
  let dmap = {}; try { dmap = r.getString("day") === day ? JSON.parse(r.getString("day_map") || "{}") || {} : {}; } catch (_) {}
  const keys = L.map((x) => x.key), nw = keys.filter((k) => prev.indexOf(k) < 0);
  L.forEach((x) => { dmap[x.key] = (x.text || "").slice(0, 200); });
  r.set("keys", JSON.stringify(keys)); r.set("n", keys.length); r.set("new_n", nw.length); r.set("at", iso(Date.now())); r.set("day", day);
  r.set("day_map", JSON.stringify(dmap)); app.save(r);
  return { n: keys.length, new_n: nw.length };
}
function runAll(app, force) {
  const c = cfgGet(app), h = new Date(Date.now() + 3 * 3600e3).getUTCHours(), stamp = msk(iso(Date.now())).slice(0, 13);
  if (!force) {
    if (!c.on || h < c.from || h > c.to) return { skipped: "вне часов" };
    if ((h - c.from) % c.every !== 0 && h !== c.to) return { skipped: "не час проверки" };
    if (app.store().get("vs_holes_last") === stamp) return { skipped: "уже было" };
  }
  app.store().set("vs_holes_last", stamp);
  const all = computeAll(app), res = [];
  F(app, "users", "active = true && scope = '' && (role = 'admin' || role = 'manager' || role = 'storekeeper')", "username", 500).forEach((u) => {
    const s = snap(app, u, mine(app, u, all)); if (h === c.to || force === "evening") { try { const r = app.findFirstRecordByFilter("holes_snap", "user = {:u}", { u: u.id }); r.set("evening_at", iso(Date.now())); app.save(r); } catch (_) {} }
    res.push({ user: u.getString("username"), n: s.n, new_n: s.new_n });
  });
  return { ok: true, users: res.length, res, total: all.length };
}
function snapGet(app, u) {
  try { const r = app.findFirstRecordByFilter("holes_snap", "user = {:u}", { u: u.id });
    return { n: r.getInt("n"), new_n: r.getInt("new_n"), at: r.getString("at"), evening_at: r.getString("evening_at"), day: r.getString("day") }; } catch (_) { return { n: 0, new_n: 0, at: "" }; }
}
// итог дня: что было в течение дня и закрыто (нет среди открытых сейчас)
function day(app, u, L) {
  let r = null; try { r = app.findFirstRecordByFilter("holes_snap", "user = {:u}", { u: u.id }); } catch (_) {}
  let dmap = {}; try { if (r && r.getString("day") === msk(iso(Date.now())).slice(0, 10)) dmap = JSON.parse(r.getString("day_map") || "{}") || {}; } catch (_) {}
  const open = {}; L.forEach((x) => { open[x.key] = 1; });
  return { done: Object.keys(dmap).filter((k) => !open[k]).map((k) => dmap[k]) };
}

// ---------------- 🧠 Дневник мыслей (видит только автор) ----------------
const CATS = { idea: "💡 идея", problem: "🕳 проблема", todo: "📌 сделать", thought: "💭 мысль" };
const sameDay = (s) => msk(s).slice(0, 10) === msk(iso(Date.now())).slice(0, 10);
function dSave(app, e, u) {
  const L = require(`${__hooks}/lib.js`), b = e.requestInfo().body || {};
  let r;
  if (b.id) { r = app.findRecordById("diary", String(b.id)); if (r.getString("user") !== u.id) throw new ForbiddenError("Чужая запись.");
    if (!sameDay(r.getString("created"))) throw new BadRequestError("Изменить можно только в тот же день.");
  } else { r = new Record(app.findCollectionByNameOrId("diary")); r.set("user", u.id); }
  const text = String(b.text || "").trim(); let files = []; try { files = e.findUploadedFiles("f") || []; } catch (_) {}
  if (!text && !files.length && !b.id) throw new BadRequestError("Пусто — напишите мысль или добавьте фото.");
  if (b.text != null) r.set("text", text.slice(0, 20000));
  if (b.cat != null) r.set("cat", CATS[b.cat] ? b.cat : "");
  if (files.length) r.set("photo", files[0]);
  if (b.drop_photo) r.set("photo", "");
  app.save(r);
  return dView(r);
}
function dView(r) { return { id: r.id, text: r.getString("text"), cat: r.getString("cat"), photo: r.getString("photo"), done: r.getBool("done"), created: r.getString("created") }; }
function dDel(app, u, id) {
  const r = app.findRecordById("diary", String(id)); if (r.getString("user") !== u.id) throw new ForbiddenError("Чужая запись.");
  if (!sameDay(r.getString("created"))) throw new BadRequestError("Удалить можно только в тот же день.");
  app.delete(r); return { ok: true };
}
function dDone(app, u, b) {
  const r = app.findRecordById("diary", String(b.id)); if (r.getString("user") !== u.id) throw new ForbiddenError("Чужая запись.");
  r.set("done", !!b.done); r.set("done_at", b.done ? iso(Date.now()) : ""); app.save(r); return dView(r);
}
// «📤 Для Claude»: дневник + действия в программе + открытые дыры — один текст, никуда не отправляется
function forClaude(app, u, days) {
  days = days === 7 ? 7 : 1;
  const d0 = msk(iso(Date.now())).slice(0, 10), since = days === 1 ? iso(Date.parse(d0 + "T00:00:00+03:00")) : iso(Date.now() - 7 * 864e5);
  const D = F(app, "diary", "user = {:u} && created >= {:s}", "created", 2000, { u: u.id, s: since });
  const A = F(app, "activity_log", "user = {:u} && created >= {:s}", "created", 3000, { u: u.id, s: since });
  const H = mine(app, u);
  const t = (s) => days === 1 ? msk(s).slice(11, 16) : msk(s).slice(8, 10) + "." + msk(s).slice(5, 7) + " " + msk(s).slice(11, 16);
  const lines = ["ДНЕВНИК — " + (u.getString("name") || u.getString("username")) + " — " + (days === 1 ? d0.split("-").reverse().join(".") : "последние 7 дней"), ""];
  lines.push("🧠 ЗАПИСИ (" + D.length + "):"); if (!D.length) lines.push("— нет");
  D.forEach((x) => lines.push(t(x.getString("created")) + " " + (CATS[x.getString("cat")] ? "[" + CATS[x.getString("cat")] + "] " : "") + (x.getString("cat") === "todo" ? (x.getBool("done") ? "✔ " : "☐ ") : "") + x.getString("text").replace(/\s*\n\s*/g, " / ") + (x.getString("photo") ? " [фото]" : "")));
  lines.push("", "⚙ ДЕЙСТВИЯ В ПРОГРАММЕ (" + A.length + "):"); if (!A.length) lines.push("— нет");
  A.slice(-300).forEach((x) => lines.push(t(x.getString("created")) + " " + x.getString("summary").replace(/\s*\n\s*/g, " / ").slice(0, 300)));
  lines.push("", "🕳 ОТКРЫТО СЕЙЧАС (" + H.length + "):"); if (!H.length) lines.push("— ничего");
  H.slice(0, 200).forEach((x) => lines.push("- " + x.text + (x.at ? " (с " + msk(x.at).slice(8, 10) + "." + msk(x.at).slice(5, 7) + " " + msk(x.at).slice(11, 16) + ")" : "")));
  let FB = []; try { FB = require(`${__hooks}/lib19124.js`).forClaude(app, since); } catch (_) { FB = []; }   // 1.9.124: «📨 Замечания» от СКК / склада
  lines.push("", "📨 ЗАМЕЧАНИЯ И ПРЕДЛОЖЕНИЯ (" + FB.length + "):"); if (!FB.length) lines.push("— нет"); FB.forEach((x) => lines.push("- " + x));
  return { text: lines.join("\n"), n_diary: D.length, n_act: A.length, n_holes: H.length, n_fb: FB.length };
}
function dAuth(e) { const a = e.auth; if (!a || a.getString("scope")) throw new ForbiddenError("Нет доступа."); if (!a.getBool("active")) throw new ForbiddenError("Пользователь отключён."); return a; }
module.exports = { dAuth, RULES, cfgGet, cfgSet, computeAll, mine, mark, runAll, snapGet, day, dSave, dDel, dDone, forClaude, CATS, msk };
