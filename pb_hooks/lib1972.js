/// <reference path="../pb_data/types.d.ts" />
// VELESSTROY 1.9.72 — ОМТС: «барабан» PDF заявок Монтажа. По PID из PDF — оперативка: поставщик, УПД, статус;
// можно ли выдавать (есть УПД / поставлено / законтрактовано / отгружено); вписать в тот же PDF поставщика, УПД, дату, № заявки вверху и подпись ОМТС.
function rows(app, sql, model, P) { const R = arrayOf(new DynamicModel(model)); const q = app.db().newQuery(sql); if (P) q.bind(P); q.all(R); return JSON.parse(JSON.stringify(R)); }
function jget(r, f, d) { try { const x = JSON.parse(r.getString(f) || ""); return x == null ? d : x; } catch (_) { return d; } }
const nk = (s) => String(s || "").toLowerCase().replace(/ё/g, "е").replace(/[\s.]/g, "");
function run(args) { return toString($os.cmd("timeout", "240", "nice", "-n", "10", "python3", ...args).output()); }
function filePath(app, r, f) { return app.dataDir() + "/storage/" + r.baseFilesPath() + "/" + r.getString(f); }
const dmy = (s) => { const m = String(s || "").match(/(\d{4})-(\d{2})-(\d{2})/); return m ? m[3] + "." + m[2] + "." + m[1] : String(s || ""); };

function auth(e) {
  const L = require(`${__hooks}/lib.js`); const a = e.auth;
  const sc = a && a.getString ? a.getString("scope") : "";
  if (sc !== "omts") L.requireRole(e, ["admin", "manager", "storekeeper"]);
  return a;
}
// состояние позиции по оперативке
function stateOf(o) {
  if (!o) return { st: "none", t: "нет в оперативке" };
  const s = String(o.stage || "").toLowerCase();
  if (String(o.torg || "").trim()) return { st: "ok", t: "есть УПД" + (o.stage ? " · " + o.stage : "") };
  if (/постав|законтракт|отгруж/.test(s)) return { st: "wait", t: o.stage + " · УПД ещё нет" };
  return { st: "no", t: o.stage ? o.stage + " — выдавать нельзя" : "статус не указан — выдавать нельзя" };
}
function analyse(app, scan, fname) {
  const P = scan.pages || []; if (!P.length) throw new BadRequestError("PDF пустой или не читается (это скан? нужен PDF из программы).");
  // кандидаты в PID: слова с цифрой; ищем в оперативке
  const W = []; P.forEach((p, pi) => p.words.forEach((w) => { if (/\d/.test(w[4]) && w[4].length >= 3 && w[4].length <= 40) W.push({ pi, w }); }));
  const keys = [...new Set(W.flatMap((x) => { const t = String(x.w[4]).replace(/\s/g, ""); return [t, t.toUpperCase(), t.toLowerCase()]; }))].slice(0, 2700);   // в SQLite LOWER не знает кириллицу
  const O = {};
  if (keys.length) {
    const ph = keys.map((k, i) => "{:k" + i + "}").join(","); const PP = {}; keys.forEach((k, i) => { PP["k" + i] = k; });
    rows(app, "SELECT '' AS k, COALESCE(pid,'') AS pid, COALESCE(name_1c,'') AS n1, COALESCE(name_proj,'') AS np, COALESCE(stage,'') AS stage, " +
      "COALESCE(supplier,'') AS sup, COALESCE(torg,'') AS torg, COALESCE(torg_date,'') AS td FROM oper_rows WHERE REPLACE(COALESCE(pid,''),' ','') IN (" + ph + ") ORDER BY torg DESC",
      { k: "", pid: "", n1: "", np: "", stage: "", sup: "", torg: "", td: "" }, PP).forEach((r) => {
      r.k = nk(r.pid); const g = O[r.k] || (O[r.k] = { pid: r.pid, name: r.n1 || r.np, stage: r.stage, sups: [], torgs: [], td: r.td });
      if (r.sup && g.sups.indexOf(r.sup) < 0) g.sups.push(r.sup);
      if (r.torg && g.torgs.indexOf(r.torg) < 0) { g.torgs.push(r.torg); if (!g.td) g.td = r.td; }
      if (r.torg && !g.torg) { g.torg = r.torg; g.td = r.td; g.stage = r.stage; }
    });
  }
  // колонки 6–8 (ОМТС): по строке нумерации «5 6 7 8 9», иначе по шапке «Контрагент / № / Дата»
  const geom = { pages: P.map((p) => ({ w: p.w, h: p.h })), cols: null, sig: null };
  P.some((p, pi) => {
    const by = {}; p.words.forEach((w) => { if (/^\d{1,2}$/.test(w[4])) { const y = Math.round(w[1]); (by[y] = by[y] || []).push(w); } });
    return Object.keys(by).some((y) => {
      const L = by[y]; const f = (n) => L.find((w) => w[4] === n); const a = [f("5"), f("6"), f("7"), f("8"), f("9")];
      if (a.some((x) => !x)) return false; const c = a.map((w) => (w[0] + w[2]) / 2); if (!(c[0] < c[1] && c[1] < c[2] && c[2] < c[3] && c[3] < c[4])) return false;
      geom.cols = { page: pi, y: +y, c6: [(c[0] + c[1]) / 2, (c[1] + c[2]) / 2], c7: [(c[1] + c[2]) / 2, (c[2] + c[3]) / 2], c8: [(c[2] + c[3]) / 2, Math.min((c[3] + c[4]) / 2, c[3] + (c[3] - c[2]) / 2)] }; return true;   // 1.9.73: колонка 9 широкая — правый край «Даты» симметрично
    });
  });
  if (!geom.cols) P.some((p, pi) => { const k = p.words.find((w) => /^контрагент/i.test(w[4])); if (!k) return false;
    const n = p.words.find((w) => w[4] === "№" && Math.abs(w[1] - k[1]) < 3 && w[0] > k[2]), d = p.words.find((w) => /^дата$/i.test(w[4]) && Math.abs(w[1] - k[1]) < 3 && w[0] > k[2]);
    if (!n || !d) return false; const c = [(k[0] + k[2]) / 2, (n[0] + n[2]) / 2, (d[0] + d[2]) / 2], w6 = c[1] - c[0];
    geom.cols = { page: pi, y: k[3], c6: [c[0] - w6 / 2, (c[0] + c[1]) / 2], c7: [(c[0] + c[1]) / 2, (c[1] + c[2]) / 2], c8: [(c[1] + c[2]) / 2, c[2] + (c[2] - c[1]) / 2] }; return true; });
  if (!geom.cols) throw new BadRequestError("В PDF не нашёл таблицу заявки (колонки «Контрагент / № / Дата»). Нужен PDF «Заявка на выдачу ТМЦ» из программы.");
  // строки: PID из оперативки, левее колонок ОМТС, ниже шапки
  const seen = {}; const R = [];
  W.filter((x) => O[nk(x.w[4])] && x.w[2] < geom.cols.c6[0] && (x.pi > geom.cols.page || x.w[1] > geom.cols.y)).forEach((x) => {
    const k = x.pi + ":" + Math.round(x.w[1]); if (seen[k]) return; seen[k] = 1; R.push({ pi: x.pi, w: x.w, o: O[nk(x.w[4])] });
  });
  if (!R.length) throw new BadRequestError("В PDF нет PID из оперативки. Проверьте: загружена ли свежая оперативка и это ли заявка Монтажа.");
  R.sort((a, b) => a.pi - b.pi || a.w[1] - b.w[1]);
  const out = R.map((x, i) => {
    const nx = R[i + 1] && R[i + 1].pi === x.pi ? R[i + 1].w[1] : x.w[1] + 22; const h = Math.max(12, Math.min(60, nx - x.w[1]));
    const pg = P[x.pi]; const inCol = (c) => pg.words.filter((w) => (w[0] + w[2]) / 2 > c[0] && (w[0] + w[2]) / 2 < c[1] && w[1] >= x.w[1] - 3 && w[1] < x.w[1] + h - 3).map((w) => w[4]).join(" ");
    const s = stateOf(x.o);
    return { pid: x.o.pid, name: x.o.name, stage: x.o.stage, sup: x.o.sups.join(", "), upd: x.o.torgs.join(", "), date: dmy(x.o.td), st: s.st, t: s.t,
      page: x.pi, y: (x.w[1] + x.w[3]) / 2, y0: x.w[1], h, has: [inCol(geom.cols.c6), inCol(geom.cols.c7), inCol(geom.cols.c8)] };
  });
  // подпись ОМТС: слово «ОМТС» ниже таблицы
  const last = out[out.length - 1];
  P.some((p, pi) => { if (pi < last.page) return false; const s = p.words.filter((w) => /^омтс$/i.test(w[4]) && (pi > last.page || w[1] > last.y)).sort((a, b) => a[1] - b[1])[0];
    if (s) { geom.sig = { page: pi, x: s[0], y: (s[1] + s[3]) / 2 }; return true; } return false; });
  // № заявки: «455-АР» в шапке первой страницы, иначе из имени файла
  let no = ""; (P[0].words || []).some((w) => { if (/^\d{1,6}-[А-ЯЁA-Z]{1,6}$/.test(w[4]) && w[1] < geom.cols.y) { no = w[4]; return true; } return false; });
  if (!no) { const m = String(fname || "").match(/(\d{1,6}-[А-ЯЁA-Zа-яa-z]{1,6})/); if (m) no = m[1].toUpperCase(); }
  return { rows: out, geom, number: no };
}
function save(app, a, e) {
  const L = require(`${__hooks}/lib.js`);
  let files = []; try { files = e.findUploadedFiles("f") || []; } catch (_) {}
  if (!files.length) throw new BadRequestError("Выберите PDF заявок Монтажа.");
  const res = [];
  files.slice(0, 30).forEach((f) => {
    const r = new Record(app.findCollectionByNameOrId("omts_docs"));
    r.set("file", f); r.set("name", String(f.originalName || f.name).slice(0, 200)); r.set("status", "new");
    r.set("by_name", L.userName(a)); r.set("created_by", a && a.id ? a.id : "");
    app.save(r);
    try {
      const scan = JSON.parse(run([`${__hooks}/omts_pdf.py`, "scan", filePath(app, r, "file")]));
      const an = analyse(app, scan, r.getString("name"));
      r.set("rows", an.rows); r.set("geom", an.geom); r.set("number", an.number); r.set("status", "checked"); r.set("err", "");
    } catch (err) { r.set("status", "error"); r.set("err", String(err && err.message || err).replace(/^GoError:\s*/, "").slice(0, 500)); }
    app.save(r); res.push(view(r));
  });
  L.log(app, a, "omts_pdf", "omts_docs", "", "ОМТС: загружено PDF заявок Монтажа — " + res.length + " (" + res.map((x) => x.name).join(", ").slice(0, 300) + ")", {});
  return res;
}
function view(r) {
  const R = jget(r, "rows", []);
  return { id: r.id, kind: r.getString("kind") || "pdf", request: r.getString("request"), name: r.getString("name"), number: r.getString("number"), status: r.getString("status"), err: r.getString("err"), rows: R, by_name: r.getString("by_name"),
    signed_by: r.getString("signed_by"), signed_at: r.getString("signed_at"), created: r.getString("created"), has_out: !!r.getString("out"),
    n: R.length, ok: R.filter((x) => x.st === "ok").length, wait: R.filter((x) => x.st === "wait").length, bad: R.filter((x) => x.st === "no" || x.st === "none").length };
}
function list(app) { return app.findRecordsByFilter("omts_docs", "id != ''", "-created", 200, 0).map(view); }
// заново проверить по свежей оперативке (без повторной загрузки)
function recheck(app, r) {
  if (r.getString("kind") === "app") return require(`${__hooks}/lib1975.js`).recheckApp(app, r);   // 1.9.75: заявка из программы
  const scan = JSON.parse(run([`${__hooks}/omts_pdf.py`, "scan", filePath(app, r, "file")]));
  const an = analyse(app, scan, r.getString("name")); const old = jget(r, "rows", []);
  an.rows.forEach((x) => { const o = old.find((y) => y.pid === x.pid && Math.abs((y.y || 0) - (x.y || 0)) < 3); if (o && o.edit) x.edit = o.edit; if (o && o.pid_edit) x.pid_edit = o.pid_edit; });
  r.set("rows", an.rows); r.set("geom", an.geom); if (!r.getString("number")) r.set("number", an.number);
  r.set("status", r.getString("out") ? "signed" : "checked"); r.set("err", ""); app.save(r); return view(r);
}
// 1.9.73: как на заявке 7119 — «Контрагент» коротко и крупно (без ООО/АО), «№» — только номер УПД, «Дата»; подпись ОМТС — штамп в 4 строки (+ скан подписи)
const LEGAL = /(^|\s)(ООО|ОАО|ЗАО|ПАО|АО|ИП|НАО|ООО\s+НПП|НПП|ТД)(?=\s|$)/gi;
function supShort(s) { return String(s || "").split(/[,;]\s*/).map((x) => x.replace(/[«»"“”„']/g, " ").replace(LEGAL, " ").replace(/\s+/g, " ").trim().toUpperCase()).filter(Boolean).filter((x, i, A) => A.indexOf(x) === i).join(", "); }
function torgParse(t, td) {
  const out = []; String(t || "").split(/[\n;,]+/).map((x) => x.trim()).filter(Boolean).forEach((x) => {
    const d = (x.match(/(\d{2}\.\d{2}\.\d{4})/) || [])[1] || "";
    const no = x.replace(/[№#]/g, " ").replace(/(^|[\s(])(?:упд|торг[\s-]*12|тн|ттн|укд|с\/ф|сф|сч[её]т-?фактура|накладная)(?=[\s:.]|$)/gi, " ").replace(/\s+от\s+.*$/i, "").replace(/\d{2}\.\d{2}\.\d{4}/, "").trim().split(/\s+/)[0] || "";
    if (no && !out.some((o) => o.no === no)) out.push({ no, d });
  });
  return { no: out.map((o) => o.no).join(", "), date: (out.find((o) => o.d) || {}).d || dmy(td) };
}
function fill(app, a, r, b) {
  const L = require(`${__hooks}/lib.js`);
  if (r.getString("status") === "error") throw new BadRequestError("Этот PDF не прочитан — загрузите другой.");
  if (r.getString("kind") === "app") return require(`${__hooks}/lib1975.js`).fillApp(app, a, r, b);   // 1.9.75: без PDF — в позиции и подпись на заявке
  const v = recheck(app, r); const G = jget(r, "geom", {}); const C = G.cols;
  const no = String(b.number == null ? r.getString("number") : b.number).trim().slice(0, 60);
  const sg = Object.assign({ pos: "Вед. специалист ОМТС", org: "ООО «Велесстрой»", obj: "Геленджик Марина", fio: L.userName(a) || "" }, b.sign || {});
  const E = Array.isArray(b.rows) ? b.rows : [];
  const R = jget(r, "rows", []);
  const D = []; let wrote = 0;
  R.forEach((x, i) => {
    const e = E[i] || {}; if (e.pid && e.pid !== x.pid) x.pid_edit = String(e.pid).slice(0, 60);
    ["sup", "upd", "date"].forEach((k) => { if (e[k] != null && String(e[k]).trim() !== String(x[k] || "").trim()) { x.edit = x.edit || {}; x.edit[k] = String(e[k]).trim().slice(0, 200); } });
    const val = (k) => (x.edit && x.edit[k] != null ? x.edit[k] : x[k]);
    const write = e.write != null ? !!e.write : x.st === "ok";
    x.written = false; if (!write) return;
    const tp = torgParse(val("upd"), "");
    const cells = [[C.c6, supShort(val("sup")), 0], [C.c7, tp.no || val("upd"), 1], [C.c8, val("date") || tp.date, 2]];
    const lines = Math.max(1, Math.min(4, Math.floor(x.h / 8)));
    cells.forEach((c) => {
      if (!c[1] || String(x.has[c[2]] || "").trim()) return;
      D.push({ page: x.page, x: (c[0][0] + c[0][1]) / 2, y: x.y + (lines > 1 ? (Math.min(x.h, lines * 8) / 2 - 4) : 0), w: c[0][1] - c[0][0] - 4, text: c[1], size: c[2] === 0 ? 7 : 6.5, bold: c[2] === 0, lines, align: "c", vmid: true, color: [10, 10, 10] });
      wrote++;
    });
    x.written = true;
  });
  // штамп ОМТС: должность / организация / объект / ФИО — 4 строки, как печать
  const today = L.todayLocal().split("-").reverse().join(".");
  const st = [sg.pos, sg.org, sg.obj, sg.fio].map((t) => String(t || "").trim()).filter(Boolean);
  const pg0 = (G.pages || [{ w: 842, h: 595 }])[0];
  const sx = G.sig ? G.sig.x + 175 : pg0.w * 0.55, sy = G.sig ? G.sig.y : 40, spage = G.sig ? G.sig.page : 0;
  // компактно, в строке «ОМТС» (между линией строки выше и «ПРИНЯТО В РАБОТУ»): 4 строки по 6 pt
  const LS = 6.4, cy = sy + 4;
  st.forEach((t, k) => D.push({ page: spage, x: sx, y: cy - (st.length - 1) * LS / 2 + k * LS, text: t, size: 6.2, bold: true, align: "l", vmid: true, color: [25, 45, 150] }));
  const hasImg = b.sign_img && /^data:image\/(png|jpe?g);base64,/.test(String(b.sign_img)) && String(b.sign_img).length < 1500000;
  D.push({ page: spage, x: sx + (hasImg ? 185 : 95), y: cy, text: today, size: 6.5, bold: false, align: "l", vmid: true, color: [25, 45, 150] });
  const tmp = $os.tempDir() + "/omts_" + r.id + "_" + Date.now();
  // скан подписи (картинка) — правее штампа
  if (hasImg) {
    D.push({ page: spage, img_data: String(b.sign_img), x: sx + 95, y: cy, h: 24 });
  }
  r.set("rows", R); app.save(r);
  $os.writeFile(tmp + ".json", JSON.stringify({ draws: D }), 0o600);
  try { run([`${__hooks}/omts_pdf.py`, "fill", filePath(app, r, "file"), tmp + ".pdf", tmp + ".json"]); }
  catch (err) { throw new BadRequestError("Не удалось записать PDF: " + String(err && err.message || err).slice(0, 300)); }
  const f = $filesystem.fileFromPath(tmp + ".pdf");
  r.set("out", f); r.set("number", no); r.set("status", "signed"); r.set("signed_by", st.join(" · ") || L.userName(a)); r.set("signed_at", L.fmt(new Date()));
  app.save(r);
  try { $os.remove(tmp + ".json"); $os.remove(tmp + ".pdf"); } catch (_) {}
  L.log(app, a, "omts_pdf_sign", "omts_docs", r.id, "ОМТС: PDF заявки № " + (no || r.getString("name")) + " заполнен и подписан (" + (sg.fio || L.userName(a)) + "): вписано строк " + R.filter((x) => x.written).length + " из " + R.length, {});
  return Object.assign(view(r), { written: wrote });
}
// поиск в оперативке для ручной проверки (по PID, названию, поставщику)
function operFind(app, q) {
  const W = String(q || "").toLowerCase().replace(/ё/g, "е").split(/\s+/).filter((w) => w.length >= 2).slice(0, 6); if (!W.length) return [];
  const P = {}; const where = W.map((w, i) => { P["w" + i] = "%" + w + "%"; return "search_lc LIKE {:w" + i + "}"; }).join(" AND ");
  return rows(app, "SELECT COALESCE(pid,'') AS pid, COALESCE(NULLIF(name_proj,''), name_1c, '') AS name, COALESCE(name_supp,'') AS ns, COALESCE(supplier,'') AS sup, COALESCE(torg,'') AS torg, COALESCE(torg_date,'') AS td, " +
    "COALESCE(stage,'') AS stage, COALESCE(code,'') AS code, COALESCE(spec,'') AS spec FROM oper_rows WHERE " + where + " ORDER BY (COALESCE(torg,'') = '') LIMIT 40",
    { pid: "", name: "", ns: "", sup: "", torg: "", td: "", stage: "", code: "", spec: "" }, P).map((x) => { const t = torgParse(x.torg, x.td); return Object.assign(x, { upd: t.no, date: t.date, st: stateOf({ torg: x.torg, stage: x.stage }).st }); });
}
module.exports = { auth, save, list, view, recheck, fill, analyse, stateOf, operFind, supShort, torgParse };
