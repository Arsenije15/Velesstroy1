/// <reference path="../pb_data/types.d.ts" />
// VELESSTROY 1.9.105 — «📄 Из PDF»: склеенный PDF с чужими заявками → текст для быстрого ввода
routerAdd("POST", "/api/vs/foreign/quick/pdf", (e) => {
  const a = require(`${__hooks}/lib1981.js`).auth(e); const L = require(`${__hooks}/lib.js`);
  return e.json(200, require(`${__hooks}/lib19105.js`).fromPdf($app, a, L, (e.requestInfo().body || {}).upload));
}, $apis.requireAuth("users"));
