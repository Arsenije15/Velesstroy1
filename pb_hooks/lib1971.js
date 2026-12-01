/// <reference path="../pb_data/types.d.ts" />
// VELESSTROY 1.9.71 — задачи стропальщикам по шагам: шапка (бригада, техника, место, ответственный), шаги (что и сколько, откуда → куда, 1–10 фото),
// хранение на сервере, ссылка для бригады с «✔ сделано» по шагам.
function rows(app, sql, model, P) { const R = arrayOf(new DynamicModel(model)); const q = app.db().newQuery(sql); if (P) q.bind(P); q.all(R); return JSON.parse(JSON.stringify(R)); }
function jarr(v) { if (Array.isArray(v)) return v; try { const x = JSON.parse(typeof v === "string" ? v || "[]" : JSON.stringify(v)); return Array.isArray(x) ? x : []; } catch (_) { return []; } }
const S = (v, n) => String(v == null ? "" : v).trim().slice(0, n || 300);
const MAXPH = 10, MAXSTEPS = 30;

function auth(e, write) {
  const L = require(`${__hooks}/lib.js`);
  const a = L.requireRole(e, write ? L.WRITE_ROLES : ["admin", "manager", "storekeeper", "viewer"]);
  let sc = ""; try { sc = a.getString("scope"); } catch (_) {}
  if (sc) throw new ForbiddenError("Недостаточно прав для этого действия.");
  return a;
}
function stepsOf(r) { return jarr(r.getString("steps")).map((s) => Object.assign({ what: "", qty: "", unit: "", from: "", to: "", note: "", ph: [] }, s, { ph: jarr(s && s.ph) })); }
function view(r, full) {
  const st = stepsOf(r); const done = st.filter((s) => s.done_at).length;
  const o = { id: r.id, no: r.getInt("no"), title: r.getString("title"), crew: r.getString("crew"), crane: r.getString("crane"), place: r.getString("place"), resp: r.getString("resp"),
    when: r.getString("when"), note: r.getString("note"), geo: r.getString("geo"), status: r.getString("status"), token: r.getString("token"), shipment: r.getString("shipment"),
    requests: r.getString("requests"), by_name: r.getString("by_name"), created: r.getString("created"), updated: r.getString("updated"), done_at: r.getString("done_at"),
    n: st.length, done, photos: st.reduce((a, s) => a + s.ph.length, 0), nophoto: st.map((s, i) => (s.ph.length ? 0 : i + 1)).filter(Boolean) };   // 1.9.74: шаги без фото — «нужно сделать»
  if (full) o.steps = st;
  else o.first = st.length ? (st[0].ph[0] || "") : "";
  return o;
}
function list(app, q) {
  const st = S(q.status, 20) || "open"; const where = [];
  if (st === "open") where.push("status IN ('new','work')"); else if (st === "done") where.push("status = 'done'"); else if (st === "cancelled") where.push("status = 'cancelled'");
  const P = {}; const w = S(q.q, 100).toLowerCase().replace(/ё/g, "е");
  if (w) { where.push("search_lc LIKE {:w}"); P.w = "%" + w + "%"; }
  const ids = rows(app, "SELECT id FROM strop_tasks" + (where.length ? " WHERE " + where.join(" AND ") : "") + " ORDER BY created DESC LIMIT 200", { id: "" }, P);
  return ids.map((x) => { try { return view(app.findRecordById("strop_tasks", x.id), false); } catch (_) { return null; } }).filter(Boolean);
}
function searchLc(r, st) {
  return [r.getInt("no") ? "№" + r.getInt("no") : "", r.getString("title"), r.getString("crew"), r.getString("crane"), r.getString("place"), r.getString("resp"), r.getString("requests"),
    st.map((s) => [s.what, s.from, s.to, s.note].join(" ")).join(" ")].join(" ").toLowerCase().replace(/ё/g, "е").slice(0, 5000);
}
// создать или изменить: data (JSON) + файлы f0, f1… (по шагу)
function save(app, e, a) {
  const L = require(`${__hooks}/lib.js`);
  const b = e.requestInfo().body || {};
  let d = b.data; if (typeof d === "string") { try { d = JSON.parse(d); } catch (_) { d = null; } }
  if (!d || typeof d !== "object") throw new BadRequestError("Нет данных задачи.");
  const inSteps = jarr(d.steps).slice(0, MAXSTEPS);
  if (!inSteps.length) throw new BadRequestError("Добавьте хотя бы один шаг: что грузить и сколько.");
  let out = null;
  app.runInTransaction((tx) => {
    let r, old = [];
    if (d.id) { r = tx.findRecordById("strop_tasks", S(d.id, 40)); old = stepsOf(r); if (r.getString("status") === "cancelled") throw new BadRequestError("Задача отменена — сначала верните её."); }
    else {
      r = new Record(tx.findCollectionByNameOrId("strop_tasks"));
      const mx = rows(tx, "SELECT COALESCE(MAX(no),0) AS n FROM strop_tasks", { n: 0 })[0].n;
      r.set("no", mx + 1); r.set("status", "new");
      r.set("token", $security.randomStringWithAlphabet(24, "abcdefghijkmnpqrstuvwxyzABCDEFGHJKLMNPQRSTUVWXYZ23456789"));
      r.set("created_by", a.id); r.set("by_name", L.userName(a));
    }
    ["title", "crew", "crane", "place", "resp", "when", "geo", "shipment", "requests"].forEach((k) => r.set(k, S(d[k], k === "place" || k === "crew" || k === "requests" ? 500 : 300)));
    r.set("note", S(d.note, 2000));
    const have = {}; (r.getStringSlice("photos") || []).forEach((n) => { have[n] = 1; });
    const keep = {}; const add = [];
    const steps = inSteps.map((s, i) => {
      const prev = old.find((x) => x.sid && x.sid === s.sid) || null;
      const ph = jarr(s.ph).map((n) => S(n, 200)).filter((n) => have[n]);
      let files = []; try { files = e.findUploadedFiles("f" + i) || []; } catch (_) { files = []; }
      if (ph.length + files.length > MAXPH) throw new BadRequestError("Шаг " + (i + 1) + ": не больше " + MAXPH + " фото.");
      files.forEach((f) => { add.push(f); ph.push(f.name); });
      ph.forEach((n) => { keep[n] = 1; });
      const what = S(s.what, 300);
      if (!what && !ph.length) throw new BadRequestError("Шаг " + (i + 1) + ": напишите, что грузить (или приложите фото).");
      return { sid: S(s.sid, 20) || $security.randomString(8), what, qty: S(s.qty, 40), unit: S(s.unit, 20), from: S(s.from, 200), to: S(s.to, 200), note: S(s.note, 500), ph,
        done_at: prev ? prev.done_at || "" : "", done_by: prev ? prev.done_by || "" : "" };
    });
    const drop = Object.keys(have).filter((n) => !keep[n]);
    if (drop.length) r.set("photos-", drop);
    if (add.length) r.set("photos+", add);
    r.set("steps", steps);
    r.set("search_lc", searchLc(r, steps));
    if (r.getString("status") === "done" && steps.some((s) => !s.done_at)) { r.set("status", "work"); r.set("done_at", ""); }
    tx.save(r);
    L.log(tx, a, d.id ? "stask_edit" : "stask_create", "strop_tasks", r.id, "Задача стропальщикам № " + r.getInt("no") + (d.id ? " изменена" : " создана") + ": " + steps.length + " шаг(ов)" +
      (r.getString("crew") ? ", бригада: " + r.getString("crew") : "") + (r.getString("place") ? ", место: " + r.getString("place") : ""), { steps: steps.length, photos: Object.keys(keep).length });
    out = view(r, true);
  });
  return out;
}
function setStep(app, r, i, done, who) {
  const st = stepsOf(r); if (!(i >= 0 && i < st.length)) throw new BadRequestError("Нет такого шага.");
  if (r.getString("status") === "cancelled") throw new BadRequestError("Задача отменена.");
  st[i].done_at = done ? new Date().toISOString().replace("T", " ") : ""; st[i].done_by = done ? S(who, 100) : "";
  r.set("steps", st);
  const all = st.every((s) => s.done_at), any = st.some((s) => s.done_at);
  r.set("status", all ? "done" : any ? "work" : "new"); r.set("done_at", all ? new Date().toISOString().replace("T", " ") : "");
  app.save(r);
  return view(r, true);
}
function byToken(app, t) {
  t = S(t, 40); if (t.length < 16) throw new NotFoundError("Ссылка не найдена.");
  const r = app.findFirstRecordByFilter("strop_tasks", "token = {:t}", { t });
  return r;
}
// краткая сводка для дашборда
function summary(app) {
  const R = list(app, { status: "open" }).slice(0, 12);
  return { open: R.length, tasks: R.map((t) => ({ id: t.id, no: t.no, title: t.title, crew: t.crew, place: t.place, n: t.n, done: t.done, status: t.status, created: t.created, token: t.token, first: t.first })) };
}
// штамп: готовый файл в кэше (ключ — задача, фото и текст штампа; правка задачи → новый штамп)
function stampOf(app, r, n) {
  const st = stepsOf(r); let i = -1, j = -1;
  st.some((s, k) => { const x = s.ph.indexOf(n); if (x >= 0) { i = k; j = x; return true; } return false; });
  if (i < 0) return "";
  const s = st[i]; const L = require(`${__hooks}/lib.js`);
  const day = String(r.getString("created") || "").slice(0, 10).split("-").reverse().join(".");
  const spec = { badge: "ШАГ " + (i + 1), sub: "из " + st.length + (s.ph.length > 1 ? " · фото " + (j + 1) + " из " + s.ph.length : ""),
    lines: [(s.what || "—") + (s.qty ? " — " + s.qty + " " + (s.unit || "") : ""), s.from || s.to ? (s.from || "…") + " → " + (s.to || "…") : "",
      ["Задача № " + r.getInt("no"), r.getString("place"), r.getString("crane") ? "Кран: " + r.getString("crane") : ""].filter(Boolean).join(" · "),
      [r.getString("crew") ? "Бригада: " + r.getString("crew") : "", day].filter(Boolean).join(" · ")].filter(Boolean) };
  const dir = $os.tempDir() + "/vs_stamp"; try { $os.mkdirAll(dir, 0o700); } catch (_) {}
  const out = dir + "/" + $security.sha256(r.id + "|" + n + "|" + JSON.stringify(spec)) + ".jpg";
  try { $os.stat(out); return out; } catch (_) {}
  try { $os.cmd("timeout", "60", "nice", "-n", "10", "python3", `${__hooks}/stamp_photo.py`, app.dataDir() + "/storage/" + r.baseFilesPath() + "/" + n, out, JSON.stringify(spec)).output(); $os.stat(out); return out; }
  catch (err) { console.log("stamp: " + err); return ""; }
}
// добавить фото к шагу (по sid) — из карточки задачи
function addPhotos(app, e, a) {
  const L = require(`${__hooks}/lib.js`); const b = e.requestInfo().body || {};
  let out = null;
  app.runInTransaction((tx) => {
    const r = tx.findRecordById("strop_tasks", S(b.id, 40)); if (r.getString("status") === "cancelled") throw new BadRequestError("Задача отменена — сначала верните её.");
    const st = stepsOf(r); const s = st.find((x) => x.sid === S(b.sid, 20)); if (!s) throw new BadRequestError("Нет такого шага.");
    let files = []; try { files = e.findUploadedFiles("f") || []; } catch (_) {}
    if (!files.length) throw new BadRequestError("Выберите фото.");
    if (s.ph.length + files.length > MAXPH) throw new BadRequestError("В шаге не больше " + MAXPH + " фото (уже " + s.ph.length + ").");
    files.forEach((f) => s.ph.push(f.name)); r.set("photos+", files); r.set("steps", st); tx.save(r);
    L.log(tx, a, "stask_edit", "strop_tasks", r.id, "Задача № " + r.getInt("no") + ": к шагу " + (st.indexOf(s) + 1) + " добавлено фото: " + files.length, {});
    out = view(r, true);
  });
  return out;
}
module.exports = { auth, list, save, setStep, byToken, view, stepsOf, summary, stampOf, addPhotos };
