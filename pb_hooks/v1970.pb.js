/// <reference path="../pb_data/types.d.ts" />
// VELESSTROY 1.9.70 — показатели дашборда, «Пора закрыть», фото отгрузки → во все заявки сборной машины
routerAdd("GET", "/api/vs/dash/kpi", (e) => {
  require(`${__hooks}/lib1968.js`).auth(e);
  const q = e.requestInfo().query || {};
  return e.json(200, require(`${__hooks}/lib1970.js`).kpi($app, String(q.p || "30")));
}, $apis.requireAuth("users"));
routerAdd("POST", "/api/vs/ship/photo_sync", (e) => {
  const L = require(`${__hooks}/lib.js`); const a = L.requireRole(e, ["admin", "manager"]);
  const n = require(`${__hooks}/lib1970.js`).shipPhotoSync($app, 3000);
  if (n) L.log($app, a, "ship_photo_sync", "requests", "", "Фото сборных отгрузок разнесены по заявкам: " + n, { n });
  return e.json(200, { n });
}, $apis.requireAuth("users"));
// новое фото отгрузки — копия в остальные заявки этой машины
onRecordAfterCreateSuccess((e) => {
  e.next();
  try { require(`${__hooks}/lib1970.js`).shipPhotoCopy(e.app, e.record); } catch (err) { console.log("ship photo copy: " + err); }
}, "request_files");
