/// <reference path="../pb_data/types.d.ts" />
// 1.9.134: «📌 Мой день» — личная доска заявок за день (только своя, на сервере: одна на телефоне и ПК).
// items = JSON [{id, from}] — id заявки (requests), from = день, когда добавлена (для «со вчера»). Пишется только через /api/vs/myday*.
migrate((app) => {
  app.save(new Collection({
    type: "base", name: "my_day", listRule: null, viewRule: null, createRule: null, updateRule: null, deleteRule: null,
    fields: [
      { name: "user", type: "relation", collectionId: "_pb_users_auth_", maxSelect: 1, cascadeDelete: true, required: true },
      { name: "day", type: "text", max: 10, required: true },
      { name: "items", type: "json", maxSize: 200000 },
      { name: "sent", type: "text", max: 40 },
      { name: "created", type: "autodate", onCreate: true, onUpdate: false },
      { name: "updated", type: "autodate", onCreate: true, onUpdate: true },
    ],
    indexes: ["CREATE UNIQUE INDEX idx_my_day_user_day ON my_day (user, day)"],
  }));
}, (app) => { try { app.delete(app.findCollectionByNameOrId("my_day")); } catch (_) {} });
