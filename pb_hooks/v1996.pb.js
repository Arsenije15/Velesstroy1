/// <reference path="../pb_data/types.d.ts" />
// VELESSTROY 1.9.96 — «📝 Текст из файла» («Инструменты»): файл → текст (без нейросети), «→ Заявка текстом»
routerAdd("POST", "/api/vs/totext", (e) => {
  const L = require(`${__hooks}/lib.js`); const a = L.requireRole(e, L.WRITE_ROLES);
  if (a.getString && a.getString("scope")) throw new ForbiddenError("Нет доступа.");
  return e.json(200, require(`${__hooks}/lib1996.js`).upload($app, e, a));
}, $apis.requireAuth("users"));
routerAdd("GET", "/api/vs/totext/last", (e) => {
  const L = require(`${__hooks}/lib.js`); const a = L.requireRole(e, L.WRITE_ROLES);
  return e.json(200, { item: require(`${__hooks}/lib1996.js`).last($app, a) });
}, $apis.requireAuth("users"));
routerAdd("POST", "/api/vs/totext/zay", (e) => {
  const L = require(`${__hooks}/lib.js`); const a = L.requireRole(e, L.WRITE_ROLES);
  if (a.getString && a.getString("scope")) throw new ForbiddenError("Нет доступа.");
  return e.json(200, require(`${__hooks}/lib1996.js`).toZay($app, a, e.requestInfo().body || {}));
}, $apis.requireAuth("users"));
