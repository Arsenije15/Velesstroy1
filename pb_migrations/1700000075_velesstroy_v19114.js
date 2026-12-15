/// <reference path="../pb_data/types.d.ts" />
// 1.9.114: 📥 УПД за день — исходные PDF (из них режутся страницы для каждой приёмки), храним последние 40
const FULL = '@request.auth.id != "" && @request.auth.scope = "" && @request.auth.role != "coord"';
migrate((app) => {
  app.save(new Collection({
    type: "base", name: "updday_src", listRule: FULL, viewRule: FULL, createRule: null, updateRule: null, deleteRule: null,
    fields: [
      { name: "file", type: "file", maxSelect: 1, maxSize: 62914560, protected: true, mimeTypes: ["application/pdf"] },
      { name: "name", type: "text", max: 200 }, { name: "pages", type: "number" },
      { name: "by", type: "relation", collectionId: "_pb_users_auth_", maxSelect: 1, cascadeDelete: false },
      { name: "created", type: "autodate", onCreate: true, onUpdate: false },
    ],
  }));
}, (app) => { try { app.delete(app.findCollectionByNameOrId("updday_src")); } catch (_) {} });
