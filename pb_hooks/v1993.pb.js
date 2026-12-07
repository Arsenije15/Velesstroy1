/// <reference path="../pb_data/types.d.ts" />
// VELESSTROY 1.9.93 — закрытие заявки: ном. № МПЗ и откуда взят материал (своя и чужая заявка одинаково)
routerAdd("GET", "/api/vs/close/info/{request}", (e) => {
  const L = require(`${__hooks}/lib.js`); const a = L.requireRole(e, ["admin", "manager", "storekeeper", "viewer"]);
  if (a.getString && a.getString("scope")) throw new ForbiddenError("Только в основной программе.");
  return e.json(200, { items: require(`${__hooks}/lib1993.js`).forClose($app, e.request.pathValue("request")) });
}, $apis.requireAuth("users"));
routerAdd("POST", "/api/vs/close/info", (e) => {
  const L = require(`${__hooks}/lib.js`); const a = L.requireRole(e, L.WRITE_ROLES);
  if (a.getString && a.getString("scope")) throw new ForbiddenError("Только в основной программе.");
  return e.json(200, require(`${__hooks}/lib1993.js`).save($app, a, e.requestInfo().body || {}));
}, $apis.requireAuth("users"));
