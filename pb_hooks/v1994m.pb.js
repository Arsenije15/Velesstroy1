/// <reference path="../pb_data/types.d.ts" />
// VELESSTROY 1.9.94m — «✉ Почта для заявок»: настройки (администратор), «Проверить сейчас», проверка по расписанию
routerAdd("GET", "/api/vs/mail/status", (e) => {
  require(`${__hooks}/lib.js`).requireRole(e, ["admin", "manager", "storekeeper"]);
  return e.json(200, require(`${__hooks}/lib1994m.js`).status($app));
}, $apis.requireAuth("users"));
routerAdd("POST", "/api/vs/mail/config", (e) => {
  const L = require(`${__hooks}/lib.js`); const a = L.requireRole(e, ["admin"]);
  const b = e.requestInfo().body || {};
  const r = require(`${__hooks}/lib1994m.js`).save($app, L.userName(a), b);
  L.log($app, a, "mail_config", "", "", "✉ Почта для заявок: " + (r.on ? "включена" : "выключена") + (r.user ? " · " + r.user : "") + (b.pass ? " · пароль приложения изменён" : "") + " · каждые " + r.every + " мин", {});
  return e.json(200, r);
}, $apis.requireAuth("users"));
routerAdd("POST", "/api/vs/mail/forget", (e) => {
  const L = require(`${__hooks}/lib.js`); const a = L.requireRole(e, ["admin"]);
  const r = require(`${__hooks}/lib1994m.js`).forget($app, L.userName(a));
  L.log($app, a, "mail_config", "", "", "✉ Почта для заявок отключена, пароль приложения удалён с сервера", {});
  return e.json(200, r);
}, $apis.requireAuth("users"));
routerAdd("POST", "/api/vs/mail/check", (e) => {
  const L = require(`${__hooks}/lib.js`); L.requireRole(e, L.WRITE_ROLES);
  const r = require(`${__hooks}/lib1994m.js`).check($app, true);
  if (r.error) throw new BadRequestError(r.error);
  return e.json(200, r);
}, $apis.requireAuth("users"));
cronAdd("vs_mail_in", "* * * * *", () => {
  try { const r = require(`${__hooks}/lib1994m.js`).tick($app); if (r && r.error) console.log("mail_in: " + r.error); } catch (err) { console.log("mail_in: " + err); }
});
