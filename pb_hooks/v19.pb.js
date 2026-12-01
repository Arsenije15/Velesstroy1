/// <reference path="../pb_data/types.d.ts" />
// VELESSTROY 1.9 — оперативка, справочник поставщиков, сопоставление прихода (УПД) с оперативкой, «Задачи и согласования».

// ---------- Оперативка: загрузка Excel (повторная загрузка файла заменяет только его строки) ----------
routerAdd("POST", "/api/vs/oper/import", (e) => {
  const L = require(`${__hooks}/lib.js`), X = require(`${__hooks}/lib_ext.js`), Q = require(`${__hooks}/lib19.js`);
  const a = L.requireRole(e, Q.OPER_ROLES);
  const b = e.requestInfo().body || {};
  const imp = L.str(b.import_id), src = L.str(b.source).slice(0, 200);
  if (!/^[a-z0-9]{6,40}$/.test(imp)) throw new BadRequestError("Неверный идентификатор загрузки.");
  if (!src) throw new BadRequestError("Нет имени файла.");
  const rows = Array.isArray(b.rows) ? b.rows : [];
  if (rows.length > 1000) throw new BadRequestError("Слишком много строк в одной части.");
  let total = 0, removed = 0, sups = 0;
  $app.runInTransaction((tx) => {
    const col = tx.findCollectionByNameOrId("oper_rows");
    const n = (v) => { const q = parseFloat(String(v === undefined || v === null ? "" : v).replace(/\s/g, "").replace(",", ".")); return isNaN(q) ? 0 : Math.round(q * 1000) / 1000; };
    const S = (v, m) => L.str(v).replace(/\s+/g, " ").trim().slice(0, m || 300);
    // 1.9.73: не длиннее, чем допускает поле (в отчёте по заявкам в «Дата ТН» бывает текст на 300+ знаков)
    const MX = {}; ["pid", "order_no", "object", "subobject", "svod", "grp", "buyer", "code", "gost", "nom_group", "unit", "unit_c", "plan_mount", "plan_ship", "plan_delivery", "stage", "supplier", "contract", "spec", "torg", "torg_date", "note", "sheet"]
      .forEach((k) => { try { const f = col.fields.getByName(k); MX[k] = (f && f.max) || 0; } catch (_) { MX[k] = 0; } });
    const cap = (k, m) => Math.min(m, MX[k] || m);
    rows.forEach((x) => {
      const nm = S(x.name_proj, 1000) || S(x.name_supp, 1000) || S(x.name_1c, 1000);
      if (!nm && !S(x.pid)) return;
      const r = new Record(col);
      r.set("source", src); r.set("sheet", S(x.sheet, cap("sheet", 120))); r.set("line_no", parseInt(x.line_no, 10) || 0); r.set("import_id", imp);
      ["pid", "order_no", "object", "subobject", "svod", "grp", "buyer", "code", "gost", "nom_group", "unit", "unit_c", "plan_mount", "plan_ship", "plan_delivery", "stage", "supplier", "contract", "spec", "torg", "torg_date", "note"]
        .forEach((k) => r.set(k, S(x[k], cap(k, k === "torg" ? 500 : k === "note" ? 1000 : 300))));
      ["name_proj", "name_supp", "name_1c"].forEach((k) => r.set(k, S(x[k], 1000)));
      ["qty", "qty_c", "qty_shipped", "qty_delivered"].forEach((k) => r.set(k, n(x[k])));
      r.set("supplier_key", X.supplierKey(S(x.supplier)));
      r.set("upd_keys", X.updKeysField(S(x.torg, 500)).slice(0, 1000));
      r.set("search_lc", X.lc([S(x.pid), nm, S(x.name_supp, 1000), S(x.name_1c, 1000), S(x.code), S(x.object), S(x.subobject), S(x.supplier), S(x.torg, 500), S(x.stage), S(x.order_no), S(x.gost)].join(" ")).slice(0, 4000));
      tx.save(r);
    });
    if (b.final) {   // 1.9.3: старые строки файла убираются одним SQL-запросом (секунды, а не минуты — база не блокируется)
      const db = tx.db();
      const cnt = (q, p) => { const m = new DynamicModel({ n: 0 }); db.newQuery(q).bind(p).one(m); return m.n; };
      removed = cnt("SELECT COUNT(*) AS n FROM oper_rows WHERE source = {:s} AND import_id != {:i}", { s: src, i: imp });
      db.newQuery("DELETE FROM oper_rows WHERE source = {:s} AND import_id != {:i}").bind({ s: src, i: imp }).execute();
      total = cnt("SELECT COUNT(*) AS n FROM oper_rows WHERE source = {:s}", { s: src });
      const sl = arrayOf(new DynamicModel({ supplier: "" }));
      db.newQuery("SELECT MIN(supplier) AS supplier FROM oper_rows WHERE source = {:s} AND supplier != '' GROUP BY supplier_key").bind({ s: src }).all(sl);
      sl.forEach((r) => { if (Q.upsertSupplier(X, tx, r.supplier, "оперативка")) sups++; });
      L.log(tx, a, "oper_import", "oper_rows", "", "Загружена оперативка «" + src + "»: " + total + " строк, поставщиков " + sups, {});
    }
  });
  return e.json(200, { total: total, removed: removed, suppliers: sups });
}, $apis.requireAuth("users"));
routerAdd("GET", "/api/vs/oper/meta", (e) => {
  const L = require(`${__hooks}/lib.js`);
  L.requireRole(e, ["admin", "manager", "storekeeper", "viewer", "skk", "skk_view", "coord"]);
  const src = arrayOf(new DynamicModel({ source: "", n: 0, last: "" })), st = arrayOf(new DynamicModel({ v: "", n: 0 }));
  $app.db().newQuery("SELECT source, COUNT(*) AS n, COALESCE(MAX(updated),'') AS last FROM oper_rows GROUP BY source ORDER BY source").all(src);
  $app.db().newQuery("SELECT COALESCE(stage,'') AS v, COUNT(*) AS n FROM oper_rows GROUP BY stage ORDER BY n DESC").all(st);
  return e.json(200, { sources: src.map((x) => ({ source: x.source, n: x.n, last: x.last })), stages: st.map((x) => ({ v: x.v, n: x.n })) });
}, $apis.requireAuth("users"));
routerAdd("POST", "/api/vs/oper/delete_source", (e) => {
  const L = require(`${__hooks}/lib.js`);
  const a = L.requireRole(e, ["admin", "manager"]);
  const src = L.str((e.requestInfo().body || {}).source); let n = 0;
  $app.runInTransaction((tx) => { const m = new DynamicModel({ n: 0 }); tx.db().newQuery("SELECT COUNT(*) AS n FROM oper_rows WHERE source = {:s}").bind({ s: src }).one(m); n = m.n;
    tx.db().newQuery("DELETE FROM oper_rows WHERE source = {:s}").bind({ s: src }).execute();   // 1.9.3: одним запросом
    L.log(tx, a, "oper_delete", "oper_rows", "", "Оперативка: удалён файл «" + src + "» (" + n + " строк)", {}); });
  return e.json(200, { removed: n });
}, $apis.requireAuth("users"));

// ---------- Справочник поставщиков ----------
routerAdd("POST", "/api/vs/suppliers/save", (e) => {
  const L = require(`${__hooks}/lib.js`), X = require(`${__hooks}/lib_ext.js`), Q = require(`${__hooks}/lib19.js`);
  const a = L.requireRole(e, ["admin", "manager", "skk"]);
  const b = e.requestInfo().body || {};
  let out = { added: 0 };
  $app.runInTransaction((tx) => {
    if (b.id) {   // переименовать / включить / выключить
      const r = tx.findRecordById("suppliers", L.str(b.id));
      if (b.name !== undefined) { const nm = L.str(b.name).trim(); if (!nm) throw new BadRequestError("Пустое название."); r.set("name", nm.slice(0, 300)); r.set("key", X.supplierKey(nm)); }
      if (b.active !== undefined) r.set("active", !!b.active);
      if (b.inn !== undefined) r.set("inn", L.str(b.inn).replace(/\D/g, "").slice(0, 12));
      tx.save(r); L.log(tx, a, "supplier_update", "suppliers", r.id, "Поставщик «" + r.getString("name") + "»" + (r.getBool("active") ? "" : " — выключен"), {}); out = { id: r.id }; return;
    }
    const names = (Array.isArray(b.names) ? b.names : [b.name]).map((x) => L.str(x).trim()).filter(Boolean).slice(0, 3000);
    if (!names.length) throw new BadRequestError("Напишите название поставщика.");
    let added = 0;
    names.forEach((nm) => { const before = tx.findRecordsByFilter("suppliers", "key = {:k}", "", 1, 0, { k: X.supplierKey(nm) }).length; if (Q.upsertSupplier(X, tx, nm, L.str(b.source) || "вручную", L.str(b.inn).replace(/\D/g, "")) && !before) added++; });
    L.log(tx, a, "supplier_add", "suppliers", "", "Справочник поставщиков: добавлено " + added + (names.length > 1 ? " из " + names.length : " — " + names[0]), {});
    out = { added: added, total: names.length };
  });
  return e.json(200, out);
}, $apis.requireAuth("users"));

// ---------- Приход: сопоставить позиции УПД с оперативкой ----------
routerAdd("GET", "/api/vs/upd/match/{id}", (e) => {
  // 1.9.75: сверка — в lib1975 (общая с папкой «Поставки»): № УПД → спецификация («Основание передачи») → название
  const L = require(`${__hooks}/lib.js`);
  L.requireRole(e, ["admin", "manager", "storekeeper", "viewer", "skk", "skk_view"]);
  const u = $app.findRecordById("upd_docs", e.request.pathValue("id"));
  let items = []; try { items = JSON.parse(u.getString("items") || "[]") || []; } catch (_) {}
  const SP = require(`${__hooks}/lib1973.js`);
  return e.json(200, require(`${__hooks}/lib1975.js`).updMatch($app, { number: u.getString("number"), supplier_key: u.getString("supplier_key"), spec: SP.specOfUpd(u), items }));
}, $apis.requireAuth("users"));

// ---------- Задачи и согласования ----------
routerAdd("POST", "/api/vs/topic/save", (e) => {
  // 1.9.6: новую тему может открыть любой сотрудник; менять — любой участник темы (логика — в lib196.js)
  const L = require(`${__hooks}/lib.js`), Q = require(`${__hooks}/lib19.js`), Z = require(`${__hooks}/lib196.js`);
  const a = e.auth; if (!L.isSuper(a) && !a.getBool("active")) throw new ForbiddenError("Учётная запись отключена.");
  const b = e.requestInfo().body || {};
  let out = null;
  $app.runInTransaction((tx) => { out = Z.topicSave(L, Q, tx, a, b); });
  return e.json(200, out);
}, $apis.requireAuth("users"));
routerAdd("POST", "/api/vs/topic/status", (e) => {
  const L = require(`${__hooks}/lib.js`), Q = require(`${__hooks}/lib19.js`);
  const a = e.auth;
  const b = e.requestInfo().body || {};
  $app.runInTransaction((tx) => {
    const t = tx.findRecordById("topics", L.str(b.id)); const close = L.str(b.status) === "closed";
    // в архив — руководитель или тот, кто открыл тему
    if (!Q.isBoss(L, a) && t.getString("created_by") !== a.id) throw new ForbiddenError("Закрыть тему может руководитель или тот, кто её открыл.");
    t.set("status", close ? "closed" : "open"); t.set("closed_at", close ? L.fmt(new Date()) : ""); tx.save(t);
    Q.topicLog(L, tx, a, t.id, (close ? "Тема закрыта (в архив): «" : "Тема открыта снова: «") + t.getString("title") + "»");
  });
  return e.json(200, { ok: true });
}, $apis.requireAuth("users"));
routerAdd("POST", "/api/vs/sub/save", (e) => {
  const L = require(`${__hooks}/lib.js`), Q = require(`${__hooks}/lib19.js`), Z = require(`${__hooks}/lib196.js`);
  const a = e.auth;
  const b = e.requestInfo().body || {};
  let out = null;
  $app.runInTransaction((tx) => { out = Z.subSave(L, Q, tx, a, b); });
  return e.json(200, out);
}, $apis.requireAuth("users"));
routerAdd("POST", "/api/vs/sub/stage", (e) => {
  const L = require(`${__hooks}/lib.js`), Q = require(`${__hooks}/lib19.js`);
  const a = e.auth;
  const b = e.requestInfo().body || {};
  let out = null;
  $app.runInTransaction((tx) => { out = Q.subStage(L, tx, a, L.str(b.sub), L.str(b.uid), !!b.done); });
  return e.json(200, out);
}, $apis.requireAuth("users"));
routerAdd("POST", "/api/vs/sub/msg", (e) => {
  const L = require(`${__hooks}/lib.js`), Q = require(`${__hooks}/lib19.js`);
  const a = e.auth;
  const b = e.requestInfo().body || {};
  $app.runInTransaction((tx) => { Q.subMsg(L, tx, a, L.str(b.sub), L.str(b.text)); });
  return e.json(200, { ok: true });
}, $apis.requireAuth("users"));
routerAdd("POST", "/api/vs/sub/status", (e) => {
  const L = require(`${__hooks}/lib.js`), Q = require(`${__hooks}/lib19.js`), Z = require(`${__hooks}/lib196.js`);
  const a = e.auth;
  const b = e.requestInfo().body || {};
  $app.runInTransaction((tx) => {
    const s = tx.findRecordById("subtopics", L.str(b.sub)), t = tx.findRecordById("topics", s.getString("topic"));
    Z.needEdit(L, Q, a, t);
    const close = L.str(b.status) === "closed"; s.set("status", close ? "closed" : "open"); tx.save(s);
    const msg = new Record(tx.findCollectionByNameOrId("topic_msgs"));
    msg.set("topic", t.id); msg.set("subtopic", s.id); msg.set("user", L.authId(a) ? a.id : ""); msg.set("user_name", L.userName(a)); msg.set("kind", "sys"); msg.set("text", close ? "закрыл(а) подтему" : "открыл(а) подтему снова"); tx.save(msg);
    Q.topicLog(L, tx, a, t.id, "«" + t.getString("title") + "» / «" + s.getString("title") + "» " + (close ? "закрыта" : "открыта снова"));
  });
  return e.json(200, { ok: true });
}, $apis.requireAuth("users"));
// Имена участников темы (участнику согласований закрыт список пользователей)
routerAdd("GET", "/api/vs/topic/people/{id}", (e) => {
  const L = require(`${__hooks}/lib.js`), Q = require(`${__hooks}/lib19.js`);
  const a = e.auth; const t = $app.findRecordById("topics", e.request.pathValue("id"));
  if (!Q.isBoss(L, a) && !Q.isMember(t, a)) throw new ForbiddenError("Вы не участник этой темы.");
  const ids = t.getStringSlice("members"); const out = [];
  ids.forEach((id) => { try { const u = $app.findRecordById("users", id); out.push({ id: u.id, name: u.getString("name") || u.getString("username"), role: u.getString("role"), company: u.getString("warehouse"), group: require(`${__hooks}/lib196.js`).groupOf(u) }); } catch (_) {} });
  return e.json(200, { people: out });
}, $apis.requireAuth("users"));
