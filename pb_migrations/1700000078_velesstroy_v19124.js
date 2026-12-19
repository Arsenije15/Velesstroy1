/// <reference path="../pb_data/types.d.ts" />
// 1.9.124: «📨 Замечания» — сообщения Арсению от СКК / склада (со страницы «УПД → ЖВК»): замечание или предложение, скриншот / видео.
// Пишется только через /api/vs/feedback; видят и отмечают «Сделано» админ / руководитель в программе. Видео старше 90 дней удаляется (cron).
migrate((app) => {
  const SEE = '@request.auth.id != "" && @request.auth.active = true && @request.auth.scope = "" && (@request.auth.role = "admin" || @request.auth.role = "manager")';
  app.save(new Collection({
    type: "base", name: "feedback", listRule: SEE, viewRule: SEE, createRule: null, updateRule: SEE, deleteRule: SEE,
    fields: [
      { name: "kind", type: "select", maxSelect: 1, values: ["remark", "idea"] },
      { name: "text", type: "text", max: 5000 },
      { name: "files", type: "file", maxSelect: 5, maxSize: 52428800, protected: true },
      { name: "by", type: "relation", collectionId: "_pb_users_auth_", maxSelect: 1, cascadeDelete: false },
      { name: "by_name", type: "text", max: 200 },
      { name: "page", type: "text", max: 200 },
      { name: "done", type: "bool" },
      { name: "done_at", type: "text", max: 40 },
      { name: "done_by", type: "text", max: 200 },
      { name: "video_removed", type: "number" },
      { name: "created", type: "autodate", onCreate: true, onUpdate: false },
      { name: "updated", type: "autodate", onCreate: true, onUpdate: true },
    ],
    indexes: ["CREATE INDEX idx_feedback_created ON feedback (created)"],
  }));
}, (app) => { try { app.delete(app.findCollectionByNameOrId("feedback")); } catch (_) {} });
