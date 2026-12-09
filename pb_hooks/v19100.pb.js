/// <reference path="../pb_data/types.d.ts" />
// VELESSTROY 1.9.100 — 💤 «Спящие функции»: список спящих в org_settings (key 'sleep'), меняется в программе.
routerAdd("GET", "/api/vs/sleep", (e) => {
  const L = require(`${__hooks}/lib.js`), X = require(`${__hooks}/lib19100.js`);
  const a = L.requireRole(e, ["admin", "manager", "storekeeper"]);
  const full = String(e.request.url.query().get("hits") || "") === "1";
  return e.json(200, X.info($app, full));
});
routerAdd("POST", "/api/vs/sleep", (e) => {
  const L = require(`${__hooks}/lib.js`), X = require(`${__hooks}/lib19100.js`);
  const a = L.requireRole(e, ["admin", "manager", "storekeeper"]);
  if (a.getString("scope")) throw new ForbiddenError("Только в программе");
  const b = e.requestInfo().body || {};
  return e.json(200, { sleep: X.set($app, b, a) });
});
