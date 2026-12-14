/// <reference path="../pb_data/types.d.ts" />
// VELESSTROY 1.9.110 — 💬 чат склада
routerAdd("POST", "/api/vs/chat/preview", (e) => {
  const a = require(`${__hooks}/lib1981.js`).auth(e, ["admin", "manager", "storekeeper", "viewer"]);
  return e.json(200, require(`${__hooks}/lib19110.js`).preview($app, require(`${__hooks}/lib.js`), a, e.requestInfo().body || {}));
}, $apis.requireAuth("users"));
routerAdd("POST", "/api/vs/chat/save", (e) => {
  const a = require(`${__hooks}/lib1981.js`).auth(e, ["admin", "manager", "storekeeper", "viewer"]);
  return e.json(200, require(`${__hooks}/lib19110.js`).save($app, e, require(`${__hooks}/lib.js`), a));
}, $apis.requireAuth("users"));
routerAdd("GET", "/api/vs/chat/list", (e) => {
  require(`${__hooks}/lib1981.js`).auth(e, ["admin", "manager", "storekeeper", "viewer"]);
  const q = e.request.url.query();
  return e.json(200, require(`${__hooks}/lib19110.js`).list($app, { q: q.get("q"), days: q.get("days"), who: q.get("who"), kind: q.get("kind"), day: q.get("day") }));
}, $apis.requireAuth("users"));
routerAdd("POST", "/api/vs/chat/apply", (e) => {
  const a = require(`${__hooks}/lib1981.js`).auth(e);
  return e.json(200, require(`${__hooks}/lib19110.js`).applyOne($app, require(`${__hooks}/lib.js`), a, (e.requestInfo().body || {}).id));
}, $apis.requireAuth("users"));
routerAdd("POST", "/api/vs/chat/del", (e) => {
  const a = require(`${__hooks}/lib1981.js`).auth(e);
  return e.json(200, require(`${__hooks}/lib19110.js`).del($app, require(`${__hooks}/lib.js`), a, (e.requestInfo().body || {}).id));
}, $apis.requireAuth("users"));
routerAdd("GET", "/api/vs/chat/cfg", (e) => {
  require(`${__hooks}/lib1981.js`).auth(e, ["admin", "manager", "storekeeper", "viewer"]);
  return e.json(200, require(`${__hooks}/lib19110.js`).cfgGet($app));
}, $apis.requireAuth("users"));
routerAdd("POST", "/api/vs/chat/cfg", (e) => {
  const a = require(`${__hooks}/lib1981.js`).auth(e, ["admin", "manager"]);
  const r = require(`${__hooks}/lib19110.js`).cfgSet($app, e.requestInfo().body || {});
  require(`${__hooks}/lib.js`).log($app, a, "chat", "org_settings", "", "💬 Чат: слова-задачи изменены (" + r.task.length + ")", {});
  return e.json(200, r);
}, $apis.requireAuth("users"));
