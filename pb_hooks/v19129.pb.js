/// <reference path="../pb_data/types.d.ts" />
// VELESSTROY 1.9.129 — «🔍 Сверка дня» (дневник ↔ программа) и «📄 Из PDF (много УПД)» в «📥 УПД за день».
routerAdd("GET", "/api/vs/diary/check", (e) => {
  const L = require(`${__hooks}/lib.js`); L.requireRole(e, L.WRITE_ROLES);
  const q = e.request.url.query(), f = String(q.get("from") || ""), t = String(q.get("to") || "");
  if (!/^\d{4}-\d\d-\d\d \d\d:\d\d:\d\d/.test(f) || !/^\d{4}-\d\d-\d\d \d\d:\d\d:\d\d/.test(t)) throw new BadRequestError("Нужен день (from / to).");
  return e.json(200, require(`${__hooks}/lib19129.js`).check($app, f, t));
}, $apis.requireAuth("users"));
routerAdd("POST", "/api/vs/updday/multi", (e) => {
  const L = require(`${__hooks}/lib.js`); L.requireRole(e, L.WRITE_ROLES);
  const b = e.requestInfo().body || {}; if (!b.src) throw new BadRequestError("Нет PDF.");
  return e.json(200, require(`${__hooks}/lib19129.js`).multiStart($app, String(b.src)));
}, $apis.requireAuth("users"));
routerAdd("GET", "/api/vs/updday/multi/{id}", (e) => {
  const L = require(`${__hooks}/lib.js`); L.requireRole(e, L.WRITE_ROLES);
  return e.json(200, require(`${__hooks}/lib19129.js`).multiStatus($app, e.request.pathValue("id")));
}, $apis.requireAuth("users"));
