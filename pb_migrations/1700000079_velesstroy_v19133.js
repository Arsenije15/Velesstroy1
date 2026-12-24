/// <reference path="../pb_data/types.d.ts" />
// 1.9.133: «🏷 Наклейки» — плотный QR заменяется ссылкой: текст наклейки хранится здесь, страница /l.html?k=<token> открывается у всех без входа.
// Пишется только через /api/vs/labels/link; читать — /api/vs/pub/label/{token}. Ссылку можно выключить в программе (off).
migrate((app) => {
  app.save(new Collection({
    type: "base", name: "label_links", listRule: null, viewRule: null, createRule: null, updateRule: null, deleteRule: null,
    fields: [
      { name: "token", type: "text", max: 40, required: true },
      { name: "text", type: "text", max: 20000 },
      { name: "upd", type: "text", max: 40 },
      { name: "off", type: "bool" },
      { name: "views", type: "number" },
      { name: "created_by", type: "text", max: 40 },
      { name: "created", type: "autodate", onCreate: true, onUpdate: false },
      { name: "updated", type: "autodate", onCreate: true, onUpdate: true },
    ],
    indexes: ["CREATE UNIQUE INDEX idx_label_links_token ON label_links (token)"],
  }));
}, (app) => { try { app.delete(app.findCollectionByNameOrId("label_links")); } catch (_) {} });
