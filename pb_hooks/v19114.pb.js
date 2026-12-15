/// <reference path="../pb_data/types.d.ts" />
// VELESSTROY 1.9.114 — «📥 УПД за день»: исходный PDF, что уже принято, дозаполнить приёмку (место, принял, страницы PDF, завершить)
routerAdd("POST", "/api/vs/updday/src", (e) => {
  const L = require(`${__hooks}/lib.js`), a = L.requireRole(e, L.WRITE_ROLES);
  return e.json(200, require(`${__hooks}/lib19114.js`).srcSave($app, a, L, e));
}, $apis.requireAuth("users"));
routerAdd("POST", "/api/vs/updday/status", (e) => {
  const L = require(`${__hooks}/lib.js`); L.requireRole(e, L.WRITE_ROLES);
  return e.json(200, require(`${__hooks}/lib19114.js`).status($app, L, e.requestInfo().body || {}));
}, $apis.requireAuth("users"));
routerAdd("POST", "/api/vs/updday/fill", (e) => {
  const L = require(`${__hooks}/lib.js`), a = L.requireRole(e, L.WRITE_ROLES);
  return e.json(200, require(`${__hooks}/lib19114.js`).fill($app, a, L, e.requestInfo().body || {}));
}, $apis.requireAuth("users"));
