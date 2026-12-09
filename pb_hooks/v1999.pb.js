/// <reference path="../pb_data/types.d.ts" />
// VELESSTROY 1.9.99 — 🕳 «Незакрытое» (проверка по расписанию, у каждого свои дыры) + 🧠 «Дневник мыслей»
cronAdd("vs_holes", "2 * * * *", () => { try { if (require(`${__hooks}/lib19100.js`).asleep($app, "holes")) return; require(`${__hooks}/lib1999.js`).runAll($app, false); } catch (err) { console.log("vs_holes", err); } });
routerAdd("GET", "/api/vs/holes", (e) => {
  const L = require(`${__hooks}/lib.js`), X = require(`${__hooks}/lib1999.js`); const a = L.requireRole(e, ["admin", "manager", "storekeeper"]);
  if (a.getString("scope")) return e.json(200, { items: [] });
  const items = X.mine($app, a), c = X.cfgGet($app);
  return e.json(200, { items, rules: Object.keys(c.rules).map((k) => ({ k, t: c.rules[k].t, on: c.rules[k].on })), snap: X.snapGet($app, a), day: X.day($app, a, items) });
}, $apis.requireAuth("users"));
routerAdd("GET", "/api/vs/holes/snap", (e) => {
  const L = require(`${__hooks}/lib.js`); const a = L.requireRole(e, ["admin", "manager", "storekeeper"]);
  return e.json(200, a.getString("scope") ? { n: 0 } : require(`${__hooks}/lib1999.js`).snapGet($app, a));
}, $apis.requireAuth("users"));
routerAdd("POST", "/api/vs/holes/mark", (e) => {
  const L = require(`${__hooks}/lib.js`); const a = L.requireRole(e, ["admin", "manager", "storekeeper"]);
  return e.json(200, require(`${__hooks}/lib1999.js`).mark($app, a, e.requestInfo().body || {}));
}, $apis.requireAuth("users"));
routerAdd("GET", "/api/vs/holes/cfg", (e) => {
  const L = require(`${__hooks}/lib.js`); L.requireRole(e, ["admin", "manager"]);
  return e.json(200, require(`${__hooks}/lib1999.js`).cfgGet($app));
}, $apis.requireAuth("users"));
routerAdd("POST", "/api/vs/holes/cfg", (e) => {
  const L = require(`${__hooks}/lib.js`); const a = L.requireRole(e, ["admin", "manager"]);
  const c = require(`${__hooks}/lib1999.js`).cfgSet($app, e.requestInfo().body || {});
  try { L.log($app, a, "holes_cfg", "org_settings", "", "🕳 Незакрытое: настройки изменены", {}); } catch (_) {}
  return e.json(200, c);
}, $apis.requireAuth("users"));
// проверить сейчас (для всех) — администратор; evening=1 — как вечерняя
routerAdd("POST", "/api/vs/holes/run", (e) => {
  const L = require(`${__hooks}/lib.js`); L.requireRole(e, ["admin"]); const b = e.requestInfo().body || {};
  return e.json(200, require(`${__hooks}/lib1999.js`).runAll($app, b.evening ? "evening" : true));
}, $apis.requireAuth("users"));
// 🧠 Дневник
routerAdd("POST", "/api/vs/diary/save", (e) => e.json(200, require(`${__hooks}/lib1999.js`).dSave($app, e, require(`${__hooks}/lib1999.js`).dAuth(e))), $apis.requireAuth("users"));
routerAdd("POST", "/api/vs/diary/del", (e) => e.json(200, require(`${__hooks}/lib1999.js`).dDel($app, require(`${__hooks}/lib1999.js`).dAuth(e), (e.requestInfo().body || {}).id)), $apis.requireAuth("users"));
routerAdd("POST", "/api/vs/diary/done", (e) => e.json(200, require(`${__hooks}/lib1999.js`).dDone($app, require(`${__hooks}/lib1999.js`).dAuth(e), e.requestInfo().body || {})), $apis.requireAuth("users"));
routerAdd("GET", "/api/vs/diary/claude", (e) => {
  const a = require(`${__hooks}/lib1999.js`).dAuth(e); return e.json(200, require(`${__hooks}/lib1999.js`).forClaude($app, a, parseInt(e.request.url.query().get("days") || "1", 10)));
}, $apis.requireAuth("users"));
