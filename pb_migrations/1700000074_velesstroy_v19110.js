/// <reference path="../pb_data/types.d.ts" />
// 1.9.110: 💬 чат склада — сообщения (свои и вставленная переписка), файлы, что из них записано
const FULL = '@request.auth.id != "" && @request.auth.scope = "" && @request.auth.role != "coord"';
migrate((app) => {
  app.save(new Collection({
    type: "base", name: "chat_msgs", listRule: FULL, viewRule: FULL, createRule: null, updateRule: null, deleteRule: null,
    fields: [
      { name: "author", type: "text", max: 60 }, { name: "at", type: "text", max: 16 }, { name: "text", type: "text", max: 20000 },
      { name: "files", type: "file", maxSelect: 10, maxSize: 31457280, protected: true },
      { name: "kind", type: "text", max: 10 }, { name: "status", type: "text", max: 10 }, { name: "refs", type: "text", max: 200 },
      { name: "result", type: "json", maxSize: 20000 }, { name: "rkey", type: "text", max: 400 }, { name: "batch", type: "text", max: 40 }, { name: "src", type: "text", max: 10 },
      { name: "by", type: "relation", collectionId: "_pb_users_auth_", maxSelect: 1, cascadeDelete: false }, { name: "by_name", type: "text", max: 200 },
      { name: "created", type: "autodate", onCreate: true, onUpdate: false },
    ],
    indexes: ["CREATE INDEX idx_chat_at ON chat_msgs (at)", "CREATE INDEX idx_chat_rkey ON chat_msgs (rkey)"],
  }));
}, (app) => { try { app.delete(app.findCollectionByNameOrId("chat_msgs")); } catch (_) {} });
