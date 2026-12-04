/// <reference path="../pb_data/types.d.ts" />
// VELESSTROY 1.9.83 — отчёт «что отгрузили» (день / период) для Excel и помощника
routerAdd("GET", "/api/vs/ship/report", (e) => {
  const L = require(`${__hooks}/lib.js`); const a = L.requireRole(e, ["admin", "manager", "storekeeper", "viewer"]);
  if (a.getString && a.getString("scope")) throw new ForbiddenError("Нет доступа.");
  const q = e.requestInfo().query || {};
  return e.json(200, require(`${__hooks}/lib1983.js`).shipReport($app, String(q.day || "today"), String(q.days || "1")));
}, $apis.requireAuth("users"));
