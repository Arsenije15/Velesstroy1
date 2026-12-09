/// <reference path="../pb_data/types.d.ts" />
// VELESSTROY 1.9.75 — автоматизации: настройки (⚙ в программе), напоминания, черновик реестра «Учёт» по пятницам
routerAdd("GET", "/api/vs/auto/cfg", (e) => {
  const L = require(`${__hooks}/lib.js`); L.requireRole(e, ["admin", "manager", "storekeeper", "viewer"]);
  const A = require(`${__hooks}/lib1975.js`); const c = A.cfg($app);
  return e.json(200, Object.assign({}, c, { text: A.cfgText(c) }));
}, $apis.requireAuth("users"));
routerAdd("POST", "/api/vs/auto/cfg", (e) => {
  const L = require(`${__hooks}/lib.js`); const a = L.requireRole(e, ["admin", "manager"]);
  const A = require(`${__hooks}/lib1975.js`); const c = A.cfgSet($app, a, e.requestInfo().body || {});
  return e.json(200, Object.assign({}, c, { text: A.cfgText(c) }));
}, $apis.requireAuth("users"));
routerAdd("GET", "/api/vs/remind", (e) => {
  const L = require(`${__hooks}/lib.js`); L.requireRole(e, ["admin", "manager", "storekeeper", "viewer"]);
  return e.json(200, require(`${__hooks}/lib1975.js`).remSummary($app));
}, $apis.requireAuth("users"));
// черновик реестра «Учёт»: посмотреть / собрать сейчас / отметить «положен в папку»
routerAdd("GET", "/api/vs/uchet/draft", (e) => {
  const L = require(`${__hooks}/lib.js`); L.requireRole(e, ["admin", "manager", "storekeeper", "viewer"]);
  const A = require(`${__hooks}/lib1975.js`); const c = A.cfg($app);
  return e.json(200, { draft: A.draftGet($app), on: c.uchet_on, when: A.DOW[c.uchet_dow] + ", " + c.uchet_hour + ":00" });
}, $apis.requireAuth("users"));
routerAdd("POST", "/api/vs/uchet/draft", (e) => {
  const L = require(`${__hooks}/lib.js`); const a = L.requireRole(e, L.WRITE_ROLES); const b = e.requestInfo().body || {};
  const A = require(`${__hooks}/lib1975.js`);
  if (b.use) return e.json(200, { draft: A.draftUse($app, a) });
  if (b.tick) { L.requireRole(e, ["admin", "manager"]); return e.json(200, { draft: A.draftTick($app), ticked: true }); }   // то же, что раз в час по расписанию (для проверки)
  const d = A.draftMake($app, "вручную: " + L.userName(a));
  return e.json(200, { draft: d });
}, $apis.requireAuth("users"));
// раз в час — в выбранный день и час: черновик реестра (по умолчанию пятница, 15:00 по местному времени)
cronAdd("vs_uchet_draft", "5 * * * *", () => {
  // 1.9.100: «Учёт» спит — черновик по расписанию не делается
  try { if (require(`${__hooks}/lib19100.js`).asleep($app, "uchet")) return; require(`${__hooks}/lib1975.js`).draftTick($app); } catch (err) { console.log("uchet draft: " + err); }
});
// заявка Монтажа из программы — для печати у ОМТС (ссылка ОМТС не видит коллекции заявок напрямую)
routerAdd("GET", "/api/vs/omts/req/{id}", (e) => {
  require(`${__hooks}/lib1972.js`).auth(e);
  const id = e.request.pathValue("id");
  if (!$app.findRecordsByFilter("omts_docs", "request = {:r}", "", 1, 0, { r: id }).length) throw new ForbiddenError("Этой заявки нет в барабане ОМТС.");
  const r = $app.findRecordById("requests", id);
  const items = $app.findRecordsByFilter("request_items", "request = {:r}", "sort,created", 0, 0, { r: id });
  return e.json(200, { r: JSON.parse(JSON.stringify(r)), items: JSON.parse(JSON.stringify(items)) });
}, $apis.requireAuth("users"));
