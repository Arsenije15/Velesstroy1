/// <reference path="../pb_data/types.d.ts" />
// VELESSTROY 1.9.134 — «📌 Мой день»: GET доска на сегодня, POST «＋ / −» заявка, POST «📓 в дневник».
routerAdd("GET", "/api/vs/myday", (e) => {
  const L = require(`${__hooks}/lib.js`); const a = L.requireRole(e, L.WRITE_ROLES);
  return e.json(200, require(`${__hooks}/lib19134.js`).view(a.id));
}, $apis.requireAuth("users"));
routerAdd("POST", "/api/vs/myday/toggle", (e) => {
  const L = require(`${__hooks}/lib.js`); const a = L.requireRole(e, L.WRITE_ROLES);
  const b = e.requestInfo().body || {};
  return e.json(200, require(`${__hooks}/lib19134.js`).toggle(a.id, String(b.id || ""), b.on === undefined ? undefined : !!b.on));
}, $apis.requireAuth("users"));
routerAdd("POST", "/api/vs/myday/send", (e) => {
  const L = require(`${__hooks}/lib.js`); const a = L.requireRole(e, L.WRITE_ROLES);
  const r = require(`${__hooks}/lib19134.js`).send(a.id, (e.requestInfo().body || {}).text);
  L.log($app, a, "myday_send", "work_log", r.id, "📌 Мой день → 📓 Дневник работы");
  return e.json(200, r);
}, $apis.requireAuth("users"));
