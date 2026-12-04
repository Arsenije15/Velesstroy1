/// <reference path="../pb_data/types.d.ts" />
// VELESSTROY 1.9.80 — «🚀 Быстро»: плитки, тоннель погрузки с телефона, пропуск ждёт печати на компьютере
routerAdd("GET", "/api/vs/quick/passdef", (e) => {
  const L = require(`${__hooks}/lib.js`); const a = L.requireRole(e, L.WRITE_ROLES);
  if (a.getString && a.getString("scope")) throw new ForbiddenError("Нет доступа.");
  return e.json(200, require(`${__hooks}/lib1980.js`).passDef($app, a, L));
}, $apis.requireAuth("users"));
routerAdd("POST", "/api/vs/quick/load", (e) => {
  const L = require(`${__hooks}/lib.js`), X = require(`${__hooks}/lib_ext.js`); const a = L.requireRole(e, L.WRITE_ROLES);
  if (a.getString && a.getString("scope")) throw new ForbiddenError("Нет доступа.");
  return e.json(200, require(`${__hooks}/lib1980.js`).quickLoad($app, a, L, X, e.requestInfo().body || {}));
}, $apis.requireAuth("users"));
routerAdd("GET", "/api/vs/print/queue", (e) => {
  const L = require(`${__hooks}/lib.js`); const a = L.requireRole(e, ["admin", "manager", "storekeeper", "viewer"]);
  if (a.getString && a.getString("scope")) throw new ForbiddenError("Нет доступа.");
  return e.json(200, require(`${__hooks}/lib1980.js`).printQueue($app));
}, $apis.requireAuth("users"));
routerAdd("POST", "/api/vs/print/done", (e) => {
  const L = require(`${__hooks}/lib.js`); const a = L.requireRole(e, L.WRITE_ROLES);
  if (a.getString && a.getString("scope")) throw new ForbiddenError("Нет доступа.");
  return e.json(200, require(`${__hooks}/lib1980.js`).printDone($app, a, L, e.requestInfo().body || {}));
}, $apis.requireAuth("users"));
routerAdd("GET", "/api/vs/quick/tiles", (e) => {
  const L = require(`${__hooks}/lib.js`); const a = L.requireRole(e, ["admin", "manager", "storekeeper", "viewer"]);
  return e.json(200, require(`${__hooks}/lib1980.js`).tilesGet($app, a.id));
}, $apis.requireAuth("users"));
routerAdd("POST", "/api/vs/quick/tiles", (e) => {
  const L = require(`${__hooks}/lib.js`); const a = L.requireRole(e, ["admin", "manager", "storekeeper", "viewer"]);
  return e.json(200, require(`${__hooks}/lib1980.js`).tilesSet($app, a.id, (e.requestInfo().body || {}).tiles));
}, $apis.requireAuth("users"));
