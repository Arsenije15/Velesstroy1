/// <reference path="../pb_data/types.d.ts" />
// 1.9.109: 📥 вечерний отчёт — «Откуда» в журнале чужой выдачи, ключ от двойной вставки, строки «⏳ Ждут заявки»
const FULL = '@request.auth.id != "" && @request.auth.scope = "" && @request.auth.role != "coord"';
migrate((app) => {
  const fi = app.findCollectionByNameOrId("foreign_issues");
  if (!fi.fields.getByName("source")) fi.fields.add(new TextField({ name: "source", max: 200 }));
  if (!fi.fields.getByName("rkey")) fi.fields.add(new TextField({ name: "rkey", max: 400 }));
  fi.addIndex("idx_fi_rkey", false, "rkey", "");
  app.save(fi);
  app.save(new Collection({
    type: "base", name: "foreign_pending", listRule: FULL, viewRule: FULL, createRule: null, updateRule: null, deleteRule: null,
    fields: [
      { name: "number", type: "text", max: 120 }, { name: "number_norm", type: "text", max: 120 }, { name: "pos", type: "number" },
      { name: "material", type: "text", max: 1500 }, { name: "qty", type: "number" }, { name: "unit", type: "text", max: 30 },
      { name: "source", type: "text", max: 200 }, { name: "keeper", type: "text", max: 200 }, { name: "date", type: "text", max: 10 },
      { name: "note", type: "text", max: 1000 }, { name: "rkey", type: "text", max: 400 }, { name: "status", type: "text", max: 10 },
      { name: "why", type: "text", max: 300 }, { name: "batch", type: "text", max: 40 }, { name: "issue", type: "text", max: 40 }, { name: "done_at", type: "text", max: 40 },
      { name: "by", type: "relation", collectionId: "_pb_users_auth_", maxSelect: 1, cascadeDelete: false }, { name: "by_name", type: "text", max: 200 },
      { name: "created", type: "autodate", onCreate: true, onUpdate: false },
    ],
    indexes: ["CREATE INDEX idx_fp_no ON foreign_pending (status, number_norm)", "CREATE INDEX idx_fp_rkey ON foreign_pending (rkey)"],
  }));
}, (app) => {
  try { app.delete(app.findCollectionByNameOrId("foreign_pending")); } catch (_) {}
  const fi = app.findCollectionByNameOrId("foreign_issues"); fi.removeIndex("idx_fi_rkey"); fi.fields.removeByName("source"); fi.fields.removeByName("rkey"); app.save(fi);
});
