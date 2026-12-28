/// <reference path="../pb_data/types.d.ts" />
// VELESSTROY 1.9.139 — «Следить за шифрами» в «📂 Приёмка из папки» (список и находки — только свои).
routerAdd("GET", "/api/vs/watch", (e) => {
  const L = require(`${__hooks}/lib.js`), a = L.requireRole(e, L.WRITE_ROLES);
  return e.json(200, require(`${__hooks}/lib19139.js`).view(a.id));
}, $apis.requireAuth("users"));
routerAdd("POST", "/api/vs/watch", (e) => {
  const L = require(`${__hooks}/lib.js`), a = L.requireRole(e, L.WRITE_ROLES);
  return e.json(200, require(`${__hooks}/lib19139.js`).save(a.id, e.requestInfo().body || {}));
}, $apis.requireAuth("users"));
routerAdd("POST", "/api/vs/watch/check", (e) => {
  const L = require(`${__hooks}/lib.js`), a = L.requireRole(e, L.WRITE_ROLES);
  return e.json(200, require(`${__hooks}/lib19139.js`).check(L, a, e.requestInfo().body || {}));
}, $apis.requireAuth("users"));
