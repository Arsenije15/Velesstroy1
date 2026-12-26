/// <reference path="../pb_data/types.d.ts" />
// 1.9.136: «🏷 Сверь этикетку» — ответ «что написано на этикетке» по позиции заявки (label_checks, одна запись на позицию)
// и «🧠 Мои грабли» — личные памятки об ошибках (rakes). Пишутся только через /api/vs/label и /api/vs/rakes.
migrate((app) => {
  const T = (name, max) => ({ name, type: "text", max }), D = [{ name: "created", type: "autodate", onCreate: true, onUpdate: false }, { name: "updated", type: "autodate", onCreate: true, onUpdate: true }];
  const U = { name: "by", type: "relation", collectionId: "_pb_users_auth_", maxSelect: 1, cascadeDelete: false };
  app.save(new Collection({ type: "base", name: "label_checks", listRule: null, viewRule: null, createRule: null, updateRule: null, deleteRule: null,
    fields: [{ name: "item", type: "relation", collectionId: app.findCollectionByNameOrId("request_items").id, maxSelect: 1, cascadeDelete: true, required: true },
      T("request", 40), T("material", 1500), T("answer", 10), T("got", 1500), U, T("by_name", 200)].concat(D),
    indexes: ["CREATE UNIQUE INDEX idx_label_item ON label_checks (item)", "CREATE INDEX idx_label_req ON label_checks (request)"] }));
  app.save(new Collection({ type: "base", name: "rakes", listRule: null, viewRule: null, createRule: null, updateRule: null, deleteRule: null,
    fields: [Object.assign({}, U, { required: true, cascadeDelete: true }), Object.assign(T("match", 300), { required: true }), Object.assign(T("note", 1000), { required: true })].concat(D),
    indexes: ["CREATE INDEX idx_rakes_by ON rakes (by)"] }));
}, (app) => { ["label_checks", "rakes"].forEach((n) => { try { app.delete(app.findCollectionByNameOrId(n)); } catch (_) {} }); });
