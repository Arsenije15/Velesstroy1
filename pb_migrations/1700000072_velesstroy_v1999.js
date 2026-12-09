/// <reference path="../pb_data/types.d.ts" />
// 1.9.99: 🧠 дневник (видит только автор), 🕳 отметки «отложить / не напоминать», снимки проверки (для 🔔 и вечернего итога)
migrate((app) => {
  const own = "user = @request.auth.id";
  app.save(new Collection({ type: "base", name: "diary", listRule: own, viewRule: own, createRule: null, updateRule: null, deleteRule: null,
    fields: [{ name: "user", type: "relation", collectionId: "_pb_users_auth_", maxSelect: 1, required: true, cascadeDelete: true }, { name: "cat", type: "text", max: 20 },
      { name: "text", type: "text", max: 20000 }, { name: "photo", type: "file", maxSelect: 1, maxSize: 15728640, protected: true }, { name: "done", type: "bool" }, { name: "done_at", type: "text", max: 40 },
      { name: "created", type: "autodate", onCreate: true, onUpdate: false }, { name: "updated", type: "autodate", onCreate: true, onUpdate: true }],
    indexes: ["CREATE INDEX idx_diary_user ON diary (user, created)"] }));
  app.save(new Collection({ type: "base", name: "holes_marks", listRule: null, viewRule: null, createRule: null, updateRule: null, deleteRule: null,
    fields: [{ name: "user", type: "relation", collectionId: "_pb_users_auth_", maxSelect: 1, cascadeDelete: true }, { name: "key", type: "text", max: 300 }, { name: "mute", type: "bool" },
      { name: "until", type: "text", max: 40 }, { name: "reason", type: "text", max: 500 }, { name: "text", type: "text", max: 300 },
      { name: "created", type: "autodate", onCreate: true, onUpdate: false }],
    indexes: ["CREATE INDEX idx_holes_marks ON holes_marks (user, key)"] }));
  app.save(new Collection({ type: "base", name: "holes_snap", listRule: null, viewRule: null, createRule: null, updateRule: null, deleteRule: null,
    fields: [{ name: "user", type: "relation", collectionId: "_pb_users_auth_", maxSelect: 1, cascadeDelete: true }, { name: "keys", type: "text", max: 200000 }, { name: "n", type: "number" },
      { name: "new_n", type: "number" }, { name: "at", type: "text", max: 40 }, { name: "evening_at", type: "text", max: 40 }, { name: "day", type: "text", max: 20 }, { name: "day_map", type: "text", max: 500000 },
      { name: "updated", type: "autodate", onCreate: true, onUpdate: true }],
    indexes: ["CREATE UNIQUE INDEX idx_holes_snap_user ON holes_snap (user)"] }));
}, (app) => { ["diary", "holes_marks", "holes_snap"].forEach((n) => { try { app.delete(app.findCollectionByNameOrId(n)); } catch (_) {} }); });
