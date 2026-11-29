/// <reference path="../pb_data/types.d.ts" />
// 1.9.68: дашборд — счётчик открытых разделов по пользователю и общие настройки (место для погоды, ветер для кранов). Доступ только через /api/vs/dash*
migrate((app) => {
  app.save(new Collection({
    type: "base", name: "dash_prefs", listRule: null, viewRule: null, createRule: null, updateRule: null, deleteRule: null,
    fields: [
      { name: "user", type: "text", max: 40, required: true },
      { name: "usage", type: "json", maxSize: 500000 }, { name: "cfg", type: "json", maxSize: 50000 },
      { name: "created", type: "autodate", onCreate: true, onUpdate: false }, { name: "updated", type: "autodate", onCreate: true, onUpdate: true },
    ],
    indexes: ["CREATE UNIQUE INDEX idx_dash_prefs_user ON dash_prefs (user)"],
  }));
}, (app) => { try { app.delete(app.findCollectionByNameOrId("dash_prefs")); } catch (_) {} });
