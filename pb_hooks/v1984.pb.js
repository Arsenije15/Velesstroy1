/// <reference path="../pb_data/types.d.ts" />
// VELESSTROY 1.9.84 — «📍 Где лежит»: флажки карты склада по поставщику и № УПД позиции заявки (и по названию), без ограничения по дате
routerAdd("POST", "/api/vs/flagwhere", (e) => {
  const L = require(`${__hooks}/lib.js`);
  const a = L.requireRole(e, ["admin", "manager", "storekeeper", "viewer", "skk", "skk_view"]);
  if (a.getString && a.getString("scope")) return e.json(200, { results: [] });   // ссылки-разделы карту склада не видят
  const b = e.requestInfo().body || {};
  const items = (Array.isArray(b.items) ? b.items : []).slice(0, 300).map((x) => ({ material: L.str(x && x.material).slice(0, 500), supplier: L.str(x && x.supplier).slice(0, 300), supply_doc: L.str(x && x.supply_doc).slice(0, 300) }));
  return e.json(200, { results: require(`${__hooks}/lib1984.js`).where($app, items) });
}, $apis.requireAuth("users"));
