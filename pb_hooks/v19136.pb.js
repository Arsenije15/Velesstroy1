/// <reference path="../pb_data/types.d.ts" />
// VELESSTROY 1.9.136 — «🏷 Сверь этикетку» (похожие материалы + ответ) и «🧠 Мои грабли» (только свои).
routerAdd("GET", "/api/vs/label", (e) => {
  const L = require(`${__hooks}/lib.js`), a = L.requireRole(e, L.WRITE_ROLES), q = e.request.url.query();
  return e.json(200, require(`${__hooks}/lib19136.js`).view(a.id, q.get("request"), String(q.get("items") || "").split(",").filter(Boolean)));
}, $apis.requireAuth("users"));
routerAdd("POST", "/api/vs/label", (e) => {
  const L = require(`${__hooks}/lib.js`), a = L.requireRole(e, L.WRITE_ROLES);
  return e.json(200, require(`${__hooks}/lib19136.js`).save(L, a, e.requestInfo().body || {}));
}, $apis.requireAuth("users"));
routerAdd("GET", "/api/vs/rakes", (e) => {
  const L = require(`${__hooks}/lib.js`), a = L.requireRole(e, L.WRITE_ROLES);
  return e.json(200, { items: require(`${__hooks}/lib19136.js`).rakes(a.id) });
}, $apis.requireAuth("users"));
routerAdd("POST", "/api/vs/rakes", (e) => {
  const L = require(`${__hooks}/lib.js`), a = L.requireRole(e, L.WRITE_ROLES);
  return e.json(200, require(`${__hooks}/lib19136.js`).rakeSave(a.id, e.requestInfo().body || {}));
}, $apis.requireAuth("users"));
routerAdd("POST", "/api/vs/rakes/del", (e) => {
  const L = require(`${__hooks}/lib.js`), a = L.requireRole(e, L.WRITE_ROLES);
  return e.json(200, require(`${__hooks}/lib19136.js`).rakeDel(a.id, (e.requestInfo().body || {}).id));
}, $apis.requireAuth("users"));
