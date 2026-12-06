/// <reference path="../pb_data/types.d.ts" />
// VELESSTROY 1.9.90 — «🕰 Лежит долго»: материал на флажках карты склада дольше N дней (для руководителя); «⬅ выдать первой» — в lib1984.whereOne
routerAdd("GET", "/api/vs/aged", (e) => {
  const L = require(`${__hooks}/lib.js`);
  const a = L.requireRole(e, ["admin", "manager", "storekeeper", "viewer", "skk", "skk_view"]);
  if (a.getString && a.getString("scope")) throw new ForbiddenError("Недостаточно прав.");   // ссылки-разделы карту склада не видят
  let d = parseInt(e.request.url.query().get("days"), 10);
  if (!(d >= 1 && d <= 3650)) d = 30;
  return e.json(200, require(`${__hooks}/lib1984.js`).aged($app, d));
}, $apis.requireAuth("users"));
