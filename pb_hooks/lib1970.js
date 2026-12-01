/// <reference path="../pb_data/types.d.ts" />
// VELESSTROY 1.9.70 — дашборд: показатели (KPI) с трендом, графики, отчёты за период; «Пора закрыть»; фото отгрузки → во все заявки сборной машины
function rows(app, sql, model, P) { const R = arrayOf(new DynamicModel(model)); const q = app.db().newQuery(sql); if (P) q.bind(P); q.all(R); return JSON.parse(JSON.stringify(R)); }
function jarr(v) { if (Array.isArray(v)) return v; try { const x = JSON.parse(v || "[]"); return Array.isArray(x) ? x : []; } catch (_) { return []; } }
const tzMin = () => { const v = parseInt($os.getenv("VS_TZ_OFFSET_MIN") || "180", 10); return isNaN(v) ? 180 : v; };
const pad = (n) => (n < 10 ? "0" : "") + n;
const ymd = (d) => d.getUTCFullYear() + "-" + pad(d.getUTCMonth() + 1) + "-" + pad(d.getUTCDate());
const fmtUtc = (t) => new Date(t).toISOString().replace("T", " ");

// период: 30 / 90 дней или текущий год; плюс такой же предыдущий период — для тренда
function period(p) {
  const tz = tzMin(); const nowL = new Date(Date.now() + tz * 60000);
  const today = Date.UTC(nowL.getUTCFullYear(), nowL.getUTCMonth(), nowL.getUTCDate());
  let n = p === "90" ? 90 : p === "7" ? 7 : 30, start = today - (n - 1) * 864e5;
  if (p === "year") { start = Date.UTC(nowL.getUTCFullYear(), 0, 1); n = Math.round((today - start) / 864e5) + 1; }
  const days = []; for (let i = 0; i < n; i++) days.push(ymd(new Date(start + i * 864e5)));
  // границы в UTC (как хранит база): локальная полночь − смещение
  const f = fmtUtc(start - tz * 60000), t = fmtUtc(today + 864e5 - tz * 60000);
  const pf = fmtUtc(start - n * 864e5 - tz * 60000);
  return { p: p === "year" ? "year" : String(n), n, days, f, t, pf, mod: (tz >= 0 ? "+" : "-") + Math.abs(tz) + " minutes" };
}

// «Пора закрыть»: открытые заявки, где выдано всё, и где осталась одна невыданная позиция
function toClose(app) {
  const R = rows(app, "SELECT q.id AS id, COALESCE(q.number,'') AS no, COALESCE(q.object,'') AS obj, COALESCE(q.recipient,'') AS rec, COALESCE(q.handed_at,'') AS handed, " +
    "COUNT(i.id) AS n, COALESCE(SUM(CASE WHEN COALESCE(i.qty_issued,0) + 0.000001 >= COALESCE(i.qty_ordered,0) THEN 1 ELSE 0 END), 0) AS full, " +
    "COALESCE(SUM(CASE WHEN COALESCE(i.qty_issued,0) > 0 THEN 1 ELSE 0 END), 0) AS anyiss, MAX(COALESCE(i.issued_at,'')) AS last " +
    "FROM requests q JOIN request_items i ON i.request = q.id WHERE q.status = 'open' GROUP BY q.id HAVING n > 0 AND n - full <= 1 AND anyiss > 0 ORDER BY last DESC LIMIT 400",
    { id: "", no: "", obj: "", rec: "", handed: "", n: 0, full: 0, anyiss: 0, last: "" });
  const one = R.filter((r) => r.n - r.full === 1 && r.n > 1);
  const left = {};
  if (one.length) {
    const ids = one.map((r) => "'" + String(r.id).replace(/[^a-z0-9]/gi, "") + "'").join(",");
    rows(app, "SELECT request AS r, COALESCE(material,'') AS m, COALESCE(qty_ordered,0) AS o, COALESCE(qty_issued,0) AS q, COALESCE(unit,'') AS u FROM request_items " +
      "WHERE request IN (" + ids + ") AND COALESCE(qty_issued,0) + 0.000001 < COALESCE(qty_ordered,0)", { r: "", m: "", o: 0.5, q: 0.5, u: "" })
      .forEach((x) => { left[x.r] = { m: x.m, o: x.o, q: x.q, u: x.u }; });
  }
  const it = (r) => ({ id: r.id, no: r.no, obj: r.obj, rec: r.rec, n: r.n, last: r.last, handed: r.handed, left: left[r.id] || null });
  return { all: R.filter((r) => r.n === r.full).map(it), one: one.map(it) };
}

function kpi(app, p) {
  const P = period(p);
  const byDay = (sql, P2) => { const m = {}; rows(app, sql, { d: "", n: 0 }, Object.assign({ m: P.mod, f: P.pf, t: P.t }, P2 || {})).forEach((x) => { m[x.d] = x.n; }); return m; };
  const S = {
    created: byDay("SELECT strftime('%Y-%m-%d', created, {:m}) AS d, COUNT(*) AS n FROM requests WHERE created >= {:f} AND created < {:t} GROUP BY d"),
    closed: byDay("SELECT strftime('%Y-%m-%d', closed_at, {:m}) AS d, COUNT(*) AS n FROM requests WHERE COALESCE(closed_at,'') != '' AND closed_at >= {:f} AND closed_at < {:t} GROUP BY d"),
    issued: byDay("SELECT strftime('%Y-%m-%d', created, {:m}) AS d, COUNT(*) AS n FROM activity_log WHERE action = 'request_issue' AND created >= {:f} AND created < {:t} GROUP BY d"),
    receipts: byDay("SELECT strftime('%Y-%m-%d', created, {:m}) AS d, COUNT(*) AS n FROM activity_log WHERE action = 'receipt_complete' AND created >= {:f} AND created < {:t} GROUP BY d"),
    shipments: byDay("SELECT strftime('%Y-%m-%d', sent_at, {:m}) AS d, COUNT(*) AS n FROM request_shipments WHERE COALESCE(sent_at,'') != '' AND sent_at >= {:f} AND sent_at < {:t} GROUP BY d"),
    uchet: byDay("SELECT strftime('%Y-%m-%d', uchet_at, {:m}) AS d, COUNT(*) AS n FROM requests WHERE COALESCE(uchet_at,'') != '' AND uchet_at >= {:f} AND uchet_at < {:t} GROUP BY d"),
  };
  const first = P.days[0];
  const series = {}, sum = {}, prev = {};
  Object.keys(S).forEach((k) => {
    series[k] = P.days.map((d) => S[k][d] || 0);
    sum[k] = series[k].reduce((a, b) => a + b, 0);
    prev[k] = Object.keys(S[k]).filter((d) => d < first).reduce((a, d) => a + S[k][d], 0);
  });
  const one = (sql) => { const r = rows(app, sql, { n: 0 }); return r.length ? r[0].n : 0; };
  const now = {
    open: one("SELECT COUNT(*) AS n FROM requests WHERE status = 'open' AND COALESCE(handed_at,'') != ''"),
    mail: one("SELECT COUNT(*) AS n FROM requests WHERE status = 'open' AND COALESCE(handed_at,'') = ''"),
    debt: one("SELECT COUNT(*) AS n FROM requests WHERE status = 'closed' AND COALESCE(signed_all, 0) IN (0, 'false', '')"),
    late: one("SELECT COUNT(*) AS n FROM requests WHERE status = 'open' AND COALESCE(handed_at,'') != '' AND julianday('now') - julianday(handed_at) >= 7"),
    rcp: one("SELECT COUNT(*) AS n FROM receipts WHERE status IN ('in_progress','pending_approval','nonconformity')"),
    ship: one("SELECT COUNT(*) AS n FROM request_shipments WHERE status IN ('preparing','sent')"),
  };
  // закрыто в срок (≤ 7 дней от передачи на склад) — для «спидометра»
  const G = rows(app, "SELECT COUNT(*) AS n, COALESCE(SUM(CASE WHEN julianday(closed_at) - julianday(COALESCE(NULLIF(handed_at,''), created)) <= 7 THEN 1 ELSE 0 END), 0) AS ok, " +
    "COALESCE(AVG(julianday(closed_at) - julianday(COALESCE(NULLIF(handed_at,''), created))), 0) AS avg FROM requests WHERE COALESCE(closed_at,'') != '' AND closed_at >= {:f} AND closed_at < {:t}",
    { n: 0, ok: 0, avg: 0.5 }, { f: P.f, t: P.t })[0] || { n: 0, ok: 0, avg: 0 };
  // по объектам: сколько заявок поступило за период и сколько из них ещё открыто
  const objects = rows(app, "SELECT COALESCE(NULLIF(TRIM(object),''),'(без объекта)') AS o, COUNT(*) AS n, COALESCE(SUM(CASE WHEN status = 'open' THEN 1 ELSE 0 END), 0) AS op FROM requests " +
    "WHERE created >= {:f} AND created < {:t} GROUP BY o ORDER BY n DESC, MAX(created) DESC LIMIT 15", { o: "", n: 0, op: 0 }, { f: P.f, t: P.t });
  // кто больше всего получил (заявители), по числу заявок за период
  const people = rows(app, "SELECT COALESCE(NULLIF(TRIM(recipient),''),'(не указан)') AS o, COUNT(*) AS n FROM requests WHERE created >= {:f} AND created < {:t} GROUP BY o ORDER BY n DESC LIMIT 10",
    { o: "", n: 0 }, { f: P.f, t: P.t });
  const tc = toClose(app);
  let rem = null; try { rem = require(`${__hooks}/lib1975.js`).remSummary(app); } catch (_) {}   // 1.9.75: напоминания на сегодня
  return { p: P.p, days: P.days, series, sum, prev, now, gauge: { n: G.n || 0, ok: G.ok || 0, avg: Math.round((G.avg || 0) * 10) / 10 }, objects, people, close: tc, rem };
}

// фото отгрузки: копия в каждую заявку сборной машины (у каждой — в «фото груза»), без повторов
function shipPhotoCopy(app, rec) {
  if (rec.getString("kind") !== "shipment" || !rec.getString("shipment") || rec.getString("src")) return 0;
  let s; try { s = app.findRecordById("request_shipments", rec.getString("shipment")); } catch (_) { return 0; }
  const ids = require(`${__hooks}/lib_ext.js`).shipRequests(s).filter((x, i, a) => x && a.indexOf(x) === i && x !== rec.getString("request"));
  if (!ids.length) return 0;
  const path = app.dataDir() + "/storage/" + rec.baseFilesPath() + "/" + rec.getString("file");
  let n = 0;
  ids.forEach((rid) => {
    try {
      if (app.findRecordsByFilter("request_files", "request = {:r} && src = {:s}", "", 1, 0, { r: rid, s: rec.id }).length) return;
      app.findRecordById("requests", rid);
      const c = new Record(app.findCollectionByNameOrId("request_files"));
      c.set("request", rid); c.set("shipment", s.id); c.set("kind", "shipment"); c.set("src", rec.id);
      c.set("uploaded_by", rec.getString("uploaded_by")); c.set("comment", rec.getString("comment"));
      c.set("file", $filesystem.fileFromPath(path)); app.save(c); n++;
    } catch (_) {}
  });
  return n;
}
// уже загруженные фото сборных отгрузок — догоняем (один раз при обновлении и по кнопке)
function shipPhotoSync(app, limit) {
  const S = rows(app, "SELECT id FROM request_shipments WHERE COALESCE(requests,'') NOT IN ('','[]','null') ORDER BY created DESC LIMIT " + (limit || 500), { id: "" });
  let n = 0;
  S.forEach((s) => {
    app.findRecordsByFilter("request_files", "shipment = {:s} && kind = 'shipment' && src = ''", "created", 0, 0, { s: s.id }).forEach((f) => { n += shipPhotoCopy(app, f); });
  });
  return n;
}
module.exports = { kpi, toClose, period, shipPhotoCopy, shipPhotoSync };
