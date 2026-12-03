/// <reference path="../pb_data/types.d.ts" />
// VELESSTROY 1.9.78 — флажки приёмки: материалы УПД, № УПД, фото груза (и добавленные позже); старые флажки — дополнить / связать; «📍 где материал по моей заявке»
onRecordAfterCreateSuccess((e) => {
  e.next();
  try { const rc = e.record.getString("receipt"); if (rc) require(`${__hooks}/lib1978.js`).fill(e.app, e.record.id, rc); } catch (err) { console.log("flag fill (new): " + err); }
}, "smap_flags");
onRecordAfterCreateSuccess((e) => {
  e.next();
  try { if (e.record.getString("kind") === "material") require(`${__hooks}/lib1978.js`).fillByReceipt(e.app, e.record.getString("receipt")); } catch (err) { console.log("flag fill (photo): " + err); }
}, "attachments");
onRecordAfterUpdateSuccess((e) => {
  e.next();
  try { require(`${__hooks}/lib1978.js`).fillByReceipt(e.app, e.record.id); } catch (err) { console.log("flag fill (receipt): " + err); }
}, "receipts");
// один раз после обновления: старые флажки «УПД № … — поставщик» — из их приёмок
cronAdd("vs_flags_v1978", "*/10 * * * *", () => { try { require(`${__hooks}/lib1978.js`).backfillOnce($app); } catch (err) { console.log("flags backfill: " + err); } });

routerAdd("GET", "/api/vs/request/flagalerts", (e) => {
  const L = require(`${__hooks}/lib.js`); const a = L.requireRole(e, ["admin", "manager", "storekeeper"]);
  if (a.getString && a.getString("scope")) return e.json(200, { alerts: [] });
  return e.json(200, { alerts: require(`${__hooks}/lib1978.js`).flagAlertsCached($app, a.id) });
}, $apis.requireAuth("users"));
// флажки приёмок без пары (с причиной) — для «🔗 связать с приёмкой»
routerAdd("GET", "/api/vs/map/legacy", (e) => {
  const L = require(`${__hooks}/lib.js`); L.requireRole(e, L.WRITE_ROLES);
  const X = require(`${__hooks}/lib1978.js`);
  const items = X.legacyList($app).map((f) => { const g = X.guess($app, f); return Object.assign({}, f, { why: g.rcp ? "найдена приёмка — нажмите «Дополнить все»" : g.why, auto: g.rcp || "", num: X.parse(f).num }); });
  return e.json(200, { items });
}, $apis.requireAuth("users"));
routerAdd("POST", "/api/vs/map/backfill", (e) => {
  const L = require(`${__hooks}/lib.js`); const a = L.requireRole(e, ["admin", "manager", "storekeeper"]);
  const out = require(`${__hooks}/lib1978.js`).backfill($app);
  L.log($app, a, "map_flags_fill", "smap_flags", "", "Флажки приёмок дополнены из УПД: " + out.linked + " (материалов " + out.items + ", фото " + out.photos + "), без пары: " + out.left.length, {});
  return e.json(200, { linked: out.linked, items: out.items, photos: out.photos, left: out.left.length });
}, $apis.requireAuth("users"));
// приёмки для выбора: по № УПД / поставщику
routerAdd("GET", "/api/vs/map/rcp", (e) => {
  const L = require(`${__hooks}/lib.js`); L.requireRole(e, L.WRITE_ROLES);
  const q = String(e.request.url.query().get("q") || "").trim().slice(0, 60);
  const R = arrayOf(new DynamicModel({ id: "", no: "", sup: "", created: "", n: 0 }));
  const like = "%" + q.toLowerCase().replace(/[%_]/g, "") + "%";
  $app.db().newQuery("SELECT id, COALESCE(upd_number,'') AS no, COALESCE(supplier,'') AS sup, created, json_array_length(CASE WHEN json_valid(upd_items) THEN upd_items ELSE '[]' END) AS n FROM receipts " +
    (q ? "WHERE LOWER(upd_number) LIKE {:q} OR LOWER(supplier) LIKE {:q} OR upd_norm LIKE {:n} " : "") + "ORDER BY created DESC LIMIT 30").bind({ q: like, n: "%" + L.normUpd(q) + "%" }).all(R);
  return e.json(200, { items: JSON.parse(JSON.stringify(R)) });
}, $apis.requireAuth("users"));
routerAdd("POST", "/api/vs/map/link", (e) => {
  const L = require(`${__hooks}/lib.js`); const a = L.requireRole(e, L.WRITE_ROLES);
  const b = e.requestInfo().body || {};
  let f, r; try { f = $app.findRecordById("smap_flags", L.str(b.flag)); r = $app.findRecordById("receipts", L.str(b.receipt)); } catch (_) { throw new BadRequestError("Флажок или приёмка не найдены."); }
  if (f.getString("receipt") && f.getString("receipt") !== r.id) throw new BadRequestError("Флажок уже связан с другой приёмкой.");
  const x = require(`${__hooks}/lib1978.js`).fill($app, f.id, r.id) || { items: 0, photos: 0 };
  L.log($app, a, "map_flag_link", "smap_flags", f.id, "Флажок № " + f.getInt("no") + " связан с приёмкой УПД № " + r.getString("upd_number") + ": материалов +" + x.items + ", фото +" + x.photos, {});
  return e.json(200, x);
}, $apis.requireAuth("users"));
