/// <reference path="../pb_data/types.d.ts" />
// 1.9.139: «Следить за шифрами» — личный список шифров (watch_shifr, одна запись на пользователя) и находки в прочитанных УПД (watch_hits).
// Пишутся и читаются только через /api/vs/watch*.
migrate((app) => {
  const T = (name, max) => ({ name, type: "text", max }), D = [{ name: "created", type: "autodate", onCreate: true, onUpdate: false }, { name: "updated", type: "autodate", onCreate: true, onUpdate: true }];
  const U = { name: "by", type: "relation", collectionId: "_pb_users_auth_", maxSelect: 1, cascadeDelete: true, required: true };
  app.save(new Collection({ type: "base", name: "watch_shifr", listRule: null, viewRule: null, createRule: null, updateRule: null, deleteRule: null,
    fields: [Object.assign({}, U), { name: "items", type: "json", maxSize: 50000 }].concat(D), indexes: ["CREATE UNIQUE INDEX idx_watch_shifr_by ON watch_shifr (by)"] }));
  app.save(new Collection({ type: "base", name: "watch_hits", listRule: null, viewRule: null, createRule: null, updateRule: null, deleteRule: null,
    fields: [Object.assign({}, U), T("key", 100), T("watch", 200), T("shifr", 2000), T("material", 1500), { name: "qty", type: "number" }, T("unit", 40), T("upd", 100), T("supplier", 500), T("spec", 100)].concat(D),
    indexes: ["CREATE UNIQUE INDEX idx_watch_hits_key ON watch_hits (by, key)"] }));
}, (app) => { ["watch_shifr", "watch_hits"].forEach((n) => { try { app.delete(app.findCollectionByNameOrId(n)); } catch (_) {} }); });
