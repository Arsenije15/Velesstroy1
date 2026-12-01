/// <reference path="../pb_data/types.d.ts" />
// VELESSTROY 1.9.75 — автоматизации:
//  (2) заявка Монтажа из программы сразу попадает в «барабан» ОМТС — без PDF: PID → оперативка, ОМТС вписывает поставщика/УПД в позиции и подписывает заявку;
//  (3) напоминания: открыта N дней, «на почте» N дней, закрыта — не передана в учёт (пульт + дашборд);
//  (4) по пятницам — черновик реестра «Учёт» (закрытые с подписями, ещё не в учёте) — проверить и передать одной кнопкой;
//  (5) УПД из папки «Поставки» читаются сами и сразу сверяются с оперативкой (№ УПД, спецификация, позиции).
// Сроки и включение — в программе: ⚙ «Автоматизации» (администратор / руководитель).
function rows(app, sql, model, P) { const R = arrayOf(new DynamicModel(model)); const q = app.db().newQuery(sql); if (P) q.bind(P); q.all(R); return JSON.parse(JSON.stringify(R)); }
function jget(r, f, d) { try { const x = JSON.parse(r.getString(f) || ""); return x == null ? d : x; } catch (_) { return d; } }
const nk = (s) => String(s || "").toLowerCase().replace(/ё/g, "е").replace(/[\s.]/g, "");
const dmy = (s) => { const m = String(s || "").match(/(\d{4})-(\d{2})-(\d{2})/); return m ? m[3] + "." + m[2] + "." + m[1] : String(s || ""); };
const days = (s) => { const t = Date.parse(String(s || "").trim().replace(" ", "T")); return isNaN(t) ? null : Math.max(0, Math.floor((Date.now() - t) / 864e5)); };

// ---------- настройки (меняются в программе) ----------
const DEF = { mz_omts: true, rem_on: true, rem_open: 5, rem_mail: 2, rem_uchet: 1, uchet_on: true, uchet_dow: 5, uchet_hour: 15, upd_auto: true };
function cfgRec(app) { try { return app.findFirstRecordByFilter("org_settings", "key = 'auto'"); } catch (_) { return null; } }
function cfg(app) { const r = cfgRec(app); let d = {}; if (r) { try { d = JSON.parse(r.getString("data") || "{}") || {}; } catch (_) { d = {}; } } return Object.assign({}, DEF, d); }
const DOW = ["", "понедельник", "вторник", "среда", "четверг", "пятница", "суббота", "воскресенье"];
function cfgText(c) {
  return [c.mz_omts ? "Монтаж → барабан ОМТС: вкл" : "Монтаж → барабан ОМТС: выкл", c.rem_on ? "напоминания: открыта " + c.rem_open + " дн., на почте " + c.rem_mail + " дн., не в учёте " + c.rem_uchet + " дн." : "напоминания: выкл",
    c.uchet_on ? "черновик реестра: " + DOW[c.uchet_dow] + ", " + c.uchet_hour + ":00" : "черновик реестра: выкл", c.upd_auto ? "УПД из папки — читать сами: вкл" : "УПД из папки — читать сами: выкл"].join("; ");
}
function cfgSet(app, a, b) {
  const L = require(`${__hooks}/lib.js`); const c = cfg(app);
  const int = (v, lo, hi, d) => { const n = parseInt(v, 10); return isNaN(n) ? d : Math.max(lo, Math.min(hi, n)); };
  ["mz_omts", "rem_on", "uchet_on", "upd_auto"].forEach((k) => { if (b[k] != null) c[k] = !!b[k]; });
  if (b.rem_open != null) c.rem_open = int(b.rem_open, 1, 90, DEF.rem_open);
  if (b.rem_mail != null) c.rem_mail = int(b.rem_mail, 1, 90, DEF.rem_mail);
  if (b.rem_uchet != null) c.rem_uchet = int(b.rem_uchet, 0, 90, DEF.rem_uchet);
  if (b.uchet_dow != null) c.uchet_dow = int(b.uchet_dow, 1, 7, DEF.uchet_dow);
  if (b.uchet_hour != null) c.uchet_hour = int(b.uchet_hour, 0, 23, DEF.uchet_hour);
  let r = cfgRec(app); if (!r) { r = new Record(app.findCollectionByNameOrId("org_settings")); r.set("key", "auto"); }
  const keep = {}; Object.keys(DEF).forEach((k) => { keep[k] = c[k]; });
  const old = jget(r, "data", {}); r.set("data", Object.assign({}, old, keep)); app.save(r);
  L.log(app, a, "auto_cfg", "org_settings", r.id, "Автоматизации изменены: " + cfgText(c), {});
  return cfg(app);
}

// ---------- (2) Монтаж → барабан ОМТС без PDF ----------
// строки по позициям заявки: PID → оперативка (как у PDF), плюс ссылка на позицию
function appRows(app, reqId) {
  const O72 = require(`${__hooks}/lib1972.js`);
  const its = app.findRecordsByFilter("request_items", "request = {:r}", "sort,created", 0, 0, { r: reqId });
  const keys = [...new Set(its.map((i) => i.getString("rd").replace(/\s/g, "")).filter(Boolean).flatMap((t) => [t, t.toUpperCase(), t.toLowerCase()]))];
  const O = {};
  if (keys.length) {
    const ph = keys.map((k, i) => "{:k" + i + "}").join(","); const PP = {}; keys.forEach((k, i) => { PP["k" + i] = k; });
    rows(app, "SELECT COALESCE(pid,'') AS pid, COALESCE(stage,'') AS stage, COALESCE(supplier,'') AS sup, COALESCE(torg,'') AS torg, COALESCE(torg_date,'') AS td FROM oper_rows WHERE REPLACE(COALESCE(pid,''),' ','') IN (" + ph + ") ORDER BY torg DESC",
      { pid: "", stage: "", sup: "", torg: "", td: "" }, PP).forEach((r) => {
      const k = nk(r.pid); const g = O[k] || (O[k] = { stage: r.stage, sups: [], torgs: [], td: r.td, torg: "" });
      if (r.sup && g.sups.indexOf(r.sup) < 0) g.sups.push(r.sup);
      if (r.torg && g.torgs.indexOf(r.torg) < 0) { g.torgs.push(r.torg); if (!g.td) g.td = r.td; }
      if (r.torg && !g.torg) { g.torg = r.torg; g.td = r.td; g.stage = r.stage; }
    });
  }
  return its.map((i) => {
    const pid = i.getString("rd"); const o = O[nk(pid)] || null; const s = O72.stateOf(o ? { torg: o.torg, stage: o.stage } : null);
    const tp = o ? O72.torgParse(o.torgs.join(", "), o.td) : { no: "", date: "" };
    return { pid, name: i.getString("material"), stage: o ? o.stage : "", sup: o ? o.sups.join(", ") : "", upd: tp.no, date: o && o.torgs.length ? tp.date : "", st: s.st, t: s.t,
      item: i.id, qty: i.getFloat("qty_ordered"), unit: i.getString("unit"), has: [i.getString("supplier") && !o ? i.getString("supplier") : "", "", ""] };
  });
}
function mzToOmts(app, a, reqId) {
  const L = require(`${__hooks}/lib.js`); const c = cfg(app); if (!c.mz_omts) return null;
  try { if (app.findRecordsByFilter("omts_docs", "request = {:r}", "", 1, 0, { r: reqId }).length) return null; } catch (_) {}
  const q = app.findRecordById("requests", reqId); const no = q.getString("number");
  const d = new Record(app.findCollectionByNameOrId("omts_docs"));
  d.set("kind", "app"); d.set("request", reqId); d.set("name", "Заявка № " + no + " — из программы (Монтаж)"); d.set("number", no);
  d.set("rows", appRows(app, reqId)); d.set("status", "checked"); d.set("by_name", "Монтаж: " + L.userName(a)); d.set("created_by", a && a.id ? a.id : "");
  app.save(d);
  L.log(app, a, "omts_app", "omts_docs", d.id, "Заявка Монтажа № " + no + " — сразу в барабан ОМТС (без PDF)", {});
  return d.id;
}
// «Вписать и подписать» для заявки из программы: поставщик и УПД — в позиции заявки, подпись ОМТС — на заявке
function fillApp(app, a, r, b) {
  const L = require(`${__hooks}/lib.js`); const O72 = require(`${__hooks}/lib1972.js`);
  const reqId = r.getString("request"); let q; try { q = app.findRecordById("requests", reqId); } catch (_) { throw new BadRequestError("Заявка удалена — подписывать нечего."); }
  if (q.getString("status") === "cancelled") throw new BadRequestError("Заявка аннулирована.");
  const sg = Object.assign({ pos: "Вед. специалист ОМТС", org: "ООО «Велесстрой»", obj: "Геленджик Марина", fio: L.userName(a) || "" }, b.sign || {});
  const E = Array.isArray(b.rows) ? b.rows : []; const R = jget(r, "rows", []); let wrote = 0;
  app.runInTransaction((tx) => {
    R.forEach((x, i) => {
      const e = E[i] || {}; if (e.pid && e.pid !== x.pid) x.pid_edit = String(e.pid).slice(0, 60);
      ["sup", "upd", "date"].forEach((k) => { if (e[k] != null && String(e[k]).trim() !== String(x[k] || "").trim()) { x.edit = x.edit || {}; x.edit[k] = String(e[k]).trim().slice(0, 200); } });
      const val = (k) => (x.edit && x.edit[k] != null ? x.edit[k] : x[k]);
      const write = e.write != null ? !!e.write : x.st === "ok"; x.written = false; if (!write || !x.item) return;
      let it; try { it = tx.findRecordById("request_items", x.item); } catch (_) { return; }
      const tp = O72.torgParse(val("upd"), ""); const no = tp.no || String(val("upd") || "").trim(); const dd = String(val("date") || "").trim() || tp.date;
      if (String(val("sup") || "").trim()) it.set("supplier", String(val("sup")).trim().slice(0, 300));
      if (no) it.set("supply_doc", (no + (dd ? " от " + dd : "")).slice(0, 300));
      if (x.pid_edit) it.set("rd", x.pid_edit);
      tx.save(it); x.written = true; wrote++;
    });
    let sig = {}; try { sig = JSON.parse(q.getString("signatures") || "{}") || {}; } catch (_) { sig = {}; }
    sig.omts = { by: L.authId(a), name: sg.fio || L.userName(a), at: L.fmt(new Date()), who: [sg.pos, sg.org, sg.obj, sg.fio].map((t) => String(t || "").trim()).filter(Boolean).join(", ") };   // в печатной форме — строка «ОМТС», как штамп
    q.set("signatures", sig); q.set("signed_all", ["omts", "wh_head", "resp", "issued", "received"].every((k) => !!sig[k])); tx.save(q);
    r.set("rows", R); r.set("status", "signed"); r.set("signed_by", [sg.pos, sg.org, sg.obj, sg.fio].map((t) => String(t || "").trim()).filter(Boolean).join(" · ")); r.set("signed_at", L.fmt(new Date()));
    tx.save(r);
  });
  L.log(app, a, "omts_pdf_sign", "omts_docs", r.id, "ОМТС: заявка Монтажа № " + q.getString("number") + " (из программы) — вписано позиций " + wrote + " из " + R.length + ", согласовано: " + (sg.fio || L.userName(a)), {});
  return Object.assign(O72.view(app.findRecordById("omts_docs", r.id)), { written: wrote });
}
// заново по оперативке — ручные правки остаются
function recheckApp(app, r) {
  const old = jget(r, "rows", []); const R = appRows(app, r.getString("request"));
  R.forEach((x) => { const o = old.find((y) => y.item === x.item); if (o) { if (o.edit) x.edit = o.edit; if (o.pid_edit) x.pid_edit = o.pid_edit; if (o.written) x.written = o.written; } });
  r.set("rows", R); if (r.getString("status") !== "signed") r.set("status", "checked"); r.set("err", ""); app.save(r);
  return require(`${__hooks}/lib1972.js`).view(r);
}

// ---------- (3) напоминания ----------
function remItems(app) {
  const c = cfg(app); if (!c.rem_on) return [];
  const M = { id: "", number: "", object: "", recipient: "", created: "", handed_at: "", closed_at: "", status: "", uchet: "" };
  const Q = "SELECT id, COALESCE(number,'') AS number, COALESCE(object,'') AS object, COALESCE(recipient,'') AS recipient, COALESCE(created,'') AS created, COALESCE(handed_at,'') AS handed_at, " +
    "COALESCE(closed_at,'') AS closed_at, COALESCE(status,'') AS status, COALESCE(uchet_status,'') AS uchet FROM requests ";
  const out = [];
  rows(app, Q + "WHERE status = 'open' ORDER BY created LIMIT 2000", M).forEach((r) => {
    if (r.handed_at) { const d = days(r.handed_at); if (d !== null && d >= c.rem_open) out.push({ r, d, miss: [{ k: "rem", t: "открыта " + d + " дн. — пора закрыть" }] }); }
    else { const d = days(r.created); if (d !== null && d >= c.rem_mail) out.push({ r, d, miss: [{ k: "mail2", t: "на почте " + d + " дн. — принять или вернуть" }] }); }
  });
  rows(app, Q + "WHERE status = 'closed' AND COALESCE(signed_all, 0) IN (1, 'true') AND COALESCE(uchet_status,'') = '' ORDER BY closed_at LIMIT 2000", M).forEach((r) => {
    const d = days(r.closed_at); if (d !== null && d >= c.rem_uchet) out.push({ r, d, miss: [{ k: "uchet", t: "закрыта " + d + " дн. назад, не в учёте — передать" }] });
  });
  out.sort((x, y) => y.d - x.d);
  return out.slice(0, 300).map((x) => ({ id: x.r.id, href: "#/request/" + x.r.id, no: x.r.number, t1: x.r.object, t2: x.r.recipient, at: x.r.status === "closed" ? x.r.closed_at : x.r.handed_at || x.r.created, miss: x.miss, kind: x.miss[0].k }));
}
function remSummary(app) {
  const c = cfg(app); const L = remItems(app); const by = (k) => L.filter((x) => x.kind === k);
  return { on: c.rem_on, cfg: { open: c.rem_open, mail: c.rem_mail, uchet: c.rem_uchet }, open: by("rem").length, mail: by("mail2").length, uchet: by("uchet").length,
    top: { open: by("rem").slice(0, 6), mail: by("mail2").slice(0, 6), uchet: by("uchet").slice(0, 6) } };
}

// ---------- (4) черновик реестра «Учёт» ----------
function draftGet(app) { try { const r = app.findFirstRecordByFilter("org_settings", "key = 'uchet_draft'"); return jget(r, "data", null); } catch (_) { return null; } }
function draftMake(app, why, auto) {
  const L = require(`${__hooks}/lib.js`);
  const R = require(`${__hooks}/lib1971u.js`).ready(app).filter((x) => x.signed_all !== false);
  let r; try { r = app.findFirstRecordByFilter("org_settings", "key = 'uchet_draft'"); } catch (_) { r = new Record(app.findCollectionByNameOrId("org_settings")); r.set("key", "uchet_draft"); }
  const old = jget(r, "data", {}) || {};
  const d = { at: L.fmt(new Date()), day: L.todayLocal(), why: why || "", ids: R.map((x) => x.id).slice(0, 500), numbers: R.map((x) => x.number).slice(0, 500), used: false, auto: !!auto,
    auto_day: auto ? L.todayLocal() : old.auto_day || "" };   // по расписанию — раз в день, даже если днём собирали вручную
  r.set("data", d); app.save(r);
  L.log(app, null, "uchet_draft", "org_settings", r.id, "Черновик реестра «Учёт»" + (why ? " (" + why + ")" : "") + ": заявок " + d.ids.length, {});
  return d;
}
function draftUse(app, a) {
  let r; try { r = app.findFirstRecordByFilter("org_settings", "key = 'uchet_draft'"); } catch (_) { return null; }
  const d = jget(r, "data", {}); d.used = true; d.used_by = require(`${__hooks}/lib.js`).userName(a); r.set("data", d); app.save(r); return d;
}
// раз в час: в выбранный день и час (по местному времени склада) — один черновик за день
function draftTick(app) {
  const L = require(`${__hooks}/lib.js`); const c = cfg(app); if (!c.uchet_on) return null;
  const loc = new Date(Date.now() + L.tzOffsetMin() * 60000); const dow = loc.getUTCDay() === 0 ? 7 : loc.getUTCDay();
  if (dow !== c.uchet_dow || loc.getUTCHours() !== c.uchet_hour) return null;
  const d = draftGet(app); if (d && d.auto_day === L.todayLocal()) return null;
  return draftMake(app, DOW[c.uchet_dow] + ", " + c.uchet_hour + ":00", true);
}

// ---------- (5) УПД: сверка с оперативкой (общая для «УПД ⇄ оперативка» и папки «Поставки») ----------
// u: { number, supplier_key, spec (или текст «Основания»), items: [{name, unit}] }
function updMatch(app, u) {
  const X = require(`${__hooks}/lib_ext.js`), Q = require(`${__hooks}/lib19.js`), SP = require(`${__hooks}/lib1973.js`);
  const items = Array.isArray(u.items) ? u.items : []; const sk = String(u.supplier_key || ""), w = sk.slice(0, 6);
  let R = w ? app.findRecordsByFilter("oper_rows", "supplier_key ~ {:w}", "", 3000, 0, { w: w }).filter((r) => X.supplierMatch(sk, r.getString("supplier_key"))) : [];
  const uk = X.updKeys(String(u.number || ""));
  const byUpd = uk.length ? R.filter((r) => uk.some((k) => r.getString("upd_keys").indexOf("|" + k + "|") >= 0)) : [];
  const sk0 = SP.specKey(String(u.spec || ""), true) || SP.specKey(String(u.basis || ""));
  let bySpec = [];
  if (sk0 && !byUpd.length) {
    bySpec = R.filter((r) => SP.specHit(sk0, r.getString("contract") + " ; " + r.getString("spec")));
    if (!bySpec.length) bySpec = app.findRecordsByFilter("oper_rows", "contract ~ {:d} || spec ~ {:d}", "", 800, 0, { d: sk0.d }).filter((r) => SP.specHit(sk0, r.getString("contract") + " ; " + r.getString("spec")));
    bySpec.forEach((r) => { if (!R.some((x) => x.id === r.id)) R.push(r); });
  }
  const pick = (r, score, why) => ({ id: r.id, score: Math.round(score * 100), why: why, pid: r.getString("pid"), code: r.getString("code"), object: r.getString("object"), subobject: r.getString("subobject"),
    name: r.getString("name_proj") || r.getString("name_supp") || r.getString("name_1c"), name_supp: r.getString("name_supp"), stage: r.getString("stage"), unit: r.getString("unit_c") || r.getString("unit"),
    qty: r.getFloat("qty_c") || r.getFloat("qty"), torg: r.getString("torg"), source: r.getString("source") });
  const RT = R.map((r) => [Q.tokset(r.getString("name_supp")), Q.tokset(r.getString("name_proj")), Q.tokset(r.getString("name_1c"))]);
  const memo = {};
  const res = items.map((it) => {
    const key = it.name + "|" + it.unit; if (memo[key]) return { name: it.name, candidates: memo[key] };
    const A = Q.toks(it.name);
    const c = R.map((r, ri) => {
      const s = Math.max(Q.simT(A, RT[ri][0]), Q.simT(A, RT[ri][1]), Q.simT(A, RT[ri][2]));
      const onUpd = byUpd.indexOf(r) >= 0, onSpec = !onUpd && bySpec.some((x) => x.id === r.id);
      return { r: r, onUpd, onSpec, s: Math.min(1, s * 0.8 + (onUpd ? 0.35 : onSpec ? 0.3 : 0) + (r.getString("unit_c") && it.unit && r.getString("unit_c").toLowerCase().indexOf(String(it.unit).toLowerCase()) === 0 ? 0.05 : 0)), sim: s };
    }).filter((x) => x.sim >= 0.25 || (x.onUpd && byUpd.length === 1) || (x.onSpec && bySpec.length === 1)).sort((x, y) => y.s - x.s).slice(0, 5);
    const cand = c.map((x) => pick(x.r, x.s, (x.onUpd ? "УПД в оперативке; " : x.onSpec ? "спецификация " + SP.specText(sk0) + " в оперативке; " : "") + "название " + Math.round(x.sim * 100) + "%"));
    memo[key] = cand; return { name: it.name, candidates: cand };
  });
  return { supplier_rows: R.length, upd_rows: byUpd.length, spec: sk0 ? SP.specText(sk0) : "", spec_rows: bySpec.length, items: res };
}
// коротко — для карточки в папке «Поставки»
function matchBrief(m) {
  const n = m.items.length, ok = m.items.filter((x) => x.candidates.length && x.candidates[0].score >= 60).length;
  return { sup_rows: m.supplier_rows, upd_rows: m.upd_rows, spec: m.spec, spec_rows: m.spec_rows, n, ok,
    by: m.upd_rows ? "upd" : m.spec_rows ? "spec" : m.supplier_rows ? "sup" : "none",
    first: m.items.slice(0, 40).map((x) => ({ name: x.name, pid: x.candidates[0] ? x.candidates[0].pid : "", score: x.candidates[0] ? x.candidates[0].score : 0 })) };
}
// папка «Поставки»: новые файлы — сразу в очередь на чтение (если включено)
function autoQueue(app) {
  const c = cfg(app); if (!c.upd_auto) return 0;
  let n = 0;
  try {
    const t = new Date().toISOString().replace("T", " ");
    const R = rows(app, "SELECT id FROM inbox_files WHERE kind = 'upd' AND status = 'new' ORDER BY created LIMIT 20", { id: "" });
    R.forEach((x) => { try { const rr = app.db().newQuery("UPDATE inbox_files SET status = 'queued', queued_at = {:t}, queued_by = 'автоматически' WHERE id = {:id} AND status = 'new'").bind({ t, id: x.id }).execute(); n += rr.rowsAffected(); } catch (_) {} });
  } catch (_) {}
  return n;
}
module.exports = { cfg, cfgSet, cfgText, appRows, mzToOmts, fillApp, recheckApp, remItems, remSummary, draftGet, draftMake, draftUse, draftTick, updMatch, matchBrief, autoQueue, DOW };
