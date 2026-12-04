/// <reference path="../pb_data/types.d.ts" />
// 1.9.81: «🤝 Чужие заявки» — заявки коллег-кладовщиков (поле «кладовщик»), выдача строкой «7015 2 15» с фото, журнал для Excel
const FULL = '@request.auth.id != "" && @request.auth.scope = "" && @request.auth.role != "coord"';
migrate((app) => {
  const r = app.findCollectionByNameOrId("requests");
  if (!r.fields.getByName("keeper")) r.fields.add(new TextField({ name: "keeper", max: 200 }));
  r.addIndex("idx_req_keeper", false, "keeper", "");
  app.save(r);
  const items = app.findCollectionByNameOrId("request_items"), users = app.findCollectionByNameOrId("users");
  app.save(new Collection({
    type: "base", name: "foreign_issues", listRule: FULL, viewRule: FULL, createRule: null, updateRule: null, deleteRule: null,
    fields: [
      { name: "request", type: "relation", collectionId: r.id, maxSelect: 1, cascadeDelete: false },
      { name: "item", type: "relation", collectionId: items.id, maxSelect: 1, cascadeDelete: false },
      { name: "number", type: "text", max: 120 }, { name: "object", type: "text", max: 300 }, { name: "recipient", type: "text", max: 300 },
      { name: "pos", type: "number" }, { name: "material", type: "text", max: 1500 }, { name: "unit", type: "text", max: 30 },
      { name: "qty", type: "number" }, { name: "ordered", type: "number" }, { name: "issued_after", type: "number" },
      { name: "keeper", type: "text", max: 200 }, { name: "date", type: "text", max: 10 }, { name: "batch", type: "text", max: 40 },
      { name: "ph_cargo", type: "number" }, { name: "ph_doc", type: "number" }, { name: "note", type: "text", max: 1000 },
      { name: "by", type: "relation", collectionId: users.id, maxSelect: 1, cascadeDelete: false }, { name: "by_name", type: "text", max: 200 },
      { name: "created", type: "autodate", onCreate: true, onUpdate: false },
    ],
    indexes: ["CREATE INDEX idx_fi_req ON foreign_issues (request)", "CREATE INDEX idx_fi_date ON foreign_issues (date)", "CREATE INDEX idx_fi_batch ON foreign_issues (batch)", "CREATE INDEX idx_fi_keeper ON foreign_issues (keeper)"],
  }));
}, (app) => {
  try { app.delete(app.findCollectionByNameOrId("foreign_issues")); } catch (_) {}
  const r = app.findCollectionByNameOrId("requests"); r.removeIndex("idx_req_keeper"); r.fields.removeByName("keeper"); app.save(r);
});
