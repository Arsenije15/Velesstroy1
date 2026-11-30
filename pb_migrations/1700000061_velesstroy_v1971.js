/// <reference path="../pb_data/types.d.ts" />
// 1.9.71: задачи стропальщикам по шагам (на сервере): бригада, техника, место, ответственный; шаги — что и сколько, откуда → куда, 1–10 фото.
// Доступ только через /api/vs/stask* и ссылку для бригады (token).
migrate((app) => {
  app.save(new Collection({
    type: "base", name: "strop_tasks", listRule: null, viewRule: null, createRule: null, updateRule: null, deleteRule: null,
    fields: [
      { name: "no", type: "number", onlyInt: true },
      { name: "title", type: "text", max: 300 }, { name: "crew", type: "text", max: 500 }, { name: "crane", type: "text", max: 300 },
      { name: "place", type: "text", max: 500 }, { name: "resp", type: "text", max: 200 }, { name: "when", type: "text", max: 100 },
      { name: "note", type: "text", max: 2000 }, { name: "geo", type: "text", max: 300 },
      { name: "status", type: "select", maxSelect: 1, values: ["new", "work", "done", "cancelled"] },
      { name: "steps", type: "json", maxSize: 2000000 },
      { name: "photos", type: "file", maxSelect: 400, maxSize: 20971520, mimeTypes: ["image/jpeg", "image/png", "image/webp", "image/heic", "image/heif"] },
      { name: "token", type: "text", max: 40 }, { name: "shipment", type: "text", max: 40 }, { name: "requests", type: "text", max: 500 },
      { name: "created_by", type: "text", max: 40 }, { name: "by_name", type: "text", max: 200 },
      { name: "done_at", type: "date" }, { name: "search_lc", type: "text", max: 5000 },
      { name: "created", type: "autodate", onCreate: true, onUpdate: false }, { name: "updated", type: "autodate", onCreate: true, onUpdate: true },
    ],
    indexes: ["CREATE UNIQUE INDEX idx_stask_token ON strop_tasks (token)", "CREATE INDEX idx_stask_status ON strop_tasks (status)", "CREATE INDEX idx_stask_no ON strop_tasks (no)"],
  }));
  // папка «Учёт»: реестры переданных заявок (снимок позиций на момент передачи — PDF и Excel можно повторить из истории)
  app.save(new Collection({
    type: "base", name: "uchet_regs", listRule: null, viewRule: null, createRule: null, updateRule: null, deleteRule: null,
    fields: [
      { name: "no", type: "number", onlyInt: true }, { name: "ids", type: "json", maxSize: 200000 }, { name: "snap", type: "json", maxSize: 20000000 },
      { name: "n_req", type: "number", onlyInt: true }, { name: "n_items", type: "number", onlyInt: true }, { name: "note", type: "text", max: 1000 },
      { name: "created_by", type: "text", max: 40 }, { name: "by_name", type: "text", max: 200 },
      { name: "created", type: "autodate", onCreate: true, onUpdate: false }, { name: "updated", type: "autodate", onCreate: true, onUpdate: true },
    ],
    indexes: ["CREATE INDEX idx_uchet_regs_no ON uchet_regs (no)"],
  }));
  // номенклатурный номер МПЗ у позиции заявки + запомненный выбор по материалу
  const it = app.findCollectionByNameOrId("request_items");
  if (!it.fields.getByName("mpz_code")) it.fields.add(new TextField({ name: "mpz_code", max: 100 }));
  if (!it.fields.getByName("mpz_name")) it.fields.add(new TextField({ name: "mpz_name", max: 500 }));
  app.save(it);
  app.save(new Collection({
    type: "base", name: "mpz_memo", listRule: null, viewRule: null, createRule: null, updateRule: null, deleteRule: null,
    fields: [{ name: "key", type: "text", max: 500, required: true }, { name: "code", type: "text", max: 100 }, { name: "name", type: "text", max: 500 }, { name: "by_name", type: "text", max: 200 },
      { name: "created", type: "autodate", onCreate: true, onUpdate: false }, { name: "updated", type: "autodate", onCreate: true, onUpdate: true }],
    indexes: ["CREATE UNIQUE INDEX idx_mpz_memo_key ON mpz_memo (key)"],
  }));
}, (app) => { ["strop_tasks", "uchet_regs", "mpz_memo"].forEach((n) => { try { app.delete(app.findCollectionByNameOrId(n)); } catch (_) {} }); });
