/// <reference path="../pb_data/types.d.ts" />
// VELESSTROY 1.9.121 — «🕳 Пропущено» за N дней: УПД без фото груза; заявки без пропуска / без фото / что осталось по позициям.
routerAdd("GET", "/api/vs/holes/missed", (e) => {
  const L = require(`${__hooks}/lib.js`); const a = L.requireRole(e, ["admin", "manager", "storekeeper"]);
  if (a.getString("scope")) throw new ForbiddenError("Нет доступа.");
  return e.json(200, require(`${__hooks}/lib19121.js`).missed($app, e.request.url.query().get("days")));
}, $apis.requireAuth("users"));
