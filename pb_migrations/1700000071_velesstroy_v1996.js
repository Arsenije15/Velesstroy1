/// <reference path="../pb_data/types.d.ts" />
// 1.9.96: «📝 Текст из файла» — файл и прочитанный текст (последние 30), только через /api/vs/totext
migrate((app) => {
  app.save(new Collection({
    type: "base", name: "totext_jobs", listRule: null, viewRule: null, createRule: null, updateRule: null, deleteRule: null,
    fields: [{ name: "file", type: "file", maxSelect: 1, maxSize: 52428800, protected: true }, { name: "fname", type: "text", max: 300 }, { name: "size", type: "number" },
      { name: "pages", type: "number" }, { name: "how", type: "text", max: 100 }, { name: "warn", type: "text", max: 500 }, { name: "text", type: "text", max: 3000000 },
      { name: "ms", type: "number" }, { name: "by", type: "relation", collectionId: "_pb_users_auth_", maxSelect: 1, cascadeDelete: false }, { name: "by_name", type: "text", max: 200 },
      { name: "created", type: "autodate", onCreate: true, onUpdate: false }, { name: "updated", type: "autodate", onCreate: true, onUpdate: true }],
    indexes: ["CREATE INDEX idx_totext_by ON totext_jobs (by, created)"],
  }));
}, (app) => { try { app.delete(app.findCollectionByNameOrId("totext_jobs")); } catch (_) {} });
