/// <reference path="../pb_data/types.d.ts" />
// VELESSTROY 1.9.80 — «🚀 Быстро»: тоннель погрузки (с телефона) — машина, строки «заявка · позиция · количество», фото;
// одна машина = одна отгрузка: сразу «в пути», выдача записана в заявки; пропуск подтверждён и ждёт печати на компьютере.
function jarr(v) { if (Array.isArray(v)) return v; try { const x = JSON.parse(v || "[]"); return Array.isArray(x) ? x : []; } catch (_) { return []; } }
const fq = (v) => String(Math.round(v * 1000) / 1000).replace(".", ",");
const TILE_RE = /^[a-z0-9_]{2,24}$/;

// руководитель / МОЛ / ответственный — из прошлого пропуска этого человека
function passDef(app, auth, L) {
  let head = "", mol = "", resp = "";
  try { const p = app.findRecordsByFilter("passes", "created_by = {:u}", "-created", 1, 0, { u: L.authId(auth) || "-" }); if (p.length) { head = p[0].getString("head"); mol = p[0].getString("mol"); resp = p[0].getString("resp"); } } catch (_) {}
  const ORG = require(`${__hooks}/lib1961.js`).ORG;
  return { head, mol: mol || ORG, resp: resp || L.userName(auth) };
}

// повтор той же отправки (телефон потерял ответ) — вернуть уже записанное
function already(app, cid) {
  const S = app.findRecordsByFilter("request_shipments", "client_id ~ {:c}", "client_id", 20, 0, { c: cid + "-" });
  if (!S.length) return null;
  return { dup: true, groups: S.map((s) => {
    let p = ""; try { const P = app.findRecordsByFilter("passes", "shipment = {:s}", "-created", 1, 0, { s: s.id }); if (P.length) p = P[0].id; } catch (_) {}
    return { vehicle: s.getString("vehicle"), shipment: s.id, pass: p, lines: require(`${__hooks}/lib_ext.js`).jsonArr(s, "lines").map((l) => ({ item: l.item, request: l.request })) };
  }) };
}

// b = { cid, groups:[{vehicle, driver, rows:[{item, qty}]}], pass:{yes, head, mol, resp, no} }
function quickLoad(app, auth, L, X, b) {
  const cid = L.str(b.cid).replace(/[^a-z0-9_-]/gi, "").slice(0, 30);
  if (cid) { const d = already(app, cid); if (d) return d; }
  const groups = (Array.isArray(b.groups) ? b.groups : []).map((g) => ({
    vehicle: L.str(g && g.vehicle).slice(0, 200) || "Машина не указана", driver: L.str(g && g.driver).slice(0, 200),
    rows: (Array.isArray(g && g.rows) ? g.rows : []).map((r) => ({ item: L.str(r && r.item), qty: Math.round(parseFloat(String(r && r.qty).replace(",", ".")) * 1000) / 1000 }))
      .filter((r) => r.item && r.qty > 0),
  })).filter((g) => g.rows.length).slice(0, 10);
  if (!groups.length) throw new BadRequestError("Добавьте хотя бы одну позицию с количеством больше нуля.");
  const P = b.pass && b.pass.yes ? b.pass : null;
  const lib61 = require(`${__hooks}/lib1961.js`);
  const out = [];
  app.runInTransaction((tx) => {
    const now = new Date(), at = L.fmt(now), who = L.userName(auth);
    groups.forEach((g, gi) => {
      const s = X.createShipment(L, tx, auth, { vehicle: g.vehicle, driver: g.driver, hours: 4, steps: [], note: "🚀 Тоннель погрузки", lines: g.rows.map((r) => ({ item: r.item, qty: r.qty })) });
      const reqIds = X.shipRequests(s), R = {};
      reqIds.forEach((id) => {
        const r = tx.findRecordById("requests", id); R[id] = r;
        if (!r.getString("handed_at")) {   // заявка была «на почте» — погрузили, значит передана на склад сегодня
          r.set("handed_at", at); if (L.authId(auth)) r.set("handed_by", auth.id); tx.saveNoValidate(r);
          L.log(tx, auth, "request_handed", "requests", r.id, "Заявка № " + r.getString("number") + " передана на склад " + L.todayLocal().split("-").reverse().join(".") + " (тоннель погрузки)");
        }
      });
      const lines = X.jsonArr(s, "lines");
      const over = [];
      lines.forEach((l) => {
        const it = tx.findRecordById("request_items", l.item), rq = R[it.getString("request")] || tx.findRecordById("requests", it.getString("request"));
        const old = it.getFloat("qty_issued"), nv = Math.round((old + l.qty) * 1000) / 1000;
        it.set("qty_issued", nv); if (L.authId(auth)) it.set("issued_by", auth.id); it.set("issued_at", at); tx.save(it);
        if (nv > it.getFloat("qty_ordered") + 1e-9) over.push("№ " + rq.getString("number") + " «" + it.getString("material").slice(0, 60) + "» +" + fq(nv - it.getFloat("qty_ordered")) + " " + it.getString("unit"));
        L.log(tx, auth, "request_issue", "requests", rq.id, "Заявка № " + rq.getString("number") + ": " + it.getString("material") + " — выдано " + nv + " из " + it.getFloat("qty_ordered") + " " + it.getString("unit") +
          " (было " + old + ", тоннель погрузки, " + s.getString("vehicle") + ")", { item: it.id, shipment: s.id });
      });
      s.set("status", "sent"); s.set("sent_at", at); if (L.authId(auth)) s.set("sent_by", auth.id); s.set("issue_done", true);
      if (cid) s.set("client_id", cid + "-" + (gi + 1));
      tx.save(s);
      const nos = reqIds.map((id) => R[id].getString("number"));
      L.log(tx, auth, "shipment_send", "requests", reqIds[0], "🚀 Тоннель погрузки — " + s.getString("vehicle") + ": погружено и выдано " + lines.length + " поз. (заявки № " + nos.join(", ") + ")" +
        (over.length ? "; больше заявки: " + over.join("; ") : ""), { shipment: s.id, requests: reqIds });
      let pid = "";
      if (P) {
        const resp = L.str(P.resp).slice(0, 200) || who;
        const rowsP = lines.map((l) => { const rq = R[l.request] || tx.findRecordById("requests", l.request);
          return { n: l.material, a: rq.getString("recipient"), q: (l.unit ? l.unit + " " : "") + fq(l.qty), t: "", w: resp, d: rq.getString("object"), item: l.item, req: l.number }; });
        const p = new Record(tx.findCollectionByNameOrId("passes"));
        p.set("title", lib61.ORG + (nos.length > 1 ? " — заявки № " + nos.join(", ") : " — заявка № " + nos[0]) + (groups.length > 1 ? " · " + s.getString("vehicle") : ""));
        p.set("org", lib61.ORG); p.set("no", L.str(P.no).slice(0, 120) || nos.join(", ")); p.set("request", reqIds[0]); p.set("requests", reqIds); p.set("request_nos", nos.join(", "));
        p.set("date", L.todayLocal()); p.set("vehicle", s.getString("vehicle") + (g.driver ? ", " + g.driver : "")); p.set("rows", rowsP);
        p.set("head", L.str(P.head).slice(0, 300)); p.set("mol", L.str(P.mol).slice(0, 300) || lib61.ORG); p.set("resp", resp);
        p.set("status", "confirmed"); p.set("confirmed_by_name", who); p.set("confirmed_at", at); p.set("by_name", who); p.set("created_by", L.authId(auth));
        p.set("print_wait", true); p.set("shipment", s.id); p.set("src", "tunnel");
        tx.save(p); pid = p.id;
        L.log(tx, auth, "pass_confirm", "passes", p.id, "Пропуск (тоннель погрузки) — ждёт печати на компьютере: " + p.getString("title"), { shipment: s.id });
        X.remember(tx, "pass_resp", resp); if (L.str(P.head)) X.remember(tx, "pass_head", L.str(P.head)); if (L.str(P.mol)) X.remember(tx, "pass_mol", L.str(P.mol));
      }
      X.remember(tx, "vehicle", s.getString("vehicle")); if (g.driver) X.remember(tx, "driver", g.driver);
      out.push({ vehicle: s.getString("vehicle"), shipment: s.id, pass: pid, lines: lines.map((l) => ({ item: l.item, request: l.request })), over: over });
    });
  });
  return { groups: out };
}

// пропуска, которые ждут печати на компьютере
function printQueue(app) {
  const P = app.findRecordsByFilter("passes", "print_wait = true && printed_at = ''", "-created", 100, 0);
  return { items: P.map((p) => ({ id: p.id, title: p.getString("title"), no: p.getString("no"), vehicle: p.getString("vehicle"), rows: jarr(p.getString("rows")).length,
    by: p.getString("by_name"), created: p.getString("created"), nos: p.getString("request_nos"), shipment: p.getString("shipment"), request: p.getString("request") })) };
}
function printDone(app, auth, L, b) {
  const p = app.findRecordById("passes", L.str(b.id));
  if (b.undo) { p.set("printed_at", ""); p.set("printed_name", ""); }
  else { if (p.getString("printed_at")) return { ok: true, already: true }; p.set("printed_at", L.fmt(new Date())); p.set("printed_name", L.userName(auth)); }
  app.save(p);
  L.log(app, auth, b.undo ? "pass_print_back" : "pass_printed", "passes", p.id, (b.undo ? "Пропуск снова ждёт печати: " : (b.skip ? "Пропуск убран из очереди печати: " : "Пропуск напечатан: ")) + p.getString("title"), {});
  return { ok: true };
}

// плитки «Быстро» — у каждого свои
function tilesGet(app, uid) {
  try { const r = app.findFirstRecordByFilter("org_settings", "key = {:k}", { k: "quick_" + uid }); const d = JSON.parse(r.getString("data") || "{}") || {}; return { tiles: Array.isArray(d.tiles) ? d.tiles : null }; } catch (_) { return { tiles: null }; }
}
function tilesSet(app, uid, tiles) {
  const T = (Array.isArray(tiles) ? tiles : []).map((x) => String(x || "")).filter((x, i, a) => TILE_RE.test(x) && a.indexOf(x) === i).slice(0, 40);
  let r = null; try { r = app.findFirstRecordByFilter("org_settings", "key = {:k}", { k: "quick_" + uid }); } catch (_) {}
  if (!r) { r = new Record(app.findCollectionByNameOrId("org_settings")); r.set("key", "quick_" + uid); }
  r.set("data", { tiles: T, at: new Date().toISOString() }); app.save(r);
  return { tiles: T };
}

module.exports = { passDef, quickLoad, printQueue, printDone, tilesGet, tilesSet };
