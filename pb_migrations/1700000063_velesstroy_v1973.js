/// <reference path="../pb_data/types.d.ts" />
// 1.9.73: уроки помощника — 👍 удачные ответы и 👎 исправления «как надо» (идут в подсказку модели)
migrate((app) => {
  app.save(new Collection({
    type: "base", name: "ai_lessons", listRule: null, viewRule: null, createRule: null, updateRule: null, deleteRule: null,
    fields: [{ name: "q", type: "text", max: 1000 }, { name: "a", type: "text", max: 3000 }, { name: "good", type: "bool" }, { name: "fix", type: "text", max: 1000 },
      { name: "tools", type: "text", max: 300 }, { name: "active", type: "bool" }, { name: "user", type: "text", max: 40 }, { name: "by_name", type: "text", max: 200 },
      { name: "created", type: "autodate", onCreate: true, onUpdate: false }, { name: "updated", type: "autodate", onCreate: true, onUpdate: true }],
  }));
  // документы для помощника: справочник (меняется в программе) и загруженные Word/Excel/PDF/PowerPoint → текст (MarkItDown)
  app.save(new Collection({
    type: "base", name: "ai_docs", listRule: null, viewRule: null, createRule: null, updateRule: null, deleteRule: null,
    fields: [{ name: "title", type: "text", max: 300 }, { name: "kind", type: "select", maxSelect: 1, values: ["guide", "doc"] }, { name: "text", type: "text", max: 3000000 },
      { name: "file", type: "file", maxSelect: 1, maxSize: 52428800 }, { name: "fname", type: "text", max: 300 }, { name: "active", type: "bool" },
      { name: "by_name", type: "text", max: 200 }, { name: "note", type: "text", max: 500 },
      { name: "created", type: "autodate", onCreate: true, onUpdate: false }, { name: "updated", type: "autodate", onCreate: true, onUpdate: true }],
  }));
}, (app) => { ["ai_lessons", "ai_docs"].forEach((n) => { try { app.delete(app.findCollectionByNameOrId(n)); } catch (_) {} }); });
