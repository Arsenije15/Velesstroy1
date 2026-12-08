/// <reference path="../pb_data/types.d.ts" />
// VELESSTROY 1.9.95 — ✉ Почта по слову в теме («Заявка» / «УПД» / «Чужая») и 🔔 о письмах, которые ждут подтверждения
routerAdd("GET", "/api/vs/mail/alerts", (e) => {
  const L = require(`${__hooks}/lib.js`); const a = L.requireRole(e, ["admin", "manager", "storekeeper"]);
  if (a.getString && a.getString("scope")) return e.json(200, { items: [] });
  return e.json(200, { items: require(`${__hooks}/lib1995.js`).alerts($app) });
}, $apis.requireAuth("users"));
// «🤝 Чужие заявки» → «✉ Из почты»: письма «Чужая» с текстом (строки выдачи)
routerAdd("GET", "/api/vs/foreign/mail", (e) => {
  require(`${__hooks}/lib1981.js`).auth(e, ["admin", "manager", "storekeeper", "viewer"]);
  return e.json(200, { items: require(`${__hooks}/lib1995.js`).fgnList($app) });
}, $apis.requireAuth("users"));
