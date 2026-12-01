/// <reference path="../pb_data/types.d.ts" />
// VELESSTROY 1.9.71 — задачи стропальщикам по шагам; ссылка для бригады
routerAdd("GET", "/api/vs/stask", (e) => {
  const T = require(`${__hooks}/lib1971.js`); T.auth(e, false);
  return e.json(200, { items: T.list($app, e.requestInfo().query || {}) });
}, $apis.requireAuth("users"));
routerAdd("GET", "/api/vs/stask/one/{id}", (e) => {
  const T = require(`${__hooks}/lib1971.js`); T.auth(e, false);
  return e.json(200, T.view($app.findRecordById("strop_tasks", e.request.pathValue("id")), true));
}, $apis.requireAuth("users"));
routerAdd("POST", "/api/vs/stask/save", (e) => {
  const T = require(`${__hooks}/lib1971.js`); const a = T.auth(e, true);
  return e.json(200, T.save($app, e, a));
}, $apis.requireAuth("users"));
routerAdd("POST", "/api/vs/stask/step", (e) => {
  const T = require(`${__hooks}/lib1971.js`); const L = require(`${__hooks}/lib.js`); const a = T.auth(e, true);
  const b = e.requestInfo().body || {};
  const r = $app.findRecordById("strop_tasks", String(b.id || ""));
  const out = T.setStep($app, r, parseInt(b.i, 10), !!b.done, L.userName(a));
  L.log($app, a, "stask_step", "strop_tasks", r.id, "Задача № " + r.getInt("no") + ": шаг " + (parseInt(b.i, 10) + 1) + (b.done ? " — сделано" : " — снята отметка"), {});
  return e.json(200, out);
}, $apis.requireAuth("users"));
routerAdd("POST", "/api/vs/stask/status", (e) => {
  const T = require(`${__hooks}/lib1971.js`); const L = require(`${__hooks}/lib.js`); const a = T.auth(e, true);
  const b = e.requestInfo().body || {}; const st = String(b.status || "");
  if (["cancelled", "new"].indexOf(st) < 0) throw new BadRequestError("Неизвестное действие.");
  const r = $app.findRecordById("strop_tasks", String(b.id || ""));
  if (st === "new") { const s = T.stepsOf(r); r.set("status", s.every((x) => x.done_at) ? "done" : s.some((x) => x.done_at) ? "work" : "new"); }
  else r.set("status", "cancelled");
  $app.save(r);
  L.log($app, a, "stask_status", "strop_tasks", r.id, "Задача № " + r.getInt("no") + (st === "cancelled" ? " отменена" : " возвращена в работу") + (b.reason ? " — " + String(b.reason).slice(0, 200) : ""), {});
  return e.json(200, T.view(r, true));
}, $apis.requireAuth("users"));
// ---------- ссылка для бригады (без входа) ----------
routerAdd("GET", "/api/vs/pub/stask/{token}", (e) => {
  const T = require(`${__hooks}/lib1971.js`); const r = T.byToken($app, e.request.pathValue("token"));
  const v = T.view(r, true); delete v.token; return e.json(200, v);
});
routerAdd("POST", "/api/vs/pub/stask/{token}/step", (e) => {
  const T = require(`${__hooks}/lib1971.js`); const L = require(`${__hooks}/lib.js`); const r = T.byToken($app, e.request.pathValue("token"));
  const b = e.requestInfo().body || {}; const who = String(b.who || "бригада").trim().slice(0, 100) || "бригада";
  const v = T.setStep($app, r, parseInt(b.i, 10), !!b.done, who);
  L.log($app, null, "stask_step", "strop_tasks", r.id, "Задача № " + r.getInt("no") + ": шаг " + (parseInt(b.i, 10) + 1) + (b.done ? " — сделано" : " — снята отметка") + " (по ссылке, " + who + ")", {});
  delete v.token; return e.json(200, v);
});
routerAdd("GET", "/api/vs/pub/stask/{token}/photo/{name}", (e) => {
  const T = require(`${__hooks}/lib1971.js`); const r = T.byToken($app, e.request.pathValue("token"));
  const n = e.request.pathValue("name"); if ((r.getStringSlice("photos") || []).indexOf(n) < 0) throw new NotFoundError("Фото не найдено.");
  // 1.9.73: ?st=1 — со штампом «ШАГ 1 · фото 1 из 3» и подписью (оригинал на сервере чистый)
  if (String((e.requestInfo().query || {}).st || "") === "1") {
    const st = T.stampOf($app, r, n);
    if (st) { e.response.header().set("Cache-Control", "private, max-age=600"); return e.blob(200, "image/jpeg", $os.readFile(st)); }
  }
  const fsys = $app.newFilesystem();
  try {
    e.response.header().set("Cache-Control", "private, max-age=3600");
    return fsys.serve(e.response, e.request, r.baseFilesPath() + "/" + n, n);
  } finally { fsys.close(); }
});
// ---------- папка «Учёт»: реестры ----------
routerAdd("POST", "/api/vs/uchet/check", (e) => {
  require(`${__hooks}/lib1971.js`).auth(e, false);
  return e.json(200, require(`${__hooks}/lib1971u.js`).check($app, e.requestInfo().body || {}));
}, $apis.requireAuth("users"));
routerAdd("GET", "/api/vs/uchet/ready", (e) => {
  require(`${__hooks}/lib1971.js`).auth(e, false);
  return e.json(200, { items: require(`${__hooks}/lib1971u.js`).ready($app) });
}, $apis.requireAuth("users"));
routerAdd("POST", "/api/vs/uchet/reg", (e) => {
  const a = require(`${__hooks}/lib1971.js`).auth(e, true);
  return e.json(200, require(`${__hooks}/lib1971u.js`).create($app, a, e.requestInfo().body || {}));
}, $apis.requireAuth("users"));
routerAdd("GET", "/api/vs/uchet/regs", (e) => {
  require(`${__hooks}/lib1971.js`).auth(e, false);
  return e.json(200, { items: require(`${__hooks}/lib1971u.js`).list($app) });
}, $apis.requireAuth("users"));
routerAdd("GET", "/api/vs/uchet/reg/{id}", (e) => {
  require(`${__hooks}/lib1971.js`).auth(e, false);
  return e.json(200, require(`${__hooks}/lib1971u.js`).view($app.findRecordById("uchet_regs", e.request.pathValue("id")), true));
}, $apis.requireAuth("users"));
// ---------- номенклатурный номер МПЗ к позициям заявки ----------
routerAdd("GET", "/api/vs/mpz/codes/{request}", (e) => {
  require(`${__hooks}/lib1971.js`).auth(e, false);
  return e.json(200, { items: require(`${__hooks}/lib1971m.js`).forRequest($app, e.request.pathValue("request")) });
}, $apis.requireAuth("users"));
routerAdd("POST", "/api/vs/mpz/codes", (e) => {
  const a = require(`${__hooks}/lib1971.js`).auth(e, true);
  return e.json(200, require(`${__hooks}/lib1971m.js`).setCodes($app, a, e.requestInfo().body || {}));
}, $apis.requireAuth("users"));
// 1.9.73: добавить фото к шагу прямо из карточки задачи (без формы правки)
routerAdd("POST", "/api/vs/stask/photo", (e) => {
  const T = require(`${__hooks}/lib1971.js`); const a = T.auth(e, true);
  return e.json(200, T.addPhotos($app, e, a));
}, $apis.requireAuth("users"));
