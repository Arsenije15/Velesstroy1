/// <reference path="../pb_data/types.d.ts" />
// 1.9.120: ссылка «Поиск» (scope = "find", для Сони) — только чтение того, что показывает «🔎 Поиск по всему»;
// «📓 Дневник Арсения» (work_log) — пишет админ/руководитель, по ссылке «Поиск» только читают и смотрят фото.
const FINDR = '(@request.auth.id != "" && @request.auth.active = true && @request.auth.scope = "find")';
const COLS = ["requests", "request_items", "request_shipments", "receipts", "leftovers", "resources", "smap_flags"];
migrate((app) => {
  { const k = app.findCollectionByNameOrId("skk_links"); const f = k.fields.getByName("scope"); if (f && f.values.indexOf("find") < 0) { f.values = f.values.concat(["find"]); app.save(k); } }
  COLS.forEach((n) => {
    let c; try { c = app.findCollectionByNameOrId(n); } catch (_) { return; }
    ["listRule", "viewRule"].forEach((k) => {
      const r = c[k];
      if (r == null || r === "" || r.indexOf('scope = "find"') >= 0) return;
      c[k] = "(" + r + ") || " + FINDR;
    });
    app.save(c);
  });
  const READ = '@request.auth.id != "" && @request.auth.active = true && @request.auth.role != "coord" && (@request.auth.scope = "" || @request.auth.scope = "find")';
  const WRITE = '@request.auth.id != "" && @request.auth.active = true && @request.auth.scope = "" && (@request.auth.role = "admin" || @request.auth.role = "manager")';
  app.save(new Collection({
    type: "base", name: "work_log", listRule: READ, viewRule: READ, createRule: WRITE, updateRule: WRITE, deleteRule: WRITE,
    fields: [
      { name: "text", type: "text", max: 5000 },
      { name: "photos", type: "file", maxSelect: 10, maxSize: 15728640, protected: true, mimeTypes: ["image/jpeg", "image/png", "image/webp", "image/heic"] },
      { name: "by", type: "relation", collectionId: "_pb_users_auth_", maxSelect: 1, cascadeDelete: false },
      { name: "created", type: "autodate", onCreate: true, onUpdate: false },
      { name: "updated", type: "autodate", onCreate: true, onUpdate: true },
    ],
    indexes: ["CREATE INDEX idx_work_log_created ON work_log (created)"],
  }));
}, (app) => {
  try { app.delete(app.findCollectionByNameOrId("work_log")); } catch (_) {}
  COLS.forEach((n) => {
    let c; try { c = app.findCollectionByNameOrId(n); } catch (_) { return; }
    ["listRule", "viewRule"].forEach((k) => { const r = c[k]; if (r && r.indexOf(" || " + FINDR) > 0) c[k] = r.slice(1, r.indexOf(") || " + FINDR)); });
    app.save(c);
  });
});
