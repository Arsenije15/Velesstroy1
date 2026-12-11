/// <reference path="../pb_data/types.d.ts" />
// VELESSTROY 1.9.103 — ⚡ быстрый ввод чужих заявок (вставка из Excel): просмотр и запись
routerAdd("POST", "/api/vs/foreign/quick/preview", (e) => {
  require(`${__hooks}/lib1981.js`).auth(e, ["admin", "manager", "storekeeper", "viewer"]);
  return e.json(200, require(`${__hooks}/lib19103.js`).preview($app, e.requestInfo().body || {}));
}, $apis.requireAuth("users"));
routerAdd("POST", "/api/vs/foreign/quick", (e) => {
  const a = require(`${__hooks}/lib1981.js`).auth(e); const L = require(`${__hooks}/lib.js`), X = require(`${__hooks}/lib_ext.js`);
  return e.json(200, require(`${__hooks}/lib19103.js`).write($app, a, L, X, e.requestInfo().body || {}));
}, $apis.requireAuth("users"));
