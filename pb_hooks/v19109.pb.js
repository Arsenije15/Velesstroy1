/// <reference path="../pb_data/types.d.ts" />
// VELESSTROY 1.9.109 — 📥 вечерний отчёт по чужим заявкам и «⏳ Ждут заявки»
routerAdd("POST", "/api/vs/foreign/report/preview", (e) => {
  require(`${__hooks}/lib1981.js`).auth(e, ["admin", "manager", "storekeeper", "viewer"]);
  return e.json(200, require(`${__hooks}/lib19109.js`).preview($app, require(`${__hooks}/lib.js`), e.requestInfo().body || {}));
}, $apis.requireAuth("users"));
routerAdd("POST", "/api/vs/foreign/report", (e) => {
  const a = require(`${__hooks}/lib1981.js`).auth(e);
  return e.json(200, require(`${__hooks}/lib19109.js`).apply($app, a, require(`${__hooks}/lib.js`), e.requestInfo().body || {}));
}, $apis.requireAuth("users"));
routerAdd("GET", "/api/vs/foreign/pending", (e) => {
  require(`${__hooks}/lib1981.js`).auth(e, ["admin", "manager", "storekeeper", "viewer"]);
  return e.json(200, require(`${__hooks}/lib19109.js`).list($app));
}, $apis.requireAuth("users"));
routerAdd("POST", "/api/vs/foreign/pending/retry", (e) => {
  const a = require(`${__hooks}/lib1981.js`).auth(e);
  return e.json(200, require(`${__hooks}/lib19109.js`).retry($app, a, require(`${__hooks}/lib.js`)));
}, $apis.requireAuth("users"));
routerAdd("POST", "/api/vs/foreign/pending/del", (e) => {
  const a = require(`${__hooks}/lib1981.js`).auth(e);
  return e.json(200, require(`${__hooks}/lib19109.js`).del($app, a, require(`${__hooks}/lib.js`), (e.requestInfo().body || {}).id));
}, $apis.requireAuth("users"));
// заявку завели (быстрый ввод, PDF, форма) — строки «ждут заявки» записываются сами; ошибка здесь не мешает созданию
onRecordAfterCreateSuccess((e) => {
  e.next();
  try { require(`${__hooks}/lib19109.js`).onItem(e.app, e.record); } catch (err) { console.log("1.9.109 pending:", err); }
}, "request_items");
