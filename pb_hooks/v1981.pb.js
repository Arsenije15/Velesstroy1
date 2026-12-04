/// <reference path="../pb_data/types.d.ts" />
// VELESSTROY 1.9.81 — «🤝 Чужие заявки»: выдача строкой «заявка позиция количество», фото груза и заявки, журнал (Excel)
routerAdd("POST", "/api/vs/foreign/preview", (e) => {
  require(`${__hooks}/lib1981.js`).auth(e, ["admin", "manager", "storekeeper", "viewer"]);
  return e.json(200, require(`${__hooks}/lib1981.js`).preview($app, e.requestInfo().body || {}));
}, $apis.requireAuth("users"));
routerAdd("POST", "/api/vs/foreign/issue", (e) => {
  const a = require(`${__hooks}/lib1981.js`).auth(e); const L = require(`${__hooks}/lib.js`), X = require(`${__hooks}/lib_ext.js`);
  return e.json(200, require(`${__hooks}/lib1981.js`).issue($app, a, L, X, e.requestInfo().body || {}));
}, $apis.requireAuth("users"));
routerAdd("POST", "/api/vs/foreign/photos", (e) => {
  require(`${__hooks}/lib1981.js`).auth(e);
  return e.json(200, require(`${__hooks}/lib1981.js`).photos($app, e.requestInfo().body || {}));
}, $apis.requireAuth("users"));
routerAdd("POST", "/api/vs/foreign/undo", (e) => {
  const a = require(`${__hooks}/lib1981.js`).auth(e); const L = require(`${__hooks}/lib.js`);
  return e.json(200, require(`${__hooks}/lib1981.js`).undo($app, a, L, e.requestInfo().body || {}));
}, $apis.requireAuth("users"));
