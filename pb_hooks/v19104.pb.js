/// <reference path="../pb_data/types.d.ts" />
// VELESSTROY 1.9.104 — 🔎 выдача по номеру чужой заявки
routerAdd("GET", "/api/vs/foreign/byno", (e) => {
  require(`${__hooks}/lib1981.js`).auth(e, ["admin", "manager", "storekeeper", "viewer"]);
  return e.json(200, require(`${__hooks}/lib19104.js`).load($app, e.request.url.query().get("no")));
}, $apis.requireAuth("users"));
routerAdd("POST", "/api/vs/foreign/byno", (e) => {
  const a = require(`${__hooks}/lib1981.js`).auth(e); const L = require(`${__hooks}/lib.js`), X = require(`${__hooks}/lib_ext.js`);
  return e.json(200, require(`${__hooks}/lib19104.js`).issue($app, a, L, X, e.requestInfo().body || {}));
}, $apis.requireAuth("users"));
