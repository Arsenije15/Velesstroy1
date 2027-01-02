/// <reference path="../pb_data/types.d.ts" />
// VELESSTROY 1.9.141 — отмена всего быстрого ввода; перезапуск сервера (только админ)
routerAdd("GET", "/api/vs/foreign/batches", (e) => {
  const a = require(`${__hooks}/lib1981.js`).auth(e);
  return e.json(200, { batches: require(`${__hooks}/lib19141.js`).batches($app, require(`${__hooks}/lib.js`), a) });
}, $apis.requireAuth("users"));
routerAdd("POST", "/api/vs/foreign/undobatch", (e) => {
  const a = require(`${__hooks}/lib1981.js`).auth(e);
  return e.json(200, require(`${__hooks}/lib19141.js`).undoBatch($app, a, require(`${__hooks}/lib.js`), e.requestInfo().body || {}));
}, $apis.requireAuth("users"));
routerAdd("GET", "/api/vs/admin/restart", (e) => {
  const a = require(`${__hooks}/lib.js`).requireRole(e, ["admin"]); if (a.getString("scope")) throw new ForbiddenError("Нет доступа.");
  const p = require(`${__hooks}/lib19141.js`).proc(); return e.json(200, { boot: p.boot, service: p.service });
}, $apis.requireAuth("users"));
routerAdd("POST", "/api/vs/admin/restart", (e) => {
  const L = require(`${__hooks}/lib.js`), a = L.requireRole(e, ["admin"]); if (a.getString("scope")) throw new ForbiddenError("Нет доступа.");
  const p = require(`${__hooks}/lib19141.js`).restart();
  try { L.log($app, a, "app_restart", "", "", "🔁 Перезапуск сервера из программы", {}); } catch (_) {}
  return e.json(200, { boot: p.boot });
}, $apis.requireAuth("users"));
