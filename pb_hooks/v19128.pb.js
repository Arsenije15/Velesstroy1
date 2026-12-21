/// <reference path="../pb_data/types.d.ts" />
// VELESSTROY 1.9.128 — «⚡ Быстрый ввод» чужих заявок из ТЕКСТА бланков (пакет «📎 Файлы для Claude»): PID, поставщик, УПД.
routerAdd("POST", "/api/vs/foreign/quick/text", (e) => {
  const a = require(`${__hooks}/lib1981.js`).auth(e); const L = require(`${__hooks}/lib.js`);   // как «📄 Из PDF»: пишущие роли, не ссылки
  return e.json(200, require(`${__hooks}/lib19128.js`).fromText($app, a, L, e.requestInfo().body || {}));
}, $apis.requireAuth("users"));
