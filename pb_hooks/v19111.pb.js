/// <reference path="../pb_data/types.d.ts" />
// VELESSTROY 1.9.111 — ✨ очистить фото / PDF из чата (копия рядом, оригинал не трогаем)
routerAdd("POST", "/api/vs/chat/clean", (e) => {
  const a = require(`${__hooks}/lib1981.js`).auth(e);
  return e.json(200, require(`${__hooks}/lib19111.js`).cleanChat($app, a, require(`${__hooks}/lib.js`), e.requestInfo().body || {}));
}, $apis.requireAuth("users"));
