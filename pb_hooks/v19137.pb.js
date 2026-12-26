/// <reference path="../pb_data/types.d.ts" />
// VELESSTROY 1.9.137 — «Как набралось» (выдачи ↔ пропуска) и прошлые УПД по спецификации для «📂 Приёмка из папки».
routerAdd("GET", "/api/vs/issue/steps", (e) => {
  const L = require(`${__hooks}/lib.js`); L.requireRole(e, L.WRITE_ROLES);
  return e.json(200, require(`${__hooks}/lib19137.js`).view(e.request.url.query().get("request")));
}, $apis.requireAuth("users"));
routerAdd("GET", "/api/vs/issue/alerts", (e) => {
  const L = require(`${__hooks}/lib.js`); L.requireRole(e, L.WRITE_ROLES);
  return e.json(200, require(`${__hooks}/lib19137.js`).alerts());
}, $apis.requireAuth("users"));
routerAdd("POST", "/api/vs/pass/printed", (e) => {
  const L = require(`${__hooks}/lib.js`), a = L.requireRole(e, L.WRITE_ROLES);
  return e.json(200, require(`${__hooks}/lib19137.js`).printed(L, a, e.requestInfo().body || {}));
}, $apis.requireAuth("users"));
routerAdd("GET", "/api/vs/fold/prev", (e) => {
  const L = require(`${__hooks}/lib.js`); L.requireRole(e, L.WRITE_ROLES);
  return e.json(200, require(`${__hooks}/lib19137.js`).prev(e.request.url.query()));
}, $apis.requireAuth("users"));
