/// <reference path="../pb_data/types.d.ts" />
// VELESSTROY 1.9.83 — отчёт «что отгрузили» за день / период: машины, заявки, позиции, количество, выдача записана, фото, пропуск
function jarr(rec, f) { try { const v = JSON.parse(rec.getString(f) || "[]"); return Array.isArray(v) ? v : []; } catch (_) { return []; } }
const n3 = (v) => Math.round((+v || 0) * 1000) / 1000;
const pad = (n) => (n < 10 ? "0" : "") + n;
const tzMin = () => { const v = parseInt($os.getenv("VS_TZ_OFFSET_MIN") || "180", 10); return isNaN(v) ? 180 : v; };
// UTC из базы → «дд.мм.гггг чч:мм» по местному времени
function loc(s) { if (!s) return ""; const t = Date.parse(String(s).replace(" ", "T")); if (isNaN(t)) return ""; const d = new Date(t + tzMin() * 60000);
  return pad(d.getUTCDate()) + "." + pad(d.getUTCMonth() + 1) + "." + d.getUTCFullYear() + " " + pad(d.getUTCHours()) + ":" + pad(d.getUTCMinutes()); }
// день: today | yesterday | YYYY-MM-DD | DD.MM(.YYYY); days — сколько дней назад от него (1 = только этот день)
function range(day, days) {
  const tz = tzMin(), nowL = new Date(Date.now() + tz * 60000);
  let d = Date.UTC(nowL.getUTCFullYear(), nowL.getUTCMonth(), nowL.getUTCDate()); const s = String(day || "today").trim().toLowerCase();
  if (/^(yesterday|вчера|ju[cč]e)$/.test(s)) d -= 864e5;
  else if (/^\d{4}-\d{2}-\d{2}$/.test(s)) d = Date.parse(s + "T00:00:00Z");
  else { const m = s.match(/^(\d{1,2})\.(\d{1,2})(?:\.(\d{2,4}))?$/); if (m) { const y = m[3] ? (m[3].length === 2 ? 2000 + +m[3] : +m[3]) : nowL.getUTCFullYear(); d = Date.UTC(y, +m[2] - 1, +m[1]); } }
  const n = Math.max(1, Math.min(92, parseInt(days, 10) || 1)), from = d - (n - 1) * 864e5;
  const f = new Date(from - tz * 60000).toISOString().replace("T", " "), t = new Date(d + 864e5 - tz * 60000).toISOString().replace("T", " ");
  const dd = (x) => { const z = new Date(x); return pad(z.getUTCDate()) + "." + pad(z.getUTCMonth() + 1) + "." + z.getUTCFullYear(); };
  return { f, t, label: n > 1 ? dd(from) + " – " + dd(d) : dd(d) };
}
const STR = { preparing: "готовится", sent: "в пути", delivered: "доставлено", cancelled: "отменена" };
function shipReport(app, day, days) {
  const R = range(day, days);
  const S = app.findRecordsByFilter("request_shipments", "status != 'cancelled' && ((sent_at != '' && sent_at >= {:f} && sent_at < {:t}) || (sent_at = '' && created >= {:f} && created < {:t}))", "created", 500, 0, { f: R.f, t: R.t });
  const reqs = {}, users = {}; const rq = (id) => { if (reqs[id] === undefined) { try { reqs[id] = app.findRecordById("requests", id); } catch (_) { reqs[id] = null; } } return reqs[id]; };
  const un = (id) => { if (!id) return ""; if (users[id] === undefined) { try { const u = app.findRecordById("users", id); users[id] = u.getString("name") || u.getString("username"); } catch (_) { users[id] = ""; } } return users[id]; };
  const rows = [], tot = {}, ships = [];
  S.forEach((s) => {
    const files = app.findRecordsByFilter("request_files", "shipment = {:s}", "", 0, 0, { s: s.id }); const seen = {}; let ph = 0;
    files.forEach((f) => { const k = f.getString("src") || f.id; if (!seen[k]) { seen[k] = 1; ph++; } });
    let pass = ""; try { const P = app.findRecordsByFilter("passes", "shipment = {:s}", "-created", 1, 0, { s: s.id }); if (P.length) pass = P[0].getString("no") + (P[0].getString("printed_at") ? " · напечатан" : P[0].getBool("print_wait") ? " · ждёт печати" : ""); } catch (_) {}
    const lines = jarr(s, "lines"), st = STR[s.getString("status")] || s.getString("status"), when = loc(s.getString("sent_at") || s.getString("created"));
    const by = un(s.getString("sent_by") || s.getString("created_by"));
    ships.push({ vehicle: s.getString("vehicle"), status: st, sent: when, lines: lines.length, requests: [...new Set(lines.map((l) => l.number))] });
    lines.forEach((l) => { const r = rq(l.request);
      rows.push({ sent: when, vehicle: s.getString("vehicle"), driver: s.getString("driver"), status: st, no: l.number, object: r ? r.getString("object") : "", applicant: r ? r.getString("recipient") : "",
        material: l.material, qty: n3(l.qty), unit: l.unit, issued: s.getBool("issue_done") ? "да" : (s.getString("status") === "delivered" ? "нет" : "при доставке"), photos: ph, pass: pass, by: by, tunnel: s.getString("note").indexOf("Тоннель") >= 0 });
      const u = l.unit || "—"; tot[u] = n3((tot[u] || 0) + (+l.qty || 0)); });
  });
  return { kind: "ships", title: "Отгрузки за " + R.label, note: "", count: rows.length, ships: ships.length, label: R.label,
    totals: Object.keys(tot).map((u) => ({ unit: u, qty: tot[u] })), rows: rows, list: ships };
}
module.exports = { shipReport, range };
