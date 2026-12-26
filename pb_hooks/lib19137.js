/// <reference path="../pb_data/types.d.ts" />
// VELESSTROY 1.9.137 — «Как набралось»: каждая выдача по позиции заявки (из журнала действий, поэтому видно и старые заявки)
// и сверка с подтверждёнными пропусками. Плюс прошлые УПД по той же спецификации — для «📂 Приёмка из папки». Ничего не запрещает.
const r3 = (v) => Math.round((+v || 0) * 1000) / 1000;
const F = (col, flt, sort, lim, p) => { try { return $app.findRecordsByFilter(col, flt, sort || "", lim || 0, 0, p || {}); } catch (_) { return []; } };
const J = (v, d) => { try { const x = JSON.parse(String(v || "")); return x == null ? d : x; } catch (_) { return d; } };
const nk = (s) => String(s || "").toLowerCase().replace(/ё/g, "е").replace(/[^a-zа-я0-9]+/g, " ").trim();
// «шт 10», «м2 10,5», «10 шт» → число (единица может содержать цифру: м2, м3)
function qn(s, unit) {
  let t = " " + String(s || "").toLowerCase().replace(/ /g, " ") + " "; const u = String(unit || "").toLowerCase().trim();
  if (u) { const i = t.indexOf(u); if (i >= 0) t = t.slice(0, i) + " " + t.slice(i + u.length); }
  t = t.replace(/[мm][23²³]/g, " "); const m = t.match(/\d[\d ]*(?:[.,]\d+)?/); return m ? r3(m[0].replace(/ /g, "").replace(",", ".")) : 0;
}
// выдачи: цепочка «было → стало»; если между записями количество менялось без записи (правка / отмена отгрузки) — отдельная строка «правка»
function steps(req, its) {
  const M = {}; its.forEach((it) => { M[it.id] = []; });
  F("activity_log", "entity_id = {:r} && action = 'request_issue'", "created", 2000, { r: req }).forEach((g) => {
    const d = J(g.getString("details"), {}), s = g.getString("summary"), L = M[d.item]; if (!L) return;
    const a = s.match(/— выдано (-?[\d.]+) из /), b = s.match(/\(было (-?[\d.]+)/); if (!a || !b) return;
    L.push({ at: g.getString("created"), by: g.getString("user_name"), old: r3(a && b[1]), now: r3(a[1]), ship: d.shipment || "", how: d.shipment ? "погрузка" : /🤝|🔎|кладовщик/.test(s) ? "быстрый ввод" : "вручную" });
  });
  const out = {};
  its.forEach((it) => { let v = 0; const R = [];
    M[it.id].forEach((x) => { if (Math.abs(x.old - v) > 1e-6) R.push({ at: x.at, by: "", q: r3(x.old - v), how: "правка", ship: "" }); if (Math.abs(x.now - x.old) > 1e-6) R.push({ at: x.at, by: x.by, q: r3(x.now - x.old), how: x.how, ship: x.ship }); v = x.now; });
    const c = r3(it.getFloat("qty_issued")); if (Math.abs(c - v) > 1e-6) R.push({ at: it.getString("updated"), by: "", q: r3(c - v), how: R.length ? "правка" : "без записи", ship: "" });
    out[it.id] = R; });
  return out;
}
function passes(rq, its) {
  const no = rq.getString("number"), P = {}, lost = []; its.forEach((it) => { P[it.id] = []; }); let n = 0;
  F("passes", "status = 'confirmed' && (request = {:r} || requests ~ {:r})", "confirmed_at", 500, { r: rq.id }).forEach((p) => {
    n++; const many = J(p.getString("requests"), []).length > 1;
    J(p.getString("rows"), []).forEach((w) => { if (!w || !w.n) return;
      if (w.req && w.req !== no) return;                               // строка другой заявки в этом же пропуске
      let it = w.item ? its.filter((x) => x.id === w.item)[0] : null; if (w.item && !it && many) return;
      if (!it) { const C = its.filter((x) => nk(x.getString("material")) === nk(w.n)); it = C[0]; }
      const e = { id: p.id, no: p.getString("no"), at: p.getString("confirmed_at") || p.getString("created"), ship: p.getString("shipment"), n: String(w.n).slice(0, 200) };
      if (!it) { if (!many || w.req) lost.push(Object.assign(e, { q: String(w.q || "") })); return; }
      e.q = qn(w.q, it.getString("unit")); P[it.id].push(e); });
  });
  return { P, lost, n };
}
const T = (s) => new Date(String(s || "").replace(" ", "T")).getTime() || 0;
function view(id) {
  const rq = $app.findRecordById("requests", String(id)), its = F("request_items", "request = {:r}", "sort,created", 500, { r: rq.id }), foreign = !!rq.getString("keeper");
  const S = steps(rq.id, its), X = foreign ? { P: {}, lost: [], n: 0 } : passes(rq, its), out = {};
  its.forEach((it) => { const L = S[it.id], P = X.P[it.id] || [], iss = r3(it.getFloat("qty_issued")), ps = r3(P.reduce((a, p) => a + p.q, 0)), used = {};
    // какой пропуск к какой выдаче: та же отгрузка, иначе то же количество, ближайшее по времени
    const take = (x, ok) => { let b = -1; P.forEach((p, i) => { if (used[i] || !ok(p)) return; if (b < 0 || Math.abs(T(p.at) - T(x.at)) < Math.abs(T(P[b].at) - T(x.at))) b = i; }); if (b >= 0) { used[b] = 1; x.pass = P[b]; } };
    L.forEach((x) => { if (x.ship) take(x, (p) => p.ship === x.ship); });
    L.forEach((x) => { if (!x.pass && x.q > 0) take(x, (p) => Math.abs(p.q - x.q) < 1e-6 && !(p.ship && x.ship)); });
    const last = L.concat(P).map((x) => x.at).sort().pop() || "";
    out[it.id] = { unit: it.getString("unit"), ord: r3(it.getFloat("qty_ordered")), iss, pass: ps, steps: L, free: P.filter((_, i) => !used[i]), diff: !foreign && X.n > 0 && (iss > 0 || ps > 0) ? r3(iss - ps) : 0, last, m: it.getString("material") }; });
  return { items: out, foreign, passes: X.n, lost: X.lost, no: rq.getString("number") };
}
// для 🔔: расхождения, где последнее изменение — от часа до трёх дней назад (пока человек вписывает — не тревожим)
function alerts() {
  const now = Date.now(), iso = (ms) => new Date(now - ms).toISOString().replace("T", " "), ids = {};
  F("activity_log", "action = 'request_issue' && created >= {:d}", "-created", 1500, { d: iso(3 * 864e5) }).forEach((g) => { ids[g.getString("entity_id")] = 1; });
  F("passes", "status = 'confirmed' && confirmed_at >= {:d}", "-confirmed_at", 500, { d: iso(3 * 864e5) }).forEach((p) => { [p.getString("request")].concat(J(p.getString("requests"), [])).forEach((r) => { if (r) ids[r] = 1; }); });
  const out = [];
  Object.keys(ids).slice(0, 200).forEach((id) => { let v; try { const rq = $app.findRecordById("requests", id); if (rq.getString("keeper") || rq.getString("status") === "cancelled") return; v = view(id); } catch (_) { return; }
    const B = Object.keys(v.items).map((k) => v.items[k]).filter((x) => Math.abs(x.diff) > 1e-6 && now - T(x.last) >= 36e5 && now - T(x.last) <= 3 * 864e5);
    if (B.length) out.push({ id, no: v.no, n: B.length, m: B[0].m, iss: B[0].iss, pass: B[0].pass, unit: B[0].unit, at: iso(now - (T(B.map((x) => x.last).sort().pop()) + 36e5)) }); });
  return { items: out.sort((a, b) => (a.at < b.at ? 1 : -1)).slice(0, 20) };
}
// печать пропуска из отгрузки раньше нигде не оставалась — без неё сумма по пропускам была бы неполной
function printed(L, a, b) {
  const s = $app.findRecordById("request_shipments", L.str(b.shipment)), ln = J(s.getString("lines"), []), rows = (Array.isArray(b.rows) ? b.rows : []).slice(0, 200).filter((r) => r && r.n);
  if (!rows.length) return { ok: false };
  const used = {}, R = rows.map((r) => { let i = -1; ln.forEach((l, k) => { if (i < 0 && !used[k] && nk(l.material) === nk(r.n)) i = k; }); const l = i >= 0 ? ln[i] : null; if (l) used[i] = 1;
    return { n: L.str(r.n).slice(0, 500), a: "", q: L.str(r.q).slice(0, 60), t: L.str(r.t).slice(0, 10), w: L.str(r.w).slice(0, 200), d: L.str(r.d).slice(0, 300), item: l ? L.str(l.item) : "", req: l ? L.str(l.number) : "" }; });
  let ids = J(s.getString("requests"), []); if (!Array.isArray(ids) || !ids.length) ids = [s.getString("request")]; ids = ids.filter(Boolean);
  const nos = ids.map((i) => { try { return $app.findRecordById("requests", i).getString("number"); } catch (_) { return ""; } }).filter(Boolean);
  let p = F("passes", "shipment = {:s} && status = 'confirmed'", "-created", 1, { s: s.id })[0]; const isNew = !p, at = L.fmt(new Date()), who = L.userName(a);
  if (isNew) { p = new Record($app.findCollectionByNameOrId("passes")); p.set("title", "Велесстрой склад — " + (nos.length > 1 ? "заявки № " : "заявка № ") + nos.join(", ")); p.set("org", "Велесстрой склад"); p.set("request", ids[0]); p.set("requests", ids); p.set("request_nos", nos.join(", "));
    p.set("status", "confirmed"); p.set("confirmed_by_name", who); p.set("confirmed_at", at); p.set("by_name", who); p.set("created_by", L.authId(a)); p.set("shipment", s.id); p.set("src", "print"); }
  ["vehicle", "head", "mol", "no"].forEach((k) => { p.set(k, L.str(b[k]).slice(0, 300)); }); p.set("date", L.str(b.date).slice(0, 10) || L.todayLocal()); p.set("rows", R); p.set("printed_at", at); p.set("printed_name", who);
  $app.save(p); L.log($app, a, "pass_confirm", "passes", p.id, "Пропуск напечатан из отгрузки: " + p.getString("title"), { shipment: s.id });
  return { ok: true, id: p.id, isNew };
}
// прошлые приёмки по той же спецификации (номер спецификации приёмка «из папки» пишет в примечание)
function prev(q) {
  const spec = String(q.get("spec") || "").trim(), upd = nk(q.get("upd")), sup = nk(q.get("supplier")).split(" ").filter((w) => w.length >= 4 && ["общество", "ограниченной", "ответственностью"].indexOf(w) < 0); if (!spec) return { items: [] };
  const out = [];
  F("receipts", "notes ~ {:s} && status != 'denied' && status != 'rejected'", "-created", 200, { s: "Спецификация № " + spec }).forEach((r) => {
    if (!new RegExp("Спецификация № " + spec.replace(/[.*+?^${}()|[\]\\]/g, "\\$&") + "(?![\\d/-])").test(r.getString("notes")) || nk(r.getString("upd_number")) === upd) return;
    if (sup.length && !sup.some((w) => nk(r.getString("supplier")).indexOf(w) >= 0)) return;
    J(r.getString("upd_items"), []).forEach((x) => { out.push({ upd: r.getString("upd_number"), name: x.name, qty: +x.qty || 0, unit: x.unit || "" }); }); });
  return { items: out };
}
module.exports = { view, alerts, printed, prev, qn };
