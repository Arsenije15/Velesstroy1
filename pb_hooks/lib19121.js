// VELESSTROY 1.9.121 — «🕳 Пропущено» за N дней (по умолчанию 30): что сделано, но не задокументировано.
// УПД без фото груза; заявки, по которым выдавали: без пропуска, без фото того, что ушло, и сколько осталось по каждой позиции.
// Только чтение из базы, без нейросети. Чужие заявки (keeper) — не наши, в список не идут.
const iso = (ms) => new Date(ms).toISOString().replace("T", " ").slice(0, 19);
const F = (app, col, flt, sort, lim, p) => { try { return app.findRecordsByFilter(col, flt, sort || "-created", lim || 300, 0, p || {}); } catch (_) { return []; } };
const q3 = (v) => Math.round(v * 1000) / 1000;
function uname(app, id, C) { if (!id) return ""; if (C[id] == null) { try { const u = app.findRecordById("users", id); C[id] = u.getString("name") || u.getString("username"); } catch (_) { C[id] = ""; } } return C[id]; }
function missed(app, days) {
  days = Math.max(1, Math.min(180, parseInt(days, 10) || 30));
  const since = iso(Date.now() - days * 864e5), C = {};
  // --- УПД без фото груза (ни в приходе, ни в приёмке)
  const upd = [];
  const U = F(app, "upd_docs", "status != 'draft' && created >= {:d}", "-created", 3000, { d: since });
  const ph = new Set(); F(app, "upd_photos", "kind = 'cargo' && created >= {:d}", "", 20000, { d: iso(Date.now() - (days + 30) * 864e5) }).forEach((p) => ph.add(p.getString("upd")));
  const rc = {}; F(app, "receipts", "created >= {:d}", "", 5000, { d: iso(Date.now() - (days + 30) * 864e5) }).forEach((r) => { const n = r.getString("upd_number").trim(); if (n) (rc[n] = rc[n] || []).push(r.id); });
  const rcPh = (n) => (rc[n] || []).some((id) => F(app, "attachments", "receipt = {:r} && kind = 'material'", "", 1, { r: id }).length > 0);
  U.forEach((u) => {
    if (ph.has(u.id) || rcPh(u.getString("number").trim())) return;
    upd.push({ id: u.id, number: u.getString("number"), date: u.getString("date"), supplier: u.getString("supplier"), place: u.getString("unload_place"), at: u.getString("created"), who: uname(app, u.getString("uploaded_by"), C) });
  });
  // --- заявки, по которым выдавали
  const reqs = [];
  const R = F(app, "requests", "keeper = '' && (created >= {:d} || closed_at >= {:d})", "-created", 2000, { d: since });
  R.forEach((r) => {
    const its = F(app, "request_items", "request = {:r}", "sort", 500, { r: r.id });
    const issued = its.filter((i) => i.getFloat("qty_issued") > 0);
    if (!issued.length) return;
    const no = r.getString("number");
    const pass = F(app, "passes", "request = {:r} || request_no = {:n} || request_nos ~ {:n}", "-created", 5, { r: r.id, n: no }).length > 0;
    const photo = F(app, "request_files", "request = {:r} && (kind = 'shipment' || kind = 'item' || kind = 'general')", "", 1, { r: r.id }).length > 0;
    const left = its.filter((i) => i.getFloat("qty_issued") + 1e-9 < i.getFloat("qty_ordered")).map((i) => ({ material: i.getString("material"), unit: i.getString("unit"), ordered: q3(i.getFloat("qty_ordered")), issued: q3(i.getFloat("qty_issued")), left: q3(i.getFloat("qty_ordered") - i.getFloat("qty_issued")) }));
    if (pass && photo && !left.length) return;
    reqs.push({ id: r.id, number: no, object: r.getString("object"), recipient: r.getString("recipient"), status: r.getString("status"), at: r.getString("created"), closed_at: r.getString("closed_at"),
      who: uname(app, r.getString("created_by"), C), pass: pass, photo: photo, items: its.length, issued: issued.length, left: left });
  });
  return { days: days, since: since, upd: upd, reqs: reqs,
    sum: { upd: upd.length, nopass: reqs.filter((x) => !x.pass).length, nophoto: reqs.filter((x) => !x.photo).length, left: reqs.filter((x) => x.left.length).length } };
}
module.exports = { missed };
