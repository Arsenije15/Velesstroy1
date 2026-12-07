/// <reference path="../pb_data/types.d.ts" />
// VELESSTROY 1.9.92 — заявка текстом (DeepSeek / Алиса): разбор таблицы и текст запроса (меняется в программе)
routerAdd("POST", "/api/vs/request/text", (e) => {
  const L = require(`${__hooks}/lib.js`); const a = L.requireRole(e, L.WRITE_ROLES);
  const text = L.str((e.requestInfo().body || {}).text).slice(0, 60000);
  const res = require(`${__hooks}/lib1992.js`).zayText($app, text);
  L.log($app, a, "request_ocr", "requests", "", "Заявка из текста (DeepSeek / Алиса): № " + ((res.header && res.header.number) || "?") + ", позиций " + res.items.length + (res.pid_hits ? ", по PID из оперативки: " + res.pid_hits : ""), {});
  return e.json(200, res);
}, $apis.requireAuth("users"));
routerAdd("GET", "/api/vs/zprompt", (e) => {
  require(`${__hooks}/lib.js`).requireRole(e, ["admin", "manager", "storekeeper", "viewer", "skk", "skk_view"]);
  return e.json(200, require(`${__hooks}/lib1992.js`).prompt($app));
}, $apis.requireAuth("users"));
routerAdd("POST", "/api/vs/zprompt", (e) => {
  const L = require(`${__hooks}/lib.js`); const a = L.requireRole(e, ["admin", "manager", "storekeeper"]);
  const r = require(`${__hooks}/lib1992.js`).savePrompt($app, a.getString("name") || a.getString("username") || a.id, L.str((e.requestInfo().body || {}).prompt));
  L.log($app, a, "zay_prompt", "", "", "Текст запроса для DeepSeek (заявка) изменён", {});
  return e.json(200, r);
}, $apis.requireAuth("users"));
// один раз: поиск по обоим наименованиям для уже сохранённых позиций (первый запуск после обновления)
cronAdd("vs_srch_1992", "*/10 * * * *", () => { try { require(`${__hooks}/lib1992.js`).backfillSearch($app); } catch (err) { console.log("srch_1992: " + err); } });
