/// <reference path="../pb_data/types.d.ts" />
// VELESSTROY 1.9.133 — «🏷 Наклейки»: плотный QR → ссылка. Страница /l.html?k=<token> без входа показывает только эту наклейку.
routerAdd("POST", "/api/vs/labels/link", (e) => {
  const L = require(`${__hooks}/lib.js`);
  const a = L.requireRole(e, L.WRITE_ROLES.concat(["viewer"]));
  return e.json(200, require(`${__hooks}/lib19133.js`).save(a, e.requestInfo().body || {}));
}, $apis.requireAuth("users"));

// выключить / включить ссылку (наклейка останется, но по QR будет «ссылка выключена»)
routerAdd("POST", "/api/vs/labels/link/{token}/off", (e) => {
  const L = require(`${__hooks}/lib.js`);
  const a = L.requireRole(e, L.WRITE_ROLES.concat(["viewer"]));
  const r = require(`${__hooks}/lib19133.js`).byToken(e.request.pathValue("token"));
  if (!r) throw new NotFoundError("Ссылка не найдена.");
  const off = (e.requestInfo().body || {}).off !== false;
  r.set("off", off); $app.save(r);
  L.log($app, a, "label_link", "label_links", r.id, "🏷 Ссылка наклейки " + (off ? "выключена" : "включена"));
  return e.json(200, { off });
}, $apis.requireAuth("users"));

// без входа: текст одной наклейки
routerAdd("GET", "/api/vs/pub/label/{token}", (e) => {
  const r = require(`${__hooks}/lib19133.js`).byToken(e.request.pathValue("token"));
  if (!r) return e.json(404, { message: "Ссылка не найдена." });
  if (r.getBool("off")) return e.json(410, { message: "Ссылка выключена на складе." });
  try { r.set("views", r.getInt("views") + 1); $app.saveNoValidate(r); } catch (_) {}
  return e.json(200, { text: r.getString("text"), updated: r.getString("updated") });
});
